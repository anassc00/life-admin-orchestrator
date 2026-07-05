"""BL1 — Add notifications table for in-app notification center."""

import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("life_admin", "0002_add_market_rate"),
    ]

    operations = [
        migrations.CreateModel(
            name="NotificationModel",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)),
                ("user_id", models.UUIDField(db_index=True)),
                ("type", models.CharField(max_length=30)),
                ("title", models.CharField(max_length=255)),
                ("body", models.TextField()),
                ("is_read", models.BooleanField(default=False, db_index=True)),
                ("created_at", models.DateTimeField(db_index=True)),
            ],
            options={
                "db_table": "notifications",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="notificationmodel",
            index=models.Index(
                fields=["user_id", "is_read", "created_at"],
                name="notifications_user_read_idx",
            ),
        ),
    ]
