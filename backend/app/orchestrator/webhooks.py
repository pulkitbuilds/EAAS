import json
from typing import Any

import httpx

from app.core.security import decrypt_secret, sign_webhook_payload


def deliver_webhook(url: str, secret_encrypted: str, payload: dict[str, Any], timeout: float = 10.0) -> bool:
    """Delivers an HMAC-SHA256 signed webhook payload to a subscriber URL."""
    body_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    sig = sign_webhook_payload(decrypt_secret(secret_encrypted), body_bytes)
    try:
        resp = httpx.post(
            url,
            content=body_bytes,
            headers={
                "Content-Type": "application/json",
                "X-EvalForge-Signature": f"sha256={sig}",
            },
            timeout=timeout,
        )
        return 200 <= resp.status_code < 300
    except httpx.HTTPError:
        return False
