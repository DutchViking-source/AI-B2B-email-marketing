"""Cold email + follow-up copy for the WarriorWear combat-gym outreach sequence.

Each step is a (subject, html_body, text_body) template rendered with a lead's
gym_name/city. Keep edits here — sequencer.py just renders and sends these.
"""
from __future__ import annotations

from ..models import Lead

STEP_WAIT_DAYS = {2: 3, 3: 7}  # step 2 fires 3 days after step 1, step 3 fires 7 days after step 2


def _footer(company_name: str, company_address: str) -> str:
    addr = f" &middot; {company_address}" if company_address else ""
    return (
        f"<p style=\"font-size:12px;color:#888;margin-top:24px\">"
        f"{company_name}{addr}<br>"
        f"Don't want these emails? Just reply and let us know.</p>"
    )


def render_step1(lead: Lead, company_name: str, company_address: str) -> tuple[str, str, str]:
    subject = f"Gear for {lead.gym_name}?"
    text = (
        f"Hey {lead.gym_name} team,\n\n"
        f"I'm with {company_name} — we make rashguards, gis, and training gear for combat "
        f"sports gyms, and help gyms like yours set up a branded pro shop (your logo, your "
        f"colors) with no upfront cost.\n\n"
        f"Worth a quick look? Happy to send over some samples or hop on a 10-minute call.\n\n"
        f"Best,\nThe {company_name} Team"
    )
    html = (
        f"<p>Hey {lead.gym_name} team,</p>"
        f"<p>I'm with {company_name} — we make rashguards, gis, and training gear for combat "
        f"sports gyms, and help gyms like yours set up a <strong>branded pro shop</strong> "
        f"(your logo, your colors) with no upfront cost.</p>"
        f"<p>Worth a quick look? Happy to send over some samples or hop on a 10-minute call.</p>"
        f"<p>Best,<br>The {company_name} Team</p>"
        f"{_footer(company_name, company_address)}"
    )
    return subject, html, text


def render_step2(lead: Lead, company_name: str, company_address: str) -> tuple[str, str, str]:
    subject = f"Following up — {lead.gym_name}"
    text = (
        f"Hey again,\n\n"
        f"Following up on my note about outfitting {lead.gym_name} with branded gear. "
        f"A few gyms we work with sell $500-1500/month in merch through their pro shop "
        f"with zero inventory risk on their end — we handle stock and fulfillment.\n\n"
        f"If it's not a fit right now, no worries at all. If it is, just reply here.\n\n"
        f"Best,\n{company_name}"
    )
    html = (
        f"<p>Hey again,</p>"
        f"<p>Following up on my note about outfitting <strong>{lead.gym_name}</strong> with "
        f"branded gear. A few gyms we work with sell $500-1500/month in merch through their "
        f"pro shop with zero inventory risk on their end — we handle stock and fulfillment.</p>"
        f"<p>If it's not a fit right now, no worries at all. If it is, just reply here.</p>"
        f"<p>Best,<br>{company_name}</p>"
        f"{_footer(company_name, company_address)}"
    )
    return subject, html, text


def render_step3(lead: Lead, company_name: str, company_address: str) -> tuple[str, str, str]:
    subject = f"Should I close the loop, {lead.gym_name}?"
    text = (
        f"Hi one more time,\n\n"
        f"I don't want to clutter your inbox, so this'll be my last note. If branded gear "
        f"for {lead.gym_name} isn't a priority right now, totally understood — just reply "
        f"'not now' and I'll leave it there.\n\n"
        f"If you'd like to see samples or pricing whenever the timing's better, I'm around.\n\n"
        f"Best,\n{company_name}"
    )
    html = (
        f"<p>Hi one more time,</p>"
        f"<p>I don't want to clutter your inbox, so this'll be my last note. If branded gear "
        f"for <strong>{lead.gym_name}</strong> isn't a priority right now, totally understood "
        f"— just reply \"not now\" and I'll leave it there.</p>"
        f"<p>If you'd like to see samples or pricing whenever the timing's better, I'm around.</p>"
        f"<p>Best,<br>{company_name}</p>"
        f"{_footer(company_name, company_address)}"
    )
    return subject, html, text


RENDERERS = {1: render_step1, 2: render_step2, 3: render_step3}
