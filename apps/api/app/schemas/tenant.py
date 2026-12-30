from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field


class TenantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    plan_tier: str
    status: str
    data_residency_region: str
    created_at: datetime


class TenantUpdateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)


class BusinessCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    industry: str = Field(default="plumbing", max_length=80)
    website: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=30)


class BusinessResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    industry: str
    website: str | None
    phone: str | None
    created_at: datetime


class LocationCreateRequest(BaseModel):
    business_id: uuid.UUID
    name: str = Field(min_length=2, max_length=200)
    address_line1: str | None = Field(default=None, max_length=255)
    city: str = Field(min_length=1, max_length=120)
    province: str = Field(min_length=2, max_length=40)
    postal_code: str | None = Field(default=None, max_length=20)
    timezone: str = Field(default="America/Toronto", max_length=64)
    is_primary: bool = False


class LocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    business_id: uuid.UUID
    name: str
    address_line1: str | None
    city: str
    province: str
    postal_code: str | None
    country: str
    timezone: str
    is_primary: bool
    created_at: datetime


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    actor_user_id: uuid.UUID | None
    action: str
    resource_type: str
    resource_id: str | None
    metadata_json: dict
    ip_address: str | None
    created_at: datetime
