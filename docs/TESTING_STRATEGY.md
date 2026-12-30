# Testing Strategy

## Phase 1 Automated Tests
Location: `apps/api/tests/test_tenant_isolation.py`

1. `test_health_endpoint`: Verifies API liveness.
2. `test_cross_tenant_isolation_for_businesses_locations_users_and_audit_logs`: Verifies Tenant A cannot read, mutate, or attach records to Tenant B's businesses, locations, users, or audit logs.
3. `test_rbac_enforcement_for_viewer_and_manager`: Verifies `viewer` is read-only and `manager` cannot mutate tenant settings or user roles.
4. `test_refresh_token_flow_and_token_type_enforcement`: Verifies refresh tokens cannot be used as access tokens and `/auth/refresh` issues valid new access tokens.

## Running Tests
```powershell
cd apps/api
.\.venv\Scripts\pytest.exe -v
```
