import uuid

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models
from django.db.models import deletion

from .base import TimestampedModel


class AccountManager(BaseUserManager):
    """Manager for the custom user model.

    Accounts have no username; ``email`` is the login field. Passwords are
    hashed with argon2id by Django's default hasher, which stores its own
    random salt inside the hash output.
    """

    use_in_migrations = True

    def _create_account(
        self,
        *,
        email: str,
        password: str | None,
        display_name: str,
        is_admin: bool = False,
        **extra_fields,
    ) -> "Account":
        email = self.normalize_email(email)
        account = self.model(email=email, displayName=display_name, **extra_fields)
        if password:
            account.set_password(password)
        else:
            account.password = self.make_password(None)
        account.isAdmin = is_admin
        account.save()
        return account

    @staticmethod
    def normalize_email(email: str | None) -> str | None:
        if not email:
            return email
        return email.lower()

    @staticmethod
    def _normalize_extra_fields(extra_fields: dict) -> tuple[str, bool, dict]:
        """Pull the camelCase model fields out of caller-supplied kwargs.

        Django's ``createsuperuser`` command and the admin form feed the model's
        camelCase field names (``displayName``, ``isAdmin``); the internal
        ``_create_account`` expects the snake_case canonicals, so bridge the two.
        """
        display_name = extra_fields.get("display_name")
        if display_name is None:
            display_name = extra_fields.pop("displayName", None)
        extra_fields.pop("display_name", None)
        is_admin = extra_fields.get("is_admin", False)
        extra_fields.pop("isAdmin", None)
        return display_name, is_admin, extra_fields

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        display_name, is_admin, extra_fields = self._normalize_extra_fields(extra_fields)
        return self._create_account(
            email=email,
            password=password,
            display_name=display_name,
            is_admin=is_admin,
            **extra_fields,
        )

    def create_superuser(
        self, email: str, password: str | None = None, **extra_fields
    ):
        display_name, is_admin, extra_fields = self._normalize_extra_fields(extra_fields)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if not extra_fields.get("is_staff"):
            raise ValueError("Superuser must have is_staff=True.")
        if not extra_fields.get("is_superuser"):
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_account(
            email=email,
            password=password,
            display_name=display_name,
            is_admin=True,
            **extra_fields,
        )


class Account(AbstractBaseUser, PermissionsMixin, TimestampedModel):
    """A person who logs in. Admins have no membership and sit outside families."""

    userId = models.UUIDField(primary_key=True, default=uuid.uuid4)
    displayName = models.CharField(max_length=50)
    email = models.EmailField(max_length=254)
    isAdmin = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    emailVerifiedAt = models.DateTimeField(null=True, blank=True)
    deletedAt = models.DateTimeField(null=True, blank=True)

    objects = AccountManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["displayName"]

    def save(self, *args, **kwargs):
        # ``is_staff`` is Django's admin-login gate; ``isAdmin`` is the domain
        # flag, so keep the two in sync with isAdmin as the source of truth.
        self.is_staff = self.isAdmin
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "account"
        verbose_name_plural = "accounts"
        constraints = [
            models.UniqueConstraint(
                fields=["email"],
                condition=models.Q(deletedAt__isnull=True),
                name="unique_email_among_active_accounts",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.displayName} <{self.email}>"
