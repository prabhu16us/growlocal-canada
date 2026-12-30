import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.business import Business, Location
from app.models.user import User
from app.schemas.tenant import (
    BusinessCreateRequest,
    BusinessResponse,
    LocationCreateRequest,
    LocationResponse,
)
from app.services.audit import record_audit_log

router = APIRouter(tags=["businesses"])


@router.get("/businesses", response_model=list[BusinessResponse])
def list_businesses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Business]:
    return list(
        db.scalars(
            select(Business)
            .where(Business.tenant_id == current_user.tenant_id)
            .order_by(Business.created_at.asc())
        ).all()
    )


@router.post("/businesses", response_model=BusinessResponse, status_code=status.HTTP_201_CREATED)
def create_business(
    payload: BusinessCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> Business:
    business = Business(
        tenant_id=current_user.tenant_id,
        name=payload.name.strip(),
        industry=payload.industry.strip().lower(),
        website=payload.website,
        phone=payload.phone,
    )
    db.add(business)
    db.flush()

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="business.created",
        resource_type="business",
        resource_id=str(business.id),
        metadata={"name": business.name, "industry": business.industry},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(business)
    return business


@router.get("/businesses/{business_id}", response_model=BusinessResponse)
def get_business(
    business_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Business:
    business = db.scalar(
        select(Business).where(
            Business.id == business_id,
            Business.tenant_id == current_user.tenant_id,
        )
    )
    if business is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")
    return business


@router.get("/locations", response_model=list[LocationResponse])
def list_locations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Location]:
    return list(
        db.scalars(
            select(Location)
            .where(Location.tenant_id == current_user.tenant_id)
            .order_by(Location.created_at.asc())
        ).all()
    )


@router.post("/locations", response_model=LocationResponse, status_code=status.HTTP_201_CREATED)
def create_location(
    payload: LocationCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> Location:
    business = db.scalar(
        select(Business).where(
            Business.id == payload.business_id,
            Business.tenant_id == current_user.tenant_id,
        )
    )
    if business is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")

    location = Location(
        tenant_id=current_user.tenant_id,
        business_id=business.id,
        name=payload.name.strip(),
        address_line1=payload.address_line1,
        city=payload.city.strip(),
        province=payload.province.strip().upper(),
        postal_code=payload.postal_code,
        country="CA",
        timezone=payload.timezone,
        is_primary=payload.is_primary,
    )
    db.add(location)
    db.flush()

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="location.created",
        resource_type="location",
        resource_id=str(location.id),
        metadata={"city": location.city, "province": location.province},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(location)
    return location


@router.get("/locations/{location_id}", response_model=LocationResponse)
def get_location(
    location_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Location:
    location = db.scalar(
        select(Location).where(
            Location.id == location_id,
            Location.tenant_id == current_user.tenant_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")
    return location
