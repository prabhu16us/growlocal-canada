# Database Design (Phase 1)

## Phase 1 Tables
1. `tenants` — Independent contractor workspaces (`id`, `name`, `slug`, `plan_tier`, `status`, `data_residency_region`).
2. `roles` — Tenant-scoped RBAC roles (`tenant_id`, `name`, `permissions`).
3. `users` — Authenticated users (`tenant_id`, `role_id`, `email`, `hashed_password`, `is_active`, `last_login_at`).
4. `businesses` — Contractor brands (`tenant_id`, `name`, `industry`, `website`, `phone`).
5. `locations` — Canadian service-area branches (`tenant_id`, `business_id`, `city`, `province`, `postal_code`, `country`, `timezone`, `is_primary`).
6. `audit_logs` — Immutable security and activity trail (`tenant_id`, `actor_user_id`, `action`, `resource_type`, `resource_id`, `metadata_json`, `ip_address`).

## Multi-Tenant Isolation
- Every tenant-owned table includes an indexed `tenant_id` foreign key (`ON DELETE CASCADE`).
- Alembic migration `0001_phase1_foundation` enables PostgreSQL Row-Level Security (RLS) on `roles`, `users`, `businesses`, `locations`, and `audit_logs` using `app.current_tenant_id`.
