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
| `GOOGLE_PLACES_API_KEY` | `find-leads` | Google Cloud Console → enable "Places API" → create an API key. Google gives a recurring free monthly credit that comfortably covers this kind of usage. |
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

# 5. Run this periodically (e.g. daily via cron) to fire follow-ups 2 and 3
#    on schedule (3 days after intro, 7 days after follow-up 2)
python cli.py send-followups

# Anytime: dump everything to a spreadsheet-friendly CSV
python cli.py export-csv --path data/leads_export.csv
```

Valid `--niches` values: `martial_arts`, `bjj`, `grappling`, `mma`, `boxing`, `muay_thai`, `kickboxing`, `k1`.

## 4. Automate follow-ups

`send-followups` is idempotent and safe to re-run — it only sends to leads whose
wait period has actually elapsed. Put it on a daily cron job or scheduled task:

```
0 14 * * * cd /path/to/repo && .venv/bin/python cli.py send-followups >> logs/followups.log 2>&1
```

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
