from fastapi.testclient import TestClient


def _register(client: TestClient, name: str, email: str, city: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "tenant_name": name,
            "full_name": f"{name} Owner",
            "email": email,
            "password": "StrongPassword123!",
            "industry": "plumbing",
            "city": city,
            "province": "ON",
        },
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_executive_dashboard_filters_provenance_and_security_headers(
    client: TestClient,
) -> None:
    headers = _register(client, "Maple Executive", "exec@maple.ca", "Toronto")
    loc = client.get("/api/v1/locations", headers=headers).json()[0]

    # Empty dashboard marks metrics as unavailable
    empty_dash = client.get("/api/v1/dashboard/overview", headers=headers)
    assert empty_dash.status_code == 200
    assert empty_dash.headers["X-Content-Type-Options"] == "nosniff"
    assert empty_dash.headers["X-Frame-Options"] == "DENY"
    assert empty_dash.json()["attributed_revenue_cad"]["origin"] == "unavailable"

    # Sync mock calls & Jobber data
    client.post(
        "/api/v1/leads/sync-mock-calls",
        headers=headers,
        json={"location_id": loc["id"]},
    )
    client.post(
        "/api/v1/growth/sync-mock-jobber",
        headers=headers,
        json={"location_id": loc["id"]},
    )

    dash = client.get("/api/v1/dashboard/overview", headers=headers).json()
    assert dash["total_enquiries"]["value"] == 2
    assert dash["total_enquiries"]["origin"] == "actual"
    assert dash["attributed_revenue_cad"]["value"] == 4440.0
    assert dash["attributed_revenue_cad"]["origin"] == "actual"
    assert dash["conversion_rate_pct"]["origin"] == "estimated"
    assert dash["contains_mock_data"] is True

    # Filter by channel=google_ads
    filtered = client.get(
        "/api/v1/dashboard/overview?channel=google_ads", headers=headers
    ).json()
    assert filtered["total_enquiries"]["value"] == 1
    assert filtered["attributed_revenue_cad"]["value"] == 4200.0


def test_billing_plans_and_no_live_charges(client: TestClient) -> None:
    headers_a = _register(client, "Plan Tester A", "a@plan.ca", "Ottawa")
    headers_b = _register(client, "Plan Tester B", "b@plan.ca", "Calgary")

    plans = client.get("/api/v1/billing/plans").json()
    assert len(plans) == 4
    assert any(p["plan_code"] == "business_growth" and p["monthly_price_cad"] == 249.0 for p in plans)

    sub_a = client.post(
        "/api/v1/billing/select-plan",
        headers=headers_a,
        json={"plan_code": "business_growth"},
    )
    assert sub_a.status_code == 200
    assert sub_a.json()["plan_code"] == "business_growth"
    assert sub_a.json()["monthly_price_cad"] == 249.0
    assert sub_a.json()["live_billing_enabled"] is False

    # Tenant B remains on its own default plan
    sub_b = client.get("/api/v1/billing/subscription", headers=headers_b).json()
    assert sub_b["plan_code"] == "local_presence"
