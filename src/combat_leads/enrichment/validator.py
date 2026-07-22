"""Email syntax + domain deliverability (MX record) checks. No external API required."""
from __future__ import annotations

import re

import dns.resolver

_SYNTAX_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

_MX_CACHE: dict[str, bool] = {}


def is_valid_syntax(email: str) -> bool:
    return bool(_SYNTAX_RE.match(email.strip()))


def domain_has_mx(domain: str) -> bool:
    domain = domain.lower()
    if domain in _MX_CACHE:
        return _MX_CACHE[domain]
    try:
        answers = dns.resolver.resolve(domain, "MX", lifetime=5)
        result = len(answers) > 0
    except Exception:
        result = False
    _MX_CACHE[domain] = result
    return result


def validate_email(email: str) -> bool:
    """True only if the address is syntactically valid AND its domain accepts mail.

    Note: an MX record confirms the domain can receive mail, not that this
    specific mailbox exists. For guessed addresses (info@, contact@) this is
    the practical ceiling without a paid SMTP-verification service.
    """
    email = email.strip()
    if not is_valid_syntax(email):
        return False
    domain = email.rsplit("@", 1)[-1]
    return domain_has_mx(domain)
