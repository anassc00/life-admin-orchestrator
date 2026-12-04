from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("life_admin", "0021_add_budget_funding_index"),
    ]

    operations = [
        migrations.AddField(
            model_name="planneditemmodel",
            name="notes",
            field=models.TextField(blank=True, null=True),
        ),
    ]
