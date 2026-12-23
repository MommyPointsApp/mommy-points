from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated

from core.auth.serializers import (
    AccountSerializer,
    ConfirmEmailSerializer,
    LoginSerializer,
    RegistrationSerializer,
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
        return generics.get_response(data, status=status.HTTP_201_CREATED)

    @staticmethod
    def _register(data):
        from core.auth.services.registration import (
            issue_confirmation_token,
            register_account,
        )

        account = register_account(
            email=data["email"],
            password=data["password"],
            display_name=data["displayName"],
        )
        issue_confirmation_token(account)
        return account


class LoginView(generics.GenericAPIView):
    """Authenticate and return a session token. Requires a verified email."""

    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from core.auth.services.session import login_user

        account, raw = login_user(
            serializer.validated_data["email"],
            serializer.validated_data["password"],
        )
        data = AccountSerializer(account).data
        data["token"] = raw
        return generics.get_response(data, status=status.HTTP_200_OK)


class ConfirmEmailView(generics.GenericAPIView):
    """Activate an account using a confirmation token."""

    serializer_class = ConfirmEmailSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from core.auth.services.confirmation import confirm_email

        account = confirm_email(serializer.validated_data["token"])
        data = AccountSerializer(account).data
        return generics.get_response(data, status=status.HTTP_200_OK)


class LogoutView(generics.GenericAPIView):
    """Revoke the caller's active session token(s)."""

    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        from core.auth.services.session import logout_user

        logout_user(request.user)
        return generics.get_response({"message": "Logged out."}, status=status.HTTP_200_OK)


class MeView(generics.RetrieveAPIView):
    """Return the authenticated account."""

    serializer_class = AccountSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user
