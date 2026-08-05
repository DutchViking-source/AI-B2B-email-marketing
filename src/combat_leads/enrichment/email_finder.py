"""Finds a contact email for a gym from its website: scrape first, guess as fallback."""
from __future__ import annotations

import re
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from .validator import domain_has_mx, is_valid_syntax

CONTACT_PATHS = ["", "/contact", "/contact-us", "/contactus", "/pages/contact",
                  "/about", "/about-us", "/pages/contact-us"]

_JUNK_DOMAINS = (
    "sentry.io", "wixpress.com", "example.com", "godaddy.com",
    "schema.org", "w3.org", "yourdomain.com", "email.com",
)
_JUNK_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; WarriorWear-LeadBot/1.0)"}


def _clean_candidates(raw_emails: set[str]) -> list[str]:
    out = []
    for email in raw_emails:
        email = email.strip().strip(".,;:")
        if not is_valid_syntax(email):
            continue
        low = email.lower()
        if low.endswith(_JUNK_EXTENSIONS):
            continue
        domain = low.rsplit("@", 1)[-1]
        if any(domain == j or domain.endswith("." + j) for j in _JUNK_DOMAINS):
            continue
        out.append(email)
    return out


class EmailFinder:
    def __init__(self, session: requests.Session | None = None, timeout: int = 8):
        self.session = session or requests.Session()
        self.timeout = timeout

    def _fetch(self, url: str) -> str | None:
        try:
            resp = self.session.get(url, headers=_HEADERS, timeout=self.timeout)
            if resp.status_code == 200:
                return resp.text
        except requests.RequestException:
            return None
        return None

    def _extract_from_html(self, html: str) -> set[str]:
        # Decode once up front so neither the mailto scan nor the raw-text
        # fallback below can pick up a stray %20 (or similar) glued onto an
        # address by whatever CMS/template produced the page.
        html = unquote(html)
        soup = BeautifulSoup(html, "html.parser")
        found = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.lower().startswith("mailto:"):
                addr = href[7:].split("?", 1)[0].strip()
                found.add(addr)
        # Fallback: scan the raw text for anything email-shaped too.
        for match in re.findall(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", html):
            found.add(match)
        return found

    def find(self, website: str) -> tuple[str, str]:
        """Returns (email, source) where source is 'found', 'guessed', or '' if nothing usable."""
        if not website:
            return "", ""
        if not website.startswith(("http://", "https://")):
            website = "https://" + website
        parsed = urlparse(website)
        base = f"{parsed.scheme}://{parsed.netloc}"
        domain = parsed.netloc.replace("www.", "")

        scraped: set[str] = set()
        for path in CONTACT_PATHS:
            html = self._fetch(urljoin(base, path))
            if html:
                scraped |= self._extract_from_html(html)
            if scraped:
                # Prefer stopping early once the homepage/contact page yields hits.
                candidates = _clean_candidates(scraped)
                if candidates:
                    on_domain = [e for e in candidates if e.lower().endswith("@" + domain)]
                    return (on_domain[0] if on_domain else candidates[0]), "found"

        if domain and domain_has_mx(domain):
            return f"info@{domain}", "guessed"
        return "", ""
