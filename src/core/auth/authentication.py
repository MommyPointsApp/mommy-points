from django.utils import timezone
from rest_framework import authentication, exceptions

from core.models import AuthToken


class AuthTokenAuthentication(authentication.BaseAuthentication):
    """Authenticate a request from a `Authorization: Bearer <raw>` header.

    The raw token is hashed and looked up by its SHA-256 digest. Expired or
    revoked tokens, and tokens whose account is soft-deleted, are rejected.
    """

    keyword = "Bearer"

    def authenticate(self, request):
        raw = self._extract_raw_token(request)
        if raw is None:
            return None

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

        return (user, token)

    @classmethod
    def _extract_raw_token(cls, request):
        header = authentication.get_authorization_header(request)
        if not header:
            return None
        parts = header.split()
        if len(parts) == 1:
            raise exceptions.AuthenticationFailed(
                "Authorization header must contain a Bearer token."
            )
        if len(parts) > 2:
            raise exceptions.AuthenticationFailed(
                "Authorization header must not contain more than one space."
            )
        prefix, token = parts
        if prefix.decode("latin1") != cls.keyword:
            raise exceptions.AuthenticationFailed(
                "Authorization header prefix must be 'Bearer'."
            )
        return token.decode("latin1")
