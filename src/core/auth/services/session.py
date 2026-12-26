"""Session lifecycle: issuing and revoking auth tokens on login/logout."""

import secrets
from datetime import timedelta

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

    The lookup filters on active accounts only and checks the password
    explicitly, so a soft-deleted account sharing an email can never be
    authenticated and a duplicate row cannot raise ``MultipleObjectsReturned``.
    """

    account = Account.objects.filter(
        email__iexact=Account.objects.normalize_email(email),
        deletedAt__isnull=True,
    ).first()
    if account is None or not account.check_password(password):
        raise ValueError("Invalid credentials.")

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
    Account.objects.select_for_update().get(pk=account.pk)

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
