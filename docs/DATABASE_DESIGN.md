# Database Design (Phase 1)

## Phase 1 Tables
1. `tenants` — Independent contractor workspaces (`id`, `name`, `slug`, `plan_tier`, `status`, `data_residency_region`).
2. `roles` — Tenant-scoped RBAC roles (`tenant_id`, `name`, `permissions`).
3. `users` — Authenticated users (`tenant_id`, `role_id`, `email`, `hashed_password`, `is_active`, `last_login_at`).
4. `businesses` — Contractor brands (`tenant_id`, `name`, `industry`, `website`, `phone`).
5. `locations` — Canadian service-area branches (`tenant_id`, `business_id`, `city`, `province`, `postal_code`, `country`, `timezone`, `is_primary`).
6. `audit_logs` — Immutable security and activity trail (`tenant_id`, `actor_user_id`, `action`, `resource_type`, `resource_id`, `metadata_json`, `ip_address`).

## Phase 2 Tables
7. `integrations` — Connected external providers (`provider`, `mode`: `mock` | `live`, `sync_status`, `last_synced_at`, `last_error_code`).
8. `local_keywords` — Location-scoped tracked local search terms.
9. `visibility_snapshots` — Historical GBP views/actions, Maps/organic rank, geo-grid JSON, competitor JSON, `is_mock`, `data_origin`.
10. `reviews` — Deduplicated Google reviews with `sentiment`, `is_negative_alert`, and approval-gated reply state (`none` -> `draft` -> `approved` -> `published`).

## Phase 3 Tables
11. `campaigns` — Marketing channel campaigns with `monthly_spend_cad` and `spend_data_origin`.
12. `leads` — Enquiries from web forms, calls, and missed calls with normalized phone/email deduplication, `source_channel`, `data_origin`, `is_mock`, `quality`, `stage`, and `response_time_minutes`.

## Phase 4 Tables
13. `customers` — Synced FSM customers with `total_jobs_count` and `lifetime_revenue_cad`.
14. `estimates` — Quotes/estimates with `status` (`sent` | `accepted` | `declined` | `expired`), `amount_cad`, and attributed `source_channel`.
15. `jobs` — Booked/completed jobs linked to `customer_id`, `estimate_id`, and `lead_id`.
16. `revenue_records` — Paid invoice revenue attributed to `job_id` and `source_channel` with `attribution_origin`.

## Phase 5 Tables
17. `ai_recommendations` — Grounded 6-part recommendations with `category`, `provider_used`, `status`, `supporting_data`, `confidence_level`, and `data_limitations`.

## Phase 7 Tables
18. `subscriptions` — Tenant plan tier (`local_presence`, `growth_intelligence`, `business_growth`, `managed_growth`), `monthly_price_cad`, `status`, and `live_billing_enabled` (`false`).

## Multi-Tenant Isolation
- Every tenant-owned table includes an indexed `tenant_id` foreign key (`ON DELETE CASCADE`).
- Alembic migration `0001_phase1_foundation` enables PostgreSQL Row-Level Security (RLS) on `roles`, `users`, `businesses`, `locations`, and `audit_logs` using `app.current_tenant_id`.
