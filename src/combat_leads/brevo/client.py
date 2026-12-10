"""Thin wrapper around the Brevo (Sendinblue) v3 REST API."""
from __future__ import annotations

import requests

BASE_URL = "https://api.brevo.com/v3"


class BrevoAPIError(RuntimeError):
    def __init__(self, status_code: int, body: str):
        super().__init__(f"Brevo API error {status_code}: {body}")
        self.status_code = status_code
        self.body = body


class BrevoClient:
    def __init__(self, api_key: str, session: requests.Session | None = None):
        self.session = session or requests.Session()
        self.session.headers.update({
            "api-key": api_key,
            "Accept": "application/json",
            "Content-Type": "application/json",
        })

    def _request(self, method: str, path: str, **kwargs) -> dict:
        resp = self.session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
        if resp.status_code >= 400:
            raise BrevoAPIError(resp.status_code, resp.text)
        if not resp.content:
            return {}
        return resp.json()

    def get_account(self) -> dict:
        return self._request("GET", "/account")

    def list_contact_lists(self) -> list[dict]:
        return self._request("GET", "/contacts/lists?limit=50").get("lists", [])

    def create_list(self, name: str, folder_id: int) -> int:
        result = self._request("POST", "/contacts/lists", json={"name": name, "folderId": folder_id})
        return result["id"]

    def get_or_create_folder(self, name: str) -> int:
        folders = self._request("GET", "/contacts/folders?limit=50").get("folders", [])
        for f in folders:
            if f["name"] == name:
                return f["id"]
        result = self._request("POST", "/contacts/folders", json={"name": name})
        return result["id"]

    def get_or_create_list(self, name: str) -> int:
        for lst in self.list_contact_lists():
            if lst["name"] == name:
                return lst["id"]
        folder_id = self.get_or_create_folder("Combat Gym Outreach")
        return self.create_list(name, folder_id)

    def list_contact_attribute_names(self) -> set[str]:
        return {a["name"] for a in self._request("GET", "/contacts/attributes").get("attributes", [])}

    def ensure_contact_attributes(self, names: list[str], attr_type: str = "text") -> None:
        """Brevo silently drops any contact attribute that hasn't been declared first."""
        existing = self.list_contact_attribute_names()
        for name in names:
            if name in existing:
                continue
            self._request("POST", f"/contacts/attributes/normal/{name}", json={"type": attr_type})

    def upsert_contact(self, email: str, attributes: dict | None = None, list_ids: list[int] | None = None) -> dict:
        payload = {"email": email, "updateEnabled": True}
        if attributes:
            payload["attributes"] = attributes
        if list_ids:
            payload["listIds"] = list_ids
        return self._request("POST", "/contacts", json=payload)

    def get_contact(self, email: str) -> dict | None:
        try:
            return self._request("GET", f"/contacts/{email}")
        except BrevoAPIError as e:
            if e.status_code == 404:
                return None
            raise

    def is_suppressed(self, email: str) -> bool:
        """True if Brevo has this contact blacklisted or as a hard bounce."""
        contact = self.get_contact(email)
        if not contact:
            return False
        if contact.get("emailBlacklisted"):
            return True
        stats = contact.get("statistics", {})
        if isinstance(stats, dict) and stats.get("messagesSent"):
            for entry in stats.get("messagesSent", []):
                if entry.get("event") == "hardBounces":
                    return True
        return False

    def list_templates(self) -> list[dict]:
        """Paginated in small pages — the full htmlContent per template makes a
        single big page slow enough to blow Brevo's own origin timeout once the
        account accumulates templates (confirmed: 20 templates -> 504s at limit=50).
        """
        templates: list[dict] = []
        offset = 0
        page_size = 10
        while True:
            page = self._request("GET", f"/smtp/templates?limit={page_size}&offset={offset}").get("templates", [])
            templates.extend(page)
            if len(page) < page_size:
                break
            offset += page_size
        return templates

    def create_or_update_template(
        self,
        name: str,
        subject: str,
        html_content: str,
        sender_name: str,
        sender_email: str,
        reply_to: str | None = None,
    ) -> int:
        """Create a Brevo email template, or update it in place if one with this
        name already exists. These show up under Brevo's Templates library and
        can be picked directly inside an Automation workflow's "Send Email" step.
        """
        payload = {
            "templateName": name,
            "subject": subject,
            "sender": {"name": sender_name, "email": sender_email},
            "htmlContent": html_content,
            "isActive": True,
        }
        if reply_to:
            payload["replyTo"] = reply_to

        for tpl in self.list_templates():
            if tpl["name"] == name:
                self._request("PUT", f"/smtp/templates/{tpl['id']}", json=payload)
                return tpl["id"]

        result = self._request("POST", "/smtp/templates", json=payload)
        return result["id"]

    def send_transactional_email(
        self,
        to_email: str,
        to_name: str,
        subject: str,
        html_content: str,
        text_content: str,
        sender_name: str,
        sender_email: str,
        reply_to: str | None = None,
        tags: list[str] | None = None,
    ) -> dict:
        payload = {
            "sender": {"name": sender_name, "email": sender_email},
            "to": [{"email": to_email, "name": to_name or to_email}],
            "subject": subject,
            "htmlContent": html_content,
            "textContent": text_content,
        }
        if reply_to:
            payload["replyTo"] = {"email": reply_to}
        if tags:
            payload["tags"] = tags
        return self._request("POST", "/smtp/email", json=payload)

    def create_weekday_sequence_workflow(
        self,
        name: str,
        description: str,
        trigger_list_id: int,
        trigger_list_name: str,
        template_ids: list[int],
        wait_durations: list[str],
        tags_prefix: str,
        sender_name: str,
        sender_email: str,
        timezone: str = "Europe/Vienna",
        window_from: str = "08:00",
        window_to: str = "19:00",
    ) -> dict:
        """Create a native Brevo Automation workflow (POST /automation/workflows):
        trigger on list join, then send each template in order with a time_delay
        wait between them. Every send_email step gets a Mon-Fri send_window so
        nothing actually goes out on a weekend, even if its wait elapses then.

        Always created as a draft ("inactive") — Brevo never activates it via
        this call, so nothing is sent until the workflow is reviewed and
        activated (in the dashboard, or via PUT .../status).

        len(wait_durations) must be len(template_ids) - 1 (one wait between
        each pair of consecutive sends). wait_durations are ISO 8601 (e.g. "P3D").
        """
        if len(wait_durations) != len(template_ids) - 1:
            raise ValueError("wait_durations must have exactly one fewer entry than template_ids")

        weekday_window = {
            "timezone": timezone,
            "days": [
                {"day": day, "from": window_from, "to": window_to}
                for day in ("monday", "tuesday", "wednesday", "thursday", "friday")
            ],
        }

        steps = []
        for i, template_id in enumerate(template_ids, start=1):
            step_id = f"step{i}"
            next_id = f"delay{i}" if i < len(template_ids) else None
            steps.append({
                "id": step_id,
                "type": "send_email",
                "next": next_id,
                "send_email": {
                    "template_id": template_id,
                    "tags": [f"{tags_prefix}{i}"],
                    "send_window": weekday_window,
                },
            })
            if i < len(template_ids):
                steps.append({
                    "id": f"delay{i}",
                    "type": "time_delay",
                    "next": f"step{i + 1}",
                    "time_delay": {"duration": wait_durations[i - 1]},
                })

        body = {
            "name": name,
            "description": description,
            "triggers": [
                {"type": "added_to_lists", "lists": [{"id": trigger_list_id, "name": trigger_list_name}]}
            ],
            "steps": steps,
        }
        return self._request("POST", "/automation/workflows", json=body)
