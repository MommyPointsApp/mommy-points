from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

Account = get_user_model()


class AccountSerializer(serializers.ModelSerializer):
    """Public representation of an account, never leaking the password hash."""

    userId = serializers.CharField(source="pk", read_only=True)
    isAdmin = serializers.BooleanField(read_only=True)

    class Meta:
        model = Account
        fields = ["userId", "displayName", "email", "isAdmin", "emailVerifiedAt"]
        read_only_fields = ["userId", "isAdmin", "emailVerifiedAt"]


class RegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    displayName = serializers.CharField(max_length=50)
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        normalized = Account.objects.normalize_email(value)
        if Account.objects.filter(
            email__iexact=normalized,
            deletedAt__isnull=True,
            emailVerifiedAt__isnull=False,
        ).exists():
            raise serializers.ValidationError("An account with that email already exists.")
        return normalized

    def validate_password(self, value):
        validate_password(
            value,
            user=Account(
                email=self.initial_data.get("email"),
                displayName=self.initial_data.get("displayName"),
            ),
        )
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class ConfirmEmailSerializer(serializers.Serializer):
    token = serializers.CharField()


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetCompleteSerializer(serializers.Serializer):
    token = serializers.CharField()
    newPassword = serializers.CharField(write_only=True)

    def validate_newPassword(self, value):
        validate_password(value)
        return value
