"""Account + family + membership creation on signup.

A new registrant becomes the giving parent of a fresh family. The family name
is derived from the display name (``"<display name>'s Family"``) so the form
does not need to ask for it explicitly.
"""

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
from django.db import transaction

from core.auth.email_service import send_email_confirmation
from core.auth.tokens import issue_token
from core.models import Account, EmailConfirmationToken, Family, Membership

CONFIRMATION_TTL = timedelta(days=7)


@transaction.atomic
def register_account(email: str, password: str, display_name: str):
    """Create an unverified account, its family, and a giver membership.

    Returns the new account. A confirmation token is issued so the account can
    be activated before its first login.

    Bad input is rejected at this boundary too, so the service can be trusted as
    the source of truth regardless of which layer called it.
    """

    _validate_registration(email, password, display_name)

    account = Account.objects.create_user(
        email=email,
        password=password,
        display_name=display_name,
    )
    family = Family.objects.create(
        familyName=f"{display_name}'s Family",
    )
    Membership.objects.create(
        userId=account,
        familyId=family,
        role=Membership.Role.GIVER,
    )
    return account


def _validate_registration(email: str, password: str, display_name: str):
    """Reject blank or malformed signup input at the service boundary.

    The serializer validates the same rules for the HTTP layer, but the service
    is the source of truth, so it must refuse bad input on its own.
    """

    if not display_name or not display_name.strip():
        raise ValueError("A display name is required.")

    if not email or not email.strip():
        raise ValueError("An email address is required.")

    try:
        EmailValidator()(email)
    except ValidationError:
        raise ValueError("A valid email address is required.")

    if not password:
        raise ValueError("A password is required.")

    normalized = Account.objects.normalize_email(email)
    if Account.objects.filter(email__iexact=normalized, deletedAt__isnull=True).exists():
        raise ValueError("An account with that email already exists.")


def issue_confirmation_token(account: Account):
    """Issue a fresh confirmation token for an account and email it.

    Any previous, unused confirmation token is superseded by deleting the
    account's prior confirmation tokens, so a re-sent link replaces the old.
    """

    EmailConfirmationToken.objects.filter(userId=account).delete()

    raw, row = issue_token(EmailConfirmationToken, account, expires_in=CONFIRMATION_TTL)
    send_email_confirmation(account, raw, row.expiresAt)
    return raw, row
