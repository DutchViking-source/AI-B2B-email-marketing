"""Data model for a single gym lead."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


NEW = "new"
SYNCED = "synced"  # created/updated as a Brevo contact
INVALID_EMAIL = "invalid_email"  # Brevo rejected the address; excluded from future sync attempts
EMAILED_STEP1 = "emailed_step1"
EMAILED_STEP2 = "emailed_step2"
EMAILED_STEP3 = "emailed_step3"
EMAILED_STEP4 = "emailed_step4"
UNSUBSCRIBED = "unsubscribed"
BOUNCED = "bounced"

TERMINAL_STATUSES = {UNSUBSCRIBED, BOUNCED, INVALID_EMAIL}


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Lead:
    gym_name: str
    niche: str
    city: str = ""
    state: str = ""
    country: str = ""
    address: str = ""
    phone: str = ""
    website: str = ""
    email: str = ""
    email_source: str = ""  # "found" | "guessed" | ""
    place_id: str = ""
    status: str = NEW
    step1_sent_at: str | None = None
    step2_sent_at: str | None = None
    step3_sent_at: str | None = None
    step4_sent_at: str | None = None
    created_at: str = field(default_factory=utcnow)
    updated_at: str = field(default_factory=utcnow)
    id: int | None = None
