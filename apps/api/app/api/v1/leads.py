import csv
import io
from collections import defaultdict
from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.integrations.mock_adapters import MockCallTrackingAdapter
from app.models.business import Location
from app.models.lead import Campaign, Lead
from app.models.user import User
from app.schemas.phase3 import (
    CampaignCreateRequest,
    CampaignResponse,
    ChannelPerformanceItem,
    LeadCreateRequest,
    LeadResponse,
    LeadSummaryResponse,
    LeadSyncCallsRequest,
    LeadUpdateRequest,
)
from app.services.audit import record_audit_log
from app.services.lead_intelligence import (
    compute_response_minutes,
    find_duplicate_lead,
    normalize_email,
    normalize_phone,
)

router = APIRouter(tags=["leads"])


@router.get("/campaigns", response_model=list[CampaignResponse])
def list_campaigns(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Campaign]:
    return list(
        db.scalars(
            select(Campaign)
            .where(Campaign.tenant_id == current_user.tenant_id)
            .order_by(Campaign.created_at.desc())
        ).all()
    )


@router.post("/campaigns", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
def create_campaign(
    payload: CampaignCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> Campaign:
    location = db.scalar(
        select(Location).where(
            Location.id == payload.location_id,
            Location.tenant_id == current_user.tenant_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")

    campaign = Campaign(
        tenant_id=current_user.tenant_id,
        location_id=location.id,
        name=payload.name.strip(),
        channel=payload.channel,
        monthly_spend_cad=payload.monthly_spend_cad,
        spend_data_origin=payload.spend_data_origin,
    )
    db.add(campaign)
    db.flush()

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="campaign.created",
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"channel": campaign.channel, "spend_cad": campaign.monthly_spend_cad},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(campaign)
    return campaign


@router.get("/leads", response_model=list[LeadResponse])
def list_leads(
    location_id: uuid.UUID | None = Query(default=None),
    source_channel: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Lead]:
    stmt = select(Lead).where(Lead.tenant_id == current_user.tenant_id)
    if location_id is not None:
        stmt = stmt.where(Lead.location_id == location_id)
    if source_channel is not None:
        stmt = stmt.where(Lead.source_channel == source_channel)
    return list(db.scalars(stmt.order_by(Lead.received_at.desc())).all())


@router.post("/leads", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
def create_lead(
    payload: LeadCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> LeadResponse:
    location = db.scalar(
        select(Location).where(
            Location.id == payload.location_id,
            Location.tenant_id == current_user.tenant_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")

    if payload.campaign_id is not None:
        campaign = db.scalar(
            select(Campaign).where(
                Campaign.id == payload.campaign_id,
                Campaign.tenant_id == current_user.tenant_id,
            )
        )
        if campaign is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    phone_norm = normalize_phone(payload.phone)
    email_norm = normalize_email(str(payload.email) if payload.email else None)

    dup = find_duplicate_lead(
        db,
        tenant_id=current_user.tenant_id,
        location_id=location.id,
        phone_norm=phone_norm,
        email_norm=email_norm,
    )
    if dup is not None:
        resp = LeadResponse.model_validate(dup)
        resp.is_duplicate_merged = True
        return resp

    lead = Lead(
        tenant_id=current_user.tenant_id,
        location_id=location.id,
        campaign_id=payload.campaign_id,
        contact_name=payload.contact_name.strip(),
        phone_normalized=phone_norm,
        email_normalized=email_norm,
        service_requested=payload.service_requested.strip().lower(),
        notes=payload.notes,
        lead_type=payload.lead_type,
        source_channel=payload.source_channel,
        data_origin=payload.data_origin,
        is_mock=False,
        is_missed_call=(payload.lead_type == "missed_call"),
    )
    db.add(lead)
    db.flush()

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="lead.created",
        resource_type="lead",
        resource_id=str(lead.id),
        metadata={"channel": lead.source_channel, "lead_type": lead.lead_type},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(lead)
    return LeadResponse.model_validate(lead)


@router.patch("/leads/{lead_id}", response_model=LeadResponse)
def update_lead(
    lead_id: uuid.UUID,
    payload: LeadUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> Lead:
    lead = db.scalar(
        select(Lead).where(
            Lead.id == lead_id,
            Lead.tenant_id == current_user.tenant_id,
        )
    )
    if lead is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    if payload.quality is not None:
        lead.quality = payload.quality
    if payload.stage is not None:
        lead.stage = payload.stage
    if payload.mark_responded_now and lead.first_responded_at is None:
        now = datetime.now(timezone.utc)
        lead.first_responded_at = now
        lead.response_time_minutes = compute_response_minutes(lead.received_at, now)

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="lead.updated",
        resource_type="lead",
        resource_id=str(lead.id),
        metadata={"quality": lead.quality, "stage": lead.stage},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(lead)
    return lead


@router.post("/leads/sync-mock-calls", response_model=list[LeadResponse])
def sync_mock_calls(
    payload: LeadSyncCallsRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> list[Lead]:
    """Sync call & missed-call leads from clearly labelled MockCallTrackingAdapter."""
    location = db.scalar(
        select(Location).where(
            Location.id == payload.location_id,
            Location.tenant_id == current_user.tenant_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")

    adapter = MockCallTrackingAdapter()
    result = adapter.fetch_recent_calls(location.city)
    synced: list[Lead] = []

    for rec in result.records:
        existing = db.scalar(
            select(Lead).where(
                Lead.tenant_id == current_user.tenant_id,
                Lead.location_id == location.id,
                Lead.external_source == "mock_call_tracking",
                Lead.external_id == rec["external_id"],
            )
        )
        if existing is not None:
            synced.append(existing)
            continue

        lead = Lead(
            tenant_id=current_user.tenant_id,
            location_id=location.id,
            external_source="mock_call_tracking",
            external_id=rec["external_id"],
            contact_name=rec["contact_name"],
            phone_normalized=normalize_phone(rec["phone"]),
            service_requested=rec["service_requested"],
            notes=rec["notes"],
            lead_type=rec["lead_type"],
            source_channel=rec["source_channel"],
            data_origin=result.data_origin,
            is_mock=result.is_mock,
            is_missed_call=rec["is_missed_call"],
            quality="qualified" if not rec["is_missed_call"] else "pending",
            stage="contacted" if not rec["is_missed_call"] else "new",
            received_at=rec["received_at"],
            first_responded_at=rec["first_responded_at"],
            response_time_minutes=compute_response_minutes(
                rec["received_at"], rec["first_responded_at"]
            ),
        )
        db.add(lead)
        synced.append(lead)

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="leads.mock_calls_synced",
        resource_type="location",
        resource_id=str(location.id),
        metadata={"calls_synced": len(synced)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    for lead in synced:
        db.refresh(lead)
    return synced


@router.get("/leads/summary", response_model=LeadSummaryResponse)
def get_lead_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeadSummaryResponse:
    leads = list(
        db.scalars(select(Lead).where(Lead.tenant_id == current_user.tenant_id)).all()
    )
    campaigns = list(
        db.scalars(
            select(Campaign).where(
                Campaign.tenant_id == current_user.tenant_id,
                Campaign.is_active.is_(True),
            )
        ).all()
    )

    total = len(leads)
    qualified = sum(1 for l in leads if l.quality == "qualified")
    missed = sum(1 for l in leads if l.is_missed_call)
    booked = sum(1 for l in leads if l.stage == "booked")

    resp_times = [l.response_time_minutes for l in leads if l.response_time_minutes is not None]
    avg_resp = round(sum(resp_times) / len(resp_times), 1) if resp_times else None

    total_spend = sum(c.monthly_spend_cad for c in campaigns)
    overall_cpl = round(total_spend / total, 2) if (total > 0 and total_spend > 0) else None
    conv_rate = round((booked / total) * 100.0, 1) if total > 0 else None

    spend_by_ch: dict[str, float] = defaultdict(float)
    origin_by_ch: dict[str, str] = {}
    for c in campaigns:
        spend_by_ch[c.channel] += c.monthly_spend_cad
        origin_by_ch[c.channel] = c.spend_data_origin

    leads_by_ch: dict[str, list[Lead]] = defaultdict(list)
    for l in leads:
        leads_by_ch[l.source_channel].append(l)

    all_channels = sorted(set(spend_by_ch.keys()) | set(leads_by_ch.keys()))
    by_channel: list[ChannelPerformanceItem] = []
    for ch in all_channels:
        ch_leads = leads_by_ch[ch]
        ch_spend = spend_by_ch[ch]
        ch_cpl = round(ch_spend / len(ch_leads), 2) if (len(ch_leads) > 0 and ch_spend > 0) else None
        by_channel.append(
            ChannelPerformanceItem(
                channel=ch,
                lead_count=len(ch_leads),
                qualified_count=sum(1 for l in ch_leads if l.quality == "qualified"),
                booked_count=sum(1 for l in ch_leads if l.stage == "booked"),
                monthly_spend_cad=round(ch_spend, 2),
                cost_per_lead_cad=ch_cpl,
                spend_data_origin=origin_by_ch.get(ch, "unavailable"),
            )
        )

    return LeadSummaryResponse(
        total_leads=total,
        qualified_leads=qualified,
        missed_calls=missed,
        booked_leads=booked,
        avg_response_time_minutes=avg_resp,
        overall_cost_per_lead_cad=overall_cpl,
        conversion_rate_pct=conv_rate,
        contains_mock_data=any(l.is_mock for l in leads),
        by_channel=by_channel,
    )


@router.get("/leads/export.csv")
def export_leads_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    leads = list(
        db.scalars(
            select(Lead)
            .where(Lead.tenant_id == current_user.tenant_id)
            .order_by(Lead.received_at.desc())
        ).all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "contact_name",
            "phone",
            "email",
            "source_channel",
            "lead_type",
            "quality",
            "stage",
            "is_missed_call",
            "response_time_minutes",
            "data_origin",
            "is_mock",
        ]
    )
    for l in leads:
        writer.writerow(
            [
                str(l.id),
                l.contact_name,
                l.phone_normalized or "",
                l.email_normalized or "",
                l.source_channel,
                l.lead_type,
                l.quality,
                l.stage,
                l.is_missed_call,
                l.response_time_minutes if l.response_time_minutes is not None else "",
                l.data_origin,
                l.is_mock,
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=growlocal_leads.csv"},
    )
