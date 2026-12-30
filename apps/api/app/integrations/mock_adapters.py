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


class MockCallTrackingAdapter:
    """Explicitly labelled Mock Call Tracking adapter (CallRail / Twilio stand-in)."""

    provider = "call_tracking"
    is_mock = True

    def fetch_recent_calls(self, city: str) -> AdapterSyncResult:
        now = datetime.now(timezone.utc)
        return AdapterSyncResult(
            provider=self.provider,
            is_mock=True,
            data_origin="measured",
            records=[
                {
                    "external_id": "mock-call-001",
                    "contact_name": "Liam Chen",
                    "phone": "+1-416-555-0142",
                    "service_requested": "furnace_repair",
                    "lead_type": "phone_call",
                    "source_channel": "google_ads",
                    "is_missed_call": False,
                    "received_at": now - timedelta(hours=6),
                    "first_responded_at": now - timedelta(hours=5, minutes=52),
                    "notes": f"Inbound call for emergency furnace check in {city}.",
                },
                {
                    "external_id": "mock-call-002",
                    "contact_name": "Unknown Caller (416-555-0199)",
                    "phone": "+1-416-555-0199",
                    "service_requested": "drain_cleaning",
                    "lead_type": "missed_call",
                    "source_channel": "gbp",
                    "is_missed_call": True,
                    "received_at": now - timedelta(hours=2),
                    "first_responded_at": None,
                    "notes": "Missed call after 4 rings; no callback logged yet.",
                },
            ],
        )


class MockJobberAdapter:
    """Explicitly labelled Mock Jobber FSM adapter (customers, quotes, jobs, invoices)."""

    provider = "jobber"
    is_mock = True

    def fetch_fsm_bundle(self, city: str) -> AdapterSyncResult:
        now = datetime.now(timezone.utc)
        return AdapterSyncResult(
            provider=self.provider,
            is_mock=True,
            data_origin="measured",
            records=[
                {
                    "customer": {
                        "external_id": "jobber-cust-101",
                        "full_name": "Claire Martin",
                        "phone": "+1-416-555-0101",
                        "email": "claire@example.ca",
                        "city": city,
                    },
                    "estimate": {
                        "external_id": "jobber-est-201",
                        "service_category": "hvac",
                        "amount_cad": 4200.0,
                        "status": "accepted",
                        "inferred_channel": "google_ads",
                        "issued_at": now - timedelta(days=10),
                    },
                    "job": {
                        "external_id": "jobber-job-301",
                        "title": "High-Efficiency Furnace Replacement",
                        "service_category": "hvac",
                        "status": "completed",
                        "scheduled_at": now - timedelta(days=7),
                        "completed_at": now - timedelta(days=6),
                    },
                    "invoice": {
                        "external_id": "jobber-inv-401",
                        "amount_cad": 4200.0,
                        "recorded_at": now - timedelta(days=5),
                    },
                },
                {
                    "customer": {
                        "external_id": "jobber-cust-102",
                        "full_name": "Liam Chen",
                        "phone": "+1-416-555-0142",
                        "email": "liam.chen@example.ca",
                        "city": city,
                    },
                    "estimate": {
                        "external_id": "jobber-est-202",
                        "service_category": "plumbing",
                        "amount_cad": 1850.0,
                        "status": "declined",
                        "inferred_channel": "organic_seo",
                        "issued_at": now - timedelta(days=4),
                    },
                    "job": None,
                    "invoice": None,
                },
                {
                    "customer": {
                        "external_id": "jobber-cust-101",
                        "full_name": "Claire Martin",
                        "phone": "+1-416-555-0101",
                        "email": "claire@example.ca",
                        "city": city,
                    },
                    "estimate": {
                        "external_id": "jobber-est-203",
                        "service_category": "hvac",
                        "amount_cad": 240.0,
                        "status": "accepted",
                        "inferred_channel": "referral",
                        "issued_at": now - timedelta(days=2),
                    },
                    "job": {
                        "external_id": "jobber-job-303",
                        "title": "Annual Duct & Thermostat Check",
                        "service_category": "hvac",
                        "status": "completed",
                        "scheduled_at": now - timedelta(days=1),
                        "completed_at": now - timedelta(hours=12),
                    },
                    "invoice": {
                        "external_id": "jobber-inv-403",
                        "amount_cad": 240.0,
                        "recorded_at": now - timedelta(hours=10),
                    },
                },
            ],
        )
