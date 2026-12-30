import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.security import hash_password
from app.models.role import Role
from app.models.user import User
from app.schemas.auth import UserCreateRequest, UserRoleUpdateRequest, UserSummary
from app.services.audit import record_audit_log

router = APIRouter(prefix="/users", tags=["users"])


def _to_summary(user: User) -> UserSummary:
    return UserSummary(
        id=user.id,
        tenant_id=user.tenant_id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        role_name=user.role.name if user.role else "viewer",
        created_at=user.created_at,
    )


@router.get("", response_model=list[UserSummary])
def list_tenant_users(
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> list[UserSummary]:
    users = db.scalars(
        select(User)
        .options(joinedload(User.role))
        .where(User.tenant_id == current_user.tenant_id)
        .order_by(User.created_at.asc())
    ).all()
    return [_to_summary(u) for u in users]


@router.post("", response_model=UserSummary, status_code=status.HTTP_201_CREATED)
def create_tenant_user(
    payload: UserCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> UserSummary:
    existing = db.scalar(
        select(User).where(
            User.tenant_id == current_user.tenant_id,
            User.email == payload.email.lower(),
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User email already exists in this workspace",
        )

    role = db.scalar(
        select(Role).where(
            Role.tenant_id == current_user.tenant_id,
            Role.name == payload.role_name,
        )
    )
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown role: {payload.role_name}",
        )

    new_user = User(
        tenant_id=current_user.tenant_id,
        role_id=role.id,
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(new_user)
    db.flush()

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="user.created",
        resource_type="user",
        resource_id=str(new_user.id),
        metadata={"email": new_user.email, "role": role.name},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(new_user)
    new_user.role = role
    return _to_summary(new_user)


@router.patch("/{user_id}/role", response_model=UserSummary)
def update_user_role(
    user_id: uuid.UUID,
    payload: UserRoleUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner")),
    db: Session = Depends(get_db),
) -> UserSummary:
    target = db.scalar(
        select(User)
        .options(joinedload(User.role))
        .where(User.id == user_id, User.tenant_id == current_user.tenant_id)
    )
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    new_role = db.scalar(
        select(Role).where(
            Role.tenant_id == current_user.tenant_id,
            Role.name == payload.role_name,
        )
    )
    if new_role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown role: {payload.role_name}",
        )

    old_role = target.role.name if target.role else None
    target.role_id = new_role.id
    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="user.role_updated",
        resource_type="user",
        resource_id=str(target.id),
        metadata={"old_role": old_role, "new_role": new_role.name},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(target)
    target.role = new_role
    return _to_summary(target)
