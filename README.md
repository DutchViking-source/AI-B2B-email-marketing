# AI-B2B-email-marketing

AI-powered B2B cold email system for WarriorWear that finds martial arts gym
leads, collects public contact emails, organizes prospects, and runs
Brevo-powered cold email campaigns with automated follow-ups for MMA, BJJ,
Muay Thai, boxing, kickboxing, K-1, grappling, and combat sports gyms.

## What it does

1. **Discover** — searches Google Places for gyms per niche/city (`find-leads`).
2. **Enrich** — scrapes each gym's website for a contact email, falling back
   to a validated guess (`info@domain.com`) when none is listed.
3. **Store** — dedupes and tracks every lead's pipeline status in a local
   SQLite database (`data/leads.db`).
4. **Sync** — pushes qualified leads into Brevo as contacts on a dedicated list.
5. **Outreach** — sends a 4-step cold email sequence via Brevo's transactional
   API, reusing the design of the live "WarriorWear B2B" Brevo campaign:
   intro → follow-up (+3 days) → follow-up (+7 days) → break-up email
   (+30 days). Weekdays only, and it automatically skips anyone Brevo has
   flagged as unsubscribed/bounced.

See [`docs/SETUP.md`](docs/SETUP.md) for installation, configuration, and the
full command reference.

## Quick start

```bash
pip install -r requirements-dev.txt
cp .env.example .env   # fill in BREVO_API_KEY, SENDER_EMAIL, etc.

python cli.py find-leads --niches bjj,mma,boxing --cities "Miami, FL"
python cli.py sync-brevo
python cli.py send-intro
python cli.py send-followups   # run daily
```

Run `pytest` to execute the test suite (uses mocked HTTP calls — no live
API keys needed).
