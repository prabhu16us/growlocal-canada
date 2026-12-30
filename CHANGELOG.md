# Changelog

All notable changes to this project are documented in this file.

## [0.9.0] - 2026-12-30 (Live Google OAuth 2.0 for GSC & GA4)
### Added
- Google OAuth 2.0 client (`app.integrations.google_oauth`) and endpoints (`/api/v1/integrations/google/status`, `/authorize`, `/callback`, `/sync-gsc`) storing encrypted tokens in `oauth_tokens`.
- Live Google OAuth connect & GSC sync controls in `/integrations`.
- Automated OAuth & live GSC sync tests in `apps/api/tests/test_google_oauth.py`.

## [0.8.0] - 2026-12-30 (High-Value Product & Compliance Features)
### Added
- Alembic migration `0007_high_value_features` adding `demo_requests` and encrypted `oauth_tokens` (Fernet AES vault in `app.core.vault`).
- Public endpoints: `POST /api/v1/public/demo-requests` and `POST /api/v1/public/enquiries/{location_id}` with deduplication.
- DSAR & Auth endpoints: `GET /api/v1/tenants/current/export`, `DELETE /api/v1/tenants/current`, and `POST /api/v1/auth/change-password`.
- CSV exports: `GET /api/v1/leads/export.csv` and `GET /api/v1/customers/export.csv`.
- Frontend: Team Management, Change Password & DSAR UI in `/settings`, Lead Capture Embed snippet in `/integrations`, CSV Export buttons in `/leads` & `/customers`, and EN/FR toggle on the public landing page.

## [0.7.0] - 2026-12-30 (Phase 7: Commercial Readiness, Executive Dashboard & Billing)
### Added
- Alembic migration `0006_phase7_subscriptions` adding `subscriptions` with PostgreSQL RLS.
- Module G Executive Dashboard (`GET /api/v1/dashboard/overview`) with location, channel, service category, and date filters plus `actual`/`estimated`/`unavailable` provenance labels.
- CAD Pricing & Subscription endpoints (`/api/v1/billing/plans`, `/subscription`, `/select-plan`) with `live_billing_enabled=False` (no live charges).
- Security headers middleware (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- Upgraded `/` Executive Dashboard and `/reports` page in Next.js.
- Automated Phase 7 tests in `apps/api/tests/test_phase7_commercial.py`.

## [0.6.0] - 2026-12-30 (Phase 6: Customer Retention Intelligence)
### Added
- Customer retention, segmentation (`vip_repeat`, `single_job`, `maintenance_due`, `at_risk_dormant`, `prospect_only`), and estimated LTV service (`app.services.retention`).
- Customer Retention API endpoints (`/api/v1/customers`, `/api/v1/customers/retention-summary`, `/api/v1/customers/{id}/history`) with CASL consent notice.
- Next.js `/customers` page and automated tests in `apps/api/tests/test_phase6_retention.py`.

## [0.5.0] - 2026-12-30 (Phase 5: AI Business Advisor)
### Added
- Alembic migration `0005_phase5_ai_advisor` adding `ai_recommendations` with PostgreSQL RLS.
- Provider-independent AI layer (`app.ai.provider`) supporting Gemini, OpenAI, Anthropic, and deterministic grounded fallback.
- Evidence-grounded Advisor service (`app.services.advisor`) enforcing the 6-part recommendation schema and zero data fabrication.
- Advisor API endpoints (`/api/v1/advisor/analyze`, `/recommendations`, `/recommendations/{id}/status`).
- Next.js `/advisor` page and automated tests in `apps/api/tests/test_phase5_advisor.py`.

## [0.4.0] - 2026-12-30 (Phase 4: Business Growth & FSM Integrations)
### Added
- Alembic migration `0004_phase4_business_growth` adding `customers`, `estimates`, `jobs`, and `revenue_records` with PostgreSQL RLS policies.
- Explicitly labelled `MockJobberAdapter` and lead-to-revenue attribution service (`app.services.growth_attribution`).
- Business Growth API endpoints (`/api/v1/growth/sync-mock-jobber`, `/api/v1/growth/estimates`, `/api/v1/growth/jobs`, `/api/v1/growth/summary`).
- Next.js `/growth` page and FSM mock connectors (`jobber`, `housecall_pro`, `servicetitan`) in `/integrations`.
- Automated Phase 4 tests in `apps/api/tests/test_phase4_growth.py`.

## [0.3.0] - 2026-12-30 (Phase 3: Lead Intelligence)
### Added
- Alembic migration `0003_phase3_lead_intelligence` adding `campaigns` and `leads` with PostgreSQL RLS policies.
- Phone/email normalization, duplicate lead detection, response-time calculation, and CPL aggregation (`app.services.lead_intelligence`).
- Explicitly labelled `MockCallTrackingAdapter` for call & missed-call lead ingestion.
- Campaigns & Leads endpoints (`/api/v1/campaigns`, `/api/v1/leads`, `/api/v1/leads/sync-mock-calls`, `/api/v1/leads/summary`).
- Next.js `/leads` page with `measured`/`estimated` and `Mock Data` labels.
- Automated Phase 3 tests in `apps/api/tests/test_phase3_leads.py`.

## [0.2.0] - 2026-12-30 (Phase 2: Local Visibility & Reputation Intelligence)
### Added
- Alembic migration `0002_phase2_visibility_reputation` adding `integrations`, `local_keywords`, `visibility_snapshots`, and `reviews` with PostgreSQL RLS policies.
- Explicitly labelled `MockGBPAdapter` and `MockRankTrackerAdapter` (`is_mock=True`, `data_origin` provenance).
- Visibility (`/api/v1/visibility/*`), Reputation (`/api/v1/reputation/*`), and Integrations (`/api/v1/integrations/*`) endpoints, including mandatory human-approval gate (`draft` -> `approved` -> `published`) before publishing review replies.
- Next.js pages for `/visibility`, `/reputation`, and `/integrations`.
- Automated Phase 2 tests in `apps/api/tests/test_phase2_visibility_reputation.py`.

## [0.1.0] - 2026-12-30 (Phase 1: SaaS Foundation)
### Added
- Multi-tenant FastAPI backend (`apps/api`) with JWT access/refresh auth, bcrypt password hashing, RBAC (`owner`, `manager`, `viewer`, `agency_advisor`), businesses, Canadian locations, and immutable audit logs.
- Alembic migration `0001_phase1_foundation` with PostgreSQL Row-Level Security (RLS) policies on all tenant-scoped tables.
- Celery + Redis worker skeleton (`app.workers.celery_app`).
- Next.js + TypeScript + Tailwind CSS frontend (`apps/web`) with `/login`, `/register`, `/`, and `/settings` using the brand palette (`#10283D`, `#176B87`, `#66D9C2`, `#F2F5F8`).
- Automated pytest suite (`tests/test_tenant_isolation.py`) verifying cross-tenant data isolation, RBAC enforcement, and token-type validation.
- Docker Compose and environment configuration (`.env.example`, `docker-compose.yml`).
- Project documentation in `docs/`.
