"""BL3 — Add market_rates table for reference exchange rates (BCV, Binance)."""

import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("life_admin", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="MarketRateModel",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)),
                ("source", models.CharField(max_length=20)),
                ("currency_pair", models.CharField(max_length=20)),
                ("rate", models.DecimalField(max_digits=20, decimal_places=6)),
                ("fetched_at", models.DateTimeField(db_index=True)),
            ],
            options={
                "db_table": "market_rates",
            },
        ),
        migrations.AddIndex(
            model_name="marketratemodel",
            index=models.Index(
                fields=["source", "currency_pair", "fetched_at"],
                name="market_rates_source_pair_idx",
            ),
        ),
    ]
