from django.db import models
from django.db.models import deletion
from django.db.models.functions import Now

from .account import Account


class EmailConfirmationToken(models.Model):
    """A one-use activation token. Only the SHA-256 hash is stored.

    Used to gate first login: an account cannot log in until its email is
    confirmed via a token of this kind.
    """

    tokenHash = models.CharField(primary_key=True, max_length=64)
    userId = models.ForeignKey(
        Account,
        on_delete=deletion.CASCADE,
        db_column="userId",
        related_name="emailConfirmationTokens",
    )
    expiresAt = models.DateTimeField()
    usedAt = models.DateTimeField(null=True, blank=True)
    createdAt = models.DateTimeField(auto_now_add=True, db_default=Now())

    class Meta:
        verbose_name = "email confirmation token"
        verbose_name_plural = "email confirmation tokens"

    def __str__(self) -> str:
        return f"email confirmation token for {self.userId}"
