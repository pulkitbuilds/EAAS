import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any

import jwt
from cryptography.fernet import Fernet

from app.core.config import settings

fernet = Fernet(settings.ENCRYPTION_KEY.encode())


class Role(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    DEVELOPER = "developer"
    VIEWER = "viewer"


ROLE_PERMISSIONS: dict[Role, set[str]] = {
    Role.OWNER: {"*"},
    Role.ADMIN: {"project:*", "dataset:*", "evaluator:*", "evaluation:*", "gate:*", "webhook:*"},
    Role.DEVELOPER: {"project:read", "dataset:*", "evaluator:*", "evaluation:*", "gate:read"},
    Role.VIEWER: {"project:read", "dataset:read", "evaluator:read", "evaluation:read", "gate:read"},
}


def has_permission(role: Role, required_perm: str) -> bool:
    perms = ROLE_PERMISSIONS.get(role, set())
    if "*" in perms or required_perm in perms:
        return True
    domain = required_perm.split(":")[0]
    return f"{domain}:*" in perms


def generate_api_key() -> tuple[str, str, str]:
    """Returns (raw_key, key_prefix, sha256_hash)."""
    raw = f"ef_live_{secrets.token_urlsafe(32)}"
    prefix = raw[:12]
    key_hash = hashlib.sha256(raw.encode()).hexdigest()
    return raw, prefix, key_hash


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()


def encrypt_secret(plaintext: str) -> str:
    return fernet.encrypt(plaintext.encode()).decode()


def decrypt_secret(ciphertext: str) -> str:
    return fernet.decrypt(ciphertext.encode()).decode()


def create_access_token(subject: str, org_id: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: dict[str, Any] = {
        "sub": subject,
        "org_id": org_id,
        "role": role,
        "exp": expire,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])


def sign_webhook_payload(secret: str, payload_bytes: bytes) -> str:
    return hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
