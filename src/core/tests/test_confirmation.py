from datetime import timedelta

import pytest
from django.utils import timezone

from core.auth.services.confirmation import confirm_email
from core.auth.services.registration import issue_confirmation_token
from core.auth.services.session import login_user
from core.models import Account, EmailConfirmationToken

pytestmark = [pytest.mark.django_db]


def _confirmed(raw: str) -> Account:
    return confirm_email(raw)


# --- happy path -------------------------------------------------------------


def test_confirm_email_stamps_verified_and_marks_token_used():
    account = Account.objects.create_user("mom@example.com", "s3cret-pass", displayName="Mom")
    raw, token = issue_confirmation_token(account)

    result = confirm_email(raw)

    assert result == account
    assert result.emailVerifiedAt is not None
    token.refresh_from_db()
    assert token.usedAt is not None


def test_confirm_email_succeeds_when_already_verified():
    account = Account.objects.create_user("mom@example.com", "s3cret-pass", displayName="Mom")
    account.emailVerifiedAt = timezone.now()
    account.save(update_fields=["emailVerifiedAt"])
    raw, _ = issue_confirmation_token(account)

    result = confirm_email(raw)

    assert result == account


# --- rejections -------------------------------------------------------------


def test_confirm_email_rejects_unknown_token():
    with pytest.raises(ValueError, match="Invalid confirmation token"):
        confirm_email("not-a-real-token")


def test_confirm_email_rejects_used_token():
    account = Account.objects.create_user("mom@example.com", "s3cret-pass", displayName="Mom")
    raw, _ = issue_confirmation_token(account)

    confirm_email(raw)

    with pytest.raises(ValueError, match="already been used"):
        confirm_email(raw)


def test_confirm_email_rejects_expired_token():
    account = Account.objects.create_user("mom@example.com", "s3cret-pass", displayName="Mom")
    raw, token = issue_confirmation_token(account)

    token.expiresAt = timezone.now() - timedelta(days=1)
    token.save(update_fields=["expiresAt"])

    with pytest.raises(ValueError, match="expired"):
        confirm_email(raw)


def test_confirm_email_rejects_deleted_account():
    account = Account.objects.create_user("mom@example.com", "s3cret-pass", displayName="Mom")
    raw, _ = issue_confirmation_token(account)

    account.deletedAt = timezone.now()
    account.save(update_fields=["deletedAt"])

    with pytest.raises(ValueError, match="no longer active"):
        confirm_email(raw)


# --- login gate -------------------------------------------------------------


def test_login_gate_blocks_unverified_account():
    account = Account.objects.create_user("mom@example.com", "s3cret-pass", displayName="Mom")

    with pytest.raises(ValueError, match="Email not confirmed"):
        login_user(account.email, "s3cret-pass")


def test_login_gate_allows_verified_account():
    account = Account.objects.create_user("mom@example.com", "s3cret-pass", displayName="Mom")
    raw, _ = issue_confirmation_token(account)
    confirm_email(raw)

    result_account, token = login_user(account.email, "s3cret-pass")

    assert result_account == account
    assert token
