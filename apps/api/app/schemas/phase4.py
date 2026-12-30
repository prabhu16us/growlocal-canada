from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict


class GrowthSyncRequest(BaseModel):
    location_id: uuid.UUID


class GrowthSyncResponse(BaseModel):
    provider: str
    is_mock: bool
    customers_created: int
    estimates_created: int
    jobs_created: int
    revenue_records_created: int


class EstimateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    customer_id: uuid.UUID
    lead_id: uuid.UUID | None
    service_category: str
    amount_cad: float
    status: str
    source_channel: str
    data_origin: str
    is_mock: bool
    issued_at: datetime


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    customer_id: uuid.UUID
    estimate_id: uuid.UUID | None
    lead_id: uuid.UUID | None
    title: str
    service_category: str
    status: str
    source_channel: str
    data_origin: str
    is_mock: bool
    completed_at: datetime | None


class ChannelRevenueItem(BaseModel):
    channel: str
    estimates_count: int
    accepted_estimates_count: int
    booked_jobs_count: int
    completed_jobs_count: int
    attributed_revenue_cad: float
    spend_cad: float
    roi_multiple: float | None


class GrowthSummaryResponse(BaseModel):
    total_estimates: int
    accepted_estimates: int
    estimate_acceptance_rate_pct: float | None
    lost_opportunities_count: int
    lost_opportunities_value_cad: float
    booked_jobs: int
    completed_jobs: int
    repeat_customers: int
    total_attributed_revenue_cad: float
    contains_mock_data: bool
    by_channel: list[ChannelRevenueItem]
