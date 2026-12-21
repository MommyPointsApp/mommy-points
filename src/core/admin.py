from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    Account,
    Family,
    Ledger,
    Membership,
    PasswordResetToken,
    ShopItem,
)


@admin.register(Account)
class AccountAdmin(UserAdmin):
    ordering = ("email",)
    list_display = (
        "email",
        "displayName",
        "isAdmin",
        "is_staff",
        "is_superuser",
        "emailVerifiedAt",
        "deletedAt",
    )
    list_filter = ("isAdmin", "is_staff", "is_superuser")
    search_fields = ("email", "displayName")
    fieldsets = (
        (None, {"fields": ("email", "password", "displayName")}),
        ("Status", {
            "fields": (
                "isAdmin",
                "is_staff",
                "is_active",
                "is_superuser",
                "emailVerifiedAt",
                "deletedAt",
            ),
        }),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "displayName", "password1", "password2"),
        }),
    )
    readonly_fields = ("emailVerifiedAt", "deletedAt", "last_login")


@admin.register(Family)
class FamilyAdmin(admin.ModelAdmin):
    ordering = ("familyName",)
    list_display = (
        "familyName",
        "defaultGiverName",
        "defaultReceiverName",
        "defaultCurrencyName",
        "createdAt",
    )
    search_fields = ("familyName",)


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    ordering = ("-createdAt",)
    list_display = ("userId", "familyId", "role", "balance", "createdAt")
    list_filter = ("role",)
    search_fields = ("userId__email", "familyId__familyName")
    readonly_fields = ("balance",)


@admin.register(ShopItem)
class ShopItemAdmin(admin.ModelAdmin):
    ordering = ("familyId", "name")
    list_display = ("id", "familyId", "name", "cost", "archivedAt", "createdAt")
    list_filter = ("archivedAt", "familyId")
    search_fields = ("name", "familyId__familyName")
    readonly_fields = ("archivedAt",)


@admin.register(Ledger)
class LedgerAdmin(admin.ModelAdmin):
    ordering = ("-createdAt",)
    list_display = (
        "id",
        "type",
        "value",
        "userId",
        "actorId",
        "familyId",
        "shopItemId",
        "createdAt",
    )
    list_filter = ("type", "createdAt")
    search_fields = ("reason", "userId__email", "actorId__email", "familyId__familyName")
    date_hierarchy = "createdAt"
    readonly_fields = (
        "id",
        "familyId",
        "userId",
        "actorId",
        "type",
        "value",
        "reason",
        "shopItemId",
        "itemNameAtPurchase",
        "reversesId",
        "idempotencyKey",
        "createdAt",
        "updatedAt",
    )


@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    ordering = ("-createdAt",)
    list_display = ("tokenHash", "userId", "expiresAt", "usedAt", "createdAt")
    search_fields = ("userId__email", "tokenHash")
    date_hierarchy = "createdAt"
    readonly_fields = ("tokenHash", "userId", "expiresAt", "usedAt", "createdAt")
