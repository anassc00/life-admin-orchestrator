from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("life_admin", "0007_add_debts"),
    ]

    operations = [
        migrations.AddField(
            model_name="transactionmodel",
            name="amount_usd",
            field=models.DecimalField(
                blank=True, decimal_places=6, max_digits=18, null=True
            ),
        ),
        migrations.AddField(
            model_name="transactionmodel",
            name="conversion_source",
            field=models.CharField(blank=True, max_length=20, null=True),
        ),
        migrations.AddField(
            model_name="transactionmodel",
            name="conversion_observed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
