from combat_leads.enrichment import validator


def test_syntax_valid():
    assert validator.is_valid_syntax("info@example.com")
    assert validator.is_valid_syntax("first.last+tag@sub.example.co")


def test_syntax_invalid():
    assert not validator.is_valid_syntax("not-an-email")
    assert not validator.is_valid_syntax("missing@domain")
    assert not validator.is_valid_syntax("@no-local.com")
    assert not validator.is_valid_syntax("")


def test_validate_email_uses_mx_lookup(monkeypatch):
    monkeypatch.setattr(validator, "domain_has_mx", lambda domain: domain == "good.com")
    assert validator.validate_email("info@good.com")
    assert not validator.validate_email("info@bad.com")
    assert not validator.validate_email("not-an-email")
