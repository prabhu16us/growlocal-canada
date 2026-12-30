from datetime import datetime, timezone
import re
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.lead import Lead


def normalize_phone(phone: str | None) -> str | None:
    """Normalize North American phone numbers to digits/+1E164-like form."""
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone)
    if len(digits) == 10:
        return f"+1{digits}"
    if len(digits) == 11 and digits.startswith("1"):
        return f"+{digits}"
    return digits or None


def normalize_email(email: str | None) -> str | None:
    if not email:
        return None
    cleaned = email.strip().lower()
    return cleaned or None


def compute_response_minutes(
    received_at: datetime, first_responded_at: datetime | None
) -> int | None:
    if first_responded_at is None:
        return None
    r_at = received_at if received_at.tzinfo else received_at.replace(tzinfo=timezone.utc)
    f_at = (
        first_responded_at
        if first_responded_at.tzinfo
        else first_responded_at.replace(tzinfo=timezone.utc)
    )
    diff = int((f_at - r_at).total_seconds() // 60)
    return max(diff, 0)


def find_duplicate_lead(
    db: Session,
    *,
    tenant_id: uuid.UUID,
    location_id: uuid.UUID,
    phone_norm: str | None,
    email_norm: str | None,
) -> Lead | None:
    """Check for an existing lead in the same tenant/location by phone or email."""
    if phone_norm:
        match = db.scalar(
            select(Lead).where(
                Lead.tenant_id == tenant_id,
                Lead.location_id == location_id,
                Lead.phone_normalized == phone_norm,
            )
        )
        if match is not None:
            return match
    if email_norm:
        match = db.scalar(
            select(Lead).where(
                Lead.tenant_id == tenant_id,
                Lead.location_id == location_id,
                Lead.email_normalized == email_norm,
            )
        )
        if match is not None:
            return match
    return None
