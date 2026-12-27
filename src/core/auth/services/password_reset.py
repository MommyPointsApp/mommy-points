"""Password-reset lifecycle: issue a reset link and apply a new password.

Mirrors the confirmation flow. Only the SHA-256 hash of a reset token is
stored; the raw value is emailed exactly once. Applying a reset revokes every
active session for the account, since the password has changed.
"""

from datetime import timedelta

from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone

from core.auth.email_service import send_password_reset
from core.auth.services.session import logout_user
from core.auth.tokens import hash_token, issue_token
from core.models import Account, PasswordResetToken

RESET_TTL = timedelta(hours=24)


@transaction.atomic
def request_password_reset(email: str) -> tuple[str | None, object | None]:
    """Email a reset link for an existing, active account.

    Returns ``(raw, row)`` when an account matched, or ``(None, None)`` when no
    active account holds the email. The caller always reports success so the
    response never reveals which emails are registered.
    """

    account = Account.objects.filter(
        email__iexact=Account.objects.normalize_email(email),
        deletedAt__isnull=True,
    ).first()
    if account is None:
        return None, None

    account.resetTokens.all().delete()
    raw, row = issue_token(PasswordResetToken, account, expires_in=RESET_TTL)
    send_password_reset(account, raw, row.expiresAt)
    return raw, row


@transaction.atomic
def complete_password_reset(raw_token: str, new_password: str) -> Account:
    """Set a new password from a raw reset token and revoke all sessions.

    The token must exist, be unused, be unexpired, and belong to an active
    account. On success the password is replaced and every active session token
    for the account is revoked.
    """

    token = PasswordResetToken.objects.select_related("userId").filter(
        tokenHash=hash_token(raw_token)
    ).first()
    if token is None:
        raise ValueError("Invalid reset token.")

    if token.usedAt is not None:
        raise ValueError("Reset token has already been used.")

    if timezone.now() > token.expiresAt:
        raise ValueError("Reset token has expired.")

    account = token.userId
    if account.deletedAt is not None:
        raise ValueError("Account is no longer active.")

    validate_password(new_password, user=account)
    account.set_password(new_password)
    account.save(update_fields=["password"])
    token.usedAt = timezone.now()
    token.save(update_fields=["usedAt"])
    logout_user(account)
    return account
