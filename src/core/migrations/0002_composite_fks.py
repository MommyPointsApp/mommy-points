from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                'ALTER TABLE "core_ledger" '
                'ADD CONSTRAINT "ledger_user_in_family" '
                'FOREIGN KEY ("userId", "familyId") '
                'REFERENCES "core_membership" ("userId", "familyId")'
            ),
            reverse_sql=(
                'ALTER TABLE "core_ledger" '
                'DROP CONSTRAINT IF EXISTS "ledger_user_in_family"'
            ),
        ),
        migrations.RunSQL(
            sql=(
                'ALTER TABLE "core_ledger" '
                'ADD CONSTRAINT "ledger_actor_in_family" '
                'FOREIGN KEY ("actorId", "familyId") '
                'REFERENCES "core_membership" ("userId", "familyId")'
            ),
            reverse_sql=(
                'ALTER TABLE "core_ledger" '
                'DROP CONSTRAINT IF EXISTS "ledger_actor_in_family"'
            ),
        ),
        migrations.RunSQL(
            sql=(
                'ALTER TABLE "core_ledger" '
                'ADD CONSTRAINT "ledger_shopitem_in_family" '
                'FOREIGN KEY ("shopItemId", "familyId") '
                'REFERENCES "core_shopitem" ("id", "familyId")'
            ),
            reverse_sql=(
                'ALTER TABLE "core_ledger" '
                'DROP CONSTRAINT IF EXISTS "ledger_shopitem_in_family"'
            ),
        ),
    ]
