"""Seed a clean dev database with one family and two verified users.

Usage:
    manage.py seed_dev

Wipes all application data, then creates a single family ("Test Family")
with two members:
  - a giver  account (momma@test.com / momma1234)
  - a receiver account (pup@test.com / pup1234)

Both accounts are marked email-verified so they can log in immediately.
"""

from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import (
    Account,
    AuthToken,
    EmailConfirmationToken,
    Family,
    Ledger,
    Membership,
    PasswordResetToken,
    ShopItem,
)


class Command(BaseCommand):
    help = "Wipe all data and seed one family with a giver and a receiver."

    # Children before parents so foreign-key constraints are satisfied.
    _WIPES = (
        Membership,
        AuthToken,
        EmailConfirmationToken,
        PasswordResetToken,
        Ledger,
        ShopItem,
        Family,
        Account,
    )

    def handle(self, *args, **options):
        self._wipe()
        family = self._create_family()
        giver = self._create_user(
            family=family,
            email="momma@test.com",
            password="momma1234",
            display_name="Momma",
            role=Membership.Role.GIVER,
            display_role="Momma",
        )
        receiver = self._create_user(
            family=family,
            email="pup@test.com",
            password="pup1234",
            display_name="Pup",
            role=Membership.Role.RECEIVER,
            display_role="Pup",
        )

        self.stdout.write(self.style.SUCCESS(f"Seeded family '{family.familyName}':"))
        self.stdout.write(f"  giver    {giver.email} / momma1234")
        self.stdout.write(f"  receiver {receiver.email} / pup1234")

    def _wipe(self) -> None:
        for model in self._WIPES:
            model.objects.all().delete()
        self.stdout.write("Wiped all application data.")

    def _create_family(self) -> Family:
        family, _ = Family.objects.get_or_create(
            familyName="Test Family",
            defaults={
                "defaultGiverName": "Momma",
                "defaultReceiverName": "Pup",
                "defaultCurrencyName": "Puppy Points",
            },
        )
        return family

    def _create_user(
        self,
        *,
        family: Family,
        email: str,
        password: str,
        display_name: str,
        role: str,
        display_role: str,
    ) -> Account:
        account, created = Account.objects.get_or_create(
            email=email,
            defaults={"displayName": display_name},
        )
        if created and password:
            account.set_password(password)
        account.emailVerifiedAt = timezone.now()
        account.deletedAt = None
        account.save()

        Membership.objects.get_or_create(
            userId=account,
            familyId=family,
            defaults={
                "role": role,
                "displayRole": display_role,
                "displayCurrency": family.defaultCurrencyName,
                "balance": 0,
            },
        )
        return account
