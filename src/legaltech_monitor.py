"""A small legal matter page monitor built around Infrai web and email calls."""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """A business response rejected by the API."""

    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected ({code})")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class LegalMatter:
    matter_id: str
    client_name: str
    page_url: str
    signed_document_name: str
    deadline: str
    alert_to: str


@dataclass(frozen=True)
class PageSnapshot:
    url: str
    content: str
    digest: str


@dataclass(frozen=True)
class MonitorResult:
    changed: bool
    snapshot: PageSnapshot
    message_id: str | None


class InfraiClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "https://api.infrai.cc",
        opener: Callable[..., Any] = urlopen,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")
        self.opener = opener
        self.sleep = sleep

    def _request(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        request = Request(
            f"{self.base_url}{path}",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        for attempt in range(3):
            try:
                response = self.opener(request, timeout=20)
                status = getattr(response, "status", 200)
                envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
                if status == 429 and attempt < 2:
                    retry_after = error.headers.get("Retry-After")
                    self.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
                raise
            except URLError:
                if attempt < 2:
                    self.sleep(2**attempt)
                    continue
                raise

            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def scrape(self, url: str) -> PageSnapshot:
        envelope = self._request("/v1/web/scrape", {"url": url, "format": "text"})
        data = envelope["data"]
        content = data["content"] if isinstance(data, dict) else str(data)
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        return PageSnapshot(url=url, content=content, digest=digest)

    def send_change_alert(self, matter: LegalMatter, snapshot: PageSnapshot) -> str:
        subject = f"Matter {matter.matter_id}: legal page changed"
        body = (
            f"Client: {matter.client_name}\n"
            f"Signed document: {matter.signed_document_name}\n"
            f"Deadline: {matter.deadline}\n"
            f"Changed page: {snapshot.url}\n"
            f"New digest: {snapshot.digest}\n"
        )
        envelope = self._request(
            "/v1/email/send",
            {"to": matter.alert_to, "subject": subject, "body": body},
        )
        return envelope["data"]["message_id"]


def monitor_page(
    client: InfraiClient, matter: LegalMatter, previous_digest: str | None
) -> MonitorResult:
    snapshot = client.scrape(matter.page_url)
    changed = previous_digest is not None and snapshot.digest != previous_digest
    message_id = client.send_change_alert(matter, snapshot) if changed else None
    return MonitorResult(changed=changed, snapshot=snapshot, message_id=message_id)
