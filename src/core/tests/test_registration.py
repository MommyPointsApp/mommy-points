import pytest
from django.core import mail
from core.models import Family, Membership
from core.auth.services.registration import register_account, issue_confirmation_token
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


def test_register_account_rejects_duplicate_email():
    register_account("mom@example.com", "s3cret-pass", "Mom")

    with pytest.raises(ValueError, match="already exists"):
        register_account("mom@example.com", "s3cret-pass", "Dup")


def test_register_account_normalizes_email_case():
    account = register_account("Mom@Example.com", "s3cret-pass", "Mom")

    assert account.email == "mom@example.com"
