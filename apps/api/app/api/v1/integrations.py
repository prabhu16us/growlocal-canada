from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.business import Location
from app.models.integration import Integration
from app.models.user import User
from app.schemas.phase2 import IntegrationConnectMockRequest, IntegrationResponse
from app.services.audit import record_audit_log

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("", response_model=list[IntegrationResponse])
def list_integrations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Integration]:
    return list(
        db.scalars(
            select(Integration)
            .where(Integration.tenant_id == current_user.tenant_id)
            .order_by(Integration.created_at.asc())
        ).all()
    )


@router.post("/connect-mock", response_model=IntegrationResponse, status_code=status.HTTP_201_CREATED)
def connect_mock_integration(
    payload: IntegrationConnectMockRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> Integration:
    """Connect an explicitly labelled mock adapter for development/testing."""
    location = db.scalar(
        select(Location).where(
            Location.id == payload.location_id,
            Location.tenant_id == current_user.tenant_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")

    existing = db.scalar(
        select(Integration).where(
            Integration.tenant_id == current_user.tenant_id,
            Integration.location_id == location.id,
            Integration.provider == payload.provider,
        )
    )
    if existing is not None:
        return existing

    integration = Integration(
        tenant_id=current_user.tenant_id,
        location_id=location.id,
        provider=payload.provider,
        mode="mock",
        status="connected",
        sync_status="idle",
        last_synced_at=datetime.now(timezone.utc),
        config_json={"note": "MockAdapter active - live credentials not configured"},
    )
    db.add(integration)
    db.flush()

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="integration.mock_connected",
        resource_type="integration",
        resource_id=str(integration.id),
        metadata={"provider": payload.provider, "location_id": str(location.id)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(integration)
    return integration
