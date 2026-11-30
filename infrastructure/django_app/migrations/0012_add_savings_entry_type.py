from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0011_add_savings_conversion_snapshot")]

    operations = [
        migrations.AddField(
            model_name="savingsdepositmodel",
            name="entry_type",
            field=models.CharField(default="contribution", max_length=20),
        ),
    ]
