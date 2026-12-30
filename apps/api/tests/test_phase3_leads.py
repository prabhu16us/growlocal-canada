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


def test_leads_deduplication_cpl_and_mock_calls(client: TestClient) -> None:
    headers_a = _register(client, "Summit HVAC", "owner@summithvac.ca", "Toronto")
    headers_b = _register(client, "Valley Plumbing", "owner@valleyplumbing.ca", "Ottawa")

    loc_a = client.get("/api/v1/locations", headers=headers_a).json()[0]
    loc_b = client.get("/api/v1/locations", headers=headers_b).json()[0]

    # Create a Google Ads campaign ($500 CAD/mo)
    camp = client.post(
        "/api/v1/campaigns",
        headers=headers_a,
        json={
            "location_id": loc_a["id"],
            "name": "Toronto Furnace Repair",
            "channel": "google_ads",
            "monthly_spend_cad": 500.0,
            "spend_data_origin": "measured",
        },
    )
    assert camp.status_code == 201

    # Create a web form lead
    lead1 = client.post(
        "/api/v1/leads",
        headers=headers_a,
        json={
            "location_id": loc_a["id"],
            "campaign_id": camp.json()["id"],
            "contact_name": "Claire Martin",
            "phone": "416-555-0101",
            "email": "claire@example.ca",
            "service_requested": "furnace_install",
            "source_channel": "google_ads",
            "lead_type": "web_form",
            "data_origin": "measured",
        },
    )
    assert lead1.status_code == 201
    assert lead1.json()["phone_normalized"] == "+14165550101"
    assert lead1.json()["is_duplicate_merged"] is False

    # Duplicate submission with different phone formatting merges into existing lead
    lead_dup = client.post(
        "/api/v1/leads",
        headers=headers_a,
        json={
            "location_id": loc_a["id"],
            "contact_name": "Claire M.",
            "phone": "+1 (416) 555-0101",
            "source_channel": "google_ads",
        },
    )
    assert lead_dup.status_code == 201
    assert lead_dup.json()["id"] == lead1.json()["id"]
    assert lead_dup.json()["is_duplicate_merged"] is True

    # Mark lead1 as qualified + booked
    upd = client.patch(
        f"/api/v1/leads/{lead1.json()['id']}",
        headers=headers_a,
        json={"quality": "qualified", "stage": "booked", "mark_responded_now": True},
    )
    assert upd.status_code == 200
    assert upd.json()["stage"] == "booked"
    assert upd.json()["response_time_minutes"] is not None

    # Sync mock call tracking (adds 2 calls, 1 missed)
    calls = client.post(
        "/api/v1/leads/sync-mock-calls",
        headers=headers_a,
        json={"location_id": loc_a["id"]},
    )
    assert calls.status_code == 200
    assert len(calls.json()) == 2

    # Summary check: 3 total leads (1 form + 2 calls), 1 missed call, $500 spend -> $166.67 CPL
    summary = client.get("/api/v1/leads/summary", headers=headers_a).json()
    assert summary["total_leads"] == 3
    assert summary["missed_calls"] == 1
    assert summary["booked_leads"] == 1
    assert summary["overall_cost_per_lead_cad"] == 166.67
    assert summary["contains_mock_data"] is True

    # Cross-tenant isolation: Tenant B cannot see or mutate Tenant A's leads/locations
    assert client.get("/api/v1/leads", headers=headers_b).json() == []
    assert (
        client.patch(
            f"/api/v1/leads/{lead1.json()['id']}",
            headers=headers_b,
            json={"stage": "lost"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/leads",
            headers=headers_b,
            json={"location_id": loc_a["id"], "contact_name": "Intruder"},
        ).status_code
        == 404
    )
    assert loc_b["id"] != loc_a["id"]
