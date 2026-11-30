from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0012_add_savings_entry_type")]

    operations = [
        migrations.AddField(
            model_name="transactionmodel",
            name="savings_entry_id",
            field=models.UUIDField(blank=True, db_index=True, null=True),
        ),
    ]
