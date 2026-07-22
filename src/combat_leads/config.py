"""Loads configuration from environment variables / .env."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    brevo_api_key: str | None
    sender_name: str
    sender_email: str | None
    reply_to_email: str | None
    company_name: str
    company_address: str
    brevo_list_name: str
    google_places_api_key: str | None
    leads_db_path: str

    def require_brevo(self) -> None:
        if not self.brevo_api_key:
            raise RuntimeError(
                "BREVO_API_KEY is not set. Copy .env.example to .env and add your Brevo API key."
            )
        if not self.sender_email:
            raise RuntimeError(
                "SENDER_EMAIL is not set. It must be a verified sender in your Brevo account."
            )

    def require_google_places(self) -> None:
        if not self.google_places_api_key:
            raise RuntimeError(
                "GOOGLE_PLACES_API_KEY is not set. Add one in .env to enable lead discovery."
            )


def load_config() -> Config:
    return Config(
        brevo_api_key=os.getenv("BREVO_API_KEY") or None,
        sender_name=os.getenv("SENDER_NAME", "WarriorWear"),
        sender_email=os.getenv("SENDER_EMAIL") or None,
        reply_to_email=os.getenv("REPLY_TO_EMAIL") or os.getenv("SENDER_EMAIL") or None,
        company_name=os.getenv("COMPANY_NAME", "WarriorWear"),
        company_address=os.getenv("COMPANY_ADDRESS", ""),
        brevo_list_name=os.getenv("BREVO_LIST_NAME", "Combat Gym Leads"),
        google_places_api_key=os.getenv("GOOGLE_PLACES_API_KEY") or None,
        leads_db_path=os.getenv("LEADS_DB_PATH", "data/leads.db"),
    )
