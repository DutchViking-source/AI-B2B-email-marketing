#!/usr/bin/env python3
"""Command-line entry point for the WarriorWear combat-gym outreach agent.

Examples:
    python cli.py find-leads --niches bjj,mma,boxing --cities "Miami, FL;Austin, TX"
    python cli.py stats
    python cli.py sync-brevo
    python cli.py send-intro --limit 50
    python cli.py send-followups
    python cli.py export-csv --path data/leads_export.csv

    # Run once to mark cities already covered by earlier ad-hoc runs, then put
    # daily-run on a daily cron for automatic ongoing lead discovery:
    python cli.py seed-searched-cities
    python cli.py daily-run
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from combat_leads.brevo.client import BrevoClient  # noqa: E402
from combat_leads.brevo.sequencer import OutreachSequencer  # noqa: E402
from combat_leads.config import load_config  # noqa: E402
from combat_leads.discovery.city_list import ALREADY_COVERED, ROTATION_CITIES  # noqa: E402
from combat_leads.discovery.google_places import NICHE_QUERIES, GooglePlacesLeadFinder  # noqa: E402
from combat_leads.enrichment.email_finder import EmailFinder  # noqa: E402
from combat_leads.pipeline import discover_leads  # noqa: E402
from combat_leads.storage import LeadStore  # noqa: E402


def cmd_find_leads(args: argparse.Namespace) -> None:
    cfg = load_config()
    cfg.require_google_places()
    niches = [n.strip() for n in args.niches.split(",") if n.strip()]
    unknown = [n for n in niches if n not in NICHE_QUERIES]
    if unknown:
        print(f"Unknown niche(s): {unknown}. Valid options: {list(NICHE_QUERIES)}")
        sys.exit(1)
    cities = [c.strip() for c in args.cities.split(";") if c.strip()]

    store = LeadStore(cfg.leads_db_path)
    finder = GooglePlacesLeadFinder(cfg.google_places_api_key)
    email_finder = EmailFinder()
    stats, _ = discover_leads(finder, email_finder, store, niches, cities, args.max_per_query)
    print(f"Places found: {stats['found']} | with email: {stats['with_email']} | new leads saved: {stats['new']}")


def cmd_stats(args: argparse.Namespace) -> None:
    cfg = load_config()
    store = LeadStore(cfg.leads_db_path)
    counts = store.counts_by_status()
    total = sum(counts.values())
    print(f"Total leads: {total}")
    for status, n in sorted(counts.items()):
        print(f"  {status}: {n}")


def _make_sequencer(cfg) -> OutreachSequencer:
    cfg.require_brevo()
    store = LeadStore(cfg.leads_db_path)
    brevo = BrevoClient(cfg.brevo_api_key)
    return OutreachSequencer(
        brevo=brevo,
        store=store,
        sender_name=cfg.sender_name,
        sender_email=cfg.sender_email,
        reply_to=cfg.reply_to_email,
        company_name=cfg.company_name,
        company_address=cfg.company_address,
        list_name=cfg.brevo_list_name,
    )


def cmd_sync_brevo(args: argparse.Namespace) -> None:
    cfg = load_config()
    seq = _make_sequencer(cfg)
    n = seq.sync_new_leads_to_brevo(limit=args.limit)
    print(f"Synced {n} lead(s) to Brevo list '{cfg.brevo_list_name}'.")


def cmd_send_intro(args: argparse.Namespace) -> None:
    cfg = load_config()
    seq = _make_sequencer(cfg)
    n = seq.send_intro_batch(limit=args.limit)
    print(f"Sent intro email to {n} lead(s).")


def cmd_send_followups(args: argparse.Namespace) -> None:
    cfg = load_config()
    seq = _make_sequencer(cfg)
    counts = seq.send_due_followups()
    print(
        f"Sent follow-up step 2 (+3d): {counts[2]} | step 3 (+7d): {counts[3]} | "
        f"step 4 (+30d): {counts[4]}"
    )


def cmd_push_brevo_templates(args: argparse.Namespace) -> None:
    cfg = load_config()
    seq = _make_sequencer(cfg)
    template_ids = seq.push_templates_to_brevo()
    print("Pushed templates to Brevo (Campaigns > Templates):")
    for step, tid in sorted(template_ids.items()):
        print(f"  step {step}: template id {tid}")
    print("Pick these by name inside your Automation workflow's 'Send Email' steps.")


def cmd_push_relaunch_templates(args: argparse.Namespace) -> None:
    cfg = load_config()
    seq = _make_sequencer(cfg)
    template_ids = seq.push_relaunch_templates_to_brevo()
    print("Pushed relaunch (link-fix) templates to Brevo (Campaigns > Templates):")
    for step, tid in sorted(template_ids.items()):
        print(f"  step {step}: template id {tid}")
    print("Pick these by name inside your Automation workflow's 'Send Email' steps.")


def cmd_create_workflow(args: argparse.Namespace) -> None:
    cfg = load_config()
    seq = _make_sequencer(cfg)
    result = seq.create_main_sequence_workflow()
    print(f"Created workflow id {result['id']}, status: {result['status']} (draft, nothing sent yet)")
    print(f"Review/edit it here: {result['definition']['editor_url']}")
    print("Activate it in the Brevo dashboard, or via PUT /automation/workflows/{id}/status, when ready.")


def cmd_seed_searched_cities(args: argparse.Namespace) -> None:
    cfg = load_config()
    store = LeadStore(cfg.leads_db_path)
    for city in ALREADY_COVERED:
        store.mark_city_searched(city)
    print(f"Marked {len(ALREADY_COVERED)} already-covered cities as searched: {ALREADY_COVERED}")


def cmd_daily_run(args: argparse.Namespace) -> None:
    """One command for a daily cron: search the next few unsearched cities,
    then sync anything new straight into Brevo. Safe to run every day —
    each city is only ever searched once thanks to the rotation queue.
    """
    cfg = load_config()
    cfg.require_google_places()
    store = LeadStore(cfg.leads_db_path)

    cities = store.next_unsearched_cities(ROTATION_CITIES, args.cities_per_run)
    if not cities:
        print(
            "City rotation exhausted — every city in ROTATION_CITIES has been "
            "searched. Add more to src/combat_leads/discovery/city_list.py to continue."
        )
        return

    niches = [n.strip() for n in args.niches.split(",") if n.strip()]
    finder = GooglePlacesLeadFinder(cfg.google_places_api_key)
    email_finder = EmailFinder()
    stats, processed_cities = discover_leads(
        finder, email_finder, store, niches, cities, args.max_per_query,
        max_new=args.max_new_per_run,
    )
    for city in processed_cities:
        store.mark_city_searched(city)
    print(
        f"Searched {processed_cities}: found {stats['found']}, with email {stats['with_email']}, "
        f"new {stats['new']}"
    )

    if cfg.brevo_api_key and cfg.sender_email:
        seq = _make_sequencer(cfg)
        synced = seq.sync_new_leads_to_brevo(limit=1000)
        print(f"Synced {synced} new lead(s) to Brevo list '{cfg.brevo_list_name}'.")
    else:
        print("Skipped Brevo sync: BREVO_API_KEY/SENDER_EMAIL not set in .env.")


def cmd_export_csv(args: argparse.Namespace) -> None:
    cfg = load_config()
    store = LeadStore(cfg.leads_db_path)
    n = store.export_csv(args.path, limit=args.limit)
    print(f"Exported {n} lead(s) to {args.path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("find-leads", help="Discover gym leads via Google Places")
    p.add_argument("--niches", required=True, help=f"Comma-separated: {list(NICHE_QUERIES)}")
    p.add_argument("--cities", required=True, help="Semicolon-separated, e.g. 'Miami, FL;Austin, TX'")
    p.add_argument("--max-per-query", type=int, default=20)
    p.set_defaults(func=cmd_find_leads)

    p = sub.add_parser("stats", help="Show lead counts by pipeline status")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("sync-brevo", help="Push new leads into Brevo as contacts")
    p.add_argument("--limit", type=int, default=100)
    p.set_defaults(func=cmd_sync_brevo)

    p = sub.add_parser("send-intro", help="Send the step-1 cold email to synced leads")
    p.add_argument("--limit", type=int, default=50)
    p.set_defaults(func=cmd_send_intro)

    p = sub.add_parser(
        "send-followups",
        help="Send step-2/3/4 follow-ups (+3d/+7d/+30d, weekdays only) that are due",
    )
    p.set_defaults(func=cmd_send_followups)

    p = sub.add_parser(
        "push-brevo-templates",
        help="Publish the 4 step designs as Brevo Templates for use in a native Automation workflow",
    )
    p.set_defaults(func=cmd_push_brevo_templates)

    p = sub.add_parser(
        "push-relaunch-templates",
        help="Publish the 4-part relaunch/link-fix mini-sequence as Brevo Templates",
    )
    p.set_defaults(func=cmd_push_relaunch_templates)

    p = sub.add_parser(
        "create-workflow",
        help="Create the native Brevo Automation workflow for the main 4-step sequence (draft only)",
    )
    p.set_defaults(func=cmd_create_workflow)

    p = sub.add_parser(
        "seed-searched-cities",
        help="One-time: mark cities already covered by past ad-hoc find-leads runs as done",
    )
    p.set_defaults(func=cmd_seed_searched_cities)

    p = sub.add_parser(
        "daily-run",
        help="Search the next unsearched cities in rotation, then sync new leads to Brevo",
    )
    p.add_argument("--cities-per-run", type=int, default=8)
    p.add_argument("--niches", default=",".join(NICHE_QUERIES), help=f"Comma-separated: {list(NICHE_QUERIES)}")
    p.add_argument("--max-per-query", type=int, default=6)
    p.add_argument("--max-new-per-run", type=int, default=50,
                    help="Stop starting new cities once this many new leads have been stored")
    p.set_defaults(func=cmd_daily_run)

    p = sub.add_parser("export-csv", help="Export leads to a CSV file")
    p.add_argument("--path", default="data/leads_export.csv")
    p.add_argument("--limit", type=int, default=None, help="Export only the first N leads (by id)")
    p.set_defaults(func=cmd_export_csv)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
