from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0013_link_savings_funded_expenses")]

    operations = [
        migrations.AddField(
            model_name="expensecategorymodel",
            name="parent_category_id",
            field=models.UUIDField(blank=True, db_index=True, null=True),
        ),
    ]
