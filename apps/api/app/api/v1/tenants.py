from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.business import Business, Location
from app.models.growth import Customer, Estimate, Job, RevenueRecord
from app.models.lead import Lead
from app.models.reputation import Review
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.tenant import TenantResponse, TenantUpdateRequest
from app.services.audit import record_audit_log

router = APIRouter(prefix="/tenants", tags=["tenants"])


@router.get("/current", response_model=TenantResponse)
def get_current_tenant(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Tenant:
    tenant = db.scalar(select(Tenant).where(Tenant.id == current_user.tenant_id))
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return tenant


@router.patch("/current", response_model=TenantResponse)
def update_current_tenant(
    payload: TenantUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner")),
    db: Session = Depends(get_db),
) -> Tenant:
    tenant = db.scalar(select(Tenant).where(Tenant.id == current_user.tenant_id))
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    old_name = tenant.name
    tenant.name = payload.name.strip()
    record_audit_log(
        db,
        tenant_id=current_user.tenant_id,
        actor_user_id=current_user.id,
        action="tenant.updated",
        resource_type="tenant",
        resource_id=str(tenant.id),
        metadata={"old_name": old_name, "new_name": tenant.name},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(tenant)
    return tenant


@router.get("/current/export")
def export_tenant_data(
    request: Request,
    current_user: User = Depends(require_roles("owner")),
    db: Session = Depends(get_db),
) -> dict:
    """PIPEDA / Quebec Law 25 DSAR export of all tenant-scoped records."""
    tid = current_user.tenant_id
    tenant = db.scalar(select(Tenant).where(Tenant.id == tid))
    businesses = list(db.scalars(select(Business).where(Business.tenant_id == tid)).all())
    locations = list(db.scalars(select(Location).where(Location.tenant_id == tid)).all())
    users = list(db.scalars(select(User).where(User.tenant_id == tid)).all())
    leads = list(db.scalars(select(Lead).where(Lead.tenant_id == tid)).all())
    reviews = list(db.scalars(select(Review).where(Review.tenant_id == tid)).all())
    customers = list(db.scalars(select(Customer).where(Customer.tenant_id == tid)).all())
    estimates = list(db.scalars(select(Estimate).where(Estimate.tenant_id == tid)).all())
    jobs = list(db.scalars(select(Job).where(Job.tenant_id == tid)).all())
    revs = list(db.scalars(select(RevenueRecord).where(RevenueRecord.tenant_id == tid)).all())

    record_audit_log(
        db,
        tenant_id=tid,
        actor_user_id=current_user.id,
        action="tenant.dsar_exported",
        resource_type="tenant",
        resource_id=str(tid),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    return {
        "tenant": {"id": str(tid), "name": tenant.name if tenant else "", "region": tenant.data_residency_region if tenant else "ca-central-1"},
        "businesses": [{"id": str(b.id), "name": b.name, "industry": b.industry} for b in businesses],
        "locations": [{"id": str(l.id), "name": l.name, "city": l.city, "province": l.province} for l in locations],
        "users": [{"id": str(u.id), "email": u.email, "full_name": u.full_name} for u in users],
        "leads": [{"id": str(l.id), "contact_name": l.contact_name, "channel": l.source_channel, "stage": l.stage} for l in leads],
        "reviews": [{"id": str(r.id), "reviewer_name": r.reviewer_name, "rating": r.rating} for r in reviews],
        "customers": [{"id": str(c.id), "full_name": c.full_name, "lifetime_revenue_cad": c.lifetime_revenue_cad} for c in customers],
        "estimates_count": len(estimates),
        "jobs_count": len(jobs),
        "revenue_records_count": len(revs),
    }


@router.delete("/current", status_code=status.HTTP_200_OK)
def delete_current_tenant(
    current_user: User = Depends(require_roles("owner")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """PIPEDA / Quebec Law 25 right-to-erasure: permanently delete tenant workspace."""
    tenant = db.scalar(select(Tenant).where(Tenant.id == current_user.tenant_id))
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    db.delete(tenant)
    db.commit()
    return {"status": "workspace_deleted"}
