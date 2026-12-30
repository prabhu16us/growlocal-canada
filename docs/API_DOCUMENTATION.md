# API Documentation (Phase 1)

Base URL: `/api/v1` (Health check at `/health`)

## Authentication
- `POST /api/v1/auth/register` — Creates a new tenant, default RBAC roles (`owner`, `manager`, `viewer`, `agency_advisor`), owner user, initial business, and primary Canadian location. Returns `{ access_token, refresh_token, token_type }`.
- `POST /api/v1/auth/login` — Authenticates email/password (optional `tenant_slug` if email belongs to multiple workspaces).
- `POST /api/v1/auth/refresh` — Exchanges a valid refresh token for a new token pair.
- `GET /api/v1/auth/me` — Returns the authenticated user's profile and role.

## Tenant & Team Management
- `GET /api/v1/tenants/current` — Returns current tenant metadata.
- `PATCH /api/v1/tenants/current` — Updates tenant name (`owner` only).
- `GET /api/v1/users` — Lists users in current tenant (`owner`, `manager`).
- `POST /api/v1/users` — Creates a user in current tenant (`owner`, `manager`).
- `PATCH /api/v1/users/{user_id}/role` — Updates a user's role within current tenant (`owner` only).

## Businesses & Locations
- `GET /api/v1/businesses` — Lists tenant businesses.
- `POST /api/v1/businesses` — Creates a business (`owner`, `manager`).
- `GET /api/v1/businesses/{business_id}` — Retrieves a tenant-owned business (`404` for other tenants).
- `GET /api/v1/locations` — Lists tenant locations.
- `POST /api/v1/locations` — Creates a Canadian location (`owner`, `manager`).
- `GET /api/v1/locations/{location_id}` — Retrieves a tenant-owned location (`404` for other tenants).

## Audit Logs
- `GET /api/v1/audit-logs?limit=50` — Lists recent immutable audit events for the current tenant (`owner`, `manager`, `agency_advisor`).

## Integrations (Phase 2)
- `GET /api/v1/integrations` — Lists tenant integrations (`mode`: `mock` | `live`).
- `POST /api/v1/integrations/connect-mock` — Connects an explicitly labelled mock adapter (`gbp`, `gsc`, `ga4`, `local_rank_tracker`).

## Local Visibility Intelligence (Phase 2)
- `GET /api/v1/visibility/keywords` & `POST /api/v1/visibility/keywords` — Manage tracked local keywords.
- `POST /api/v1/visibility/sync` — Runs `MockGBPAdapter` & `MockRankTrackerAdapter` to store `VisibilitySnapshot`s.
- `GET /api/v1/visibility/snapshots` — Lists historical visibility, geo-grid, and competitor snapshots.

## Reputation Intelligence (Phase 2)
- `POST /api/v1/reputation/sync` — Syncs and deduplicates Google reviews via `MockGBPAdapter`.
- `GET /api/v1/reputation/reviews` & `GET /api/v1/reputation/summary` — Review feed, sentiment, and negative alerts.
- `POST /api/v1/reputation/reviews/{review_id}/draft-reply` — Generates or saves a draft reply (`reply_status = draft`).
- `POST /api/v1/reputation/reviews/{review_id}/approve-reply` — Customer approval gate (`reply_status = approved`).
- `POST /api/v1/reputation/reviews/{review_id}/publish-reply` — Publishes only after prior approval (`400` otherwise).

## Lead Intelligence (Phase 3)
- `GET /api/v1/campaigns` & `POST /api/v1/campaigns` — Manage marketing campaigns and monthly spend (CAD).
- `GET /api/v1/leads` & `POST /api/v1/leads` — Capture and list enquiries with automatic phone/email deduplication.
- `PATCH /api/v1/leads/{lead_id}` — Update lead quality, funnel stage, and response-time tracking.
- `POST /api/v1/leads/sync-mock-calls` — Sync inbound and missed calls via `MockCallTrackingAdapter`.
- `GET /api/v1/leads/summary` — Returns lead totals, missed calls, average response time, overall/channel CPL, and conversion rate.

## Business Growth & FSM Revenue (Phase 4)
- `POST /api/v1/growth/sync-mock-jobber` — Idempotently syncs customers, estimates, jobs, and revenue from `MockJobberAdapter` and links them to tracked leads.
- `GET /api/v1/growth/estimates` & `GET /api/v1/growth/jobs` — Lists tenant estimates and jobs.
- `GET /api/v1/growth/summary` — Returns estimate acceptance rate, lost opportunities, booked/completed jobs, repeat customers, attributed revenue, and per-channel ROI.

## AI Business Advisor (Phase 5)
- `POST /api/v1/advisor/analyze` — Generates and persists 6-part evidence-grounded recommendations (`observation`, `supporting_data`, `business_impact`, `recommended_action`, `confidence_level`, `data_limitations`).
- `GET /api/v1/advisor/recommendations` — Lists tenant recommendations.
- `PATCH /api/v1/advisor/recommendations/{id}/status` — Updates status (`active` | `acknowledged` | `dismissed`).

## Customer Retention Intelligence (Phase 6)
- `GET /api/v1/customers` — Lists customers with segmentation, measured lifetime revenue, estimated LTV, and maintenance/reactivation flags.
- `GET /api/v1/customers/retention-summary` — Returns repeat rate, segment counts, avg estimated LTV, and CASL notice.
- `GET /api/v1/customers/{customer_id}/history` — Returns customer estimate, job, and revenue counts.

## Executive Dashboard & Billing (Phase 7)
- `GET /api/v1/dashboard/overview` — Aggregated Executive Dashboard with `location_id`, `channel`, `service_category`, `date_from`, `date_to` filters and `actual`/`estimated`/`unavailable` labels.
- `GET /api/v1/billing/plans` — Returns CAD pricing hypothesis tiers.
- `GET /api/v1/billing/subscription` & `POST /api/v1/billing/select-plan` — Tenant plan state with `live_billing_enabled=False`.

## Public Capture, DSAR, Password & CSV Exports
- `POST /api/v1/public/demo-requests` — Persists demo requests from the marketing site.
- `POST /api/v1/public/enquiries/{location_id}` — Public website lead capture with deduplication.
- `POST /api/v1/auth/change-password` — Updates authenticated user password.
- `GET /api/v1/tenants/current/export` & `DELETE /api/v1/tenants/current` — PIPEDA / Quebec Law 25 DSAR export and workspace deletion.
- `GET /api/v1/leads/export.csv` & `GET /api/v1/customers/export.csv` — Streaming CSV exports.

## Live Google OAuth 2.0 (GSC & GA4)
- `GET /api/v1/integrations/google/status` — Checks whether `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` are configured and whether the tenant is connected.
- `POST /api/v1/integrations/google/authorize` — Returns Google OAuth 2.0 consent URL with signed `state`.
- `GET /api/v1/integrations/google/callback` — Exchanges code, encrypts tokens in `oauth_tokens`, and marks `gsc`/`ga4` as `live`.
- `POST /api/v1/integrations/google/sync-gsc` — Pulls live Google Search Console clicks, impressions, and average position (`is_mock=False`, `data_origin=measured`).
