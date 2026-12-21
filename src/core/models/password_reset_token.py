from django.db import models
from django.db.models import deletion
from django.db.models.functions import Now

from .account import Account


class PasswordResetToken(models.Model):
    """A one-use reset token. Only the SHA-256 hash of the token is stored."""

    tokenHash = models.CharField(primary_key=True, max_length=64)
    userId = models.ForeignKey(
        Account,
        on_delete=deletion.CASCADE,
        db_column="userId",
        related_name="resetTokens",
    )
    expiresAt = models.DateTimeField()
    usedAt = models.DateTimeField(null=True, blank=True)
    createdAt = models.DateTimeField(auto_now_add=True, db_default=Now())

    class Meta:
        verbose_name = "password reset token"
        verbose_name_plural = "password reset tokens"

    def __str__(self) -> str:
        return f"reset token for {self.userId}"
