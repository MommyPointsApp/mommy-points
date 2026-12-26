from django.conf import settings
from django.utils import timezone
from rest_framework import authentication, exceptions

from core.models import AuthToken


class AuthTokenAuthentication(authentication.BaseAuthentication):
    """Authenticate a request from an auth cookie or a `Authorization: Bearer` header.

    The raw token is hashed and looked up by its SHA-256 digest. Expired or
    revoked tokens, and tokens whose account is soft-deleted, are rejected.

    When the token is delivered via the auth cookie (the browser path), CSRF is
    enforced: cookie credentials are attached automatically by the browser on
    same-site requests, so a cross-site forgery needs a matching CSRF token.
    Explicit Bearer-header requests (e.g. a backend-for-frontend) carry the
    token deliberately and do not require CSRF.
    """

    keyword = "Bearer"

    def authenticate_header(self, request):
        return self.keyword

    def authenticate(self, request):
        raw, from_cookie = self._extract_raw_token(request)
        if raw is None:
            return None

        token = self._validate(raw)

        if from_cookie:
            self.enforce_csrf(request)

        return (token.userId, token)

    @classmethod
    def _extract_raw_token(cls, request):
        raw = request.COOKIES.get(settings.AUTH_COOKIE_NAME)
        if raw:
            return raw, True

        header = authentication.get_authorization_header(request)
        if not header:
            return None, False
        parts = header.split()
        if len(parts) == 1:
            raise exceptions.AuthenticationFailed(
                "Authorization header must contain a Bearer token."
            )
        if len(parts) > 2:
            raise exceptions.AuthenticationFailed(
                "Authorization header must not contain more than one space."
            )
        prefix, raw = parts
        if prefix.decode("latin1") != cls.keyword:
            raise exceptions.AuthenticationFailed(
                "Authorization header prefix must be 'Bearer'."
            )
        return raw.decode("latin1"), False

    def _validate(self, raw):
        from core.auth.tokens import hash_token

        token = AuthToken.objects.select_related("userId").filter(
            tokenHash=hash_token(raw)
        ).first()
        if token is None:
            raise exceptions.AuthenticationFailed("Invalid token.")

        if token.revokedAt is not None:
            raise exceptions.AuthenticationFailed("Token has been revoked.")

        if timezone.now() > token.expiresAt:
            raise exceptions.AuthenticationFailed("Token has expired.")

        user = token.userId
        if user.deletedAt is not None:
            raise exceptions.AuthenticationFailed("Account is no longer active.")

        return token

    def enforce_csrf(self, request):
        """Enforce CSRF validation for cookie-based authentication."""

        def dummy_get_response(request):  # pragma: no cover
            return None

        check = authentication.CSRFCheck(dummy_get_response)
        check.process_request(request)
        reason = check.process_view(request, None, (), {})
        if reason:
            raise exceptions.PermissionDenied("CSRF Failed: %s" % reason)
