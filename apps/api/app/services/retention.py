from datetime import datetime, timezone
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.growth import Customer, Estimate, Job, RevenueRecord


def _classify_customer(
    *,
    total_jobs: int,
    lifetime_revenue: float,
    last_job_at: datetime | None,
    now: datetime,
) -> tuple[str, bool, bool]:
    """Return (segment, maintenance_opportunity, reactivation_candidate)."""
    days_since_last = None
    if last_job_at is not None:
        lj = last_job_at if last_job_at.tzinfo else last_job_at.replace(tzinfo=timezone.utc)
        days_since_last = (now - lj).days

    if total_jobs == 0:
        return "prospect_only", False, True
    if total_jobs >= 2 and lifetime_revenue >= 1000.0:
        maint = days_since_last is not None and days_since_last >= 180
        return "vip_repeat", maint, False
    if days_since_last is not None and days_since_last >= 365:
        return "at_risk_dormant", True, True
    if days_since_last is not None and days_since_last >= 180:
        return "maintenance_due", True, False
    return "single_job", False, False


def _estimate_ltv(total_jobs: int, lifetime_revenue: float) -> float:
    """Estimate 3-year customer LTV (explicitly labelled as estimated)."""
    if total_jobs == 0:
        return 0.0
    avg_ticket = lifetime_revenue / total_jobs
    projected_jobs = max(total_jobs + 1.5, 2.5)
    return round(avg_ticket * projected_jobs, 2)


def build_customer_retention_profiles(
    db: Session,
    *,
    tenant_id: uuid.UUID,
) -> list[dict]:
    """Compute retention segmentation, maintenance flags, and estimated LTV per customer."""
    now = datetime.now(timezone.utc)
    customers = list(
        db.scalars(
            select(Customer)
            .where(Customer.tenant_id == tenant_id)
            .order_by(Customer.lifetime_revenue_cad.desc())
        ).all()
    )
    jobs = list(
        db.scalars(select(Job).where(Job.tenant_id == tenant_id)).all()
    )

    last_job_by_cust: dict[uuid.UUID, datetime] = {}
    for j in jobs:
        dt = j.completed_at or j.scheduled_at or j.created_at
        prev = last_job_by_cust.get(j.customer_id)
        if prev is None or dt > prev:
            last_job_by_cust[j.customer_id] = dt

    profiles: list[dict] = []
    for c in customers:
        last_job_at = last_job_by_cust.get(c.id)
        segment, maint_opp, reactivate = _classify_customer(
            total_jobs=c.total_jobs_count,
            lifetime_revenue=c.lifetime_revenue_cad,
            last_job_at=last_job_at,
            now=now,
        )
        profiles.append(
            {
                "id": c.id,
                "full_name": c.full_name,
                "city": c.city,
                "phone_normalized": c.phone_normalized,
                "email_normalized": c.email_normalized,
                "total_jobs_count": c.total_jobs_count,
                "measured_lifetime_revenue_cad": round(c.lifetime_revenue_cad, 2),
                "estimated_ltv_cad": _estimate_ltv(c.total_jobs_count, c.lifetime_revenue_cad),
                "segment": segment,
                "maintenance_opportunity": maint_opp,
                "reactivation_candidate": reactivate,
                "last_job_at": last_job_at,
                "is_mock": c.is_mock,
            }
        )
    return profiles


def get_customer_history(
    db: Session,
    *,
    tenant_id: uuid.UUID,
    customer_id: uuid.UUID,
) -> dict | None:
    customer = db.scalar(
        select(Customer).where(
            Customer.id == customer_id,
            Customer.tenant_id == tenant_id,
        )
    )
    if customer is None:
        return None

    estimates = list(
        db.scalars(
            select(Estimate)
            .where(Estimate.tenant_id == tenant_id, Estimate.customer_id == customer.id)
            .order_by(Estimate.issued_at.desc())
        ).all()
    )
    jobs = list(
        db.scalars(
            select(Job)
            .where(Job.tenant_id == tenant_id, Job.customer_id == customer.id)
            .order_by(Job.created_at.desc())
        ).all()
    )
    revs = list(
        db.scalars(
            select(RevenueRecord)
            .where(
                RevenueRecord.tenant_id == tenant_id,
                RevenueRecord.customer_id == customer.id,
            )
            .order_by(RevenueRecord.recorded_at.desc())
        ).all()
    )
    return {
        "customer": customer,
        "estimates": estimates,
        "jobs": jobs,
        "revenue_records": revs,
    }
