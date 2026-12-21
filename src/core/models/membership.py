from django.db import models
from django.db.models import deletion

from .account import Account
from .base import TimestampedModel
from .family import Family


class Membership(TimestampedModel):
    """Links an account to a family with a role and a cached balance."""

    class Role(models.TextChoices):
        GIVER = "giver", "Giver"
        RECEIVER = "receiver", "Receiver"

    userId = models.ForeignKey(
        Account,
        on_delete=deletion.CASCADE,
        db_column="userId",
        related_name="memberships",
    )
    familyId = models.ForeignKey(
        Family,
        on_delete=deletion.CASCADE,
        db_column="familyId",
        related_name="members",
    )
    role = models.CharField(max_length=10, choices=Role.choices)
    displayRole = models.CharField(max_length=50, null=True, blank=True)
    displayCurrency = models.CharField(max_length=50, null=True, blank=True)
    balance = models.BigIntegerField(default=0)

    class Meta:
        verbose_name = "membership"
        verbose_name_plural = "memberships"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(balance__gte=0),
                name="membership_balance_non_negative",
            ),
            models.UniqueConstraint(
                fields=["userId"],
                name="one_family_per_user",
            ),
            models.UniqueConstraint(
                fields=["userId", "familyId"],
                name="membership_user_family_unique",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.userId} in {self.familyId} ({self.role})"
