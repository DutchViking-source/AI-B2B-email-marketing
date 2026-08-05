"""Discovery pipeline: Google Places -> website email lookup -> LeadStore."""
from __future__ import annotations

from .discovery.google_places import NICHE_QUERIES, GooglePlacesLeadFinder
from .enrichment.email_finder import EmailFinder
from .enrichment.validator import validate_email
from .models import Lead
from .storage import LeadStore


def discover_leads(
    finder: GooglePlacesLeadFinder,
    email_finder: EmailFinder,
    store: LeadStore,
    niches: list[str],
    cities: list[str],
    max_per_query: int = 20,
    progress=print,
    max_new: int | None = None,
) -> tuple[dict[str, int], list[str]]:
    """Runs Places search for every (niche, city) pair and stores validated leads.

    Cities are processed one at a time, each fully (every niche) before moving
    to the next, so a city is never left partially searched. If max_new is
    set, no new city is started once that many new leads have been stored.

    Returns (stats, processed_cities) where stats is
    {"found": N, "with_email": N, "new": N} and processed_cities is the subset
    of `cities` that was actually (fully) searched this run.
    """
    stats = {"found": 0, "with_email": 0, "new": 0}
    processed_cities = []
    for city in cities:
        if max_new is not None and stats["new"] >= max_new:
            break
        for niche in niches:
            query = NICHE_QUERIES.get(niche, niche)
            progress(f"Searching '{query}' in {city}...")
            places = finder.search(query, city, max_results=max_per_query)
            for place in places:
                stats["found"] += 1
                details = finder.get_details(place.place_id)
                website = details.get("website", "")
                email, source = email_finder.find(website)
                if email and not validate_email(email):
                    email, source = "", ""
                if email:
                    stats["with_email"] += 1
                lead = Lead(
                    gym_name=details.get("name") or place.name,
                    niche=niche,
                    city=details.get("city") or city,
                    state=details.get("state", ""),
                    country=details.get("country", ""),
                    address=details.get("address", ""),
                    phone=details.get("phone", ""),
                    website=website,
                    email=email,
                    email_source=source,
                    place_id=place.place_id,
                )
                _, created = store.upsert_lead(lead)
                if created:
                    stats["new"] += 1
        processed_cities.append(city)
    return stats, processed_cities
