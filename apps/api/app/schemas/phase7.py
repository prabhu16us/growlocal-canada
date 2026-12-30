from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field


class LabeledMetric(BaseModel):
    value: float | int | str | None
    origin: str  # actual | estimated | unavailable


class ChannelDashboardItem(BaseModel):
    channel: str
    leads: int
    booked_jobs: int
    revenue_cad: float


class ExecutiveDashboardResponse(BaseModel):
    total_enquiries: LabeledMetric
    qualified_leads: LabeledMetric
    missed_calls: LabeledMetric
    booked_jobs: LabeledMetric
    completed_jobs: LabeledMetric
    conversion_rate_pct: LabeledMetric
    attributed_revenue_cad: LabeledMetric
    local_visibility_maps_rank: LabeledMetric
    average_review_rating: LabeledMetric
    total_reviews: LabeledMetric
    repeat_customer_rate_pct: LabeledMetric
    active_ai_recommendations: LabeledMetric
    contains_mock_data: bool
    channel_performance: list[ChannelDashboardItem]


class PlanOption(BaseModel):
    plan_code: str
    name: str
    monthly_price_cad: float
    currency: str = "CAD"
    features: list[str]


class SelectPlanRequest(BaseModel):
    plan_code: str = Field(
        pattern="^(local_presence|growth_intelligence|business_growth|managed_growth)$"
    )


class SubscriptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    plan_code: str
    monthly_price_cad: float
    currency: str
    status: str
    live_billing_enabled: bool
    created_at: datetime
