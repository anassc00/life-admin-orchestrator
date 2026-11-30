from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0017_backfill_account_balance_cache")]

    operations = [
        migrations.AlterField(
            model_name="budgetplanmodel",
            name="budget_usd",
            field=models.DecimalField(decimal_places=2, max_digits=14),
        ),
    ]
