from django.db import models
from django.db.models import deletion
from django.db.models.functions import Now

from .account import Account


class AuthToken(models.Model):
    """A bearer token that authenticates an API session.

    Only the SHA-256 hash of the raw token is stored; the raw value is shown
    to the client exactly once and never persisted in plaintext.
    """

    tokenHash = models.CharField(primary_key=True, max_length=64)
    userId = models.ForeignKey(
        Account,
        on_delete=deletion.CASCADE,
        db_column="userId",
        related_name="authTokens",
    )
    expiresAt = models.DateTimeField()
    revokedAt = models.DateTimeField(null=True, blank=True)
    createdAt = models.DateTimeField(auto_now_add=True, db_default=Now())

    class Meta:
        verbose_name = "auth token"
        verbose_name_plural = "auth tokens"
        constraints = [
            models.UniqueConstraint(
                fields=["userId"],
                condition=models.Q(revokedAt__isnull=True),
                name="one_active_token_per_user",
            ),
        ]

    def __str__(self) -> str:
        return f"auth token for {self.userId}"
