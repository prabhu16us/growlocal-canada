import csv
import io
from collections import Counter
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.phase6 import (
    CustomerHistoryResponse,
    CustomerRetentionItem,
    RetentionSummaryResponse,
)
from app.services.retention import build_customer_retention_profiles, get_customer_history

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("", response_model=list[CustomerRetentionItem])
def list_customers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    return build_customer_retention_profiles(db, tenant_id=current_user.tenant_id)


@router.get("/retention-summary", response_model=RetentionSummaryResponse)
def get_retention_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RetentionSummaryResponse:
    profiles = build_customer_retention_profiles(db, tenant_id=current_user.tenant_id)
    total = len(profiles)
    repeat = sum(1 for p in profiles if p["total_jobs_count"] > 1)
    repeat_rate = round((repeat / total) * 100.0, 1) if total > 0 else None
    ltvs = [p["estimated_ltv_cad"] for p in profiles if p["estimated_ltv_cad"] > 0]
    avg_ltv = round(sum(ltvs) / len(ltvs), 2) if ltvs else None
    segments = dict(Counter(p["segment"] for p in profiles))

    return RetentionSummaryResponse(
        total_customers=total,
        repeat_customers=repeat,
        repeat_rate_pct=repeat_rate,
        maintenance_opportunities=sum(1 for p in profiles if p["maintenance_opportunity"]),
        reactivation_candidates=sum(1 for p in profiles if p["reactivation_candidate"]),
        avg_estimated_ltv_cad=avg_ltv,
        segments=segments,
        contains_mock_data=any(p["is_mock"] for p in profiles),
        casl_notice=(
            "CASL Compliance: Verify express or documented implied consent before sending "
            "automated reactivation or maintenance emails/SMS."
        ),
    )


@router.get("/{customer_id}/history", response_model=CustomerHistoryResponse)
def read_customer_history(
    customer_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CustomerHistoryResponse:
    data = get_customer_history(
        db, tenant_id=current_user.tenant_id, customer_id=customer_id
    )
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    c = data["customer"]
    return CustomerHistoryResponse(
        customer_id=c.id,
        full_name=c.full_name,
        total_jobs_count=c.total_jobs_count,
        measured_lifetime_revenue_cad=round(c.lifetime_revenue_cad, 2),
        estimates_count=len(data["estimates"]),
        jobs_count=len(data["jobs"]),
        revenue_records_count=len(data["revenue_records"]),
    )


@router.get("/export.csv")
def export_customers_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    profiles = build_customer_retention_profiles(db, tenant_id=current_user.tenant_id)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "full_name",
            "city",
            "segment",
            "total_jobs_count",
            "measured_lifetime_revenue_cad",
            "estimated_ltv_cad",
            "maintenance_opportunity",
            "reactivation_candidate",
            "is_mock",
        ]
    )
    for p in profiles:
        writer.writerow(
            [
                str(p["id"]),
                p["full_name"],
                p["city"] or "",
                p["segment"],
                p["total_jobs_count"],
                p["measured_lifetime_revenue_cad"],
                p["estimated_ltv_cad"],
                p["maintenance_opportunity"],
                p["reactivation_candidate"],
                p["is_mock"],
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=growlocal_customers.csv"},
    )
