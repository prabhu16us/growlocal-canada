import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.mock_adapters import MockJobberAdapter
from app.models.business import Location
from app.models.growth import Customer, Estimate, Job, RevenueRecord
from app.services.lead_intelligence import (
    find_duplicate_lead,
    normalize_email,
    normalize_phone,
)


def sync_mock_jobber_for_location(
    db: Session,
    *,
    tenant_id: uuid.UUID,
    location: Location,
) -> dict[str, int]:
    """Idempotently sync customers, estimates, jobs, and revenue from MockJobberAdapter."""
    adapter = MockJobberAdapter()
    bundle = adapter.fetch_fsm_bundle(location.city)
    source = "mock_jobber"

    counts = {"customers": 0, "estimates": 0, "jobs": 0, "revenue_records": 0}

    for item in bundle.records:
        c_data = item["customer"]
        phone_norm = normalize_phone(c_data.get("phone"))
        email_norm = normalize_email(c_data.get("email"))

        customer = db.scalar(
            select(Customer).where(
                Customer.tenant_id == tenant_id,
                Customer.external_source == source,
                Customer.external_id == c_data["external_id"],
            )
        )
        if customer is None:
            customer = Customer(
                tenant_id=tenant_id,
                location_id=location.id,
                external_source=source,
                external_id=c_data["external_id"],
                full_name=c_data["full_name"],
                phone_normalized=phone_norm,
                email_normalized=email_norm,
                city=c_data.get("city"),
                is_mock=True,
            )
            db.add(customer)
            db.flush()
            counts["customers"] += 1

        matched_lead = find_duplicate_lead(
            db,
            tenant_id=tenant_id,
            location_id=location.id,
            phone_norm=phone_norm,
            email_norm=email_norm,
        )

        e_data = item["estimate"]
        channel = (
            matched_lead.source_channel
            if matched_lead is not None
            else e_data["inferred_channel"]
        )
        attr_origin = "measured" if matched_lead is not None else "estimated"

        estimate = db.scalar(
            select(Estimate).where(
                Estimate.tenant_id == tenant_id,
                Estimate.external_source == source,
                Estimate.external_id == e_data["external_id"],
            )
        )
        if estimate is None:
            estimate = Estimate(
                tenant_id=tenant_id,
                location_id=location.id,
                customer_id=customer.id,
                lead_id=matched_lead.id if matched_lead else None,
                external_source=source,
                external_id=e_data["external_id"],
                service_category=e_data["service_category"],
                amount_cad=e_data["amount_cad"],
                status=e_data["status"],
                source_channel=channel,
                data_origin=attr_origin,
                is_mock=True,
                issued_at=e_data["issued_at"],
            )
            db.add(estimate)
            db.flush()
            counts["estimates"] += 1

        j_data = item.get("job")
        job: Job | None = None
        if j_data is not None:
            job = db.scalar(
                select(Job).where(
                    Job.tenant_id == tenant_id,
                    Job.external_source == source,
                    Job.external_id == j_data["external_id"],
                )
            )
            if job is None:
                job = Job(
                    tenant_id=tenant_id,
                    location_id=location.id,
                    customer_id=customer.id,
                    estimate_id=estimate.id,
                    lead_id=matched_lead.id if matched_lead else None,
                    external_source=source,
                    external_id=j_data["external_id"],
                    title=j_data["title"],
                    service_category=j_data["service_category"],
                    status=j_data["status"],
                    source_channel=channel,
                    data_origin=attr_origin,
                    is_mock=True,
                    scheduled_at=j_data.get("scheduled_at"),
                    completed_at=j_data.get("completed_at"),
                )
                db.add(job)
                db.flush()
                counts["jobs"] += 1
                customer.total_jobs_count += 1

        inv_data = item.get("invoice")
        if inv_data is not None and job is not None:
            rev = db.scalar(
                select(RevenueRecord).where(
                    RevenueRecord.tenant_id == tenant_id,
                    RevenueRecord.external_source == source,
                    RevenueRecord.external_id == inv_data["external_id"],
                )
            )
            if rev is None:
                rev = RevenueRecord(
                    tenant_id=tenant_id,
                    location_id=location.id,
                    customer_id=customer.id,
                    job_id=job.id,
                    external_source=source,
                    external_id=inv_data["external_id"],
                    amount_cad=inv_data["amount_cad"],
                    source_channel=channel,
                    attribution_origin=attr_origin,
                    is_mock=True,
                    recorded_at=inv_data["recorded_at"],
                )
                db.add(rev)
                counts["revenue_records"] += 1
                customer.lifetime_revenue_cad += inv_data["amount_cad"]

    return counts
