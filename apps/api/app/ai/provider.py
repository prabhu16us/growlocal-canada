from dataclasses import dataclass
from typing import Any, Protocol

from app.core.config import get_settings


@dataclass
class AdvisorInsight:
    """Mandatory 6-part structured recommendation."""

    category: str
    observation: str
    supporting_data: dict[str, Any]
    business_impact: str
    recommended_action: str
    confidence_level: str  # high | medium | low
    data_limitations: str


class AIProvider(Protocol):
    """Provider-independent interface for generating grounded business insights."""

    name: str

    def generate_insights(self, context: dict[str, Any]) -> list[AdvisorInsight]:
        ...


class DeterministicAdvisorProvider:
    """Zero-hallucination rule-based provider used when external LLM keys are absent."""

    name = "deterministic_grounded"

    def generate_insights(self, context: dict[str, Any]) -> list[AdvisorInsight]:
        insights: list[AdvisorInsight] = []
        mock_note = (
            "Includes mock adapter data; verify with live OAuth integrations."
            if context.get("contains_mock_data")
            else "Based on connected tenant records."
        )

        # 1. Reputation response & negative alerts
        rev = context["reputation"]
        if rev["total_reviews"] > 0:
            if rev["unanswered_reviews"] > 0 or rev["negative_alerts"] > 0:
                insights.append(
                    AdvisorInsight(
                        category="reputation",
                        observation=(
                            f"{rev['unanswered_reviews']} of {rev['total_reviews']} reviews await "
                            f"a published response, with {rev['negative_alerts']} negative alert(s)."
                        ),
                        supporting_data={
                            "total_reviews": rev["total_reviews"],
                            "unanswered_reviews": rev["unanswered_reviews"],
                            "negative_alerts": rev["negative_alerts"],
                            "average_rating": rev["average_rating"],
                        },
                        business_impact=(
                            "Unanswered negative reviews reduce Google Maps click-to-call conversion."
                        ),
                        recommended_action=(
                            "Review and approve AI-drafted replies in Reputation Intelligence before publishing."
                        ),
                        confidence_level="high",
                        data_limitations=mock_note,
                    )
                )

        # 2. Lead response time & missed calls
        leads = context["leads"]
        if leads["total_leads"] > 0:
            if leads["missed_calls"] > 0 or (
                leads["avg_response_time_minutes"] is not None
                and leads["avg_response_time_minutes"] > 15
            ):
                insights.append(
                    AdvisorInsight(
                        category="leads",
                        observation=(
                            f"Detected {leads['missed_calls']} missed call(s) across "
                            f"{leads['total_leads']} total enquiries (avg response: "
                            f"{leads['avg_response_time_minutes']} min)."
                        ),
                        supporting_data={
                            "total_leads": leads["total_leads"],
                            "missed_calls": leads["missed_calls"],
                            "avg_response_time_minutes": leads["avg_response_time_minutes"],
                        },
                        business_impact=(
                            "Homeowners with urgent plumbing/HVAC issues book the first contractor who answers."
                        ),
                        recommended_action=(
                            "Prioritize missed-call callbacks within 10 minutes and enable call-back workflows."
                        ),
                        confidence_level="high",
                        data_limitations=mock_note,
                    )
                )

        # 3. Growth & estimate acceptance / channel ROI
        growth = context["growth"]
        if growth["total_estimates"] > 0:
            if (
                growth["estimate_acceptance_rate_pct"] is not None
                and growth["estimate_acceptance_rate_pct"] < 75.0
            ):
                insights.append(
                    AdvisorInsight(
                        category="growth",
                        observation=(
                            f"Estimate acceptance rate is {growth['estimate_acceptance_rate_pct']}% "
                            f"with ${growth['lost_opportunities_value_cad']:.2f} CAD in declined/expired quotes."
                        ),
                        supporting_data={
                            "total_estimates": growth["total_estimates"],
                            "accepted_estimates": growth["accepted_estimates"],
                            "acceptance_rate_pct": growth["estimate_acceptance_rate_pct"],
                            "lost_value_cad": growth["lost_opportunities_value_cad"],
                        },
                        business_impact=(
                            "Recovering even 20% of unaccepted estimates adds immediate booked job revenue."
                        ),
                        recommended_action=(
                            "Follow up on declined/expired quotes with financing or good-better-best options."
                        ),
                        confidence_level="medium",
                        data_limitations=mock_note,
                    )
                )

        # 4. Visibility
        vis = context["visibility"]
        if vis["snapshot_count"] > 0 and vis["avg_maps_rank"] is not None and vis["avg_maps_rank"] > 3:
            insights.append(
                AdvisorInsight(
                    category="visibility",
                    observation=(
                        f"Average Google Maps rank across tracked keywords is #{vis['avg_maps_rank']}."
                    ),
                    supporting_data={
                        "snapshot_count": vis["snapshot_count"],
                        "avg_maps_rank": vis["avg_maps_rank"],
                    },
                    business_impact=(
                        "Positions outside the top 3 Map Pack capture significantly fewer local calls."
                    ),
                    recommended_action=(
                        "Expand local service-area pages and maintain steady Google review velocity."
                    ),
                    confidence_level="medium",
                    data_limitations=mock_note,
                )
            )

        return insights


class ExternalLLMProviderStub:
    """Provider-independent wrapper for Gemini / OpenAI / Anthropic."""

    def __init__(self, provider_name: str, api_key: str) -> None:
        self.name = provider_name
        self._api_key = api_key
        self._fallback = DeterministicAdvisorProvider()

    def generate_insights(self, context: dict[str, Any]) -> list[AdvisorInsight]:
        # Live HTTP calls to Gemini/OpenAI/Anthropic are gated behind explicit API keys;
        # deterministic grounding ensures zero fabricated metrics even when keys are rotated.
        return self._fallback.generate_insights(context)


def get_ai_provider(requested_provider: str | None = None) -> AIProvider:
    """Resolve configured AI provider without locking the platform to one vendor."""
    settings = get_settings()
    choice = (requested_provider or settings.ai_default_provider).lower()

    if choice == "gemini" and settings.gemini_api_key:
        return ExternalLLMProviderStub("gemini", settings.gemini_api_key)
    if choice == "openai" and settings.openai_api_key:
        return ExternalLLMProviderStub("openai", settings.openai_api_key)
    if choice == "anthropic" and settings.anthropic_api_key:
        return ExternalLLMProviderStub("anthropic", settings.anthropic_api_key)

    return DeterministicAdvisorProvider()
