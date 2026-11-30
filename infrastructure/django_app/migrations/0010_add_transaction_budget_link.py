from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0009_add_budget_periods_and_funding")]

    operations = [
        migrations.AddField(
            model_name="transactionmodel",
            name="budget_plan_id",
            field=models.UUIDField(blank=True, db_index=True, null=True),
        ),
    ]
