from datetime import date, datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field


class IntegrationConnectMockRequest(BaseModel):
    location_id: uuid.UUID
    provider: str = Field(
        pattern="^(gbp|gsc|ga4|local_rank_tracker|jobber|housecall_pro|servicetitan)$"
    )


class IntegrationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    location_id: uuid.UUID | None
    provider: str
    mode: str
    status: str
    sync_status: str
    last_synced_at: datetime | None
    last_error_code: str | None


class KeywordCreateRequest(BaseModel):
    location_id: uuid.UUID
    keyword: str = Field(min_length=2, max_length=200)
    service_category: str = Field(default="plumbing", max_length=80)
    target_city: str = Field(min_length=2, max_length=120)


class KeywordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    location_id: uuid.UUID
    keyword: str
    service_category: str
    target_city: str
    created_at: datetime


class VisibilitySyncRequest(BaseModel):
    location_id: uuid.UUID


class VisibilitySnapshotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    location_id: uuid.UUID
    keyword_id: uuid.UUID | None
    snapshot_date: date
    source_system: str
    data_origin: str
    is_mock: bool
    maps_rank: int | None
    organic_rank: int | None
    gbp_views: int | None
    gbp_actions: int | None
    seo_health_score: float | None
    geo_grid_json: list
    competitor_json: list
    created_at: datetime


class ReputationSyncRequest(BaseModel):
    location_id: uuid.UUID


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    location_id: uuid.UUID
    external_review_id: str
    source_system: str
    data_origin: str
    is_mock: bool
    reviewer_name: str
    rating: int
    comment: str | None
    sentiment: str
    is_negative_alert: bool
    reviewed_at: datetime
    reply_status: str
    draft_reply: str | None
    published_reply: str | None
    approved_by_user_id: uuid.UUID | None
    approved_at: datetime | None
    published_at: datetime | None


class DraftReplyRequest(BaseModel):
    draft_reply: str | None = Field(default=None, max_length=2000)


class ReputationSummaryResponse(BaseModel):
    total_reviews: int
    average_rating: float | None
    negative_alerts: int
    pending_approval_count: int
    published_replies_count: int
    contains_mock_data: bool
