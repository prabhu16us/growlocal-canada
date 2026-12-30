import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.advisor import AIRecommendation
from app.models.user import User
from app.schemas.phase5 import (
    AIRecommendationResponse,
    AdvisorAnalyzeRequest,
    RecommendationStatusRequest,
)
from app.services.advisor import generate_and_store_recommendations
from app.services.audit import record_audit_log

router = APIRouter(prefix="/advisor", tags=["advisor"])


@router.post("/analyze", response_model=list[AIRecommendationResponse])
def run_advisor_analysis(
    payload: AdvisorAnalyzeRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> list[AIRecommendation]:
    """Analyze grounded tenant data and generate 6-part AI recommendations."""
    created = generate_and_store_recommendations(
        db,
        tenant_id=current_user.tenant_id,
        provider_name=payload.provider,
    )
    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="advisor.analyzed",
        resource_type="ai_recommendation",
        metadata={"recommendations_generated": len(created)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    for rec in created:
        db.refresh(rec)
    return created


@router.get("/recommendations", response_model=list[AIRecommendationResponse])
def list_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AIRecommendation]:
    return list(
        db.scalars(
            select(AIRecommendation)
            .where(AIRecommendation.tenant_id == current_user.tenant_id)
            .order_by(AIRecommendation.created_at.desc())
        ).all()
    )


@router.patch("/recommendations/{rec_id}/status", response_model=AIRecommendationResponse)
def update_recommendation_status(
    rec_id: uuid.UUID,
    payload: RecommendationStatusRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> AIRecommendation:
    rec = db.scalar(
        select(AIRecommendation).where(
            AIRecommendation.id == rec_id,
            AIRecommendation.tenant_id == current_user.tenant_id,
        )
    )
    if rec is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found"
        )

    rec.status = payload.status
    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="advisor.status_updated",
        resource_type="ai_recommendation",
        resource_id=str(rec.id),
        metadata={"status": rec.status},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(rec)
    return rec
