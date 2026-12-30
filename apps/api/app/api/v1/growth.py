from collections import defaultdict
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.business import Location
from app.models.growth import Customer, Estimate, Job, RevenueRecord
from app.models.lead import Campaign
from app.models.user import User
from app.schemas.phase4 import (
    ChannelRevenueItem,
    EstimateResponse,
    GrowthSummaryResponse,
    GrowthSyncRequest,
    GrowthSyncResponse,
    JobResponse,
)
from app.services.audit import record_audit_log
from app.services.growth_attribution import sync_mock_jobber_for_location

router = APIRouter(prefix="/growth", tags=["growth"])


@router.post("/sync-mock-jobber", response_model=GrowthSyncResponse)
def sync_mock_jobber(
    payload: GrowthSyncRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> GrowthSyncResponse:
    """Sync customers, estimates, jobs, and revenue from clearly labelled MockJobberAdapter."""
    location = db.scalar(
        select(Location).where(
            Location.id == payload.location_id,
            Location.tenant_id == current_user.tenant_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")

    counts = sync_mock_jobber_for_location(
        db,
        tenant_id=current_user.tenant_id,
        location=location,
    )
    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="growth.mock_jobber_synced",
        resource_type="location",
        resource_id=str(location.id),
        metadata=counts,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    return GrowthSyncResponse(
        provider="mock_jobber",
        is_mock=True,
        customers_created=counts["customers"],
        estimates_created=counts["estimates"],
        jobs_created=counts["jobs"],
        revenue_records_created=counts["revenue_records"],
    )


@router.get("/estimates", response_model=list[EstimateResponse])
def list_estimates(
    location_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Estimate]:
    stmt = select(Estimate).where(Estimate.tenant_id == current_user.tenant_id)
    if location_id is not None:
        stmt = stmt.where(Estimate.location_id == location_id)
    return list(db.scalars(stmt.order_by(Estimate.issued_at.desc())).all())


@router.get("/jobs", response_model=list[JobResponse])
def list_jobs(
    location_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Job]:
    stmt = select(Job).where(Job.tenant_id == current_user.tenant_id)
    if location_id is not None:
        stmt = stmt.where(Job.location_id == location_id)
    return list(db.scalars(stmt.order_by(Job.created_at.desc())).all())


@router.get("/summary", response_model=GrowthSummaryResponse)
def get_growth_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GrowthSummaryResponse:
    estimates = list(
        db.scalars(select(Estimate).where(Estimate.tenant_id == current_user.tenant_id)).all()
    )
    jobs = list(
        db.scalars(select(Job).where(Job.tenant_id == current_user.tenant_id)).all()
    )
    revs = list(
        db.scalars(
            select(RevenueRecord).where(RevenueRecord.tenant_id == current_user.tenant_id)
        ).all()
    )
    customers = list(
        db.scalars(select(Customer).where(Customer.tenant_id == current_user.tenant_id)).all()
    )
    campaigns = list(
        db.scalars(
            select(Campaign).where(
                Campaign.tenant_id == current_user.tenant_id,
                Campaign.is_active.is_(True),
            )
        ).all()
    )

    total_est = len(estimates)
    accepted_est = sum(1 for e in estimates if e.status == "accepted")
    acceptance_rate = (
        round((accepted_est / total_est) * 100.0, 1) if total_est > 0 else None
    )
    lost_ests = [e for e in estimates if e.status in ("declined", "expired")]
    lost_value = round(sum(e.amount_cad for e in lost_ests), 2)

    booked_jobs = sum(1 for j in jobs if j.status in ("booked", "in_progress", "completed"))
    completed_jobs = sum(1 for j in jobs if j.status == "completed")
    repeat_customers = sum(1 for c in customers if c.total_jobs_count > 1)
    total_rev = round(sum(r.amount_cad for r in revs), 2)

    spend_by_ch: dict[str, float] = defaultdict(float)
    for c in campaigns:
        spend_by_ch[c.channel] += c.monthly_spend_cad

    est_by_ch: dict[str, list[Estimate]] = defaultdict(list)
    for e in estimates:
        est_by_ch[e.source_channel].append(e)

    jobs_by_ch: dict[str, list[Job]] = defaultdict(list)
    for j in jobs:
        jobs_by_ch[j.source_channel].append(j)

    rev_by_ch: dict[str, float] = defaultdict(float)
    for r in revs:
        rev_by_ch[r.source_channel] += r.amount_cad

    all_channels = sorted(
        set(spend_by_ch.keys()) | set(est_by_ch.keys()) | set(jobs_by_ch.keys()) | set(rev_by_ch.keys())
    )
    by_channel: list[ChannelRevenueItem] = []
    for ch in all_channels:
        ch_est = est_by_ch[ch]
        ch_jobs = jobs_by_ch[ch]
        ch_rev = round(rev_by_ch[ch], 2)
        ch_spend = round(spend_by_ch[ch], 2)
        roi = round(ch_rev / ch_spend, 2) if ch_spend > 0 else None
        by_channel.append(
            ChannelRevenueItem(
                channel=ch,
                estimates_count=len(ch_est),
                accepted_estimates_count=sum(1 for e in ch_est if e.status == "accepted"),
                booked_jobs_count=sum(
                    1 for j in ch_jobs if j.status in ("booked", "in_progress", "completed")
                ),
                completed_jobs_count=sum(1 for j in ch_jobs if j.status == "completed"),
                attributed_revenue_cad=ch_rev,
                spend_cad=ch_spend,
                roi_multiple=roi,
            )
        )

    return GrowthSummaryResponse(
        total_estimates=total_est,
        accepted_estimates=accepted_est,
        estimate_acceptance_rate_pct=acceptance_rate,
        lost_opportunities_count=len(lost_ests),
        lost_opportunities_value_cad=lost_value,
        booked_jobs=booked_jobs,
        completed_jobs=completed_jobs,
        repeat_customers=repeat_customers,
        total_attributed_revenue_cad=total_rev,
        contains_mock_data=any(r.is_mock for r in revs) or any(e.is_mock for e in estimates),
        by_channel=by_channel,
    )
