from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.subscription import PLAN_CATALOG_CAD, Subscription
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.phase7 import PlanOption, SelectPlanRequest, SubscriptionResponse
from app.services.audit import record_audit_log

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/plans", response_model=list[PlanOption])
def list_pricing_plans() -> list[PlanOption]:
    """Return CAD pricing hypothesis tiers (no live payment processing active)."""
    return [
        PlanOption(
            plan_code=code,
            name=info["name"],
            monthly_price_cad=info["monthly_price_cad"],
            features=info["features"],
        )
        for code, info in PLAN_CATALOG_CAD.items()
    ]


@router.get("/subscription", response_model=SubscriptionResponse)
def get_current_subscription(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Subscription:
    sub = db.scalar(
        select(Subscription).where(Subscription.tenant_id == current_user.tenant_id)
    )
    if sub is None:
        sub = Subscription(
            tenant_id=current_user.tenant_id,
            plan_code="local_presence",
            monthly_price_cad=PLAN_CATALOG_CAD["local_presence"]["monthly_price_cad"],
            currency="CAD",
            status="trialing",
            live_billing_enabled=False,
        )
        db.add(sub)
        db.commit()
        db.refresh(sub)
    return sub


@router.post("/select-plan", response_model=SubscriptionResponse)
def select_subscription_plan(
    payload: SelectPlanRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner")),
    db: Session = Depends(get_db),
) -> Subscription:
    """Record tenant plan selection without activating live payment charges."""
    plan = PLAN_CATALOG_CAD.get(payload.plan_code)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown plan")

    sub = db.scalar(
        select(Subscription).where(Subscription.tenant_id == current_user.tenant_id)
    )
    if sub is None:
        sub = Subscription(
            tenant_id=current_user.tenant_id,
            live_billing_enabled=False,
        )
        db.add(sub)

    sub.plan_code = payload.plan_code
    sub.monthly_price_cad = plan["monthly_price_cad"]
    sub.status = "trialing"
    sub.live_billing_enabled = False

    tenant = db.scalar(select(Tenant).where(Tenant.id == current_user.tenant_id))
    if tenant is not None:
        tenant.plan_tier = payload.plan_code

    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="billing.plan_selected",
        resource_type="subscription",
        metadata={"plan_code": payload.plan_code, "live_billing_enabled": False},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(sub)
    return sub
