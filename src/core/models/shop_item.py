from django.db import models
from django.db.models import deletion

from .base import TimestampedModel
from .family import Family


class ShopItem(TimestampedModel):
    """A redeemable reward owned by a family. Archived, never deleted."""

    id = models.BigAutoField(primary_key=True)
    familyId = models.ForeignKey(
        Family,
        on_delete=deletion.CASCADE,
        db_column="familyId",
        related_name="shopItems",
    )
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=1000, null=True, blank=True)
    cost = models.IntegerField()
    archivedAt = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "shop item"
        verbose_name_plural = "shop items"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cost__gte=1),
                name="shop_item_cost_at_least_one",
            ),
            models.UniqueConstraint(
                fields=["id", "familyId"],
                name="shop_item_family_unique",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.cost})"
