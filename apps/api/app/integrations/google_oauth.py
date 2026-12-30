from datetime import date, timedelta
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings

GOOGLE_AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/webmasters.readonly",
    "https://www.googleapis.com/auth/analytics.readonly",
]


def is_google_oauth_configured() -> bool:
    settings = get_settings()
    return bool(settings.google_client_id.strip() and settings.google_client_secret.strip())


def build_google_auth_url(state: str) -> str:
    settings = get_settings()
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": " ".join(GOOGLE_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return f"{GOOGLE_AUTH_ENDPOINT}?{urlencode(params)}"


def exchange_code_for_tokens(code: str) -> dict:
    settings = get_settings()
    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            GOOGLE_TOKEN_ENDPOINT,
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        resp.raise_for_status()
        return resp.json()


def refresh_access_token(refresh_token: str) -> dict:
    settings = get_settings()
    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            GOOGLE_TOKEN_ENDPOINT,
            data={
                "refresh_token": refresh_token,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "grant_type": "refresh_token",
            },
        )
        resp.raise_for_status()
        return resp.json()


def fetch_gsc_sites(access_token: str) -> list[dict]:
    with httpx.Client(timeout=15.0) as client:
        resp = client.get(
            "https://www.googleapis.com/webmasters/v3/sites",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        resp.raise_for_status()
        return resp.json().get("siteEntry", [])


def fetch_gsc_totals(access_token: str, site_url: str) -> dict:
    end_dt = date.today() - timedelta(days=1)
    start_dt = end_dt - timedelta(days=27)
    encoded_site = httpx.URL(site_url)
    url = f"https://www.googleapis.com/webmasters/v3/sites/{httpx.URL(str(encoded_site))}/searchAnalytics/query"
    # Properly URL-encode site_url as path segment
    from urllib.parse import quote

    safe_site = quote(site_url, safe="")
    url = f"https://www.googleapis.com/webmasters/v3/sites/{safe_site}/searchAnalytics/query"

    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            url,
            headers={"Authorization": f"Bearer {access_token}"},
            json={
                "startDate": start_dt.isoformat(),
                "endDate": end_dt.isoformat(),
                "rowLimit": 1,
            },
        )
        resp.raise_for_status()
        rows = resp.json().get("rows", [])
        if not rows:
            return {"clicks": 0, "impressions": 0, "position": None}
        row = rows[0]
        return {
            "clicks": int(row.get("clicks", 0)),
            "impressions": int(row.get("impressions", 0)),
            "position": round(float(row.get("position", 0)), 1) if row.get("position") else None,
        }
