import requests_mock

from combat_leads.enrichment import email_finder as email_finder_module
from combat_leads.enrichment.email_finder import EmailFinder


def test_finds_mailto_on_homepage():
    with requests_mock.Mocker() as m:
        m.get(
            "https://example-gym.com/",
            text='<html><body><a href="mailto:owner@example-gym.com">Email us</a></body></html>',
        )
        finder = EmailFinder()
        email, source = finder.find("https://example-gym.com")
    assert email == "owner@example-gym.com"
    assert source == "found"


def test_falls_back_to_contact_page():
    with requests_mock.Mocker() as m:
        m.get("https://gym2.com/", text="<html><body>No email here</body></html>")
        m.get(
            "https://gym2.com/contact",
            text='<html><body>Reach us at contact@gym2.com</body></html>',
        )
        finder = EmailFinder()
        email, source = finder.find("https://gym2.com")
    assert email == "contact@gym2.com"
    assert source == "found"


def test_ignores_junk_addresses(monkeypatch):
    monkeypatch.setattr(email_finder_module, "domain_has_mx", lambda domain: False)
    with requests_mock.Mocker() as m:
        m.get(
            "https://gym3.com/",
            text='<html><body><a href="mailto:noreply@sentry.io">x</a></body></html>',
        )
        m.get("https://gym3.com/contact", text="<html><body>nothing</body></html>")
        m.get("https://gym3.com/contact-us", text="<html><body>nothing</body></html>")
        m.get("https://gym3.com/contactus", text="<html><body>nothing</body></html>")
        m.get("https://gym3.com/pages/contact", text="<html><body>nothing</body></html>")
        m.get("https://gym3.com/about", text="<html><body>nothing</body></html>")
        m.get("https://gym3.com/about-us", text="<html><body>nothing</body></html>")
        m.get("https://gym3.com/pages/contact-us", text="<html><body>nothing</body></html>")

        finder = EmailFinder()
        email, source = finder.find("https://gym3.com")
    assert email == ""
    assert source == ""


def test_no_website_returns_empty():
    finder = EmailFinder()
    email, source = finder.find("")
    assert (email, source) == ("", "")


def test_strips_url_encoded_junk_from_mailto():
    with requests_mock.Mocker() as m:
        m.get(
            "https://gym4.com/",
            text='<html><body><a href="mailto:%20redbasement@web.de">Email us</a></body></html>',
        )
        finder = EmailFinder()
        email, source = finder.find("https://gym4.com")
    assert email == "redbasement@web.de"
    assert source == "found"
