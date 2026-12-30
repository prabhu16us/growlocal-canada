import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.integrations.mock_adapters import MockGBPAdapter, MockRankTrackerAdapter
from app.models.business import Location
from app.models.user import User
from app.models.visibility import LocalKeyword, VisibilitySnapshot
from app.schemas.phase2 import (
    KeywordCreateRequest,
    KeywordResponse,
    VisibilitySnapshotResponse,
    VisibilitySyncRequest,
)
from app.services.audit import record_audit_log

router = APIRouter(prefix="/visibility", tags=["visibility"])


@router.get("/keywords", response_model=list[KeywordResponse])
def list_keywords(
    location_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LocalKeyword]:
    stmt = select(LocalKeyword).where(LocalKeyword.tenant_id == current_user.tenant_id)
    if location_id is not None:
        stmt = stmt.where(LocalKeyword.location_id == location_id)
    return list(db.scalars(stmt.order_by(LocalKeyword.created_at.desc())).all())


@router.post("/keywords", response_model=KeywordResponse, status_code=status.HTTP_201_CREATED)
def create_keyword(
    payload: KeywordCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> LocalKeyword:
    location = db.scalar(
        select(Location).where(
            Location.id == payload.location_id,
            Location.tenant_id == current_user.tenant_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")

    kw = LocalKeyword(
        tenant_id=current_user.tenant_id,
        location_id=location.id,
        keyword=payload.keyword.strip(),
        service_category=payload.service_category.strip().lower(),
        target_city=payload.target_city.strip(),
    )
    db.add(kw)
    db.flush()

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="visibility.keyword_created",
        resource_type="local_keyword",
        resource_id=str(kw.id),
        metadata={"keyword": kw.keyword, "city": kw.target_city},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(kw)
    return kw


@router.post("/sync", response_model=list[VisibilitySnapshotResponse])
def sync_visibility_mock(
    payload: VisibilitySyncRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> list[VisibilitySnapshot]:
    """Run clearly labelled MockGBPAdapter and MockRankTrackerAdapter sync."""
    location = db.scalar(
        select(Location).where(
            Location.id == payload.location_id,
            Location.tenant_id == current_user.tenant_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")

    gbp_adapter = MockGBPAdapter()
    rank_adapter = MockRankTrackerAdapter()

    created: list[VisibilitySnapshot] = []
    gbp_res = gbp_adapter.fetch_profile_metrics(location.city)
    for rec in gbp_res.records:
        snap = VisibilitySnapshot(
            tenant_id=current_user.tenant_id,
            location_id=location.id,
            snapshot_date=rec["snapshot_date"],
            source_system="mock_gbp",
            data_origin=gbp_res.data_origin,
            is_mock=gbp_res.is_mock,
            gbp_views=rec["gbp_views"],
            gbp_actions=rec["gbp_actions"],
            seo_health_score=rec["seo_health_score"],
            competitor_json=rec["competitor_json"],
        )
        db.add(snap)
        created.append(snap)

    keywords = list(
        db.scalars(
            select(LocalKeyword).where(
                LocalKeyword.tenant_id == current_user.tenant_id,
                LocalKeyword.location_id == location.id,
            )
        ).all()
    )
    for kw in keywords:
        rank_res = rank_adapter.fetch_keyword_snapshot(kw.keyword, kw.target_city)
        for rec in rank_res.records:
            snap = VisibilitySnapshot(
                tenant_id=current_user.tenant_id,
                location_id=location.id,
                keyword_id=kw.id,
                snapshot_date=rec["snapshot_date"],
                source_system="mock_local_rank_tracker",
                data_origin=rank_res.data_origin,
                is_mock=rank_res.is_mock,
                maps_rank=rec["maps_rank"],
                organic_rank=rec["organic_rank"],
                geo_grid_json=rec["geo_grid_json"],
            )
            db.add(snap)
            created.append(snap)

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="visibility.mock_synced",
        resource_type="location",
        resource_id=str(location.id),
        metadata={"snapshots_created": len(created)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    for snap in created:
        db.refresh(snap)
    return created


@router.get("/snapshots", response_model=list[VisibilitySnapshotResponse])
def list_visibility_snapshots(
    location_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[VisibilitySnapshot]:
    stmt = select(VisibilitySnapshot).where(
        VisibilitySnapshot.tenant_id == current_user.tenant_id
    )
    if location_id is not None:
        stmt = stmt.where(VisibilitySnapshot.location_id == location_id)
    return list(db.scalars(stmt.order_by(VisibilitySnapshot.created_at.desc()).limit(50)).all())
