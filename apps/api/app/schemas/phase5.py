from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field


class AdvisorAnalyzeRequest(BaseModel):
    provider: str | None = Field(
        default=None, pattern="^(deterministic|gemini|openai|anthropic)$"
    )


class RecommendationStatusRequest(BaseModel):
    status: str = Field(pattern="^(active|acknowledged|dismissed)$")


class AIRecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    category: str
    provider_used: str
    status: str
    observation: str
    supporting_data: dict
    business_impact: str
    recommended_action: str
    confidence_level: str
    data_limitations: str
    created_at: datetime
