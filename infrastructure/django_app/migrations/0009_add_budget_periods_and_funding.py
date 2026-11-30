import uuid

import django.db.models.deletion
from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0008_add_transaction_conversion_snapshot")]

    operations = [
        migrations.AlterUniqueTogether(
            name="budgetplanmodel",
            unique_together=[],
        ),
        migrations.AddField(
            model_name="budgetplanmodel",
            name="period_type",
            field=models.CharField(default="monthly", max_length=20),
        ),
        migrations.AddField(
            model_name="budgetplanmodel",
            name="biweekly_period",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="budgetplanmodel",
            name="funding_reference_year",
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="budgetplanmodel",
            name="funding_reference_month",
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AddConstraint(
            model_name="budgetplanmodel",
            constraint=models.UniqueConstraint(
                condition=Q(period_type="monthly"),
                fields=("user_id", "year", "month", "period_type"),
                name="budget_monthly_unique",
            ),
        ),
        migrations.AddConstraint(
            model_name="budgetplanmodel",
            constraint=models.UniqueConstraint(
                condition=Q(period_type="biweekly"),
                fields=("user_id", "year", "month", "period_type", "biweekly_period"),
                name="budget_biweekly_unique",
            ),
        ),
        migrations.CreateModel(
            name="BudgetFundingAllocationModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("amount_usd", models.DecimalField(decimal_places=2, max_digits=14)),
                ("source", models.CharField(max_length=20)),
                ("note", models.TextField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "plan",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="funding_allocations",
                        to="life_admin.budgetplanmodel",
                    ),
                ),
            ],
            options={
                "db_table": "budget_funding_allocations",
            },
        ),
    ]
