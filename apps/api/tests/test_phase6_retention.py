from fastapi.testclient import TestClient


def _register(client: TestClient, name: str, email: str, city: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "tenant_name": name,
            "full_name": f"{name} Owner",
            "email": email,
            "password": "StrongPassword123!",
            "industry": "hvac",
            "city": city,
            "province": "ON",
        },
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_customer_retention_ltv_history_and_tenant_isolation(
    client: TestClient,
) -> None:
    headers_a = _register(client, "Arctic Air", "owner@arcticair.ca", "Toronto")
    headers_b = _register(client, "Boreal Heat", "owner@borealheat.ca", "Ottawa")

    loc_a = client.get("/api/v1/locations", headers=headers_a).json()[0]
    assert (
        client.post(
            "/api/v1/growth/sync-mock-jobber",
            headers=headers_a,
            json={"location_id": loc_a["id"]},
        ).status_code
        == 200
    )

    customers = client.get("/api/v1/customers", headers=headers_a).json()
    assert len(customers) == 2

    vip = next(c for c in customers if c["full_name"] == "Claire Martin")
    assert vip["segment"] == "vip_repeat"
    assert vip["total_jobs_count"] == 2
    assert vip["measured_lifetime_revenue_cad"] == 4440.0
    assert vip["estimated_ltv_cad"] > vip["measured_lifetime_revenue_cad"]

    prospect = next(c for c in customers if c["full_name"] == "Liam Chen")
    assert prospect["segment"] == "prospect_only"
    assert prospect["reactivation_candidate"] is True

    # Customer history timeline
    hist = client.get(f"/api/v1/customers/{vip['id']}/history", headers=headers_a)
    assert hist.status_code == 200
    assert hist.json()["estimates_count"] == 2
    assert hist.json()["jobs_count"] == 2
    assert hist.json()["revenue_records_count"] == 2

    # Retention summary
    summary = client.get("/api/v1/customers/retention-summary", headers=headers_a).json()
    assert summary["total_customers"] == 2
    assert summary["repeat_customers"] == 1
    assert summary["repeat_rate_pct"] == 50.0
    assert "CASL" in summary["casl_notice"]

    # Cross-tenant isolation: Tenant B cannot see Tenant A's customers or history
    assert client.get("/api/v1/customers", headers=headers_b).json() == []
    assert (
        client.get(f"/api/v1/customers/{vip['id']}/history", headers=headers_b).status_code
        == 404
    )
