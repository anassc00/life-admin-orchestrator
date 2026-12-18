from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0028_consolidate_budget_payment_items")]

    operations = [
        migrations.AddField(
            model_name="notificationmodel",
            name="data",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
