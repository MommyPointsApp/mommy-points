import uuid

from django.db import models
from django.db.models import deletion

from .account import Account
from .base import TimestampedModel
from .family import Family
from .shop_item import ShopItem


class Ledger(TimestampedModel):
    """An append-only record of every point movement and purchase."""

    class Type(models.TextChoices):
        AWARD = "award", "Award"
        PURCHASE = "purchase", "Purchase"
        ADJUSTMENT = "adjustment", "Adjustment"
        REVERSAL = "reversal", "Reversal"
        PUNISHMENT = "punishment", "Punishment"

    id = models.BigAutoField(primary_key=True)
    familyId = models.ForeignKey(
        Family,
        on_delete=deletion.CASCADE,
        db_column="familyId",
        related_name="ledgerEntries",
    )
    userId = models.ForeignKey(
        Account,
        on_delete=deletion.CASCADE,
        db_column="userId",
        related_name="ledgerEntries",
    )
    actorId = models.ForeignKey(
        Account,
        on_delete=deletion.CASCADE,
        db_column="actorId",
        related_name="ledgerActions",
    )
    type = models.CharField(max_length=12, choices=Type.choices)
    value = models.BigIntegerField()
    reason = models.CharField(max_length=500, null=True, blank=True)
    shopItemId = models.ForeignKey(
        ShopItem,
        on_delete=deletion.DO_NOTHING,
        db_column="shopItemId",
        null=True,
        blank=True,
        related_name="ledgerEntries",
    )
    itemNameAtPurchase = models.CharField(max_length=100, null=True, blank=True)
    reversesId = models.OneToOneField(
        "self",
        on_delete=deletion.DO_NOTHING,
        db_column="reversesId",
        null=True,
        blank=True,
        related_name="reversal",
    )
    idempotencyKey = models.UUIDField(default=uuid.uuid4)

    class Meta:
        verbose_name = "ledger entry"
        verbose_name_plural = "ledger entries"
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(value=0),
                name="ledger_value_never_zero",
            ),
            models.UniqueConstraint(
                fields=["actorId", "idempotencyKey"],
                name="ledger_actor_idempotency",
            ),
            models.UniqueConstraint(
                fields=["shopItemId", "familyId"],
                name="ledger_shopitem_family_unique",
            ),
            # Composite foreign keys are enforced in raw SQL by a follow-up
            # migration (Django has no composite-FK API):
            #   (userId, familyId)    -> membership(userId, familyId)
            #   (actorId, familyId)   -> membership(userId, familyId)
            #   (shopItemId, familyId) -> shopItem(id, familyId)
            # Each target is made uniquely indexable by the constraints on
            # Membership (membership_user_family_unique) and ShopItem
            # (shop_item_family_unique), plus ledger_shopitem_family_unique above.
        ]
        indexes = [
            models.Index(fields=["familyId", "userId", "createdAt"]),
            models.Index(fields=["familyId", "createdAt"]),
        ]

    def __str__(self) -> str:
        return f"{self.type} {self.value:+d} to {self.userId} by {self.actorId}"
