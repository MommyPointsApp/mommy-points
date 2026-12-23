"""Email delivery for auth flows.

Confirmation and password-reset links point at the single-page frontend, which
reads the token from the URL and calls the matching backend endpoint. The base
URL is configurable so the same code works locally and in production.
"""

from django.conf import settings
from django.core.mail import send_mail


def _frontend_url(path: str, raw_token: str) -> str:
    base = settings.FRONTEND_BASE_URL.rstrip("/")
    return f"{base}{path}?token={raw_token}"


def send_email_confirmation(user, raw_token: str, expires_at) -> None:
    """Send an account-activation email containing a confirmation link."""

    link = _frontend_url("/confirm-email", raw_token)
    send_mail(
        subject="Confirm your account",
        message=(
            f"Welcome {user.displayName}!\n\n"
            f"Confirm your email by visiting the link below before it expires "
            f"at {expires_at}:\n\n{link}\n\n"
            "If you did not create this account, you can ignore this email."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def send_password_reset(user, raw_token: str, expires_at) -> None:
    """Send a password-reset email containing a reset link."""

    link = _frontend_url("/reset-password", raw_token)
    send_mail(
        subject="Reset your password",
        message=(
            f"Hi {user.displayName},\n\n"
            f"Reset your password by visiting the link below before it expires "
            f"at {expires_at}:\n\n{link}\n\n"
            "If you did not request this, you can ignore this email."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
