# Security & Privacy (Phase 1)

## Implemented Controls
- **Password Hashing:** `bcrypt` via `app.core.security.hash_password`.
- **JWT Claims:** Signed tokens carry `sub`, `tenant_id`, `role`, and `type` (`access` vs `refresh`). Refresh tokens are rejected on API endpoints.
- **Tenant Isolation:** Enforced in FastAPI dependencies (`get_current_user`), SQLAlchemy `WHERE tenant_id = ...` filters, and PostgreSQL RLS policies (`set_tenant_context`).
- **RBAC:** `require_roles(...)` enforces least privilege across `owner`, `manager`, `viewer`, and `agency_advisor`.
- **Audit Logging:** `record_audit_log` records tenant registration, logins, user/role mutations, and business/location creation.

## Canadian Compliance Roadmap (Pending Legal Review)
- **Data Residency:** Default tenant region is `ca-central-1`.
- **PIPEDA / Quebec Law 25 / CASL:** Formal Privacy Impact Assessment (PIA), Privacy Officer designation, and CASL consent workflows must be reviewed by Canadian privacy counsel before enabling Phase 2+ external syncs, SMS, or call recording.
