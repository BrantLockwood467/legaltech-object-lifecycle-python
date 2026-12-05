"""Small typed REST boundary for the two Infrai capabilities used here."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any


BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: object, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status


class InfraiClient:
    # The copyable capability shape is infrai.storage.bucket.set_lifecycle.
    def __init__(self, key: str | None = None, base_url: str = BASE_URL) -> None:
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def _call(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
            },
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read()
                    retry_after = None
            except urllib.error.HTTPError as response:
                status = response.code
                raw = response.read()
                retry_after = response.headers.get("Retry-After")
            except urllib.error.URLError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
                continue

            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            if status == 429 and attempt < 3:
                delay = float(retry_after) if retry_after else float(2**attempt)
                time.sleep(delay)
                continue
            return envelope.get("data") or {}
        raise RuntimeError("request retry limit reached")

    def create_bucket(self, name: str) -> dict[str, Any]:
        return self._call("POST", "/v1/storage/bucket/create", {"name": name})

    def set_lifecycle(self, bucket: str, rules: list[dict[str, Any]], key: str) -> dict[str, Any]:
        return self._call(
            "POST",
            f"/v1/storage/bucket/set_lifecycle/{bucket}",
            {"rules": rules, "idempotency_key": key},
        )

    def schedule_sweep(self, task: str) -> dict[str, Any]:
        return self._call(
            "POST",
            "/v1/cron/create",
            {"cron_expr": "17 * * * *", "task": task},
        )
