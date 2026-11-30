from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0010_add_transaction_budget_link")]

    operations = [
        migrations.AddField(
            model_name="savingsdepositmodel",
            name="amount_usd",
            field=models.DecimalField(blank=True, decimal_places=6, max_digits=14, null=True),
        ),
        migrations.AddField(
            model_name="savingsdepositmodel",
            name="conversion_source",
            field=models.CharField(blank=True, max_length=20, null=True),
        ),
        migrations.AddField(
            model_name="savingsdepositmodel",
            name="conversion_observed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
