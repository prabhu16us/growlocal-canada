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
