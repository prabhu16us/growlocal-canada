from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict


class CustomerRetentionItem(BaseModel):
    id: uuid.UUID
    full_name: str
    city: str | None
    phone_normalized: str | None
    email_normalized: str | None
    total_jobs_count: int
    measured_lifetime_revenue_cad: float
    estimated_ltv_cad: float
    segment: str
    maintenance_opportunity: bool
    reactivation_candidate: bool
    last_job_at: datetime | None
    is_mock: bool


class RetentionSummaryResponse(BaseModel):
    total_customers: int
    repeat_customers: int
    repeat_rate_pct: float | None
    maintenance_opportunities: int
    reactivation_candidates: int
    avg_estimated_ltv_cad: float | None
    segments: dict[str, int]
    contains_mock_data: bool
    casl_notice: str


class CustomerHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    customer_id: uuid.UUID
    full_name: str
    total_jobs_count: int
    measured_lifetime_revenue_cad: float
    estimates_count: int
    jobs_count: int
    revenue_records_count: int
