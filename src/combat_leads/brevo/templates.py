"""Cold email + follow-up copy for the WarriorWear combat-gym outreach sequence.

Step 1 is a static export of the "WarriorWear B2B" campaign already designed
and sent from the Brevo dashboard (campaign id 1, sender contact@
warriorwearfighter.com) — same HTML, just with a personalized opening line
inserted for each gym. Steps 2-4 are shorter follow-ups built from the same
CSS/branding (dark background, gold #B8952A accent, same signature/footer)
so the whole sequence reads as one consistent series.

If you redesign the WarriorWear B2B campaign in Brevo, re-export its HTML
(Brevo dashboard -> Campaigns -> WarriorWear B2B -> ... -> export/view code)
and drop it into STEP1_HTML below, keeping the "@@GYM_NAME@@" token so
personalization keeps working.
"""
from __future__ import annotations

from ..models import Lead

# step -> wait days *after the previous step* before this one fires
STEP_WAIT_DAYS = {2: 3, 3: 7, 4: 30}

CTA_URL = "https://calendly.com/niels-bjornsson/30min"
INSTAGRAM_HANDLE = "@warriorwearr"
CONTACT_PHONE = "+352 661 660 100"
NO_CALENDLY_LINE = (
    f"If you don't have or don't want to schedule a meeting on Calendly, or you'd rather "
    f"discuss this somewhere else, just reply to this email or reach us at {CONTACT_PHONE}."
)

BASE_CSS = """
body{background:#1a1a1a;padding:24px;font-family:Arial,sans-serif}
.ew{max-width:560px;margin:0 auto}
*{box-sizing:border-box}
.b-header{text-align:center;padding:22px 22px 14px}
.b-brand{font-size:8px;letter-spacing:5px;color:#B8952A}
.b-kicker{padding:14px 22px 4px}
.kk{font-size:8px;letter-spacing:3px;text-transform:uppercase;color:#B8952A}
.b-headline{padding:16px 22px 8px}
.hl{font-weight:900;line-height:1.1;font-size:26px;color:#ffffff}
.hl-em{font-style:normal;display:block;font-size:26px;color:#B8952A}
.b-text{padding:20px 22px}
.b-text p{font-size:14px;line-height:1.8;color:#999999}
.b-stats .proof{display:flex;border-top:1px solid rgba(255,255,255,.05);border-bottom:1px solid rgba(255,255,255,.05)}
.b-stats .proof-item{flex:1;padding:14px;text-align:center;border-right:1px solid rgba(255,255,255,.05)}
.b-stats .proof-item:last-child{border-right:none}
.pnum{font-size:20px;font-weight:900;line-height:1;color:#B8952A}
.plbl{font-size:8px;letter-spacing:1px;margin-top:3px;color:#999999}
.b-cta{padding:22px;text-align:center}
.cta-btn{display:inline-block;background:#B8952A;color:#fff;padding:13px 28px;font-size:10px;font-weight:700;letter-spacing:2px;text-transform:uppercase;text-decoration:none}
.cta-sub{font-size:10px;margin-top:8px;display:block;color:#999999}
.b-sig{padding:16px 22px;display:flex;align-items:center;gap:12px}
.av{width:40px;height:40px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:900;color:#fff;flex-shrink:0;background:#B8952A}
.sname{font-size:12px;font-weight:700;margin-bottom:2px;color:#ffffff}
.srole{font-size:9px;margin-bottom:3px;color:#999999}
.scon{font-size:10px;color:#B8952A}
.b-footer{padding:10px 22px;text-align:center}
.b-footer p{font-size:7px;letter-spacing:1px;opacity:.4;color:#999999}
.b-hero img{width:100%;object-fit:cover;display:block}
.b-imgrid .grid{display:grid;grid-template-columns:1fr 1fr;gap:2px}
.b-imgrid img{width:100%;height:130px;object-fit:cover;display:block}
.b-fullimg img{width:100%;object-fit:cover;display:block}
"""

HEADER_HTML = (
    '<div class="eblock b-header" style="background:#0d0d0d"><div class="b-inner">'
    '<div class="b-brand">WARRIOR WEAR</div></div></div>'
)

SIGNATURE_HTML = (
    '<div class="eblock b-sig" style="background:#0d0d0d"><div class="b-inner">'
    '<div class="av">NB</div><div>'
    '<div class="sname">Niels Björnsson</div>'
    '<div class="srole">Co-Founder · WarriorWear · European Muay Thai Champion</div>'
    f'<div class="scon">{INSTAGRAM_HANDLE}</div></div></div></div>'
)


def _footer_html(company_name: str) -> str:
    return (
        '<div class="eblock b-footer" style="background:#0d0d0d"><div class="b-inner">'
        f'<p>{company_name.upper()} &middot; WARRIORWEARFIGHTER.COM &middot; BUILT BY FIGHTERS, FOR FIGHTERS '
        "&middot; Reply and let us know if you'd rather not hear from us again.</p></div></div>"
    )


def _shell(title: str, inner_blocks: str, company_name: str) -> str:
    return (
        f'<!DOCTYPE html><html><head><meta charset="UTF-8"><title>{title}</title>'
        f"<style>{BASE_CSS}</style></head><body><div class=\"ew\">"
        f'<div style="background:#0d0d0d">{HEADER_HTML}{inner_blocks}{SIGNATURE_HTML}'
        f"{_footer_html(company_name)}</div></div></body></html>"
    )


def _cta_block(cta_text: str, cta_sub: str) -> str:
    return (
        '<div class="eblock b-cta"><div class="b-inner">'
        f'<a class="cta-btn" href="{CTA_URL}">{cta_text}</a>'
        f'<span class="cta-sub">{cta_sub}</span>'
        f'<span class="cta-sub" style="display:block;margin-top:10px">{NO_CALENDLY_LINE}</span>'
        '</div></div>'
    )


# --- Step 1: static export of the live "WarriorWear B2B" Brevo campaign ---
# (campaign id 1, sender contact@warriorwearfighter.com), personalized via @@GYM_NAME@@.
STEP1_HTML = '''<!DOCTYPE html><html><head><meta charset="UTF-8"><title>Your Gym Deserves Gear That Represents You</title>
<style>
body{background:#1a1a1a;padding:24px;font-family:Arial,sans-serif}
.ew{max-width:560px;margin:0 auto}
*{box-sizing:border-box}
.b-header{text-align:center;padding:22px 22px 14px}
.b-brand{font-size:8px;letter-spacing:5px}
.b-hero img{width:100%;object-fit:cover;display:block}
.b-text{padding:20px 22px}
.b-text p{font-size:12px;line-height:1.8}
.b-headline{padding:16px 22px 8px}
.hl{font-weight:900;line-height:1.1}
.hl-em{font-style:normal;display:block}
.b-kicker{padding:14px 22px 4px}
.kk{font-size:8px;letter-spacing:3px;text-transform:uppercase}
.b-stats .proof{display:flex;border-top:1px solid rgba(255,255,255,.05);border-bottom:1px solid rgba(255,255,255,.05)}
.b-stats .proof-item{flex:1;padding:14px;text-align:center;border-right:1px solid rgba(255,255,255,.05)}
.b-stats .proof-item:last-child{border-right:none}
.pnum{font-size:20px;font-weight:900;line-height:1}
.plbl{font-size:8px;letter-spacing:1px;margin-top:3px}
.b-features{padding:14px 22px}
.b-feat-title{font-size:8px;letter-spacing:2px;font-weight:700;margin-bottom:12px;text-transform:uppercase}
.b-feat-row{display:flex;align-items:flex-start;gap:8px;margin-bottom:8px}
.b-feat-arr{font-size:11px;flex-shrink:0;margin-top:1px}
.b-feat-txt{font-size:11px;line-height:1.5}
.b-cta{padding:22px;text-align:center}
.cta-btn{display:inline-block;color:#fff;padding:13px 28px;font-size:10px;font-weight:700;letter-spacing:2px;text-transform:uppercase;text-decoration:none}
.cta-sub{font-size:10px;margin-top:8px;display:block}
.b-imgrid .grid{display:grid;grid-template-columns:1fr 1fr;gap:2px}
.b-imgrid img{width:100%;height:130px;object-fit:cover;display:block}
.b-fullimg img{width:100%;object-fit:cover;display:block}
.b-qr{padding:18px 22px;text-align:center}
.qlbl{font-size:8px;letter-spacing:2px;text-transform:uppercase;font-weight:700;margin-bottom:10px}
.qhdl{font-size:11px;margin-top:8px}
.b-sig{padding:16px 22px;display:flex;align-items:center;gap:12px}
.av{width:40px;height:40px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:900;color:#fff;flex-shrink:0}
.sname{font-size:12px;font-weight:700;margin-bottom:2px}
.srole{font-size:9px;margin-bottom:3px}
.scon{font-size:10px}
.b-footer{padding:10px 22px;text-align:center}
.b-footer p{font-size:7px;letter-spacing:1px;opacity:.2}
.b-divider{padding:8px 22px}
.b-divider hr{border:none;height:1px;background:rgba(255,255,255,.08)}
.b-spacer{height:32px}
</style></head><body><div class="ew"><div id="email-canvas" style="background: rgb(13, 13, 13);"><div class="eblock b-header" data-type="header" id="b1" style="background: rgb(13, 13, 13);"><div class="b-inner"><div class="b-brand" style="color:#B8952A">WARRIOR WEAR</div></div></div><div class="eblock b-hero" data-type="hero" id="b2"><div class="b-inner">
        <div class="img-ph" id="ph-b2" style="height: 240px; background: rgb(26, 26, 26); display: none;">
          <span>Click to upload hero image</span>

        </div>
        <img id="img-b2" src="https://i.ibb.co/rKQQNjk4/muay-thai-set.jpg" alt="muay-thai-set" border="0"></a></div></div><div class="eblock b-kicker" data-type="kicker" id="b3"><div class="b-inner"><div class="kk" style="color:#B8952A">A DIRECT MESSAGE FROM THE FOUNDERS</div></div></div><div class="eblock b-headline" data-type="headline" id="b4"><div class="b-inner">
        <div class="hl" style="font-size:26px;color:#ffffff">Your gym has an identity.</div>
        <div class="hl-em" style="font-size:26px;color:#B8952A">Your gear should too.</div></div></div><div class="eblock b-text" data-type="text" id="b5"><div class="b-inner"><p style="color:#999999"><span style="color: rgb(136, 136, 136); font-size: 11px; background-color: rgb(17, 17, 17);"><span style="font-size: 14px;">Hey @@GYM_NAME@@ — We know most gyms already have a supplier, but what if we offered something better?&nbsp;</span></span><div><span style="color: rgb(136, 136, 136); font-size: 11px; background-color: rgb(17, 17, 17);"><span style="font-size: 14px;"><br></span></span></div><div><span style="color: rgb(136, 136, 136); font-size: 11px; background-color: rgb(17, 17, 17);"><span style="font-size: 14px;">I'm Niels Björnsson, co-founder of WarriorWear a premium fightwear brand built by fighters, for fighters. We´ve created costum gear for UFC fighter Thema Goribmo, fight teams across Europe, and gyms who refuse to settle for generic:</span></span><div><font color="#888888"><span style="font-size: 14px;"><br></span></font></div><div><font color="#888888"><span style="font-size: 14px;">Would it really be a bad idea to see a rashguard designed exclusively for your academy?</span></font></div></div></p></div></div><div class="eblock b-stats" data-type="stats" id="b6"><div class="b-inner">
        <div class="proof">
          <div class="proof-item">
            <div class="pnum" style="color:#B8952A">100%</div>
            <div class="plbl" style="color:#999999">Custom Design</div>
          </div>
          <div class="proof-item">
            <div class="pnum" style="color:#B8952A">UFC</div>
            <div class="plbl" style="color:#999999">Fighter Backed</div>
          </div>
          <div class="proof-item">
            <div class="pnum" style="color:#B8952A">Free</div>
            <div class="plbl" style="color:#999999">Design Process</div>
          </div>
        </div></div></div><div class="eblock b-features" data-type="features" id="b7"><div class="b-inner">
        <div class="b-feat-title" style="color:#B8952A">WHAT WE OFFER YOUR GYM</div>
        <div class="b-feat-row">
          <span class="b-feat-arr" style="color:#B8952A">→</span>
          <span class="b-feat-txt" style="color:#999999"><span style="font-size: 14px;">Fully custom design — your logo, colors, and culture. No templates.</span></span>
        </div>
        <div class="b-feat-row">
          <span class="b-feat-arr" style="color:#B8952A">→</span>
          <span class="b-feat-txt" style="color:#999999"><span style="font-size: 14px;"><span style="font-size: 18px;"><span style="font-size: 16px;"><span style="font-size: 14px;">Premium quality — sublimation print that never fades, anti-slip waist, anti-bacterial fabric.</span></span></span></span></span>
        </div>
        <div class="b-feat-row"><span class="b-feat-arr" style="color:#b8952a">→</span><span class="b-feat-txt" style="color:#999999"><span style="background-color: rgb(26, 26, 26);"><span style="font-size: 16px;"><span style="font-size: 14px;">Free design work — zero cost for the creative process. We handle everything.</span></span></span></span></div><div class="b-feat-row"><span class="b-feat-arr" style="color:#b8952a">→</span><span class="b-feat-txt" style="color:#999999"><span style="background-color: rgb(26, 26, 26);"><span style="font-size: 16px;"><span style="font-size: 14px;">No effort for you — we manage the full process, you just give feedback until it's perfect</span></span></span></span></div></div></div><div class="eblock b-imgrid" data-type="imgrid" id="b8"><div class="b-inner">
        <div class="grid">
          <div class="cell">
            <div class="cph" style="background: rgb(26, 26, 26); display: none;"><span>Click — left image</span></div>
            <img src="https://i.ibb.co/VY89w9rb/thai-short6.jpg" alt="thai-short6" border="0"></a>

          </div>
          <div class="cell">
            <div class="cph" style="background: rgb(34, 34, 34); display: none;"><span>Click — right image</span></div>
            <img src="https://i.ibb.co/kVszYWd8/Viking-short6.jpg" alt="Viking-short6" border="0"></a>

          </div>
        </div></div></div><div class="eblock b-fullimg" data-type="fullimg" id="b9"><div class="b-inner">
        <div class="fph" id="fph-b9" style="height: 180px; background: rgb(26, 26, 26); display: none;">
          <span>Click to upload full-width image</span>

        </div>
        <img id="fimg-b9" src="https://i.ibb.co/4GMY5MT/Eagypt-tshirt.jpg" alt="Eagypt-tshirt" border="0"></a></div></div><div class="eblock b-cta" data-type="cta" id="b10" style="background: rgb(13, 13, 13);"><div class="b-inner">
        <a class="cta-btn" id="ctabtn-b10" href="https://calendly.com/niels-bjornsson/30min" style="background:#B8952A;text-decoration:none;color:#ffffff">Book a Free Discovery Call →</a>
        <span class="cta-sub" style="color:#999999">No commitment. No minimums. Just a real conversation.</span>
        <span class="cta-sub" style="color:#999999;display:block;margin-top:10px">@@NO_CALENDLY_LINE@@</span>
        </div></div><div class="eblock b-qr" data-type="qr" id="b11"><div class="b-inner">
        <div class="qlbl" style="color:#B8952A">FOLLOW US ON INSTAGRAM</div>
        <div id="qr-out" title="https://www.instagram.com/warriorwearr/"><canvas width="110" height="110" style="display: none;"></canvas><img src=""><img src="https://i.ibb.co/3yY2DMtd/QR-code.png" alt="QR code" border="0"></a></div>
        <div class="qhdl" style="color:#B8952A">@warriorwearr</div></div></div><div class="eblock b-sig" data-type="sig" id="b12" style="background: rgb(13, 13, 13);"><div class="b-inner">
        <div class="av" style="background:#B8952A">NB</div>
        <div>
          <div class="sname" style="color:#ffffff">Niels Björnsson</div>
          <div class="srole" style="color:#999999">Co-Founder · WarriorWear · European Muay Thai Champion</div>
          <div class="scon" style="color:#B8952A">@warriorwearr @curly_fighter</div>
        </div></div></div><div class="eblock b-footer" data-type="footer" id="b13" style="background: rgb(13, 13, 13);"><div class="b-inner"><p>WARRIORWEAR · WARRIORWEARFIGHTER.COM · BUILT BY FIGHTERS, FOR FIGHTERS · Reply and let us know if you'd rather not hear from us again.</p></div></div></div></div></body></html>'''


def render_step1(lead: Lead, company_name: str, company_address: str) -> tuple[str, str, str]:
    subject = "Your Gym Deserves Gear That Represents You"
    html = STEP1_HTML.replace("@@GYM_NAME@@", lead.gym_name).replace("@@NO_CALENDLY_LINE@@", NO_CALENDLY_LINE)
    text = (
        f"Hey {lead.gym_name} — we know most gyms already have a supplier, but what if we "
        f"offered something better?\n\n"
        f"I'm Niels Björnsson, co-founder of WarriorWear, a premium fightwear brand built by "
        f"fighters, for fighters. We've created custom gear for UFC fighters and fight teams "
        f"across Europe.\n\n"
        f"Would it really be a bad idea to see a rashguard designed exclusively for your academy?\n\n"
        f"100% custom design, free design process, zero effort on your end.\n\n"
        f"Book a free discovery call: {CTA_URL}\n\n"
        f"{NO_CALENDLY_LINE}\n\n"
        f"Niels Björnsson\nCo-Founder, WarriorWear"
    )
    return subject, html, text


def render_step2(lead: Lead, company_name: str, company_address: str) -> tuple[str, str, str]:
    subject = f"Still worth a look, {lead.gym_name}?"
    inner = (
        '<div class="eblock b-kicker"><div class="b-inner"><div class="kk">JUST CIRCLING BACK</div></div></div>'
        '<div class="eblock b-headline"><div class="b-inner">'
        '<div class="hl">No pressure, promise.</div>'
        '<div class="hl-em">Just don\'t want this to get lost.</div></div></div>'
        '<div class="eblock b-text"><div class="b-inner"><p>'
        f'Quick bump on my note about custom gear for {lead.gym_name} — free design process, '
        "no upfront cost, and it's built by fighters who actually train the sport. "
        "If it's useful, happy to send samples or grab 10 minutes."
        "</p></div></div>"
        + _cta_block("Book a Free Discovery Call →", "No commitment. No minimums.")
    )
    html = _shell(subject, inner, company_name)
    text = (
        f"Quick bump on my note about custom gear for {lead.gym_name} — free design process, "
        f"no upfront cost. Happy to send samples or grab 10 minutes if useful.\n\n"
        f"Book a call: {CTA_URL}\n\n{NO_CALENDLY_LINE}\n\nNiels Björnsson, WarriorWear"
    )
    return subject, html, text


def render_step3(lead: Lead, company_name: str, company_address: str) -> tuple[str, str, str]:
    subject = f"A few gyms like {lead.gym_name} are already doing this"
    inner = (
        '<div class="eblock b-kicker"><div class="b-inner"><div class="kk">WHY GYMS SWITCH TO US</div></div></div>'
        '<div class="eblock b-headline"><div class="b-inner">'
        '<div class="hl">Built by fighters.</div>'
        '<div class="hl-em">Backed by results.</div></div></div>'
        '<div class="eblock b-text"><div class="b-inner"><p>'
        f"Wanted to try one more angle for {lead.gym_name}: this isn't a generic supplier "
        "relationship. We handle the entire design process for free, and gyms typically have "
        "their own branded line live within a few weeks."
        "</p></div></div>"
        '<div class="eblock b-stats"><div class="b-inner"><div class="proof">'
        '<div class="proof-item"><div class="pnum">100%</div><div class="plbl">Custom Design</div></div>'
        '<div class="proof-item"><div class="pnum">UFC</div><div class="plbl">Fighter Backed</div></div>'
        '<div class="proof-item"><div class="pnum">Free</div><div class="plbl">Design Process</div></div>'
        "</div></div></div>"
        + _cta_block("Book a Free Discovery Call →", "No commitment. No minimums.")
    )
    html = _shell(subject, inner, company_name)
    text = (
        f"One more angle for {lead.gym_name}: free design process, gyms usually have their own "
        f"branded line live within a few weeks.\n\nBook a call: {CTA_URL}\n\n{NO_CALENDLY_LINE}\n\n"
        f"Niels Björnsson, WarriorWear"
    )
    return subject, html, text


def render_step4(lead: Lead, company_name: str, company_address: str) -> tuple[str, str, str]:
    subject = f"Should I close the loop, {lead.gym_name}?"
    inner = (
        '<div class="eblock b-kicker"><div class="b-inner"><div class="kk">LAST CALL</div></div></div>'
        '<div class="eblock b-headline"><div class="b-inner">'
        '<div class="hl">Should we close the loop?</div></div></div>'
        '<div class="eblock b-text"><div class="b-inner"><p>'
        f"Last note from me — if branded gear for {lead.gym_name} isn't a priority right now, "
        "totally understood. Reply \"not now\" and I'll leave it there. If timing's ever better, "
        "the offer stands."
        "</p></div></div>"
        + _cta_block("Book a Free Discovery Call →", "No commitment. No minimums.")
    )
    html = _shell(subject, inner, company_name)
    text = (
        f"Last note — if branded gear for {lead.gym_name} isn't a priority right now, no worries. "
        f"Reply 'not now' and I'll leave it there.\n\nBook a call: {CTA_URL}\n\n{NO_CALENDLY_LINE}\n\n"
        f"Niels Björnsson, WarriorWear"
    )
    return subject, html, text


def render_link_fix_email(lead: Lead, company_name: str, company_address: str) -> tuple[str, str, str]:
    """One-off correction blast: our Calendly booking link was broken, now fixed.

    First of a 4-part "relaunch" mini-sequence (link_fix -> followup 2/3/4),
    pushed to Brevo as standalone Templates for a hand-built Automation
    workflow — not wired into the automated step 1-4 sequence.
    """
    subject = f"{lead.gym_name}, you almost missed this — our mistake"
    inner = (
        '<div class="eblock b-hero"><div class="b-inner">'
        '<img src="https://i.ibb.co/rKQQNjk4/muay-thai-set.jpg" alt="WarriorWear fightwear"></div></div>'
        '<div class="eblock b-kicker"><div class="b-inner"><div class="kk">QUICK CORRECTION</div></div></div>'
        '<div class="eblock b-headline"><div class="b-inner">'
        '<div class="hl">Our bad.</div>'
        '<div class="hl-em">The booking link was broken.</div></div></div>'
        '<div class="eblock b-text"><div class="b-inner"><p>'
        f"Quick one — if you tried to book a call with us about custom rashguards for {lead.gym_name} "
        "and the link didn't work, that one's on us. It's fixed now."
        "</p><p>"
        "Still happy to design something built around your gym's colors and identity — zero upfront cost, "
        "we handle the rest. Grab a slot below, or just hit reply and tell us what you're picturing — "
        "either way works."
        "</p></div></div>"
        '<div class="eblock b-imgrid"><div class="b-inner"><div class="grid">'
        '<div class="cell"><img src="https://i.ibb.co/VY89w9rb/thai-short6.jpg" alt="Custom fight shorts"></div>'
        '<div class="cell"><img src="https://i.ibb.co/kVszYWd8/Viking-short6.jpg" alt="Custom fight shorts"></div>'
        '</div></div></div>'
        + _cta_block("Book a Free Discovery Call →", "Link's live again. No commitment.")
    )
    html = _shell(subject, inner, company_name)
    text = (
        f"Quick one — if you tried to book a call about custom rashguards for {lead.gym_name} and the "
        f"link didn't work, that's on us. It's fixed now.\n\n"
        f"Book a call: {CTA_URL}\n\nOr just reply and tell us what you're picturing.\n\n"
        f"{NO_CALENDLY_LINE}\n\n"
        f"Niels Björnsson, WarriorWear"
    )
    return subject, html, text


def render_relaunch_step2(lead: Lead, company_name: str, company_address: str) -> tuple[str, str, str]:
    """2nd of the 4-part relaunch mini-sequence: a short, curiosity-driven nudge."""
    subject = f"{lead.gym_name}, did you catch this the second time?"
    inner = (
        '<div class="eblock b-kicker"><div class="b-inner"><div class="kk">SECOND TRY</div></div></div>'
        '<div class="eblock b-headline"><div class="b-inner">'
        '<div class="hl">Still on the table.</div>'
        '<div class="hl-em">Just checking the link found you this time.</div></div></div>'
        '<div class="eblock b-text"><div class="b-inner"><p>'
        f"Following up in case our last note got buried — the booking link is fixed, and the offer for "
        f"{lead.gym_name} hasn't changed: a custom rashguard line built around your gym, zero upfront cost, "
        "we handle design and production."
        "</p><p>"
        "Takes 10 minutes to see if it's a fit. No pressure if the timing's off — just didn't want this one "
        "to slip through because of a technical hiccup on our end."
        "</p></div></div>"
        + _cta_block("Book a Free Discovery Call →", "Link confirmed working. No commitment.")
    )
    html = _shell(subject, inner, company_name)
    text = (
        f"Following up in case the last note got buried — booking link is fixed, offer for {lead.gym_name} "
        f"stands: custom rashguard line, zero upfront cost.\n\n"
        f"Book a call: {CTA_URL}\n\n{NO_CALENDLY_LINE}\n\nNiels Björnsson, WarriorWear"
    )
    return subject, html, text


def render_relaunch_step3(lead: Lead, company_name: str, company_address: str) -> tuple[str, str, str]:
    """3rd of the 4-part relaunch mini-sequence: value/proof angle, image + stats."""
    subject = f"What {lead.gym_name} would get that most gyms don't"
    inner = (
        '<div class="eblock b-kicker"><div class="b-inner"><div class="kk">WHY THIS IS DIFFERENT</div></div></div>'
        '<div class="eblock b-headline"><div class="b-inner">'
        '<div class="hl">Not another supplier.</div>'
        '<div class="hl-em">A brand built around your gym.</div></div></div>'
        '<div class="eblock b-text"><div class="b-inner"><p>'
        f"Most gear offers {lead.gym_name} gets are templates with a logo slapped on. This isn't that — "
        "we design the line from scratch around your colors, your identity, your fighters."
        "</p></div></div>"
        '<div class="eblock b-fullimg"><div class="b-inner">'
        '<img src="https://i.ibb.co/4GMY5MT/Eagypt-tshirt.jpg" alt="WarriorWear apparel"></div></div>'
        '<div class="eblock b-stats"><div class="b-inner"><div class="proof">'
        '<div class="proof-item"><div class="pnum">100%</div><div class="plbl">Custom Design</div></div>'
        '<div class="proof-item"><div class="pnum">€0</div><div class="plbl">Upfront Cost</div></div>'
        '<div class="proof-item"><div class="pnum">Free</div><div class="plbl">Design Process</div></div>'
        "</div></div></div>"
        + _cta_block("Book a Free Discovery Call →", "No commitment. No minimums.")
    )
    html = _shell(subject, inner, company_name)
    text = (
        f"Most gear offers {lead.gym_name} gets are templated. This is a line designed from scratch around "
        f"your gym — 100% custom, free design process, zero upfront cost.\n\n"
        f"Book a call: {CTA_URL}\n\n{NO_CALENDLY_LINE}\n\nNiels Björnsson, WarriorWear"
    )
    return subject, html, text


def render_relaunch_step4(lead: Lead, company_name: str, company_address: str) -> tuple[str, str, str]:
    """4th of the 4-part relaunch mini-sequence: final, low-key break-up note."""
    subject = f"Last word on this, {lead.gym_name} — then I'll stop"
    inner = (
        '<div class="eblock b-kicker"><div class="b-inner"><div class="kk">LAST CALL</div></div></div>'
        '<div class="eblock b-headline"><div class="b-inner">'
        '<div class="hl">Should we close the loop?</div></div></div>'
        '<div class="eblock b-text"><div class="b-inner"><p>'
        f"Last note from me on this one — if custom gear for {lead.gym_name} isn't a priority right now, "
        "totally understood, and sorry again for the broken link earlier. Reply \"not now\" and I'll leave "
        "it there. If timing's ever better, the offer stands."
        "</p></div></div>"
        + _cta_block("Book a Free Discovery Call →", "No commitment. No minimums.")
    )
    html = _shell(subject, inner, company_name)
    text = (
        f"Last note — if custom gear for {lead.gym_name} isn't a priority right now, no worries. Reply "
        f"'not now' and I'll leave it there.\n\nBook a call: {CTA_URL}\n\n{NO_CALENDLY_LINE}\n\n"
        f"Niels Björnsson, WarriorWear"
    )
    return subject, html, text


RENDERERS = {1: render_step1, 2: render_step2, 3: render_step3, 4: render_step4}

# --- Support for pushing these designs into Brevo as native Templates ---
# so they can be dropped straight into a Brevo Automation workflow's
# "Send Email" step, personalized via Brevo's own contact merge tag instead
# of our Python-side substitution.
GYM_MERGE_TAG = "{{ contact.GYM_NAME | default : 'your gym' }}"

TEMPLATE_NAMES = {
    1: "Combat Gym Outreach - Step 1 Intro",
    2: "Combat Gym Outreach - Step 2 Follow-up (+3 days)",
    3: "Combat Gym Outreach - Step 3 Follow-up (+7 days)",
    4: "Combat Gym Outreach - Step 4 Break-up (+30 days)",
}


def render_for_brevo_template(step: int, company_name: str) -> tuple[str, str]:
    """Same copy/design as render_stepN, but with the gym name as a Brevo merge
    tag rather than a literal string — for saving as a reusable Brevo Template.
    """
    merge_lead = Lead(gym_name=GYM_MERGE_TAG, niche="")
    subject, html, _text = RENDERERS[step](merge_lead, company_name, "")
    return subject, html


# --- "Relaunch" mini-sequence: Calendly-link-fix correction + 3 follow-ups ---
# Standalone 4-part sequence, separate from the main RENDERERS/STEP_WAIT_DAYS
# cadence — pushed to Brevo as Templates for a hand-built Automation workflow.
RELAUNCH_RENDERERS = {
    1: render_link_fix_email,
    2: render_relaunch_step2,
    3: render_relaunch_step3,
    4: render_relaunch_step4,
}

RELAUNCH_TEMPLATE_NAMES = {
    1: "Combat Gym Relaunch - Step 1 Link Fix Correction",
    2: "Combat Gym Relaunch - Step 2 Second Try",
    3: "Combat Gym Relaunch - Step 3 Why This Is Different",
    4: "Combat Gym Relaunch - Step 4 Last Call",
}


def render_relaunch_for_brevo_template(step: int, company_name: str) -> tuple[str, str]:
    """Same copy/design as the RELAUNCH_RENDERERS, but with the gym name as a
    Brevo merge tag rather than a literal string — for saving as a reusable
    Brevo Template.
    """
    merge_lead = Lead(gym_name=GYM_MERGE_TAG, niche="")
    subject, html, _text = RELAUNCH_RENDERERS[step](merge_lead, company_name, "")
    return subject, html
