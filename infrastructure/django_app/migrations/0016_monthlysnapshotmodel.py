"""DB7 — Monthly snapshot model for annual report optimisation.

Adds the monthly_snapshots table. Rows are populated by the
generate_monthly_snapshot Celery beat task (runs on the first day of each month
for the previous month) and via the manual POST /api/finance/snapshots/generate
endpoint.
"""

import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("life_admin", "0015_alter_expensemodel_invoice_related_name"),
    ]

    operations = [
        migrations.CreateModel(
            name="MonthlySnapshotModel",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)),
                ("user_id", models.UUIDField(db_index=True)),
                ("year", models.IntegerField()),
                ("month", models.IntegerField()),
                ("income_usd", models.DecimalField(max_digits=18, decimal_places=6)),
                ("expenses_usd", models.DecimalField(max_digits=18, decimal_places=6)),
                ("savings_usd", models.DecimalField(max_digits=18, decimal_places=6)),
                ("net_worth_usd", models.DecimalField(max_digits=18, decimal_places=6)),
                ("computed_at", models.DateTimeField()),
            ],
            options={"db_table": "monthly_snapshots"},
        ),
        migrations.AlterUniqueTogether(
            name="monthlysnapshotmodel",
            unique_together={("user_id", "year", "month")},
        ),
    ]
