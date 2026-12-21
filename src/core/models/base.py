from django.db import models
from django.db.models.functions import Now


class TimestampedModel(models.Model):
    """Base class adding created/updated timestamps to a model."""

    createdAt = models.DateTimeField(
        auto_now_add=True,
        db_default=Now(),
    )
    updatedAt = models.DateTimeField(
        auto_now=True,
        db_default=Now(),
    )

    class Meta:
        abstract = True
