import pytest
from unittest import mock
from django.core import mail
from core.models import Account, Family, Membership
from core.auth.serializers import RegistrationSerializer
from core.auth.services.confirmation import confirm_email
from core.auth.services.registration import (
    complete_registration,
    issue_confirmation_token,
    register_account,
)
from core.auth.tokens import hash_token


pytestmark = [pytest.mark.django_db]


# --- service: happy path -----------------------------------------------------


def test_register_account_creates_unverified_account():
    account = register_account("mom@example.com", "s3cret-pass", "Mom")

    assert account.email == "mom@example.com"
    assert account.displayName == "Mom"
    assert account.check_password("s3cret-pass")
    assert account.emailVerifiedAt is None


def test_register_account_creates_family_with_derived_name():
    account = register_account("mom@example.com", "s3cret-pass", "Mom")

    family = Family.objects.get(members__userId=account)
    assert family.familyName == "Mom's Family"


def test_register_account_creates_giver_membership():
    account = register_account("mom@example.com", "s3cret-pass", "Mom")

    membership = Membership.objects.get(userId=account)
    assert membership.role == Membership.Role.GIVER
    assert membership.balance == 0


def test_register_account_family_defaults_names_and_currency():
    account = register_account("mom@example.com", "s3cret-pass", "Mom")

    family = Family.objects.get(members__userId=account)
    assert family.defaultGiverName == "Momma"
    assert family.defaultReceiverName == "Pup"
    assert family.defaultCurrencyName == "Puppy Points"


# --- service: confirmation token --------------------------------------------


def test_issue_confirmation_token_persists_only_hash():
    account = register_account("mom@example.com", "s3cret-pass", "Mom")
    raw, _ = issue_confirmation_token(account)

    stored = account.emailConfirmationTokens.get()
    assert stored.tokenHash == hash_token(raw)
    assert raw != stored.tokenHash
    assert account.emailConfirmationTokens.count() == 1


def test_issue_confirmation_token_supersedes_previous():
    account = register_account("mom@example.com", "s3cret-pass", "Mom")
    issue_confirmation_token(account)
    issue_confirmation_token(account)

    assert account.emailConfirmationTokens.count() == 1


def test_issue_confirmation_token_sends_email_to_user():
    account = register_account("mom@example.com", "s3cret-pass", "Mom")
    issue_confirmation_token(account)

    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["mom@example.com"]
    assert "Confirm your account" in mail.outbox[0].subject


# --- service: input validation ----------------------------------------------


def test_register_account_requires_email():
    with pytest.raises(ValueError, match="email"):
        register_account("", "s3cret-pass", "Mom")


def test_register_account_requires_display_name():
    with pytest.raises(ValueError, match="display name"):
        register_account("mom@example.com", "s3cret-pass", "")


def test_register_account_requires_password():
    with pytest.raises(ValueError, match="password"):
        register_account("mom@example.com", "", "Mom")


def test_register_account_rejects_malformed_email():
    with pytest.raises(ValueError):
        register_account("mom@@example", "s3cret-pass", "Mom")


def test_register_account_rejects_confirmed_duplicate_email():
    account = register_account("mom@example.com", "s3cret-pass", "Mom")
    raw, _ = issue_confirmation_token(account)
    confirm_email(raw)

    with pytest.raises(ValueError, match="already exists"):
        register_account("mom@example.com", "s3cret-pass", "Dup")


def test_register_account_replaces_stale_unconfirmed_duplicate():
    register_account("mom@example.com", "s3cret-pass", "Mom")

    account = register_account("mom@example.com", "newer-pass", "Dup")

    assert Account.objects.filter(email="mom@example.com").count() == 1
    assert account.check_password("newer-pass")
    assert account.emailVerifiedAt is None


def test_register_account_normalizes_email_case():
    account = register_account("Mom@Example.com", "s3cret-pass", "Mom")

    assert account.email == "mom@example.com"


# --- serializer: password validation ----------------------------------------


def test_registration_serializer_rejects_password_resembling_email():
    serializer = RegistrationSerializer(data={
        "email": "mom@example.com",
        "displayName": "Mom",
        "password": "example.com",
    })

    assert serializer.is_valid() is False
    assert "password" in serializer.errors


def test_registration_serializer_accepts_strong_password():
    serializer = RegistrationSerializer(data={
        "email": "mom@example.com",
        "displayName": "Mom",
        "password": "xK9vQ2mZ8pLw",
    })

    assert serializer.is_valid() is True


# --- service: atomic registration -------------------------------------------


def test_complete_registration_creates_account_and_sends_email():
    account = complete_registration("mom@example.com", "s3cret-pass", "Mom")

    assert Account.objects.filter(email="mom@example.com").exists()
    assert account.emailConfirmationTokens.count() == 1
    assert len(mail.outbox) == 1


def test_complete_registration_rolls_back_account_on_email_failure():
    with mock.patch(
        "core.auth.services.registration.send_email_confirmation",
        side_effect=RuntimeError("smtp down"),
    ):
        with pytest.raises(RuntimeError, match="smtp down"):
            complete_registration("mom@example.com", "s3cret-pass", "Mom")

    assert not Account.objects.filter(email="mom@example.com").exists()
    assert Family.objects.count() == 0
    assert Membership.objects.count() == 0
    assert mail.outbox == []
