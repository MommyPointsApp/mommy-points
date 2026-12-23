import uuid

from django.db import models

from .base import TimestampedModel


class Family(TimestampedModel):
    """A family is the tenant boundary. Every other record is scoped to one."""

    familyId = models.UUIDField(primary_key=True, default=uuid.uuid4)
    familyName = models.CharField(max_length=100)
    defaultGiverName = models.CharField(max_length=50, default="Momma")
    defaultReceiverName = models.CharField(max_length=50, default="Pup")
    defaultCurrencyName = models.CharField(max_length=50, default="Puppy Points")

    class Meta:
        verbose_name = "family"
        verbose_name_plural = "families"

    def __str__(self) -> str:
        return self.familyName
