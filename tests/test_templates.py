from combat_leads.brevo.templates import (
    CONTACT_PHONE,
    RELAUNCH_RENDERERS,
    RELAUNCH_TEMPLATE_NAMES,
    RENDERERS,
    TEMPLATE_NAMES,
    render_for_brevo_template,
    render_relaunch_for_brevo_template,
)
from combat_leads.models import Lead


def make_lead():
    return Lead(gym_name="Apex BJJ", niche="bjj", email="owner@apexbjj.com")


def test_step1_personalizes_and_has_no_leftover_token():
    lead = make_lead()
    subject, html, text = RENDERERS[1](lead, "WarriorWear", "Some Address")
    assert "Apex BJJ" in html
    assert "@@GYM_NAME@@" not in html
    assert "Apex BJJ" in text
    assert subject


def test_followup_steps_mention_gym_name_and_share_branding():
    lead = make_lead()
    for step in (2, 3, 4):
        subject, html, text = RENDERERS[step](lead, "WarriorWear", "Some Address")
        assert "Apex BJJ" in subject or "Apex BJJ" in html
        assert "WARRIOR WEAR" in html
        assert "Niels Björnsson" in html
        assert "calendly.com" in html


def test_render_for_brevo_template_uses_merge_tag_not_literal_name():
    for step in (1, 2, 3, 4):
        subject, html = render_for_brevo_template(step, "WarriorWear")
        assert "{{ contact.GYM_NAME" in subject or "{{ contact.GYM_NAME" in html
        assert step in TEMPLATE_NAMES


def test_relaunch_steps_personalize_and_share_branding():
    lead = make_lead()
    for step in (1, 2, 3, 4):
        subject, html, text = RELAUNCH_RENDERERS[step](lead, "WarriorWear", "Some Address")
        assert "Apex BJJ" in subject or "Apex BJJ" in html
        assert "Apex BJJ" in text
        assert "WARRIOR WEAR" in html
        assert "Niels Björnsson" in html
        assert "calendly.com" in html


def test_render_relaunch_for_brevo_template_uses_merge_tag():
    for step in (1, 2, 3, 4):
        subject, html = render_relaunch_for_brevo_template(step, "WarriorWear")
        assert "{{ contact.GYM_NAME" in subject or "{{ contact.GYM_NAME" in html
        assert step in RELAUNCH_TEMPLATE_NAMES


def test_every_email_includes_phone_fallback():
    lead = make_lead()
    for step in (1, 2, 3, 4):
        _subject, html, text = RENDERERS[step](lead, "WarriorWear", "Some Address")
        assert CONTACT_PHONE in html
        assert CONTACT_PHONE in text
        _subject, html, text = RELAUNCH_RENDERERS[step](lead, "WarriorWear", "Some Address")
        assert CONTACT_PHONE in html
        assert CONTACT_PHONE in text
