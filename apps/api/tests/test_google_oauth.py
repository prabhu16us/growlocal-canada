from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient

from app.core.config import get_settings


def _register(client: TestClient, name: str, email: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "tenant_name": name,
            "full_name": f"{name} Owner",
            "email": email,
            "password": "StrongPassword123!",
            "industry": "plumbing",
            "city": "Toronto",
            "province": "ON",
        },
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_google_oauth_flow_and_live_gsc_sync(client: TestClient, monkeypatch) -> None:
    headers = _register(client, "LiveGoogle Plumbing", "owner@livegoogle.ca")
    loc = client.get("/api/v1/locations", headers=headers).json()[0]

    # 1. Unconfigured by default
    stat1 = client.get("/api/v1/integrations/google/status", headers=headers)
    assert stat1.status_code == 200
    assert stat1.json()["configured"] is False

    # 2. Configure Google OAuth credentials in test env
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-google-client-secret")
    get_settings.cache_clear()

    try:
        stat2 = client.get("/api/v1/integrations/google/status", headers=headers)
        assert stat2.json()["configured"] is True
        assert stat2.json()["connected"] is False

        # 3. Authorize returns signed state URL
        auth_resp = client.post(
            "/api/v1/integrations/google/authorize",
            headers=headers,
            json={"location_id": loc["id"]},
        )
        assert auth_resp.status_code == 200
        auth_url = auth_resp.json()["authorization_url"]
        state = parse_qs(urlparse(auth_url).query)["state"][0]

        # 4. Mock token exchange & GSC API calls
        monkeypatch.setattr(
            "app.api.v1.google_oauth.exchange_code_for_tokens",
            lambda code: {
                "access_token": "ya29.mock-live-access",
                "refresh_token": "1//mock-live-refresh",
                "expires_in": 3600,
                "scope": "https://www.googleapis.com/auth/webmasters.readonly",
            },
        )
        monkeypatch.setattr(
            "app.api.v1.google_oauth.fetch_gsc_sites",
            lambda access_token: [{"siteUrl": "https://livegoogle.ca/"}],
        )
        monkeypatch.setattr(
            "app.api.v1.google_oauth.fetch_gsc_totals",
            lambda access_token, site_url: {"clicks": 320, "impressions": 4800, "position": 4.2},
        )

        # 5. Callback stores encrypted tokens & redirects to frontend
        cb = client.get(
            f"/api/v1/integrations/google/callback?code=auth-code-123&state={state}",
            follow_redirects=False,
        )
        assert cb.status_code == 307
        assert "/integrations?google=connected" in cb.headers["location"]

        stat3 = client.get("/api/v1/integrations/google/status", headers=headers)
        assert stat3.json()["connected"] is True

        # 6. Sync live GSC metrics -> VisibilitySnapshot with is_mock=False, data_origin="measured"
        sync_resp = client.post(
            "/api/v1/integrations/google/sync-gsc",
            headers=headers,
            json={"location_id": loc["id"]},
        )
        assert sync_resp.status_code == 200
        assert sync_resp.json()["is_mock"] is False
        assert sync_resp.json()["data_origin"] == "measured"
        assert sync_resp.json()["clicks"] == 320

        snaps = client.get("/api/v1/visibility/snapshots", headers=headers).json()
        assert len(snaps) == 1
        assert snaps[0]["is_mock"] is False
        assert snaps[0]["source_system"] == "gsc"
    finally:
        get_settings.cache_clear()
