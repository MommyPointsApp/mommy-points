"""Token generation and hashing helpers.

Tokens are cryptographically random raw strings. Only the SHA-256 hex digest of
the raw token is persisted; the raw value is handed to the client exactly once
and never stored in plaintext.
"""

import hashlib
import secrets

from django.conf import settings
from django.utils import timezone


def new_raw_token() -> str:
    """Return a fresh, URL-safe raw token string."""

    return secrets.token_urlsafe(32)


def hash_token(raw_token: str) -> str:
    """Return the SHA-256 hex digest of a raw token."""

    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def issue_token(model, user, *, expires_in) -> tuple[str, object]:
    """Create a hashed token row for ``user`` and return (raw, row).

    The caller is responsible for emailing the raw token. The hashed row is
    returned so callers can inspect or log metadata without the secret.
    """

    raw = new_raw_token()
    expires_at = timezone.now() + expires_in
    row = model.objects.create(
        tokenHash=hash_token(raw),
        userId=user,
        expiresAt=expires_at,
    )
    return raw, row
