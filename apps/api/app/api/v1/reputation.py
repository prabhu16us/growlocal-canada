from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.integrations.mock_adapters import MockGBPAdapter
from app.models.business import Business, Location
from app.models.reputation import Review
from app.models.user import User
from app.schemas.phase2 import (
    DraftReplyRequest,
    ReputationSummaryResponse,
    ReputationSyncRequest,
    ReviewResponse,
)
from app.services.audit import record_audit_log
from app.services.reputation import classify_sentiment, generate_draft_reply

router = APIRouter(prefix="/reputation", tags=["reputation"])


@router.post("/sync", response_model=list[ReviewResponse])
def sync_reviews_mock(
    payload: ReputationSyncRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> list[Review]:
    """Sync reviews from clearly labelled MockGBPAdapter with deduplication."""
    location = db.scalar(
        select(Location).where(
            Location.id == payload.location_id,
            Location.tenant_id == current_user.tenant_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")

    business = db.scalar(
        select(Business).where(
            Business.id == location.business_id,
            Business.tenant_id == current_user.tenant_id,
        )
    )
    biz_name = business.name if business else "Your Business"

    adapter = MockGBPAdapter()
    result = adapter.fetch_reviews(biz_name, location.city)

    synced: list[Review] = []
    for rec in result.records:
        existing = db.scalar(
            select(Review).where(
                Review.tenant_id == current_user.tenant_id,
                Review.location_id == location.id,
                Review.external_review_id == rec["external_review_id"],
            )
        )
        if existing is not None:
            synced.append(existing)
            continue

        sentiment, is_neg_alert = classify_sentiment(rec["rating"])
        review = Review(
            tenant_id=current_user.tenant_id,
            location_id=location.id,
            external_review_id=rec["external_review_id"],
            source_system="mock_gbp",
            data_origin=result.data_origin,
            is_mock=result.is_mock,
            reviewer_name=rec["reviewer_name"],
            rating=rec["rating"],
            comment=rec["comment"],
            sentiment=sentiment,
            is_negative_alert=is_neg_alert,
            reviewed_at=rec["reviewed_at"],
            reply_status="none",
        )
        db.add(review)
        synced.append(review)

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="reputation.mock_synced",
        resource_type="location",
        resource_id=str(location.id),
        metadata={"reviews_synced": len(synced)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    for rev in synced:
        db.refresh(rev)
    return synced


@router.get("/reviews", response_model=list[ReviewResponse])
def list_reviews(
    location_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Review]:
    stmt = select(Review).where(Review.tenant_id == current_user.tenant_id)
    if location_id is not None:
        stmt = stmt.where(Review.location_id == location_id)
    return list(db.scalars(stmt.order_by(Review.reviewed_at.desc())).all())


@router.get("/summary", response_model=ReputationSummaryResponse)
def get_reputation_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReputationSummaryResponse:
    reviews = list(
        db.scalars(select(Review).where(Review.tenant_id == current_user.tenant_id)).all()
    )
    total = len(reviews)
    avg = round(sum(r.rating for r in reviews) / total, 2) if total else None
    return ReputationSummaryResponse(
        total_reviews=total,
        average_rating=avg,
        negative_alerts=sum(1 for r in reviews if r.is_negative_alert),
        pending_approval_count=sum(1 for r in reviews if r.reply_status == "draft"),
        published_replies_count=sum(1 for r in reviews if r.reply_status == "published"),
        contains_mock_data=any(r.is_mock for r in reviews),
    )


@router.post("/reviews/{review_id}/draft-reply", response_model=ReviewResponse)
def draft_review_reply(
    review_id: uuid.UUID,
    payload: DraftReplyRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> Review:
    """Create or update a draft reply. Requires explicit approval before publishing."""
    review = db.scalar(
        select(Review).where(
            Review.id == review_id,
            Review.tenant_id == current_user.tenant_id,
        )
    )
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    if payload.draft_reply and payload.draft_reply.strip():
        draft_text = payload.draft_reply.strip()
    else:
        location = db.scalar(
            select(Location).where(
                Location.id == review.location_id,
                Location.tenant_id == current_user.tenant_id,
            )
        )
        business = (
            db.scalar(
                select(Business).where(
                    Business.id == location.business_id,
                    Business.tenant_id == current_user.tenant_id,
                )
            )
            if location
            else None
        )
        draft_text = generate_draft_reply(
            reviewer_name=review.reviewer_name,
            rating=review.rating,
            business_name=business.name if business else "Our Team",
            city=location.city if location else "your area",
        )

    review.draft_reply = draft_text
    review.reply_status = "draft"
    review.approved_by_user_id = None
    review.approved_at = None

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="reputation.reply_drafted",
        resource_type="review",
        resource_id=str(review.id),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(review)
    return review


@router.post("/reviews/{review_id}/approve-reply", response_model=ReviewResponse)
def approve_review_reply(
    review_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> Review:
    """Explicit customer approval gate before a review reply can be published."""
    review = db.scalar(
        select(Review).where(
            Review.id == review_id,
            Review.tenant_id == current_user.tenant_id,
        )
    )
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    if not review.draft_reply or review.reply_status != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A draft reply must exist before approval",
        )

    review.reply_status = "approved"
    review.approved_by_user_id = current_user.id
    review.approved_at = datetime.now(timezone.utc)

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="reputation.reply_approved",
        resource_type="review",
        resource_id=str(review.id),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(review)
    return review


@router.post("/reviews/{review_id}/publish-reply", response_model=ReviewResponse)
def publish_review_reply(
    review_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> Review:
    """Publish an approved reply (enforces prior customer approval)."""
    review = db.scalar(
        select(Review).where(
            Review.id == review_id,
            Review.tenant_id == current_user.tenant_id,
        )
    )
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    if review.reply_status != "approved" or not review.approved_by_user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Customer approval is required before publishing a review reply",
        )

    review.published_reply = review.draft_reply
    review.reply_status = "published"
    review.published_at = datetime.now(timezone.utc)

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="reputation.reply_published",
        resource_type="review",
        resource_id=str(review.id),
        metadata={"is_mock": review.is_mock},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(review)
    return review
