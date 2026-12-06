"""Small typed client for the Infrai cron and queue endpoints."""
from __future__ import annotations

import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status


@dataclass(frozen=True)
class CronJob:
    job_id: str


class InfraiClient:
    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, body: dict[str, Any], key: str) -> dict[str, Any]:
        payload = __import__("json").dumps(body).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Idempotency-Key": key,
        }
        for attempt in range(4):
            try:
                response = urlopen(Request(self.base_url + path, data=payload, headers=headers, method=method), timeout=30)
                status = response.status
                raw = response.read()
            except HTTPError as exc:
                status = exc.code
                raw = exc.read()
            except URLError as exc:
                raise InfraiError("TRANSPORT_ERROR", str(exc.reason), 0) from exc
            envelope = __import__("json").loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if status == 429 and attempt < 3:
                    time.sleep(2**attempt)
                    continue
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            return envelope.get("data") or {}
        raise InfraiError("RATE_LIMITED", {}, 429)

    def create_reminder(self, cron_expr: str, task: str, request_key: str | None = None) -> CronJob:
        data = self._request("POST", "/v1/cron/create", {"cron_expr": cron_expr, "task": task}, request_key or str(uuid.uuid4()))
        return CronJob(job_id=str(data["job_id"]))

    def publish_update(self, queue: str, payload: dict[str, Any], request_key: str | None = None) -> dict[str, Any]:
        return self._request("POST", "/v1/queue/publish", {"queue": queue, "payload": payload}, request_key or str(uuid.uuid4()))


class _CronNamespace:
    def __init__(self, client: InfraiClient) -> None:
        self._client = client

    def create(self, *, cron_expr: str, task: str, request_key: str | None = None) -> CronJob:
        return self._client.create_reminder(cron_expr, task, request_key)


# Call sites can follow the concise ``infrai.cron.create`` idiom.


class _Infrai:
    def __init__(self, client: InfraiClient) -> None:
        self.cron = _CronNamespace(client)


def infrai(api_key: str | None = None) -> _Infrai:
    return _Infrai(InfraiClient(api_key))
