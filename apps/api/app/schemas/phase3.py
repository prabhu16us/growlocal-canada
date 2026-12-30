from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CampaignCreateRequest(BaseModel):
    location_id: uuid.UUID
    name: str = Field(min_length=2, max_length=200)
    channel: str = Field(pattern="^(google_ads|organic_seo|gbp|referral|direct)$")
    monthly_spend_cad: float = Field(ge=0.0)
    spend_data_origin: str = Field(
        default="measured", pattern="^(measured|estimated|unavailable)$"
    )


class CampaignResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    location_id: uuid.UUID
    name: str
    channel: str
    monthly_spend_cad: float
    spend_data_origin: str
    is_active: bool
    created_at: datetime


class LeadCreateRequest(BaseModel):
    location_id: uuid.UUID
    campaign_id: uuid.UUID | None = None
    contact_name: str = Field(min_length=1, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    service_requested: str = Field(default="general", max_length=120)
    notes: str | None = Field(default=None, max_length=2000)
    lead_type: str = Field(
        default="web_form", pattern="^(web_form|phone_call|missed_call|chat)$"
    )
    source_channel: str = Field(
        default="organic_seo",
        pattern="^(google_ads|organic_seo|gbp|referral|direct)$",
    )
    data_origin: str = Field(
        default="measured", pattern="^(measured|estimated|unavailable)$"
    )


class LeadUpdateRequest(BaseModel):
    quality: str | None = Field(
        default=None, pattern="^(pending|qualified|unqualified|spam)$"
    )
    stage: str | None = Field(
        default=None,
        pattern="^(new|contacted|qualified|estimate_sent|booked|lost)$",
    )
    mark_responded_now: bool = False


class LeadSyncCallsRequest(BaseModel):
    location_id: uuid.UUID


class LeadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    location_id: uuid.UUID
    campaign_id: uuid.UUID | None
    contact_name: str
    phone_normalized: str | None
    email_normalized: str | None
    service_requested: str
    notes: str | None
    lead_type: str
    source_channel: str
    data_origin: str
    is_mock: bool
    is_missed_call: bool
    quality: str
    stage: str
    received_at: datetime
    first_responded_at: datetime | None
    response_time_minutes: int | None
    is_duplicate_merged: bool = False


class ChannelPerformanceItem(BaseModel):
    channel: str
    lead_count: int
    qualified_count: int
    booked_count: int
    monthly_spend_cad: float
    cost_per_lead_cad: float | None
    spend_data_origin: str


class LeadSummaryResponse(BaseModel):
    total_leads: int
    qualified_leads: int
    missed_calls: int
    booked_leads: int
    avg_response_time_minutes: float | None
    overall_cost_per_lead_cad: float | None
    conversion_rate_pct: float | None
    contains_mock_data: bool
    by_channel: list[ChannelPerformanceItem]
