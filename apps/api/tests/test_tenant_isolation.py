from fastapi.testclient import TestClient


def _register_tenant(
    client: TestClient,
    *,
    tenant_name: str,
    full_name: str,
    email: str,
    city: str,
    province: str = "ON",
) -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "tenant_name": tenant_name,
            "full_name": full_name,
            "email": email,
            "password": "StrongPassword123!",
            "industry": "plumbing",
            "city": city,
            "province": province,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _auth_headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_cross_tenant_isolation_for_businesses_locations_users_and_audit_logs(
    client: TestClient,
) -> None:
    tokens_a = _register_tenant(
        client,
        tenant_name="Maple Plumbing Co",
        full_name="Alice Owner",
        email="alice@mapleplumbing.ca",
        city="Toronto",
    )
    tokens_b = _register_tenant(
        client,
        tenant_name="Cedar HVAC Inc",
        full_name="Bob Owner",
        email="bob@cedarhvac.ca",
        city="Ottawa",
    )

    headers_a = _auth_headers(tokens_a["access_token"])
    headers_b = _auth_headers(tokens_b["access_token"])

    # Tenant A & B each see only their own businesses and locations
    biz_a = client.get("/api/v1/businesses", headers=headers_a).json()
    biz_b = client.get("/api/v1/businesses", headers=headers_b).json()
    assert len(biz_a) == 1
    assert len(biz_b) == 1
    assert biz_a[0]["id"] != biz_b[0]["id"]
    assert biz_a[0]["name"] == "Maple Plumbing Co"

    locs_a = client.get("/api/v1/locations", headers=headers_a).json()
    locs_b = client.get("/api/v1/locations", headers=headers_b).json()
    assert len(locs_a) == 1
    assert len(locs_b) == 1
    assert locs_a[0]["city"] == "Toronto"
    assert locs_b[0]["city"] == "Ottawa"

    # Tenant A cannot fetch Tenant B's business or location by ID
    assert (
        client.get(f"/api/v1/businesses/{biz_b[0]['id']}", headers=headers_a).status_code
        == 404
    )
    assert (
        client.get(f"/api/v1/locations/{locs_b[0]['id']}", headers=headers_a).status_code
        == 404
    )

    # Tenant A cannot create a location attached to Tenant B's business
    cross_loc = client.post(
        "/api/v1/locations",
        headers=headers_a,
        json={
            "business_id": biz_b[0]["id"],
            "name": "Hijacked Branch",
            "city": "Mississauga",
            "province": "ON",
        },
    )
    assert cross_loc.status_code == 404

    # Tenant A cannot update Tenant B's user role
    users_b = client.get("/api/v1/users", headers=headers_b).json()
    assert len(users_b) == 1
    cross_role = client.patch(
        f"/api/v1/users/{users_b[0]['id']}/role",
        headers=headers_a,
        json={"role_name": "viewer"},
    )
    assert cross_role.status_code == 404

    # Audit logs are strictly tenant-scoped
    logs_a = client.get("/api/v1/audit-logs", headers=headers_a).json()
    logs_b = client.get("/api/v1/audit-logs", headers=headers_b).json()
    tenant_a_id = client.get("/api/v1/tenants/current", headers=headers_a).json()["id"]
    tenant_b_id = client.get("/api/v1/tenants/current", headers=headers_b).json()["id"]
    assert all(entry["tenant_id"] == tenant_a_id for entry in logs_a)
    assert all(entry["tenant_id"] == tenant_b_id for entry in logs_b)


def test_rbac_enforcement_for_viewer_and_manager(client: TestClient) -> None:
    owner_tokens = _register_tenant(
        client,
        tenant_name="Northern Heat & Cool",
        full_name="Sam Owner",
        email="sam@northernheat.ca",
        city="Calgary",
        province="AB",
    )
    owner_headers = _auth_headers(owner_tokens["access_token"])

    # Owner creates a viewer and a manager
    viewer_resp = client.post(
        "/api/v1/users",
        headers=owner_headers,
        json={
            "email": "viewer@northernheat.ca",
            "full_name": "Vera Viewer",
            "password": "StrongPassword123!",
            "role_name": "viewer",
        },
    )
    assert viewer_resp.status_code == 201

    manager_resp = client.post(
        "/api/v1/users",
        headers=owner_headers,
        json={
            "email": "manager@northernheat.ca",
            "full_name": "Mike Manager",
            "password": "StrongPassword123!",
            "role_name": "manager",
        },
    )
    assert manager_resp.status_code == 201

    viewer_tokens = client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@northernheat.ca", "password": "StrongPassword123!"},
    ).json()
    viewer_headers = _auth_headers(viewer_tokens["access_token"])

    manager_tokens = client.post(
        "/api/v1/auth/login",
        json={"email": "manager@northernheat.ca", "password": "StrongPassword123!"},
    ).json()
    manager_headers = _auth_headers(manager_tokens["access_token"])

    # Viewer can read businesses/locations, but cannot write or view users/audit logs
    assert client.get("/api/v1/businesses", headers=viewer_headers).status_code == 200
    assert (
        client.post(
            "/api/v1/businesses",
            headers=viewer_headers,
            json={"name": "Unauthorized Biz", "industry": "hvac"},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/users", headers=viewer_headers).status_code == 403
    assert client.get("/api/v1/audit-logs", headers=viewer_headers).status_code == 403

    # Manager can create businesses and list users, but cannot update tenant or roles
    assert (
        client.post(
            "/api/v1/businesses",
            headers=manager_headers,
            json={"name": "Northern Commercial", "industry": "hvac"},
        ).status_code
        == 201
    )
    assert client.get("/api/v1/users", headers=manager_headers).status_code == 200
    assert (
        client.patch(
            "/api/v1/tenants/current",
            headers=manager_headers,
            json={"name": "Renamed"},
        ).status_code
        == 403
    )


def test_refresh_token_flow_and_token_type_enforcement(client: TestClient) -> None:
    tokens = _register_tenant(
        client,
        tenant_name="Pacific Drain Ltd",
        full_name="Pat Owner",
        email="pat@pacificdrain.ca",
        city="Vancouver",
        province="BC",
    )

    # Refresh token must not be accepted as an access token
    assert (
        client.get(
            "/api/v1/auth/me",
            headers=_auth_headers(tokens["refresh_token"]),
        ).status_code
        == 401
    )

    # Refresh endpoint returns a valid new access token
    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    new_access = refreshed.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers=_auth_headers(new_access))
    assert me.status_code == 200
    assert me.json()["email"] == "pat@pacificdrain.ca"
