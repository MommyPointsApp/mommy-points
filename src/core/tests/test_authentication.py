import re

import pytest
from django.core import mail
from rest_framework.test import APIClient

from core.auth.services.confirmation import confirm_email
from core.auth.services.registration import issue_confirmation_token
from core.auth.services.session import login_user
from core.models import Account, AuthToken

pytestmark = [pytest.mark.django_db]


def _verified_account() -> Account:
    account = Account.objects.create_user(
        "mom@example.com", "s3cret-pass", displayName="Mom"
    )
    raw, _ = issue_confirmation_token(account)
    confirm_email(raw)
    return account


def _raw_session_token(account: Account) -> str:
    _, raw = login_user(account.email, "s3cret-pass")
    return raw


def _cookie_auth_client(account: Account, *, enforce_csrf: bool = True) -> APIClient:
    """Log in through the HTTP endpoint so the client holds the auth cookie and
    the CSRF cookie. With `enforce_csrf=True` the client (like
    `CsrfViewMiddleware` in production) rejects cookie-authenticated mutations
    that carry no valid CSRF token."""
    client = APIClient(enforce_csrf_checks=enforce_csrf)
    client.post(
        "/api/auth/login",
        {"email": account.email, "password": "s3cret-pass"},
        format="json",
    )
    return client


def test_protected_endpoint_rejects_missing_token_with_401():
    account = _verified_account()

    client = APIClient()
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response["WWW-Authenticate"] == "Bearer"


def test_protected_endpoint_rejects_invalid_token_with_401():
    _verified_account()

    client = APIClient()
    response = client.get("/api/auth/me", HTTP_AUTHORIZATION="Bearer not-a-real-token")

    assert response.status_code == 401
    assert response["WWW-Authenticate"] == "Bearer"


def test_protected_endpoint_accepts_valid_token():
    account = _verified_account()
    raw = _raw_session_token(account)

    client = APIClient()
    response = client.get(
        "/api/auth/me", HTTP_AUTHORIZATION=f"Bearer {raw}"
    )

    assert response.status_code == 200
    assert response.data["email"] == "mom@example.com"


def test_login_does_not_require_csrf():
    """Login is the unauthenticated entry point, so a cross-site forgery
    cannot carry a session cookie yet; CSRF is not enforced here."""
    account = _verified_account()

    client = APIClient(enforce_csrf_checks=True)
    response = client.post(
        "/api/auth/login",
        {"email": account.email, "password": "s3cret-pass"},
        format="json",
    )

    assert response.status_code == 200
    assert "auth_token" in client.cookies
    assert "csrftoken" in client.cookies


def test_cookie_authenticated_request_without_csrf_is_rejected():
    account = _verified_account()
    client = _cookie_auth_client(account, enforce_csrf=True)

    response = client.post("/api/auth/logout", format="json")

    assert response.status_code == 403
    assert response.data["detail"].startswith("CSRF Failed")


def test_cookie_authenticated_request_with_bad_csrf_is_rejected():
    account = _verified_account()
    client = _cookie_auth_client(account, enforce_csrf=True)

    response = client.post(
        "/api/auth/logout", format="json", HTTP_X_CSRFTOKEN="bogus"
    )

    assert response.status_code == 403
    assert response.data["detail"].startswith("CSRF Failed")


def test_cookie_authenticated_request_with_valid_csrf_succeeds():
    account = _verified_account()
    client = _cookie_auth_client(account, enforce_csrf=True)
    csrf = client.cookies["csrftoken"].value

    response = client.post(
        "/api/auth/logout", format="json", HTTP_X_CSRFTOKEN=csrf
    )

    assert response.status_code == 200
    assert response.data["message"] == "Logged out."


def test_bearer_request_does_not_require_csrf():
    """An explicit Bearer header is sent deliberately (e.g. a backend-for-
    frontend), so CSRF is not required even under enforcement."""
    account = _verified_account()
    raw = _raw_session_token(account)

    client = APIClient(
        enforce_csrf_checks=True, HTTP_AUTHORIZATION=f"Bearer {raw}"
    )
    response = client.post("/api/auth/logout", format="json")

    assert response.status_code == 200
    assert response.data["message"] == "Logged out."


# --- logout-all -------------------------------------------------------------


def test_logout_all_revokes_every_active_session():
    account = _verified_account()
    first = _raw_session_token(account)
    second = _raw_session_token(account)
    assert AuthToken.objects.filter(
        userId=account, revokedAt__isnull=True
    ).count() == 2

    client = APIClient(
        enforce_csrf_checks=True, HTTP_AUTHORIZATION=f"Bearer {first}"
    )
    response = client.post("/api/auth/logout-all", format="json")

    assert response.status_code == 200
    assert response.data["message"] == "Logged out on all devices."
    assert AuthToken.objects.filter(
        userId=account, revokedAt__isnull=True
    ).count() == 0


# --- password reset ---------------------------------------------------------


def _reset_token_from_outbox() -> str:
    match = re.search(r"token=([^\s]+)", mail.outbox[-1].body)
    assert match is not None
    return match.group(1)


def test_password_reset_request_and_complete_revokes_sessions():
    account = _verified_account()
    _raw_session_token(account)
    assert AuthToken.objects.filter(
        userId=account, revokedAt__isnull=True
    ).count() == 1

    client = APIClient()
    response = client.post(
        "/api/auth/password-reset", {"email": account.email}, format="json"
    )
    assert response.status_code == 200
    raw_token = _reset_token_from_outbox()

    response = client.post(
        "/api/auth/password-reset-complete",
        {"token": raw_token, "newPassword": "n3w-s3cret-pw"},
        format="json",
    )
    assert response.status_code == 200

    assert AuthToken.objects.filter(
        userId=account, revokedAt__isnull=True
    ).count() == 0
    account.refresh_from_db()
    assert account.check_password("n3w-s3cret-pw")
    assert not account.check_password("s3cret-pass")


def test_password_reset_request_is_enum_safe_for_unknown_email():
    response = APIClient().post(
        "/api/auth/password-reset",
        {"email": "ghost@example.com"},
        format="json",
    )

    assert response.status_code == 200
    assert mail.outbox == []


def test_password_reset_complete_invalid_token_returns_400():
    _verified_account()

    response = APIClient().post(
        "/api/auth/password-reset-complete",
        {"token": "not-a-real-token", "newPassword": "n3w-s3cret-pw"},
        format="json",
    )

    assert response.status_code == 400
