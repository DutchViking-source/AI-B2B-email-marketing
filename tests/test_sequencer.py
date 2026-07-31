from datetime import datetime, timedelta, timezone

from combat_leads.brevo.client import BrevoAPIError
from combat_leads.brevo.sequencer import OutreachSequencer
from combat_leads.models import EMAILED_STEP1, EMAILED_STEP2, INVALID_EMAIL, SYNCED, Lead
from combat_leads.storage import LeadStore


class FakeBrevo:
    def __init__(self):
        self.sent = []
        self.suppressed_emails = set()
        self.rejected_emails = set()

    def get_or_create_list(self, name):
        return 1

    def ensure_contact_attributes(self, names):
        pass

    def upsert_contact(self, email, attributes=None, list_ids=None):
        if email in self.rejected_emails:
            raise BrevoAPIError(400, '{"code":"invalid_parameter","message":"Invalid email address"}')
        return {}

    def is_suppressed(self, email):
        return email in self.suppressed_emails

    def send_transactional_email(self, to_email, to_name, subject, html_content,
                                  text_content, sender_name, sender_email,
                                  reply_to=None, tags=None):
        self.sent.append((to_email, tags[0] if tags else None))
        return {"messageId": "fake"}


def make_sequencer(tmp_path):
    store = LeadStore(str(tmp_path / "leads.db"))
    brevo = FakeBrevo()
    seq = OutreachSequencer(
        brevo=brevo, store=store, sender_name="WarriorWear",
        sender_email="contact@warriorwearfighter.com",
        reply_to="contact@warriorwearfighter.com",
        company_name="WarriorWear", company_address="Addr",
        list_name="Combat Gym Leads",
    )
    return seq, store, brevo


def test_send_intro_skips_on_weekend(tmp_path):
    seq, store, brevo = make_sequencer(tmp_path)
    lead = Lead(gym_name="Gym A", niche="mma", email="a@gym.com", place_id="p1")
    row_id, _ = store.upsert_lead(lead)
    store.update_status(row_id, "synced")

    saturday = datetime(2026, 7, 25, 12, 0, tzinfo=timezone.utc)  # a Saturday
    sent = seq.send_intro_batch(now=saturday)
    assert sent == 0
    assert brevo.sent == []

    monday = datetime(2026, 7, 27, 12, 0, tzinfo=timezone.utc)
    sent = seq.send_intro_batch(now=monday)
    assert sent == 1
    assert store.get_by_id(row_id).status == EMAILED_STEP1


def test_followups_respect_wait_days_and_weekdays(tmp_path):
    seq, store, brevo = make_sequencer(tmp_path)
    lead = Lead(gym_name="Gym B", niche="boxing", email="b@gym.com", place_id="p2")
    row_id, _ = store.upsert_lead(lead)

    step1_sent = datetime(2026, 7, 20, 12, 0, tzinfo=timezone.utc)  # Monday
    store.update_status(row_id, EMAILED_STEP1, "step1_sent_at")
    store._conn.execute(
        "UPDATE leads SET step1_sent_at = ? WHERE id = ?",
        (step1_sent.isoformat(), row_id),
    )
    store._conn.commit()

    too_early = step1_sent + timedelta(days=1)
    counts = seq.send_due_followups(now=too_early)
    assert counts[2] == 0

    due = step1_sent + timedelta(days=3)  # Thursday
    counts = seq.send_due_followups(now=due)
    assert counts[2] == 1
    assert store.get_by_id(row_id).status == EMAILED_STEP2


def test_suppressed_lead_is_marked_unsubscribed_not_sent(tmp_path):
    seq, store, brevo = make_sequencer(tmp_path)
    lead = Lead(gym_name="Gym C", niche="grappling", email="blocked@gym.com", place_id="p3")
    row_id, _ = store.upsert_lead(lead)
    store.update_status(row_id, "synced")
    brevo.suppressed_emails.add("blocked@gym.com")

    monday = datetime(2026, 7, 27, 12, 0, tzinfo=timezone.utc)
    sent = seq.send_intro_batch(now=monday)
    assert sent == 0
    assert store.get_by_id(row_id).status == "unsubscribed"
    assert brevo.sent == []


def test_sync_skips_invalid_email_without_blocking_rest_of_batch(tmp_path):
    seq, store, brevo = make_sequencer(tmp_path)
    bad_id, _ = store.upsert_lead(
        Lead(gym_name="Bad Gym", niche="mma", email="%20bad@gym.com", place_id="p4")
    )
    good_id, _ = store.upsert_lead(
        Lead(gym_name="Good Gym", niche="mma", email="good@gym.com", place_id="p5")
    )
    brevo.rejected_emails.add("%20bad@gym.com")

    synced = seq.sync_new_leads_to_brevo(progress=lambda msg: None)

    assert synced == 1
    assert store.get_by_id(bad_id).status == INVALID_EMAIL
    assert store.get_by_id(good_id).status == SYNCED
