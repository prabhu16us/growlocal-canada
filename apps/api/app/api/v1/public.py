from datetime import datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.business import Location
from app.models.lead import Lead
from app.models.vault import DemoRequest
from app.services.audit import record_audit_log
from app.services.lead_intelligence import (
    find_duplicate_lead,
    normalize_email,
    normalize_phone,
)

router = APIRouter(prefix="/public", tags=["public"])


class DemoRequestCreate(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    work_email: EmailStr
    industry: str = Field(default="plumbing", max_length=80)
    notes: str | None = Field(default=None, max_length=1000)


class DemoRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_name: str
    work_email: EmailStr
    industry: str
    created_at: datetime


class PublicEnquiryCreate(BaseModel):
    contact_name: str = Field(min_length=1, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    service_requested: str = Field(default="general", max_length=120)
    notes: str | None = Field(default=None, max_length=2000)
    source_channel: str = Field(
        default="organic_seo",
        pattern="^(google_ads|organic_seo|gbp|referral|direct)$",
    )


class PublicEnquiryResponse(BaseModel):
    status: str
    lead_id: uuid.UUID
    is_duplicate_merged: bool


@router.post("/demo-requests", response_model=DemoRequestResponse, status_code=status.HTTP_201_CREATED)
def submit_demo_request(
    payload: DemoRequestCreate,
    db: Session = Depends(get_db),
) -> DemoRequest:
    """Persist a public demo/market-validation enquiry."""
    demo = DemoRequest(
        company_name=payload.company_name.strip(),
        work_email=payload.work_email.lower(),
        industry=payload.industry.strip().lower(),
        notes=payload.notes,
    )
    db.add(demo)
    db.commit()
    db.refresh(demo)
    return demo


@router.post(
    "/enquiries/{location_id}",
    response_model=PublicEnquiryResponse,
    status_code=status.HTTP_201_CREATED,
)
def capture_website_enquiry(
    location_id: uuid.UUID,
    payload: PublicEnquiryCreate,
    request: Request,
    db: Session = Depends(get_db),
) -> PublicEnquiryResponse:
    """Public website form capture endpoint mapped to a contractor location."""
    location = db.scalar(select(Location).where(Location.id == location_id))
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")

    phone_norm = normalize_phone(payload.phone)
    email_norm = normalize_email(str(payload.email) if payload.email else None)

    dup = find_duplicate_lead(
        db,
        tenant_id=location.tenant_id,
        location_id=location.id,
        phone_norm=phone_norm,
        email_norm=email_norm,
    )
    if dup is not None:
        return PublicEnquiryResponse(
            status="merged",
            lead_id=dup.id,
            is_duplicate_merged=True,
        )

    lead = Lead(
        tenant_id=location.tenant_id,
        location_id=location.id,
        contact_name=payload.contact_name.strip(),
        phone_normalized=phone_norm,
        email_normalized=email_norm,
        service_requested=payload.service_requested.strip().lower(),
        notes=payload.notes,
        lead_type="web_form",
        source_channel=payload.source_channel,
        data_origin="measured",
        is_mock=False,
    )
    db.add(lead)
    db.flush()

    record_audit_log(
        db,
        tenant_id=location.tenant_id,
        actor_user_id=None,
        action="lead.public_web_captured",
        resource_type="lead",
        resource_id=str(lead.id),
        metadata={"location_id": str(location.id), "channel": lead.source_channel},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return PublicEnquiryResponse(
        status="created",
        lead_id=lead.id,
        is_duplicate_merged=False,
    )
