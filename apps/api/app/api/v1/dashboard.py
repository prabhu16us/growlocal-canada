from collections import defaultdict
from datetime import date, datetime, time, timezone
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.advisor import AIRecommendation
from app.models.growth import Customer, Job, RevenueRecord
from app.models.lead import Lead
from app.models.reputation import Review
from app.models.user import User
from app.models.visibility import VisibilitySnapshot
from app.schemas.phase7 import (
    ChannelDashboardItem,
    ExecutiveDashboardResponse,
    LabeledMetric,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _to_utc_range(
    date_from: date | None, date_to: date | None
) -> tuple[datetime | None, datetime | None]:
    start = (
        datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        if date_from
        else None
    )
    end = (
        datetime.combine(date_to, time.max, tzinfo=timezone.utc)
        if date_to
        else None
    )
    return start, end


@router.get("/overview", response_model=ExecutiveDashboardResponse)
def get_executive_dashboard(
    location_id: uuid.UUID | None = Query(default=None),
    channel: str | None = Query(default=None),
    service_category: str | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExecutiveDashboardResponse:
    """Module G Executive Dashboard aggregating Modules A-F with provenance labels."""
    tid = current_user.tenant_id
    start_dt, end_dt = _to_utc_range(date_from, date_to)

    # Leads
    lead_stmt = select(Lead).where(Lead.tenant_id == tid)
    if location_id:
        lead_stmt = lead_stmt.where(Lead.location_id == location_id)
    if channel:
        lead_stmt = lead_stmt.where(Lead.source_channel == channel)
    if service_category:
        lead_stmt = lead_stmt.where(Lead.service_requested == service_category.lower())
    if start_dt:
        lead_stmt = lead_stmt.where(Lead.received_at >= start_dt)
    if end_dt:
        lead_stmt = lead_stmt.where(Lead.received_at <= end_dt)
    leads = list(db.scalars(lead_stmt).all())

    # Jobs
    job_stmt = select(Job).where(Job.tenant_id == tid)
    if location_id:
        job_stmt = job_stmt.where(Job.location_id == location_id)
    if channel:
        job_stmt = job_stmt.where(Job.source_channel == channel)
    if service_category:
        job_stmt = job_stmt.where(Job.service_category == service_category.lower())
    jobs = list(db.scalars(job_stmt).all())

    # Revenue
    rev_stmt = select(RevenueRecord).where(RevenueRecord.tenant_id == tid)
    if location_id:
        rev_stmt = rev_stmt.where(RevenueRecord.location_id == location_id)
    if channel:
        rev_stmt = rev_stmt.where(RevenueRecord.source_channel == channel)
    if start_dt:
        rev_stmt = rev_stmt.where(RevenueRecord.recorded_at >= start_dt)
    if end_dt:
        rev_stmt = rev_stmt.where(RevenueRecord.recorded_at <= end_dt)
    revs = list(db.scalars(rev_stmt).all())

    # Visibility & Reviews
    vis_stmt = select(VisibilitySnapshot).where(VisibilitySnapshot.tenant_id == tid)
    if location_id:
        vis_stmt = vis_stmt.where(VisibilitySnapshot.location_id == location_id)
    snapshots = list(db.scalars(vis_stmt).all())

    rev_q = select(Review).where(Review.tenant_id == tid)
    if location_id:
        rev_q = rev_q.where(Review.location_id == location_id)
    reviews = list(db.scalars(rev_q).all())

    cust_q = select(Customer).where(Customer.tenant_id == tid)
    if location_id:
        cust_q = cust_q.where(Customer.location_id == location_id)
    customers = list(db.scalars(cust_q).all())

    active_recs = list(
        db.scalars(
            select(AIRecommendation).where(
                AIRecommendation.tenant_id == tid,
                AIRecommendation.status == "active",
            )
        ).all()
    )

    total_leads = len(leads)
    qualified_leads = sum(1 for l in leads if l.quality == "qualified")
    missed_calls = sum(1 for l in leads if l.is_missed_call)
    booked_jobs = sum(1 for j in jobs if j.status in ("booked", "in_progress", "completed"))
    completed_jobs = sum(1 for j in jobs if j.status == "completed")
    total_rev = round(sum(r.amount_cad for r in revs), 2)

    conv_rate = round((booked_jobs / total_leads) * 100.0, 1) if total_leads > 0 else None
    ranks = [s.maps_rank for s in snapshots if s.maps_rank is not None]
    avg_rank = round(sum(ranks) / len(ranks), 1) if ranks else None
    avg_rating = (
        round(sum(r.rating for r in reviews) / len(reviews), 2) if reviews else None
    )
    repeat_custs = sum(1 for c in customers if c.total_jobs_count > 1)
    repeat_rate = (
        round((repeat_custs / len(customers)) * 100.0, 1) if customers else None
    )

    # Channel performance breakdown
    ch_leads: dict[str, int] = defaultdict(int)
    for l in leads:
        ch_leads[l.source_channel] += 1
    ch_jobs: dict[str, int] = defaultdict(int)
    for j in jobs:
        if j.status in ("booked", "in_progress", "completed"):
            ch_jobs[j.source_channel] += 1
    ch_rev: dict[str, float] = defaultdict(float)
    for r in revs:
        ch_rev[r.source_channel] += r.amount_cad

    all_channels = sorted(set(ch_leads) | set(ch_jobs) | set(ch_rev))
    channel_perf = [
        ChannelDashboardItem(
            channel=ch,
            leads=ch_leads[ch],
            booked_jobs=ch_jobs[ch],
            revenue_cad=round(ch_rev[ch], 2),
        )
        for ch in all_channels
    ]

    contains_mock = any(
        [
            any(l.is_mock for l in leads),
            any(j.is_mock for j in jobs),
            any(r.is_mock for r in revs),
            any(s.is_mock for s in snapshots),
            any(rv.is_mock for rv in reviews),
        ]
    )

    return ExecutiveDashboardResponse(
        total_enquiries=LabeledMetric(
            value=total_leads, origin="actual" if total_leads > 0 else "unavailable"
        ),
        qualified_leads=LabeledMetric(
            value=qualified_leads, origin="actual" if total_leads > 0 else "unavailable"
        ),
        missed_calls=LabeledMetric(
            value=missed_calls, origin="actual" if total_leads > 0 else "unavailable"
        ),
        booked_jobs=LabeledMetric(
            value=booked_jobs, origin="actual" if jobs else "unavailable"
        ),
        completed_jobs=LabeledMetric(
            value=completed_jobs, origin="actual" if jobs else "unavailable"
        ),
        conversion_rate_pct=LabeledMetric(
            value=conv_rate, origin="estimated" if conv_rate is not None else "unavailable"
        ),
        attributed_revenue_cad=LabeledMetric(
            value=total_rev,
            origin="actual" if revs else "unavailable",
        ),
        local_visibility_maps_rank=LabeledMetric(
            value=avg_rank, origin="estimated" if avg_rank is not None else "unavailable"
        ),
        average_review_rating=LabeledMetric(
            value=avg_rating, origin="actual" if avg_rating is not None else "unavailable"
        ),
        total_reviews=LabeledMetric(
            value=len(reviews), origin="actual" if reviews else "unavailable"
        ),
        repeat_customer_rate_pct=LabeledMetric(
            value=repeat_rate,
            origin="actual" if repeat_rate is not None else "unavailable",
        ),
        active_ai_recommendations=LabeledMetric(
            value=len(active_recs),
            origin="actual" if active_recs else "unavailable",
        ),
        contains_mock_data=contains_mock,
        channel_performance=channel_perf,
    )
