import pytest
import requests_mock

from combat_leads.brevo.client import BrevoAPIError, BrevoClient


def test_get_account_sends_api_key_header():
    client = BrevoClient("test-key-123")
    with requests_mock.Mocker() as m:
        m.get("https://api.brevo.com/v3/account", json={"email": "x@warriorwear.com"})
        result = client.get_account()
    assert result["email"] == "x@warriorwear.com"
    assert m.last_request.headers["api-key"] == "test-key-123"


def test_get_or_create_list_reuses_existing():
    client = BrevoClient("k")
    with requests_mock.Mocker() as m:
        m.get(
            "https://api.brevo.com/v3/contacts/lists?limit=50",
            json={"lists": [{"id": 7, "name": "Combat Gym Leads"}]},
        )
        list_id = client.get_or_create_list("Combat Gym Leads")
    assert list_id == 7


def test_get_or_create_list_creates_when_missing():
    client = BrevoClient("k")
    with requests_mock.Mocker() as m:
        m.get("https://api.brevo.com/v3/contacts/lists?limit=50", json={"lists": []})
        m.get("https://api.brevo.com/v3/contacts/folders?limit=50", json={"folders": []})
        m.post("https://api.brevo.com/v3/contacts/folders", json={"id": 3})
        m.post("https://api.brevo.com/v3/contacts/lists", json={"id": 9})
        list_id = client.get_or_create_list("New List")
    assert list_id == 9


def test_send_transactional_email_payload():
    client = BrevoClient("k")
    with requests_mock.Mocker() as m:
        m.post("https://api.brevo.com/v3/smtp/email", json={"messageId": "abc"})
        client.send_transactional_email(
            to_email="lead@gym.com",
            to_name="Gym",
            subject="Hi",
            html_content="<p>hi</p>",
            text_content="hi",
            sender_name="WarriorWear",
            sender_email="sales@warriorwear.com",
            reply_to="sales@warriorwear.com",
            tags=["step1"],
        )
        sent = m.last_request.json()
    assert sent["to"] == [{"email": "lead@gym.com", "name": "Gym"}]
    assert sent["sender"]["email"] == "sales@warriorwear.com"
    assert sent["tags"] == ["step1"]


def test_raises_on_error_status():
    client = BrevoClient("bad-key")
    with requests_mock.Mocker() as m:
        m.get("https://api.brevo.com/v3/account", status_code=401, text='{"message":"invalid key"}')
        with pytest.raises(BrevoAPIError):
            client.get_account()


def test_ensure_contact_attributes_creates_only_missing():
    client = BrevoClient("k")
    with requests_mock.Mocker() as m:
        m.get(
            "https://api.brevo.com/v3/contacts/attributes",
            json={"attributes": [{"name": "GYM_NAME"}]},
        )
        create_mock = m.post("https://api.brevo.com/v3/contacts/attributes/normal/NICHE", json={})
        client.ensure_contact_attributes(["GYM_NAME", "NICHE"])
    assert create_mock.called
    assert create_mock.call_count == 1


def test_create_or_update_template_creates_when_missing():
    client = BrevoClient("k")
    with requests_mock.Mocker() as m:
        m.get("https://api.brevo.com/v3/smtp/templates?limit=10&offset=0", json={"templates": []})
        create_mock = m.post("https://api.brevo.com/v3/smtp/templates", json={"id": 42})
        tid = client.create_or_update_template(
            name="Combat Gym Outreach - Step 1 Intro",
            subject="Hi {{contact.GYM_NAME}}",
            html_content="<p>hi</p>",
            sender_name="WarriorWear",
            sender_email="contact@warriorwearfighter.com",
        )
    assert tid == 42
    assert create_mock.called
    sent = create_mock.last_request.json()
    assert sent["templateName"] == "Combat Gym Outreach - Step 1 Intro"


def test_create_or_update_template_updates_existing():
    client = BrevoClient("k")
    with requests_mock.Mocker() as m:
        m.get(
            "https://api.brevo.com/v3/smtp/templates?limit=10&offset=0",
            json={"templates": [{"id": 7, "name": "Combat Gym Outreach - Step 1 Intro"}]},
        )
        put_mock = m.put("https://api.brevo.com/v3/smtp/templates/7", json={})
        tid = client.create_or_update_template(
            name="Combat Gym Outreach - Step 1 Intro",
            subject="Hi again",
            html_content="<p>hi</p>",
            sender_name="WarriorWear",
            sender_email="contact@warriorwearfighter.com",
        )
    assert tid == 7
    assert put_mock.called


def test_list_templates_paginates_in_small_pages():
    client = BrevoClient("k")
    page1 = [{"id": i, "name": f"t{i}"} for i in range(10)]
    page2 = [{"id": 10, "name": "t10"}]
    with requests_mock.Mocker() as m:
        m.get(
            "https://api.brevo.com/v3/smtp/templates?limit=10&offset=0",
            json={"templates": page1},
        )
        m.get(
            "https://api.brevo.com/v3/smtp/templates?limit=10&offset=10",
            json={"templates": page2},
        )
        result = client.list_templates()
    assert len(result) == 11
    assert result[-1]["id"] == 10


def test_get_contact_returns_none_on_404():
    client = BrevoClient("k")
    with requests_mock.Mocker() as m:
        m.get("https://api.brevo.com/v3/contacts/missing@x.com", status_code=404, text="{}")
        assert client.get_contact("missing@x.com") is None
