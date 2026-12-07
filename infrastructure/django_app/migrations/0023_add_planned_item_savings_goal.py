from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("life_admin", "0022_add_planned_item_notes"),
    ]

    operations = [
        migrations.AddField(
            model_name="planneditemmodel",
            name="savings_goal_id",
            field=models.UUIDField(blank=True, db_index=True, null=True),
        ),
    ]
