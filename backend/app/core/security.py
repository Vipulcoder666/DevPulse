import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def _derive_fernet_key(raw_key: str) -> bytes:
    """Return a valid 32-byte url-safe base64 Fernet key from raw_key."""
    candidate = raw_key.strip().encode("utf-8")
    try:
        Fernet(candidate)
        return candidate
    except (ValueError, TypeError):
        digest = hashlib.sha256(candidate).digest()
        return base64.urlsafe_b64encode(digest)


def get_fernet() -> Fernet:
    settings = get_settings()
    return Fernet(_derive_fernet_key(settings.token_encryption_key))


def encrypt_token(plain_token: str) -> str:
    """Encrypt a GitHub OAuth access token for storage at rest."""
    if not plain_token:
        raise ValueError("Cannot encrypt an empty token.")
    return get_fernet().encrypt(plain_token.encode("utf-8")).decode("utf-8")


def decrypt_token(encrypted_token: str) -> str:
    """Decrypt a stored GitHub OAuth access token."""
    if not encrypted_token:
        raise ValueError("Cannot decrypt an empty token.")
    try:
        return get_fernet().decrypt(encrypted_token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Stored token could not be decrypted. Check TOKEN_ENCRYPTION_KEY.") from exc


def generate_oauth_state() -> str:
    """Generate a cryptographically secure random OAuth state value."""
    return secrets.token_urlsafe(32)


def sign_oauth_state(state: str) -> str:
    """Sign an OAuth state token using HMAC-SHA256 for cookie verification."""
    settings = get_settings()
    sig = hmac.new(
        settings.jwt_secret_key.encode("utf-8"),
        state.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{state}.{sig}"


def verify_oauth_state(signed_cookie: Optional[str], returned_state: Optional[str]) -> bool:
    """Constant-time verification of OAuth callback state against signed cookie."""
    if not signed_cookie or not returned_state:
        return False
    parts = signed_cookie.split(".", 1)
    if len(parts) != 2:
        return False
    cookie_state, cookie_sig = parts
    expected_signed = sign_oauth_state(cookie_state)
    expected_sig = expected_signed.split(".", 1)[1]
    return hmac.compare_digest(cookie_sig, expected_sig) and hmac.compare_digest(
        cookie_state, returned_state
    )


def create_session_token(user_id: str, username: str) -> str:
    """Create a signed JWT session token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    exp = now + timedelta(hours=settings.session_expire_hours)
    payload: Dict[str, Any] = {
        "sub": user_id,
        "username": username,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "iss": settings.app_name,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_session_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a signed JWT session token."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            issuer=settings.app_name,
        )
        return payload
    except jwt.PyJWTError:
        return None
