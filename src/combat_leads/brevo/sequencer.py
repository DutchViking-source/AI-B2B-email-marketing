"""Drives the outreach workflow: sync leads to Brevo, send the intro, then
follow-ups at +3 / +7 / +30 days, weekdays only (no sends on Sat/Sun).

Historical note: for most of this project, Brevo's public API had no way to
create a true multi-step Automation workflow with delays, so this class was
the workflow (send_due_followups driven by a daily cron). Brevo added
POST /automation/workflows on 2026-11-30 — see
create_main_sequence_workflow()/push the workflow once via the CLI and Brevo
itself now handles the timing natively. This class is kept as a fallback/
for accounts or periods where the native workflow isn't set up or active.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ..models import (
    EMAILED_STEP1,
    EMAILED_STEP2,
    EMAILED_STEP3,
    EMAILED_STEP4,
    INVALID_EMAIL,
    NEW,
    SYNCED,
    UNSUBSCRIBED,
    Lead,
)
from ..storage import LeadStore
from .client import BrevoAPIError, BrevoClient
from .templates import (
    RELAUNCH_TEMPLATE_NAMES,
    RENDERERS,
    STEP_WAIT_DAYS,
    TEMPLATE_NAMES,
    render_for_brevo_template,
    render_relaunch_for_brevo_template,
)

STEP_STATUS = {1: EMAILED_STEP1, 2: EMAILED_STEP2, 3: EMAILED_STEP3, 4: EMAILED_STEP4}
STEP_SENT_FIELD = {1: "step1_sent_at", 2: "step2_sent_at", 3: "step3_sent_at", 4: "step4_sent_at"}
PREV_STATUS = {2: EMAILED_STEP1, 3: EMAILED_STEP2, 4: EMAILED_STEP3}
FOLLOWUP_STEPS = (2, 3, 4)
LEAD_ATTRIBUTES = ["GYM_NAME", "NICHE", "CITY", "WEBSITE"]


def _is_weekday(dt: datetime) -> bool:
    return dt.weekday() < 5  # Monday=0 ... Sunday=6


class OutreachSequencer:
    def __init__(self, brevo: BrevoClient, store: LeadStore, sender_name: str,
                 sender_email: str, reply_to: str, company_name: str,
                 company_address: str, list_name: str):
        self.brevo = brevo
        self.store = store
        self.sender_name = sender_name
        self.sender_email = sender_email
        self.reply_to = reply_to
        self.company_name = company_name
        self.company_address = company_address
        self.list_name = list_name
        self._list_id: int | None = None
        self._attributes_ensured = False

    def _list_id_cached(self) -> int:
        if self._list_id is None:
            self._list_id = self.brevo.get_or_create_list(self.list_name)
        return self._list_id

    def push_templates_to_brevo(self) -> dict[int, int]:
        """Publish all 4 steps as Brevo Templates (personalized via Brevo's own
        {{ contact.GYM_NAME }} merge tag) so they can be picked directly inside
        a native Brevo Automation workflow's "Send Email" step.
        """
        template_ids = {}
        for step, name in TEMPLATE_NAMES.items():
            subject, html = render_for_brevo_template(step, self.company_name)
            template_ids[step] = self.brevo.create_or_update_template(
                name=name,
                subject=subject,
                html_content=html,
                sender_name=self.sender_name,
                sender_email=self.sender_email,
                reply_to=self.reply_to,
            )
        return template_ids

    def push_relaunch_templates_to_brevo(self) -> dict[int, int]:
        """Publish the 4-part "relaunch" mini-sequence (link-fix correction +
        3 follow-ups) as Brevo Templates, same merge-tag approach as
        push_templates_to_brevo.
        """
        template_ids = {}
        for step, name in RELAUNCH_TEMPLATE_NAMES.items():
            subject, html = render_relaunch_for_brevo_template(step, self.company_name)
            template_ids[step] = self.brevo.create_or_update_template(
                name=name,
                subject=subject,
                html_content=html,
                sender_name=self.sender_name,
                sender_email=self.sender_email,
                reply_to=self.reply_to,
            )
        return template_ids

    def create_main_sequence_workflow(self, template_ids: dict[int, int] | None = None) -> dict:
        """Create the native Brevo Automation workflow for the main 4-step
        sequence: trigger on joining self.list_name, step1 -> 3d -> step2 ->
        7d -> step3 -> 30d -> step4, weekdays-only sends.

        template_ids defaults to the known step 1-4 template IDs (11-14) from
        push_templates_to_brevo's first run; pass the dict it returns if those
        ever change. Returns Brevo's create-workflow response (id, status
        "inactive"/draft, editor_url, ...) — nothing is sent until the
        workflow is reviewed and activated.
        """
        ids = template_ids or {1: 11, 2: 12, 3: 13, 4: 14}
        return self.brevo.create_weekday_sequence_workflow(
            name="Combat Gym Outreach - Main Sequence",
            description=(
                "Step 1 intro -> 3d -> Step 2 -> 7d -> Step 3 -> 30d -> Step 4. "
                "Weekdays only via send_window."
            ),
            trigger_list_id=self._list_id_cached(),
            trigger_list_name=self.list_name,
            template_ids=[ids[1], ids[2], ids[3], ids[4]],
            wait_durations=["P3D", "P7D", "P30D"],
            tags_prefix="combat-gym-outreach-step",
            sender_name=self.sender_name,
            sender_email=self.sender_email,
        )

    def sync_new_leads_to_brevo(self, limit: int = 100, progress=print) -> int:
        """Create/update Brevo contacts for leads with a validated email, mark them 'synced'.

        A lead whose email Brevo itself rejects (400 invalid_parameter) is marked
        'invalid_email' and skipped, so one bad address can't block the rest of the batch.
        """
        if not self._attributes_ensured:
            self.brevo.ensure_contact_attributes(LEAD_ATTRIBUTES)
            self._attributes_ensured = True
        leads = self.store.get_by_status(NEW)[:limit]
        synced = 0
        for lead in leads:
            if not lead.email:
                continue
            try:
                self.brevo.upsert_contact(
                    lead.email,
                    attributes={
                        "GYM_NAME": lead.gym_name,
                        "NICHE": lead.niche,
                        "CITY": lead.city,
                        "WEBSITE": lead.website,
                    },
                    list_ids=[self._list_id_cached()],
                )
            except BrevoAPIError as e:
                if e.status_code == 400:
                    progress(f"Skipping lead {lead.id} ({lead.email!r}): Brevo rejected it as invalid — {e}")
                    self.store.update_status(lead.id, INVALID_EMAIL)
                    continue
                raise
            self.store.update_status(lead.id, SYNCED)
            synced += 1
        return synced

    def _send(self, lead: Lead, step: int) -> None:
        renderer = RENDERERS[step]
        subject, html, text = renderer(lead, self.company_name, self.company_address)
        self.brevo.send_transactional_email(
            to_email=lead.email,
            to_name=lead.gym_name,
            subject=subject,
            html_content=html,
            text_content=text,
            sender_name=self.sender_name,
            sender_email=self.sender_email,
            reply_to=self.reply_to,
            tags=[f"combat-gym-outreach-step{step}"],
        )
        self.store.update_status(lead.id, STEP_STATUS[step], STEP_SENT_FIELD[step])

    def send_intro_batch(self, limit: int = 50, now: datetime | None = None) -> int:
        """Send step-1 email to leads that are synced but not yet emailed. Weekdays only."""
        now = now or datetime.now(timezone.utc)
        if not _is_weekday(now):
            return 0
        leads = self.store.get_by_status(SYNCED)[:limit]
        sent = 0
        for lead in leads:
            if self.brevo.is_suppressed(lead.email):
                self.store.update_status(lead.id, UNSUBSCRIBED)
                continue
            self._send(lead, 1)
            sent += 1
        return sent

    def send_due_followups(self, now: datetime | None = None) -> dict[int, int]:
        """Send step 2 (+3d), 3 (+7d), 4 (+30d) once each wait period has elapsed.

        Safe to call every day, including weekends: it's a no-op on Sat/Sun,
        so anything due over the weekend simply goes out the next weekday.
        """
        now = now or datetime.now(timezone.utc)
        sent_counts = {step: 0 for step in FOLLOWUP_STEPS}
        if not _is_weekday(now):
            return sent_counts
        for step in FOLLOWUP_STEPS:
            wait_days = STEP_WAIT_DAYS[step]
            candidates = self.store.get_by_status(PREV_STATUS[step])
            prior_field = STEP_SENT_FIELD[step - 1]
            for lead in candidates:
                sent_at_raw = getattr(lead, prior_field)
                if not sent_at_raw:
                    continue
                sent_at = datetime.fromisoformat(sent_at_raw)
                if now - sent_at < timedelta(days=wait_days):
                    continue
                if self.brevo.is_suppressed(lead.email):
                    self.store.update_status(lead.id, UNSUBSCRIBED)
                    continue
                self._send(lead, step)
                sent_counts[step] += 1
        return sent_counts
