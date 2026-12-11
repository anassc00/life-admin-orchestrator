from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0023_add_planned_item_savings_goal")]

    operations = [
        migrations.AddField(
            model_name="transactionmodel",
            name="planned_item_id",
            field=models.UUIDField(blank=True, db_index=True, null=True),
        ),
    ]
