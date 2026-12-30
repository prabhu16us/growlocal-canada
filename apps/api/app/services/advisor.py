import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.provider import get_ai_provider
from app.models.advisor import AIRecommendation
from app.models.growth import Estimate, RevenueRecord
from app.models.lead import Lead
from app.models.reputation import Review
from app.models.visibility import VisibilitySnapshot


def build_tenant_context(db: Session, *, tenant_id: uuid.UUID) -> dict:
    """Aggregate real, grounded tenant metrics across Phases 2-4."""
    snapshots = list(
        db.scalars(
            select(VisibilitySnapshot).where(VisibilitySnapshot.tenant_id == tenant_id)
        ).all()
    )
    reviews = list(
        db.scalars(select(Review).where(Review.tenant_id == tenant_id)).all()
    )
    leads = list(
        db.scalars(select(Lead).where(Lead.tenant_id == tenant_id)).all()
    )
    estimates = list(
        db.scalars(select(Estimate).where(Estimate.tenant_id == tenant_id)).all()
    )
    revs = list(
        db.scalars(select(RevenueRecord).where(RevenueRecord.tenant_id == tenant_id)).all()
    )

    maps_ranks = [s.maps_rank for s in snapshots if s.maps_rank is not None]
    avg_rank = round(sum(maps_ranks) / len(maps_ranks), 1) if maps_ranks else None

    total_revs = len(reviews)
    avg_rating = (
        round(sum(r.rating for r in reviews) / total_revs, 2) if total_revs else None
    )

    resp_times = [l.response_time_minutes for l in leads if l.response_time_minutes is not None]
    avg_resp = round(sum(resp_times) / len(resp_times), 1) if resp_times else None

    total_est = len(estimates)
    accepted_est = sum(1 for e in estimates if e.status == "accepted")
    acc_rate = round((accepted_est / total_est) * 100.0, 1) if total_est else None
    lost_val = round(
        sum(e.amount_cad for e in estimates if e.status in ("declined", "expired")), 2
    )

    contains_mock = any(
        [
            any(s.is_mock for s in snapshots),
            any(r.is_mock for r in reviews),
            any(l.is_mock for l in leads),
            any(e.is_mock for e in estimates),
            any(rv.is_mock for rv in revs),
        ]
    )

    return {
        "contains_mock_data": contains_mock,
        "visibility": {
            "snapshot_count": len(snapshots),
            "avg_maps_rank": avg_rank,
        },
        "reputation": {
            "total_reviews": total_revs,
            "average_rating": avg_rating,
            "negative_alerts": sum(1 for r in reviews if r.is_negative_alert),
            "unanswered_reviews": sum(1 for r in reviews if r.reply_status != "published"),
        },
        "leads": {
            "total_leads": len(leads),
            "missed_calls": sum(1 for l in leads if l.is_missed_call),
            "avg_response_time_minutes": avg_resp,
        },
        "growth": {
            "total_estimates": total_est,
            "accepted_estimates": accepted_est,
            "estimate_acceptance_rate_pct": acc_rate,
            "lost_opportunities_value_cad": lost_val,
            "total_revenue_cad": round(sum(rv.amount_cad for rv in revs), 2),
        },
    }


def generate_and_store_recommendations(
    db: Session,
    *,
    tenant_id: uuid.UUID,
    provider_name: str | None = None,
) -> list[AIRecommendation]:
    """Run AI Advisor on grounded tenant context and persist recommendations."""
    context = build_tenant_context(db, tenant_id=tenant_id)
    provider = get_ai_provider(provider_name)
    insights = provider.generate_insights(context)

    created: list[AIRecommendation] = []
    for ins in insights:
        rec = AIRecommendation(
            tenant_id=tenant_id,
            category=ins.category,
            provider_used=provider.name,
            status="active",
            observation=ins.observation,
            supporting_data=ins.supporting_data,
            business_impact=ins.business_impact,
            recommended_action=ins.recommended_action,
            confidence_level=ins.confidence_level,
            data_limitations=ins.data_limitations,
        )
        db.add(rec)
        created.append(rec)
    return created
