from datetime import date, datetime, timedelta, timezone

from app.integrations.base import AdapterSyncResult


class MockGBPAdapter:
    """Explicitly labelled Mock Google Business Profile adapter for dev/testing."""

    provider = "gbp"
    is_mock = True

    def fetch_profile_metrics(self, city: str) -> AdapterSyncResult:
        return AdapterSyncResult(
            provider=self.provider,
            is_mock=True,
            data_origin="estimated",
            records=[
                {
                    "snapshot_date": date.today(),
                    "gbp_views": 1420,
                    "gbp_actions": 118,
                    "seo_health_score": 84.5,
                    "competitor_json": [
                        {"name": f"{city} Pro Plumbing", "avg_rating": 4.7, "reviews": 134, "maps_rank": 1},
                        {"name": f"NorthStar {city} Drain", "avg_rating": 4.5, "reviews": 88, "maps_rank": 3},
                    ],
                }
            ],
        )

    def fetch_reviews(self, business_name: str, city: str) -> AdapterSyncResult:
        now = datetime.now(timezone.utc)
        return AdapterSyncResult(
            provider=self.provider,
            is_mock=True,
            data_origin="measured",
            records=[
                {
                    "external_review_id": "mock-gbp-rev-001",
                    "reviewer_name": "Marc Tremblay",
                    "rating": 5,
                    "comment": f"Fast emergency pipe repair in {city}. {business_name} arrived within 45 minutes.",
                    "reviewed_at": now - timedelta(days=2),
                },
                {
                    "external_review_id": "mock-gbp-rev-002",
                    "reviewer_name": "Sarah Jenkins",
                    "rating": 4,
                    "comment": "Clean installation and clear pricing, arrived slightly past the window.",
                    "reviewed_at": now - timedelta(days=5),
                },
                {
                    "external_review_id": "mock-gbp-rev-003",
                    "reviewer_name": "David Patel",
                    "rating": 2,
                    "comment": "Technician did not call ahead and quote felt high for a minor valve swap.",
                    "reviewed_at": now - timedelta(days=1),
                },
            ],
        )


class MockRankTrackerAdapter:
    """Explicitly labelled Mock Local Rank Tracker (DataForSEO / Local Falcon stand-in)."""

    provider = "local_rank_tracker"
    is_mock = True

    def fetch_keyword_snapshot(self, keyword: str, city: str) -> AdapterSyncResult:
        grid = [
            {"row": 0, "col": 0, "rank": 4, "label": f"{city} NW"},
            {"row": 0, "col": 1, "rank": 2, "label": f"{city} N"},
            {"row": 0, "col": 2, "rank": 5, "label": f"{city} NE"},
            {"row": 1, "col": 0, "rank": 3, "label": f"{city} W"},
            {"row": 1, "col": 1, "rank": 1, "label": f"{city} Core"},
            {"row": 1, "col": 2, "rank": 3, "label": f"{city} E"},
            {"row": 2, "col": 0, "rank": 6, "label": f"{city} SW"},
            {"row": 2, "col": 1, "rank": 4, "label": f"{city} S"},
            {"row": 2, "col": 2, "rank": 7, "label": f"{city} SE"},
        ]
        return AdapterSyncResult(
            provider=self.provider,
            is_mock=True,
            data_origin="estimated",
            records=[
                {
                    "snapshot_date": date.today(),
                    "keyword": keyword,
                    "maps_rank": 3,
                    "organic_rank": 5,
                    "geo_grid_json": grid,
                }
            ],
        )
