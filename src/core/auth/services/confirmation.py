"""Activate an account by confirming its email via a token."""

from django.db import transaction
from django.utils import timezone

from core.auth.tokens import hash_token
from core.models import Account, EmailConfirmationToken


@transaction.atomic
def confirm_email(raw_token: str) -> Account:
    """Confirm the email for an account using a raw confirmation token.

    The token must exist and be unused. On success the account's
    ``emailVerifiedAt`` is stamped. Re-confirming an already-verified account is
    idempotent and returns the account without error.
    """

    token = EmailConfirmationToken.objects.select_related("userId").filter(
        tokenHash=hash_token(raw_token)
    ).first()
    if token is None:
        raise ValueError("Invalid confirmation token.")

    if token.usedAt is not None:
        raise ValueError("Confirmation token has already been used.")

    if timezone.now() > token.expiresAt:
        raise ValueError("Confirmation token has expired.")

    account = token.userId
    if account.deletedAt is not None:
        raise ValueError("Account is no longer active.")

    if account.emailVerifiedAt is None:
        account.emailVerifiedAt = timezone.now()
        account.save(update_fields=["emailVerifiedAt"])
    token.usedAt = timezone.now()
    token.save(update_fields=["usedAt"])
    return account
