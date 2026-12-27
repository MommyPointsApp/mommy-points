from django.conf import settings
from django.middleware.csrf import get_token
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from core.auth.serializers import (
    AccountSerializer,
    ConfirmEmailSerializer,
    LoginSerializer,
    PasswordResetCompleteSerializer,
    PasswordResetRequestSerializer,
    RegistrationSerializer,
)


def _cookie_kwargs() -> dict:
    return {
        "secure": settings.AUTH_COOKIE_SECURE,
        "httponly": True,
        "samesite": settings.AUTH_COOKIE_SAMESITE,
    }


def _set_auth_cookie(response, raw_token: str, max_age: int) -> None:
    kwargs = _cookie_kwargs()
    kwargs["value"] = raw_token
    kwargs["max_age"] = max_age
    response.set_cookie(settings.AUTH_COOKIE_NAME, path="/", **kwargs)


def _clear_auth_cookie(response) -> None:
    kwargs = _cookie_kwargs()
    kwargs["max_age"] = 0
    response.set_cookie(settings.AUTH_COOKIE_NAME, "", path="/", **kwargs)


def _set_csrf_cookie(response, request) -> None:
    token = get_token(request)
    response.set_cookie(
        "csrftoken",
        token,
        max_age=settings.AUTH_COOKIE_MAX_AGE,
        path="/",
        secure=settings.AUTH_COOKIE_SECURE,
        httponly=False,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )


class RegisterView(generics.CreateAPIView):
    """Create an unverified account and email a confirmation link."""

    serializer_class = RegistrationSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account = self._register(serializer.validated_data)
        data = AccountSerializer(account).data
        return Response(data, status=status.HTTP_201_CREATED)

    @staticmethod
    def _register(data):
        from core.auth.services.registration import complete_registration

        return complete_registration(
            email=data["email"],
            password=data["password"],
            display_name=data["displayName"],
        )


class LoginView(generics.GenericAPIView):
    """Authenticate and issue a session cookie. Requires a verified email.

    The raw token is delivered in an httpOnly/Secure/SameSite cookie rather
    than the JSON body, so page scripts cannot read it. A CSRF token is also
    issued for the cookie-authenticated requests that follow.
    """

    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from core.auth.services.session import login_user

        try:
            account, raw = login_user(
                serializer.validated_data["email"],
                serializer.validated_data["password"],
            )
        except ValueError:
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        data = AccountSerializer(account).data
        response = Response(data, status=status.HTTP_200_OK)
        _set_auth_cookie(response, raw, settings.AUTH_COOKIE_MAX_AGE)
        _set_csrf_cookie(response, request)
        return response


class ConfirmEmailView(generics.GenericAPIView):
    """Activate an account using a confirmation token."""

    serializer_class = ConfirmEmailSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from core.auth.services.confirmation import confirm_email

        try:
            account = confirm_email(serializer.validated_data["token"])
        except ValueError:
            return Response(
                {"detail": "Invalid or expired confirmation token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        data = AccountSerializer(account).data
        return Response(data, status=status.HTTP_200_OK)


class LogoutView(generics.GenericAPIView):
    """Revoke the caller's session on this device and clear the cookie."""

    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        from core.auth.services.session import logout_current_session

        logout_current_session(request.user, request.auth)
        response = Response({"message": "Logged out."}, status=status.HTTP_200_OK)
        _clear_auth_cookie(response)
        return response


class LogoutAllView(generics.GenericAPIView):
    """Revoke every active session for the caller and clear the cookie."""

    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        from core.auth.services.session import logout_user

        logout_user(request.user)
        response = Response({"message": "Logged out on all devices."}, status=status.HTTP_200_OK)
        _clear_auth_cookie(response)
        return response


class PasswordResetRequestView(generics.GenericAPIView):
    """Email a password-reset link. Always reports success to avoid leaking which
    emails hold accounts."""

    serializer_class = PasswordResetRequestSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from core.auth.services.password_reset import request_password_reset

        request_password_reset(serializer.validated_data["email"])
        return Response(
            {"message": "If that email exists, a reset link has been sent."},
            status=status.HTTP_200_OK,
        )


class PasswordResetCompleteView(generics.GenericAPIView):
    """Set a new password from a reset token. Revokes all existing sessions."""

    serializer_class = PasswordResetCompleteSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from core.auth.services.password_reset import complete_password_reset

        try:
            complete_password_reset(
                serializer.validated_data["token"],
                serializer.validated_data["newPassword"],
            )
        except ValueError:
            return Response(
                {"detail": "Invalid or expired reset token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"message": "Password reset. Please sign in again."},
            status=status.HTTP_200_OK,
        )


class MeView(generics.RetrieveAPIView):
    """Return the authenticated account."""

    serializer_class = AccountSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user
