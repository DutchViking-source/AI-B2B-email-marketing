"""Rotation queue of US metros to search over time, largest population first.

Cities already searched via ad-hoc runs before this rotation existed are
pre-seeded as done in LeadStore (see cli.py cmd_seed_searched_cities), so the
daily job starts from the next untouched city instead of re-scraping them.
"""
from __future__ import annotations

US_METRO_CITIES = [
    "Miami, FL",
    "Los Angeles, CA",
    "New York, NY",
    "Chicago, IL",
    "Houston, TX",
    "Phoenix, AZ",
    "Philadelphia, PA",
    "San Antonio, TX",
    "San Diego, CA",
    "Dallas, TX",
    "San Jose, CA",
    "Austin, TX",
    "Jacksonville, FL",
    "Fort Worth, TX",
    "Columbus, OH",
    "Charlotte, NC",
    "San Francisco, CA",
    "Indianapolis, IN",
    "Seattle, WA",
    "Denver, CO",
    "Washington, DC",
    "Boston, MA",
    "Nashville, TN",
    "Detroit, MI",
    "Oklahoma City, OK",
    "Portland, OR",
    "Las Vegas, NV",
    "Memphis, TN",
    "Louisville, KY",
    "Baltimore, MD",
    "Milwaukee, WI",
    "Albuquerque, NM",
    "Tucson, AZ",
    "Fresno, CA",
    "Sacramento, CA",
    "Kansas City, MO",
    "Atlanta, GA",
    "Long Beach, CA",
    "Colorado Springs, CO",
    "Raleigh, NC",
    "Omaha, NE",
    "Virginia Beach, VA",
    "Oakland, CA",
    "Minneapolis, MN",
    "Tulsa, OK",
    "Tampa, FL",
    "Arlington, TX",
    "New Orleans, LA",
    "Cleveland, OH",
    "Honolulu, HI",
]

# Cities already covered by ad-hoc find-leads runs before the daily rotation existed.
ALREADY_COVERED = ["Miami, FL", "Los Angeles, CA", "New York, NY", "Chicago, IL", "Houston, TX"]
