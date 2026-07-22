"""Finds combat-sports gyms via the Google Places API (Text Search + Details)."""
from __future__ import annotations

import time
from dataclasses import dataclass

import requests

TEXT_SEARCH_URL = "https://maps.googleapis.com/maps/api/place/textsearch/json"
DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"

# Search phrases covering the niches the user asked for.
NICHE_QUERIES = {
    "martial_arts": "martial arts gym",
    "bjj": "Brazilian Jiu-Jitsu gym",
    "grappling": "grappling gym",
    "mma": "MMA gym",
    "boxing": "boxing gym",
    "muay_thai": "Muay Thai gym",
    "kickboxing": "kickboxing gym",
    "k1": "K-1 gym",
}


@dataclass
class PlaceResult:
    place_id: str
    name: str
    address: str = ""


class GooglePlacesLeadFinder:
    def __init__(self, api_key: str, session: requests.Session | None = None):
        self.api_key = api_key
        self.session = session or requests.Session()

    def search(self, query: str, location: str, max_results: int = 20) -> list[PlaceResult]:
        """Text-search e.g. query='boxing gym', location='Miami, FL'."""
        params = {"query": f"{query} in {location}", "key": self.api_key}
        results: list[PlaceResult] = []
        while True:
            resp = self.session.get(TEXT_SEARCH_URL, params=params, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            status = data.get("status")
            if status not in ("OK", "ZERO_RESULTS"):
                raise RuntimeError(f"Google Places error: {status} - {data.get('error_message', '')}")
            for item in data.get("results", []):
                results.append(
                    PlaceResult(
                        place_id=item["place_id"],
                        name=item.get("name", ""),
                        address=item.get("formatted_address", ""),
                    )
                )
                if len(results) >= max_results:
                    return results
            next_token = data.get("next_page_token")
            if not next_token:
                break
            # Google requires a short delay before a page token becomes valid.
            time.sleep(2)
            params = {"pagetoken": next_token, "key": self.api_key}
        return results

    def get_details(self, place_id: str) -> dict:
        params = {
            "place_id": place_id,
            "fields": "name,formatted_address,formatted_phone_number,website,address_component",
            "key": self.api_key,
        }
        resp = self.session.get(DETAILS_URL, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") != "OK":
            raise RuntimeError(f"Google Places details error: {data.get('status')}")
        result = data.get("result", {})
        city, state, country = "", "", ""
        for comp in result.get("address_components", []):
            types = comp.get("types", [])
            if "locality" in types:
                city = comp["long_name"]
            elif "administrative_area_level_1" in types:
                state = comp["short_name"]
            elif "country" in types:
                country = comp["short_name"]
        return {
            "name": result.get("name", ""),
            "address": result.get("formatted_address", ""),
            "phone": result.get("formatted_phone_number", ""),
            "website": result.get("website", ""),
            "city": city,
            "state": state,
            "country": country,
        }
