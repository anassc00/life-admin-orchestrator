import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("life_admin", "0014_add_category_parent")]

    operations = [
        migrations.CreateModel(
            name="PushTokenModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                ("token", models.CharField(max_length=512, unique=True)),
                ("platform", models.CharField(default="unknown", max_length=20)),
                ("is_active", models.BooleanField(db_index=True, default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "db_table": "push_tokens",
                "indexes": [
                    models.Index(
                        fields=["user_id", "is_active"], name="push_tokens_user_active_idx"
                    )
                ],
            },
        ),
    ]
