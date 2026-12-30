from datetime import datetime, timezone
import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
import jwt
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.models.business import Business, Location
from app.models.role import DEFAULT_ROLE_PERMISSIONS, Role
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserSummary,
)
from app.services.audit import record_audit_log

router = APIRouter(prefix="/auth", tags=["auth"])


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return f"{slug or 'contractor'}-{uuid.uuid4().hex[:6]}"


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_tenant_and_owner(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Create a new tenant, default RBAC roles, owner user, and initial business/location."""
    tenant = Tenant(
        name=payload.tenant_name.strip(),
        slug=_slugify(payload.tenant_name),
        plan_tier="trial",
        status="active",
        data_residency_region="ca-central-1",
    )
    db.add(tenant)
    db.flush()

    roles_by_name: dict[str, Role] = {}
    for role_name, perms in DEFAULT_ROLE_PERMISSIONS.items():
        role = Role(
            tenant_id=tenant.id,
            name=role_name,
            description=f"Default {role_name} role",
            permissions=perms,
        )
        db.add(role)
        roles_by_name[role_name] = role
    db.flush()

    owner = User(
        tenant_id=tenant.id,
        role_id=roles_by_name["owner"].id,
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(owner)
    db.flush()

    business = Business(
        tenant_id=tenant.id,
        name=tenant.name,
        industry=payload.industry.strip().lower(),
    )
    db.add(business)
    db.flush()

    location = Location(
        tenant_id=tenant.id,
        business_id=business.id,
        name=f"{tenant.name} - {payload.city}",
        city=payload.city.strip(),
        province=payload.province.strip().upper(),
        country="CA",
        is_primary=True,
    )
    db.add(location)

    record_audit_log(
        db,
        tenant_id=tenant.id,
        actor_user_id=owner.id,
        action="tenant.registered",
        resource_type="tenant",
        resource_id=str(tenant.id),
        metadata={"email": owner.email, "industry": business.industry},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    return TokenResponse(
        access_token=create_token(owner.id, tenant.id, "owner", token_type="access"),
        refresh_token=create_token(owner.id, tenant.id, "owner", token_type="refresh"),
    )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate user and return tenant-scoped JWT pair."""
    stmt = (
        select(User)
        .options(joinedload(User.role), joinedload(User.tenant))
        .where(User.email == payload.email.lower())
    )
    if payload.tenant_slug:
        stmt = stmt.join(Tenant).where(Tenant.slug == payload.tenant_slug)

    users = list(db.scalars(stmt).all())
    if len(users) > 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Multiple workspaces found for email; specify tenant_slug",
        )

    user = users[0] if users else None
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    user.last_login_at = datetime.now(timezone.utc)
    role_name = user.role.name if user.role else "viewer"
    record_audit_log(
        db,
        tenant_id=user.tenant_id,
        actor_user_id=user.id,
        action="auth.login",
        resource_type="user",
        resource_id=str(user.id),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    return TokenResponse(
        access_token=create_token(user.id, user.tenant_id, role_name, token_type="access"),
        refresh_token=create_token(user.id, user.tenant_id, role_name, token_type="refresh"),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Exchange a valid refresh token for a fresh access/refresh token pair."""
    try:
        claims = decode_token(payload.refresh_token)
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    if claims.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    user_id = uuid.UUID(claims["sub"])
    tenant_id = uuid.UUID(claims["tenant_id"])
    user = db.scalar(
        select(User)
        .options(joinedload(User.role))
        .where(User.id == user_id, User.tenant_id == tenant_id)
    )
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    role_name = user.role.name if user.role else "viewer"
    return TokenResponse(
        access_token=create_token(user.id, user.tenant_id, role_name, token_type="access"),
        refresh_token=create_token(user.id, user.tenant_id, role_name, token_type="refresh"),
    )


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


@router.get("/me", response_model=UserSummary)
def get_me(current_user: User = Depends(get_current_user)) -> UserSummary:
    return UserSummary(
        id=current_user.id,
        tenant_id=current_user.tenant_id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        role_name=current_user.role.name if current_user.role else "viewer",
        created_at=current_user.created_at,
    )


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    current_user.hashed_password = hash_password(payload.new_password)
    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="auth.password_changed",
        resource_type="user",
        resource_id=str(current_user.id),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"status": "password_updated"}
