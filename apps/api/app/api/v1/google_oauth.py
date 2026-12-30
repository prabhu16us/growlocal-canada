from datetime import date, datetime, timedelta, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
import jwt
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_token
from app.core.vault import decrypt_secret, encrypt_secret
from app.integrations.google_oauth import (
    GOOGLE_SCOPES,
    build_google_auth_url,
    exchange_code_for_tokens,
    fetch_gsc_sites,
    fetch_gsc_totals,
    is_google_oauth_configured,
    refresh_access_token,
)
from app.models.business import Location
from app.models.integration import Integration
from app.models.user import User
from app.models.vault import OAuthToken
from app.models.visibility import VisibilitySnapshot
from app.services.audit import record_audit_log

router = APIRouter(prefix="/integrations/google", tags=["google-oauth"])


class GoogleAuthorizeRequest(BaseModel):
    location_id: uuid.UUID


class GoogleSyncRequest(BaseModel):
    location_id: uuid.UUID
    site_url: str | None = None


def _create_oauth_state(tenant_id: uuid.UUID, user_id: uuid.UUID, location_id: uuid.UUID) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "type": "google_oauth_state",
        "tenant_id": str(tenant_id),
        "user_id": str(user_id),
        "location_id": str(location_id),
        "iat": now,
        "exp": now + timedelta(minutes=15),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


@router.get("/status")
def google_oauth_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    token_row = db.scalar(
        select(OAuthToken).where(
            OAuthToken.tenant_id == current_user.tenant_id,
            OAuthToken.provider == "google",
        )
    )
    return {
        "configured": is_google_oauth_configured(),
        "connected": token_row is not None,
        "redirect_uri": settings.google_redirect_uri,
        "scopes": GOOGLE_SCOPES,
    }


@router.post("/authorize")
def start_google_oauth(
    payload: GoogleAuthorizeRequest,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if not is_google_oauth_configured():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be configured in .env",
        )

    location = db.scalar(
        select(Location).where(
            Location.id == payload.location_id,
            Location.tenant_id == current_user.tenant_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")

    state = _create_oauth_state(current_user.tenant_id, current_user.id, location.id)
    return {"authorization_url": build_google_auth_url(state)}


@router.get("/callback")
def google_oauth_callback(
    code: str = Query(...),
    state: str = Query(...),
    request: Request = None,
    db: Session = Depends(get_db),
):
    settings = get_settings()
    try:
        claims = decode_token(state)
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OAuth state")

    if claims.get("type") != "google_oauth_state":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid state type")

    tenant_id = uuid.UUID(claims["tenant_id"])
    user_id = uuid.UUID(claims["user_id"])
    location_id = uuid.UUID(claims["location_id"])

    tokens = exchange_code_for_tokens(code)
    access_token = tokens.get("access_token")
    if not access_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing access_token")

    refresh_token = tokens.get("refresh_token")
    expires_in = int(tokens.get("expires_in", 3600))
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

    existing_tok = db.scalar(
        select(OAuthToken).where(
            OAuthToken.tenant_id == tenant_id,
            OAuthToken.location_id == location_id,
            OAuthToken.provider == "google",
        )
    )
    if existing_tok is None:
        existing_tok = OAuthToken(
            tenant_id=tenant_id,
            location_id=location_id,
            provider="google",
            encrypted_access_token=encrypt_secret(access_token),
            encrypted_refresh_token=encrypt_secret(refresh_token) if refresh_token else None,
            scope=tokens.get("scope"),
            expires_at=expires_at,
        )
        db.add(existing_tok)
    else:
        existing_tok.encrypted_access_token = encrypt_secret(access_token)
        if refresh_token:
            existing_tok.encrypted_refresh_token = encrypt_secret(refresh_token)
        existing_tok.scope = tokens.get("scope")
        existing_tok.expires_at = expires_at

    for prov in ("gsc", "ga4"):
        integ = db.scalar(
            select(Integration).where(
                Integration.tenant_id == tenant_id,
                Integration.location_id == location_id,
                Integration.provider == prov,
            )
        )
        if integ is None:
            integ = Integration(
                tenant_id=tenant_id,
                location_id=location_id,
                provider=prov,
                mode="live",
                status="connected",
                sync_status="idle",
                last_synced_at=datetime.now(timezone.utc),
            )
            db.add(integ)
        else:
            integ.mode = "live"
            integ.status = "connected"
            integ.last_synced_at = datetime.now(timezone.utc)

    record_audit_log(
        db,
        tenant_id=tenant_id,
        actor_user_id=user_id,
        action="integration.google_oauth_connected",
        resource_type="oauth_token",
        metadata={"location_id": str(location_id), "providers": ["gsc", "ga4"]},
        ip_address=request.client.host if request and request.client else None,
    )
    db.commit()

    return RedirectResponse(url=f"{settings.frontend_url}/integrations?google=connected")


@router.post("/sync-gsc")
def sync_live_gsc(
    payload: GoogleSyncRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> dict:
    """Pull live Google Search Console metrics for a connected location."""
    token_row = db.scalar(
        select(OAuthToken).where(
            OAuthToken.tenant_id == current_user.tenant_id,
            OAuthToken.location_id == payload.location_id,
            OAuthToken.provider == "google",
        )
    )
    if token_row is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google OAuth is not connected for this location",
        )

    access_token = decrypt_secret(token_row.encrypted_access_token)
    expires_at = token_row.expires_at
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if (
        expires_at is not None
        and expires_at <= datetime.now(timezone.utc)
        and token_row.encrypted_refresh_token
    ):
        refreshed = refresh_access_token(decrypt_secret(token_row.encrypted_refresh_token))
        access_token = refreshed["access_token"]
        token_row.encrypted_access_token = encrypt_secret(access_token)

    sites = fetch_gsc_sites(access_token)
    if not sites and not payload.site_url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No verified Search Console sites found in Google account",
        )

    target_site = payload.site_url or sites[0]["siteUrl"]
    totals = fetch_gsc_totals(access_token, target_site)

    snap = VisibilitySnapshot(
        tenant_id=current_user.tenant_id,
        location_id=payload.location_id,
        snapshot_date=date.today(),
        source_system="gsc",
        data_origin="measured",
        is_mock=False,
        organic_rank=int(totals["position"]) if totals["position"] else None,
        gbp_views=totals["impressions"],
        gbp_actions=totals["clicks"],
        geo_grid_json=[],
        competitor_json=[],
    )
    db.add(snap)

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="visibility.live_gsc_synced",
        resource_type="location",
        resource_id=str(payload.location_id),
        metadata={"site_url": target_site, **totals},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    return {
        "site_url": target_site,
        "is_mock": False,
        "data_origin": "measured",
        **totals,
    }
