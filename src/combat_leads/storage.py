"""SQLite-backed storage for leads, with dedup by website/email."""
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from .models import Lead, utcnow

SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gym_name TEXT NOT NULL,
    niche TEXT NOT NULL,
    city TEXT,
    state TEXT,
    country TEXT,
    address TEXT,
    phone TEXT,
    website TEXT,
    email TEXT,
    email_source TEXT,
    place_id TEXT,
    status TEXT NOT NULL DEFAULT 'new',
    step1_sent_at TEXT,
    step2_sent_at TEXT,
    step3_sent_at TEXT,
    step4_sent_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_leads_place_id ON leads(place_id) WHERE place_id != '';
CREATE INDEX IF NOT EXISTS idx_leads_website ON leads(website);
CREATE INDEX IF NOT EXISTS idx_leads_email ON leads(email);
CREATE INDEX IF NOT EXISTS idx_leads_status ON leads(status);

CREATE TABLE IF NOT EXISTS searched_cities (
    city TEXT PRIMARY KEY,
    searched_at TEXT NOT NULL
);
"""

COLUMNS = [
    "gym_name", "niche", "city", "state", "country", "address", "phone",
    "website", "email", "email_source", "place_id", "status",
    "step1_sent_at", "step2_sent_at", "step3_sent_at", "step4_sent_at", "created_at", "updated_at",
]


class LeadStore:
    def __init__(self, db_path: str):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._migrate_missing_columns()
        self._conn.commit()

    def _migrate_missing_columns(self) -> None:
        """CREATE TABLE IF NOT EXISTS won't add columns to a table that predates
        them, so backfill any COLUMNS entry missing from an older leads.db.
        """
        existing = {row["name"] for row in self._conn.execute("PRAGMA table_info(leads)")}
        for col in COLUMNS:
            if col not in existing:
                self._conn.execute(f"ALTER TABLE leads ADD COLUMN {col} TEXT")

    def close(self) -> None:
        self._conn.close()

    def _find_existing_id(self, lead: Lead) -> int | None:
        cur = self._conn.cursor()
        if lead.place_id:
            cur.execute("SELECT id FROM leads WHERE place_id = ?", (lead.place_id,))
            row = cur.fetchone()
            if row:
                return row["id"]
        if lead.website:
            cur.execute("SELECT id FROM leads WHERE website = ? AND website != ''", (lead.website,))
            row = cur.fetchone()
            if row:
                return row["id"]
        if lead.email:
            cur.execute("SELECT id FROM leads WHERE email = ? AND email != ''", (lead.email,))
            row = cur.fetchone()
            if row:
                return row["id"]
        return None

    def upsert_lead(self, lead: Lead) -> tuple[int, bool]:
        """Insert a lead, or update an existing one matched by place_id/website/email.

        Returns (row_id, created).
        """
        existing_id = self._find_existing_id(lead)
        lead.updated_at = utcnow()
        if existing_id is None:
            cur = self._conn.execute(
                f"INSERT INTO leads ({', '.join(COLUMNS)}) VALUES ({', '.join('?' for _ in COLUMNS)})",
                [getattr(lead, c) for c in COLUMNS],
            )
            self._conn.commit()
            return cur.lastrowid, True

        # Only fill in blanks on the existing row, never clobber known-good data.
        cur = self._conn.execute("SELECT * FROM leads WHERE id = ?", (existing_id,))
        row = cur.fetchone()
        updates = {}
        for c in ("email", "email_source", "website", "phone", "address"):
            if not row[c] and getattr(lead, c):
                updates[c] = getattr(lead, c)
        if updates:
            updates["updated_at"] = utcnow()
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            self._conn.execute(
                f"UPDATE leads SET {set_clause} WHERE id = ?",
                [*updates.values(), existing_id],
            )
            self._conn.commit()
        return existing_id, False

    def update_status(self, lead_id: int, status: str, sent_at_field: str | None = None) -> None:
        if sent_at_field:
            self._conn.execute(
                f"UPDATE leads SET status = ?, {sent_at_field} = ?, updated_at = ? WHERE id = ?",
                (status, utcnow(), utcnow(), lead_id),
            )
        else:
            self._conn.execute(
                "UPDATE leads SET status = ?, updated_at = ? WHERE id = ?",
                (status, utcnow(), lead_id),
            )
        self._conn.commit()

    def get_by_status(self, status: str) -> list[Lead]:
        cur = self._conn.execute("SELECT * FROM leads WHERE status = ? ORDER BY id", (status,))
        return [self._row_to_lead(r) for r in cur.fetchall()]

    def get_by_id(self, lead_id: int) -> Lead | None:
        cur = self._conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
        row = cur.fetchone()
        return self._row_to_lead(row) if row else None

    def counts_by_status(self) -> dict[str, int]:
        cur = self._conn.execute("SELECT status, COUNT(*) as n FROM leads GROUP BY status")
        return {r["status"]: r["n"] for r in cur.fetchall()}

    def all_leads(self) -> list[Lead]:
        cur = self._conn.execute("SELECT * FROM leads ORDER BY id")
        return [self._row_to_lead(r) for r in cur.fetchall()]

    def export_csv(self, path: str, limit: int | None = None) -> int:
        leads = self.all_leads()[:limit] if limit else self.all_leads()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id", *COLUMNS])
            for lead in leads:
                writer.writerow([lead.id, *[getattr(lead, c) for c in COLUMNS]])
        return len(leads)

    def searched_cities(self) -> set[str]:
        cur = self._conn.execute("SELECT city FROM searched_cities")
        return {r["city"] for r in cur.fetchall()}

    def mark_city_searched(self, city: str) -> None:
        self._conn.execute(
            "INSERT OR IGNORE INTO searched_cities (city, searched_at) VALUES (?, ?)",
            (city, utcnow()),
        )
        self._conn.commit()

    def next_unsearched_cities(self, master_list: list[str], count: int) -> list[str]:
        """Returns the next `count` cities from master_list not yet marked searched,
        preserving master_list order. Empty once the whole list has been covered.
        """
        done = self.searched_cities()
        return [c for c in master_list if c not in done][:count]

    @staticmethod
    def _row_to_lead(row: sqlite3.Row) -> Lead:
        return Lead(
            id=row["id"],
            gym_name=row["gym_name"],
            niche=row["niche"],
            city=row["city"] or "",
            state=row["state"] or "",
            country=row["country"] or "",
            address=row["address"] or "",
            phone=row["phone"] or "",
            website=row["website"] or "",
            email=row["email"] or "",
            email_source=row["email_source"] or "",
            place_id=row["place_id"] or "",
            status=row["status"],
            step1_sent_at=row["step1_sent_at"],
            step2_sent_at=row["step2_sent_at"],
            step3_sent_at=row["step3_sent_at"],
            step4_sent_at=row["step4_sent_at"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
