import pytest
from django.db import connection
from django.utils import timezone

from core.auth.services.confirmation import confirm_email
from core.auth.services.registration import issue_confirmation_token
from core.auth.services.session import login_user, logout_user
from core.models import Account, AuthToken

pytestmark = [pytest.mark.django_db]


def _verified_account() -> Account:
    account = Account.objects.create_user(
        "mom@example.com", "s3cret-pass", displayName="Mom"
    )
    raw, _ = issue_confirmation_token(account)
    confirm_email(raw)
    return account


# --- happy path -------------------------------------------------------------


def test_login_returns_account_and_token():
    account = _verified_account()

    result_account, raw = login_user(account.email, "s3cret-pass")

    assert result_account == account
    assert raw
    assert AuthToken.objects.filter(userId=account, revokedAt__isnull=True).count() == 1


def test_login_keeps_previous_active_token():
    account = _verified_account()

    _, first = login_user(account.email, "s3cret-pass")
    _, second = login_user(account.email, "s3cret-pass")

    active = AuthToken.objects.filter(userId=account, revokedAt__isnull=True)
    assert active.count() == 2
    assert first != second


# --- login rejections -------------------------------------------------------


def test_login_is_case_insensitive():
    account = _verified_account()

    result_account, raw = login_user("Mom@Example.COM", "s3cret-pass")

    assert result_account == account
    assert raw
    assert AuthToken.objects.filter(userId=account, revokedAt__isnull=True).count() == 1


def test_login_rejects_wrong_password():
    account = _verified_account()

    with pytest.raises(ValueError, match="Invalid credentials"):
        login_user(account.email, "wrong-password")


def test_login_rejects_unverified_account():
    account = Account.objects.create_user(
        "mom@example.com", "s3cret-pass", displayName="Mom"
    )

    with pytest.raises(ValueError, match="Email not confirmed"):
        login_user(account.email, "s3cret-pass")


def test_login_rejects_deleted_account():
    account = _verified_account()
    account.deletedAt = timezone.now()
    account.save(update_fields=["deletedAt"])

    with pytest.raises(ValueError, match="Invalid credentials"):
        login_user(account.email, "s3cret-pass")


# --- logout -----------------------------------------------------------------


def test_logout_revokes_active_token():
    account = _verified_account()

    login_user(account.email, "s3cret-pass")
    logout_user(account)

    assert AuthToken.objects.filter(userId=account, revokedAt__isnull=True).count() == 0


def test_logout_is_safe_with_no_active_token():
    account = _verified_account()

    logout_user(account)

    assert AuthToken.objects.filter(userId=account).count() == 0


def test_logout_revokes_all_active_tokens():
    account = _verified_account()

    login_user(account.email, "s3cret-pass")
    login_user(account.email, "s3cret-pass")
    logout_user(account)

    assert AuthToken.objects.filter(userId=account, revokedAt__isnull=True).count() == 0


# --- concurrency ------------------------------------------------------------


def test_concurrent_logins_do_not_collide(transactional_db):
    import threading

    account = _verified_account()
    account_pk = account.pk

    errors: dict[str, BaseException] = {}
    barrier = threading.Barrier(2)

    def worker(key: str) -> None:
        try:
            barrier.wait()
            login_user(account.email, "s3cret-pass")
        except BaseException as exc:  # noqa: BLE001
            errors[key] = exc
        finally:
            connection.close()

    threads = [threading.Thread(target=worker, args=(k,)) for k in ("a", "b")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert not errors, {k: repr(v) for k, v in errors.items()}
    assert AuthToken.objects.filter(userId=account, revokedAt__isnull=True).count() == 2

    Account.objects.filter(pk=account_pk).delete()
