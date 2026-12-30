def classify_sentiment(rating: int) -> tuple[str, bool]:
    """Return (sentiment, is_negative_alert) from 1-5 star rating."""
    if rating >= 4:
        return "positive", False
    if rating == 3:
        return "neutral", False
    return "negative", True


def generate_draft_reply(
    *,
    reviewer_name: str,
    rating: int,
    business_name: str,
    city: str,
) -> str:
    """Generate a polite, Canadian-English review reply draft requiring human approval."""
    first_name = reviewer_name.split()[0] if reviewer_name.strip() else "there"
    if rating >= 4:
        return (
            f"Thank you, {first_name}! We appreciate your {rating}-star review and are glad "
            f"our {city} team at {business_name} could help. We look forward to serving you again."
        )
    if rating == 3:
        return (
            f"Thank you for your feedback, {first_name}. We aim for 5-star service in {city} "
            f"and would value the chance to learn how {business_name} can improve."
        )
    return (
        f"Hi {first_name}, thank you for sharing your experience. At {business_name} in {city}, "
        f"we take communication and transparent pricing seriously. Please contact our office "
        f"manager directly so we can review this with you and make it right."
    )
