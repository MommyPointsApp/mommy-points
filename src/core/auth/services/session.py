"""Session lifecycle: issuing and revoking auth tokens on login/logout."""

import secrets
from datetime import timedelta

from django.contrib.auth import authenticate
from django.db import transaction
from django.utils import timezone

from core.auth.tokens import hash_token
from core.models import Account, AuthToken

SESSION_TTL = timedelta(days=30)


def login_user(email: str, password: str) -> tuple[Account, str]:
    """Authenticate an account and return (account, raw_token).

    Fails if credentials are wrong or the email is not yet confirmed. A new
    session token is issued and any previously active token is revoked, so each
    device holds a single valid token.
    """

    account = authenticate(username=email, password=password)
    if account is None:
        raise ValueError("Invalid credentials.")

    if account.deletedAt is not None:
        raise ValueError("Account is no longer active.")

    if account.emailVerifiedAt is None:
        raise ValueError("Email not confirmed.")

    raw = _issue_session_token(account)
    return account, raw


def logout_user(account: Account) -> None:
    """Revoke every active session token for the account."""

    AuthToken.objects.filter(userId=account, revokedAt__isnull=True).update(
        revokedAt=timezone.now()
    )


@transaction.atomic
def _issue_session_token(account: Account) -> str:
    AuthToken.objects.filter(
        userId=account, revokedAt__isnull=True
    ).update(revokedAt=timezone.now())

    raw = secrets.token_urlsafe(32)
    expires_at = timezone.now() + SESSION_TTL
    AuthToken.objects.create(
        tokenHash=hash_token(raw),
        userId=account,
        expiresAt=expires_at,
    )
    return raw
