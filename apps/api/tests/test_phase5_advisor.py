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


def test_advisor_never_invents_data_and_enforces_six_part_schema(
    client: TestClient,
) -> None:
    headers_a = _register(client, "TrueNorth Plumbing", "owner@truenorth.ca", "Toronto")
    headers_b = _register(client, "WestCoast HVAC", "owner@westcoast.ca", "Vancouver")

    # With zero business data, advisor must NOT fabricate recommendations
    empty_res = client.post("/api/v1/advisor/analyze", headers=headers_a, json={})
    assert empty_res.status_code == 200
    assert empty_res.json() == []

    # Sync mock reputation, calls, and Jobber data
    loc_a = client.get("/api/v1/locations", headers=headers_a).json()[0]
    assert (
        client.post(
            "/api/v1/reputation/sync",
            headers=headers_a,
            json={"location_id": loc_a["id"]},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/leads/sync-mock-calls",
            headers=headers_a,
            json={"location_id": loc_a["id"]},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/growth/sync-mock-jobber",
            headers=headers_a,
            json={"location_id": loc_a["id"]},
        ).status_code
        == 200
    )

    # Now analyze: should generate grounded recommendations across reputation, leads, growth
    res = client.post("/api/v1/advisor/analyze", headers=headers_a, json={})
    assert res.status_code == 200
    recs = res.json()
    categories = {r["category"] for r in recs}
    assert {"reputation", "leads", "growth"}.issubset(categories)

    for rec in recs:
        assert rec["observation"]
        assert isinstance(rec["supporting_data"], dict) and len(rec["supporting_data"]) > 0
        assert rec["business_impact"]
        assert rec["recommended_action"]
        assert rec["confidence_level"] in ("high", "medium", "low")
        assert rec["data_limitations"]

    # Acknowledge one recommendation; Tenant B cannot see or mutate it
    rec_id = recs[0]["id"]
    ack = client.patch(
        f"/api/v1/advisor/recommendations/{rec_id}/status",
        headers=headers_a,
        json={"status": "acknowledged"},
    )
    assert ack.status_code == 200
    assert ack.json()["status"] == "acknowledged"

    assert client.get("/api/v1/advisor/recommendations", headers=headers_b).json() == []
    assert (
        client.patch(
            f"/api/v1/advisor/recommendations/{rec_id}/status",
            headers=headers_b,
            json={"status": "dismissed"},
        ).status_code
        == 404
    )
