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


def test_mock_jobber_sync_attribution_and_tenant_isolation(client: TestClient) -> None:
    headers_a = _register(client, "NorthAir HVAC", "owner@northair.ca", "Toronto")
    headers_b = _register(client, "SouthPipe Plumbing", "owner@southpipe.ca", "Ottawa")

    loc_a = client.get("/api/v1/locations", headers=headers_a).json()[0]

    # Create a $1,000 Google Ads campaign and a matching lead for Claire Martin
    camp = client.post(
        "/api/v1/campaigns",
        headers=headers_a,
        json={
            "location_id": loc_a["id"],
            "name": "GTA Furnace Ads",
            "channel": "google_ads",
            "monthly_spend_cad": 1000.0,
        },
    )
    assert camp.status_code == 201

    lead = client.post(
        "/api/v1/leads",
        headers=headers_a,
        json={
            "location_id": loc_a["id"],
            "campaign_id": camp.json()["id"],
            "contact_name": "Claire Martin",
            "phone": "416-555-0101",
            "email": "claire@example.ca",
            "source_channel": "google_ads",
        },
    )
    assert lead.status_code == 201

    # Sync Mock Jobber data
    sync1 = client.post(
        "/api/v1/growth/sync-mock-jobber",
        headers=headers_a,
        json={"location_id": loc_a["id"]},
    )
    assert sync1.status_code == 200
    assert sync1.json()["customers_created"] == 2
    assert sync1.json()["estimates_created"] == 3
    assert sync1.json()["jobs_created"] == 2
    assert sync1.json()["revenue_records_created"] == 2

    # Second sync is idempotent (0 new rows)
    sync2 = client.post(
        "/api/v1/growth/sync-mock-jobber",
        headers=headers_a,
        json={"location_id": loc_a["id"]},
    )
    assert sync2.status_code == 200
    assert sync2.json()["customers_created"] == 0
    assert sync2.json()["estimates_created"] == 0

    # Verify summary metrics & measured attribution to google_ads
    summary = client.get("/api/v1/growth/summary", headers=headers_a).json()
    assert summary["total_estimates"] == 3
    assert summary["accepted_estimates"] == 2
    assert summary["estimate_acceptance_rate_pct"] == 66.7
    assert summary["lost_opportunities_count"] == 1
    assert summary["lost_opportunities_value_cad"] == 1850.0
    assert summary["completed_jobs"] == 2
    assert summary["repeat_customers"] == 1
    assert summary["total_attributed_revenue_cad"] == 4440.0
    assert summary["contains_mock_data"] is True

    gads_ch = next(c for c in summary["by_channel"] if c["channel"] == "google_ads")
    assert gads_ch["attributed_revenue_cad"] == 4440.0
    assert gads_ch["roi_multiple"] == 4.44

    # Cross-tenant isolation: Tenant B cannot sync Tenant A's location or read Tenant A's data
    assert (
        client.post(
            "/api/v1/growth/sync-mock-jobber",
            headers=headers_b,
            json={"location_id": loc_a["id"]},
        ).status_code
        == 404
    )
    assert client.get("/api/v1/growth/estimates", headers=headers_b).json() == []
    assert client.get("/api/v1/growth/jobs", headers=headers_b).json() == []
