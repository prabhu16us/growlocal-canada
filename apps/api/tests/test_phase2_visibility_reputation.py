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


def test_visibility_and_integrations_with_tenant_isolation(client: TestClient) -> None:
    headers_a = _register(client, "Alpha Plumbing", "a@alpha.ca", "Toronto")
    headers_b = _register(client, "Beta HVAC", "b@beta.ca", "Ottawa")

    loc_a = client.get("/api/v1/locations", headers=headers_a).json()[0]
    loc_b = client.get("/api/v1/locations", headers=headers_b).json()[0]

    # Connect mock integration for Tenant A
    conn = client.post(
        "/api/v1/integrations/connect-mock",
        headers=headers_a,
        json={"location_id": loc_a["id"], "provider": "gbp"},
    )
    assert conn.status_code == 201
    assert conn.json()["mode"] == "mock"

    # Tenant A cannot connect integration to Tenant B's location
    cross_conn = client.post(
        "/api/v1/integrations/connect-mock",
        headers=headers_a,
        json={"location_id": loc_b["id"], "provider": "gbp"},
    )
    assert cross_conn.status_code == 404

    # Add keyword and sync visibility for Tenant A
    kw = client.post(
        "/api/v1/visibility/keywords",
        headers=headers_a,
        json={
            "location_id": loc_a["id"],
            "keyword": "emergency plumber toronto",
            "service_category": "plumbing",
            "target_city": "Toronto",
        },
    )
    assert kw.status_code == 201

    sync_resp = client.post(
        "/api/v1/visibility/sync",
        headers=headers_a,
        json={"location_id": loc_a["id"]},
    )
    assert sync_resp.status_code == 200
    snaps = sync_resp.json()
    assert len(snaps) == 2
    assert all(s["is_mock"] is True for s in snaps)

    # Tenant B sees zero keywords and zero snapshots
    assert client.get("/api/v1/visibility/keywords", headers=headers_b).json() == []
    assert client.get("/api/v1/visibility/snapshots", headers=headers_b).json() == []


def test_reputation_sync_and_mandatory_approval_gate(client: TestClient) -> None:
    headers_a = _register(client, "Maple Drain", "owner@mapledrain.ca", "Hamilton")
    headers_b = _register(client, "Other Drain", "owner@otherdrain.ca", "London")

    loc_a = client.get("/api/v1/locations", headers=headers_a).json()[0]

    # Sync mock reviews (and verify idempotent deduplication on second sync)
    sync1 = client.post(
        "/api/v1/reputation/sync",
        headers=headers_a,
        json={"location_id": loc_a["id"]},
    )
    assert sync1.status_code == 200
    assert len(sync1.json()) == 3

    sync2 = client.post(
        "/api/v1/reputation/sync",
        headers=headers_a,
        json={"location_id": loc_a["id"]},
    )
    assert sync2.status_code == 200
    assert len(client.get("/api/v1/reputation/reviews", headers=headers_a).json()) == 3

    summary = client.get("/api/v1/reputation/summary", headers=headers_a).json()
    assert summary["total_reviews"] == 3
    assert summary["negative_alerts"] == 1
    assert summary["contains_mock_data"] is True

    review_id = sync1.json()[0]["id"]

    # Cannot publish before drafting and approving
    assert (
        client.post(
            f"/api/v1/reputation/reviews/{review_id}/publish-reply",
            headers=headers_a,
        ).status_code
        == 400
    )

    # Draft reply
    draft = client.post(
        f"/api/v1/reputation/reviews/{review_id}/draft-reply",
        headers=headers_a,
        json={},
    )
    assert draft.status_code == 200
    assert draft.json()["reply_status"] == "draft"

    # Still cannot publish without explicit approval
    assert (
        client.post(
            f"/api/v1/reputation/reviews/{review_id}/publish-reply",
            headers=headers_a,
        ).status_code
        == 400
    )

    # Tenant B cannot approve Tenant A's review
    assert (
        client.post(
            f"/api/v1/reputation/reviews/{review_id}/approve-reply",
            headers=headers_b,
        ).status_code
        == 404
    )

    # Tenant A approves, then publishes
    approved = client.post(
        f"/api/v1/reputation/reviews/{review_id}/approve-reply",
        headers=headers_a,
    )
    assert approved.status_code == 200
    assert approved.json()["reply_status"] == "approved"

    published = client.post(
        f"/api/v1/reputation/reviews/{review_id}/publish-reply",
        headers=headers_a,
    )
    assert published.status_code == 200
    assert published.json()["reply_status"] == "published"
