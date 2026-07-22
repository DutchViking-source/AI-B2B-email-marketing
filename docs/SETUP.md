# Setup

## 1. Install

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt   # includes runtime deps + test tools
cp .env.example .env
```

## 2. Fill in `.env`

| Variable | Required for | Notes |
|---|---|---|
| `BREVO_API_KEY` | Brevo commands | Settings → SMTP & API → API Keys in Brevo. |
| `SENDER_NAME` / `SENDER_EMAIL` | sending emails | `SENDER_EMAIL` must already be a **verified sender** in Brevo (Senders, Domains & Dedicated IPs → Senders). |
| `REPLY_TO_EMAIL` | sending emails | Where prospect replies land. Usually same as `SENDER_EMAIL`. |
| `COMPANY_NAME` / `COMPANY_ADDRESS` | compliance footer | CAN-SPAM/GDPR require a physical address in marketing email. |
| `BREVO_LIST_NAME` | Brevo sync | Contact list leads get added to; created automatically if missing. |
| `GOOGLE_PLACES_API_KEY` | `find-leads` | Google Cloud Console → enable "Places API" → create an API key. Text Search + Place Details are billed per call beyond Google's free monthly credit — keep `--max-per-query` modest and check your Cloud Console billing/quota page if you plan to run large multi-city searches. |
| `LEADS_DB_PATH` | everything | SQLite file leads are stored in (default `data/leads.db`). |

## 3. Run the pipeline

```bash
# 1. Discover gyms (repeat with whatever niches/cities you want)
python cli.py find-leads --niches bjj,mma,boxing,muay_thai,kickboxing,k1,grappling,martial_arts \
    --cities "Miami, FL;Austin, TX;Denver, CO"

# 2. See what you've got
python cli.py stats

# 3. Push new leads into Brevo as contacts (creates the list + custom fields on first run)
python cli.py sync-brevo

# 4. Send the cold-email intro to everyone who's synced but not yet emailed
python cli.py send-intro --limit 50

# 5. Run this daily (weekends included, it's a no-op then) to fire the
#    follow-up workflow: step 2 at +3 days, step 3 at +7 days after that,
#    step 4 at +30 days after that — actual sends only ever go out Mon-Fri
python cli.py send-followups

# Anytime: dump everything to a spreadsheet-friendly CSV
python cli.py export-csv --path data/leads_export.csv
```

Valid `--niches` values: `martial_arts`, `bjj`, `grappling`, `mma`, `boxing`, `muay_thai`, `kickboxing`, `k1`.

## 4. The follow-up workflow

Brevo's public API doesn't support creating a true multi-step Automation
workflow with delays (that part of Brevo is dashboard-only) — so
`send-followups` *is* the workflow. It's idempotent and safe to run every
single day, including weekends:

```
0 14 * * * cd /path/to/repo && .venv/bin/python cli.py send-followups >> logs/followups.log 2>&1
```

Cadence: **step 2 fires 3 days after the intro, step 3 fires 7 days after
step 2, step 4 fires 30 days after step 3.** All sends (intro included) only
go out Monday–Friday — if a wait period elapses on a Saturday or Sunday, it
simply goes out the next weekday once the cron runs again.

## 5. Email design

Step 1 reuses the exact HTML from the already-designed **"WarriorWear B2B"**
Brevo campaign (dark background, gold `#B8952A` accent, Niels Björnsson
signature), personalized per gym via a name insert. Steps 2–4 are shorter
follow-ups built from the same CSS/branding so the whole sequence reads as
one consistent series. All of this lives in
`src/combat_leads/brevo/templates.py` — edit the copy there directly. If you
redesign the WarriorWear B2B campaign in Brevo later, re-export its HTML and
swap it into `STEP1_HTML` (keep the `@@GYM_NAME@@` token for personalization).

## Notes & limits

- **Email discovery is free but heuristic**: it scrapes each gym's site for a
  listed contact address, and falls back to guessing `info@domain.com`
  (only kept if the domain actually has an MX record). It cannot confirm a
  guessed mailbox truly exists — expect a higher bounce rate on guessed
  addresses than scraped ones (`email_source` column tracks which is which).
- **Reply detection isn't automated.** Brevo's transactional API doesn't
  give us inbox visibility, so the sequencer stops emailing a lead only when
  Brevo marks it blacklisted/hard-bounced — not when they've replied. Check
  your inbox periodically and consider manually excluding leads who reply.
- **Free Brevo plan caps sends at 300/day.** `send-intro --limit` and the
  follow-up scheduler both respect whatever limit you pass; keep batches
  under your daily cap.
- **Compliance**: templates in `src/combat_leads/brevo/templates.py` include
  your company name/address and an opt-out line. Since this is B2B outreach
  to publicly listed business contacts, no prior opt-in is required under
  CAN-SPAM, but you must honor opt-outs — the sequencer already checks
  Brevo's blacklist status before every send.
