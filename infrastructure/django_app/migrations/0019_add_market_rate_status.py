from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0018_require_explicit_budget_amount")]

    operations = [
        migrations.AlterField(
            model_name="marketratemodel",
            name="rate",
            field=models.DecimalField(
                blank=True, decimal_places=6, max_digits=20, null=True
            ),
        ),
        migrations.AddField(
            model_name="marketratemodel",
            name="status",
            field=models.CharField(default="success", max_length=20),
        ),
        migrations.AddField(
            model_name="marketratemodel",
            name="error",
            field=models.TextField(blank=True, null=True),
        ),
    ]
