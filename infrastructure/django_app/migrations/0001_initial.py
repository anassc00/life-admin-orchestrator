"""
Historical initial migration for the finance app (later migrations extend it through 0018).

Run on a fresh database:
    python manage.py migrate

Apply to an existing database (schema already in place):
    python manage.py migrate --fake-initial
"""

import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        # ------------------------------------------------------------------ #
        # UserModel — no FK dependencies                                      #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="UserModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("first_name", models.CharField(max_length=150)),
                ("last_name", models.CharField(max_length=150)),
                ("email", models.EmailField(db_index=True, max_length=254, unique=True)),
                ("hashed_password", models.CharField(max_length=255)),
                ("is_admin", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"db_table": "users"},
        ),
        # ------------------------------------------------------------------ #
        # PasswordResetTokenModel — FK → UserModel                           #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="PasswordResetTokenModel",
            fields=[
                (
                    "token",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="reset_tokens",
                        to="life_admin.usermodel",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("used", models.BooleanField(default=False)),
            ],
            options={"db_table": "password_reset_tokens"},
        ),
        # ------------------------------------------------------------------ #
        # AccountModel — no FK dependencies (user_id is a plain UUIDField)   #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="AccountModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                ("name", models.CharField(max_length=255)),
                ("type", models.CharField(max_length=20)),
                ("supported_currencies", models.JSONField(default=list)),
                ("default_currencies", models.JSONField(default=list)),
                ("balance_cache", models.JSONField(default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"db_table": "accounts"},
        ),
        migrations.AlterUniqueTogether(
            name="accountmodel",
            unique_together={("user_id", "name")},
        ),
        # ------------------------------------------------------------------ #
        # ExpenseCategoryModel — no FK dependencies                           #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="ExpenseCategoryModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                ("name", models.CharField(max_length=255)),
                ("is_fixed_expense", models.BooleanField(default=False)),
                (
                    "default_amount_usd",
                    models.DecimalField(decimal_places=2, default=0, max_digits=14),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"db_table": "expense_categories"},
        ),
        migrations.AlterUniqueTogether(
            name="expensecategorymodel",
            unique_together={("user_id", "name")},
        ),
        # ------------------------------------------------------------------ #
        # SavingsGoalModel — no FK dependencies                               #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="SavingsGoalModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                ("motive", models.CharField(max_length=500)),
                ("target_amount_usd", models.DecimalField(decimal_places=2, max_digits=14)),
                (
                    "expected_monthly_contribution",
                    models.DecimalField(decimal_places=2, default=0, max_digits=14),
                ),
                ("is_completed", models.BooleanField(default=False)),
                ("deadline", models.DateField(blank=True, null=True)),
                ("priority", models.IntegerField(default=0)),
                ("category", models.CharField(default="other", max_length=30)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"db_table": "savings_goals"},
        ),
        # ------------------------------------------------------------------ #
        # InvoiceModel — no FK dependencies                                   #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="InvoiceModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                ("vendor", models.CharField(max_length=255)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=14)),
                ("currency", models.CharField(default="MXN", max_length=3)),
                ("due_date", models.DateField()),
                ("is_paid", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"db_table": "invoices"},
        ),
        # ------------------------------------------------------------------ #
        # BudgetPlanModel — no FK dependencies                                #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="BudgetPlanModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                ("year", models.IntegerField()),
                ("month", models.IntegerField()),
                (
                    "budget_usd",
                    models.DecimalField(decimal_places=2, default=500, max_digits=14),
                ),
                (
                    "income_usd",
                    models.DecimalField(blank=True, decimal_places=2, max_digits=14, null=True),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "db_table": "budget_plans",
                "indexes": [
                    models.Index(
                        fields=["user_id", "year", "month"], name="budget_user_period_idx"
                    ),
                ],
            },
        ),
        migrations.AlterUniqueTogether(
            name="budgetplanmodel",
            unique_together={("user_id", "year", "month")},
        ),
        # ------------------------------------------------------------------ #
        # SavingsDistributionPlanModel — no FK dependencies                   #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="SavingsDistributionPlanModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                ("year", models.IntegerField()),
                ("month", models.IntegerField()),
                ("total_planned_usd", models.DecimalField(decimal_places=2, max_digits=14)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"db_table": "savings_distribution_plans"},
        ),
        migrations.AlterUniqueTogether(
            name="savingsdistributionplanmodel",
            unique_together={("user_id", "year", "month")},
        ),
        # ------------------------------------------------------------------ #
        # UserExchangeRateModel — no FK dependencies                          #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="UserExchangeRateModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                ("year", models.IntegerField()),
                ("month", models.IntegerField()),
                ("usd_ves", models.DecimalField(decimal_places=4, max_digits=14)),
                (
                    "usd_mxn",
                    models.DecimalField(blank=True, decimal_places=4, max_digits=14, null=True),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"db_table": "user_exchange_rates"},
        ),
        migrations.AlterUniqueTogether(
            name="userexchangeratemodel",
            unique_together={("user_id", "year", "month")},
        ),
        # ------------------------------------------------------------------ #
        # MonthlySnapshotModel — no FK dependencies                           #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="MonthlySnapshotModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                ("year", models.IntegerField()),
                ("month", models.IntegerField()),
                ("income_usd", models.DecimalField(decimal_places=6, max_digits=18)),
                ("expenses_usd", models.DecimalField(decimal_places=6, max_digits=18)),
                ("savings_usd", models.DecimalField(decimal_places=6, max_digits=18)),
                ("net_worth_usd", models.DecimalField(decimal_places=6, max_digits=18)),
                ("computed_at", models.DateTimeField()),
            ],
            options={"db_table": "monthly_snapshots"},
        ),
        migrations.AlterUniqueTogether(
            name="monthlysnapshotmodel",
            unique_together={("user_id", "year", "month")},
        ),
        # ------------------------------------------------------------------ #
        # TransactionModel — FK → AccountModel + self-referential FK          #
        # Indexes: tx_user_date_idx, tx_account_date_idx, tx_account_user_idx #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="TransactionModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                (
                    "account",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="transactions",
                        to="life_admin.accountmodel",
                    ),
                ),
                ("type", models.CharField(max_length=20)),
                ("amount", models.DecimalField(decimal_places=6, max_digits=18)),
                ("currency", models.CharField(max_length=10)),
                ("exchange_rate", models.DecimalField(decimal_places=6, max_digits=18)),
                ("category", models.CharField(blank=True, max_length=50, null=True)),
                ("is_base_salary", models.BooleanField(default=False)),
                ("category_id", models.UUIDField(blank=True, null=True)),
                ("description", models.CharField(blank=True, max_length=500, null=True)),
                ("date", models.DateField()),
                ("notes", models.TextField(blank=True, null=True)),
                (
                    "related_transaction",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="linked_transaction",
                        to="life_admin.transactionmodel",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "db_table": "transactions",
                "indexes": [
                    models.Index(fields=["user_id", "date"], name="tx_user_date_idx"),
                    models.Index(fields=["account_id", "date"], name="tx_account_date_idx"),
                    models.Index(fields=["account_id", "user_id"], name="tx_account_user_idx"),
                ],
            },
        ),
        # ------------------------------------------------------------------ #
        # SavingsDepositModel — FK → SavingsGoalModel + AccountModel          #
        # Index: deposit_user_date_idx                                        #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="SavingsDepositModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                (
                    "goal",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="deposits",
                        to="life_admin.savingsgoalmodel",
                    ),
                ),
                (
                    "account",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="savings_deposits",
                        to="life_admin.accountmodel",
                    ),
                ),
                ("amount", models.DecimalField(decimal_places=6, max_digits=14)),
                ("currency", models.CharField(max_length=10)),
                ("date", models.DateField()),
                ("notes", models.TextField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "db_table": "savings_deposits",
                "indexes": [
                    models.Index(fields=["user_id", "date"], name="deposit_user_date_idx"),
                ],
            },
        ),
        # ------------------------------------------------------------------ #
        # PlannedItemModel — FK → BudgetPlanModel                            #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="PlannedItemModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "plan",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="planned_items",
                        to="life_admin.budgetplanmodel",
                    ),
                ),
                ("category_id", models.UUIDField(blank=True, null=True)),
                ("planned_amount_usd", models.DecimalField(decimal_places=2, max_digits=14)),
            ],
            options={"db_table": "planned_items"},
        ),
        # ------------------------------------------------------------------ #
        # ExpenseModel — FK → ExpenseCategoryModel + InvoiceModel             #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="ExpenseModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                ("description", models.TextField()),
                ("amount", models.DecimalField(decimal_places=2, max_digits=14)),
                ("currency", models.CharField(default="MXN", max_length=3)),
                ("category", models.CharField(max_length=100)),
                (
                    "expense_category",
                    models.ForeignKey(
                        blank=True,
                        db_column="expense_category_id",
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="expenses",
                        to="life_admin.expensecategorymodel",
                    ),
                ),
                ("date", models.DateField()),
                (
                    "invoice",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="invoice_expenses",
                        to="life_admin.invoicemodel",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"db_table": "expenses"},
        ),
        # ------------------------------------------------------------------ #
        # SavingsDistributionItemModel — FK → Plan + Goal                    #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="SavingsDistributionItemModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "plan",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="items",
                        to="life_admin.savingsdistributionplanmodel",
                    ),
                ),
                (
                    "goal",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="distribution_items",
                        to="life_admin.savingsgoalmodel",
                    ),
                ),
                ("planned_usd", models.DecimalField(decimal_places=2, max_digits=14)),
            ],
            options={"db_table": "savings_distribution_items"},
        ),
        migrations.AlterUniqueTogether(
            name="savingsdistributionitemmodel",
            unique_together={("plan_id", "goal_id")},
        ),
        # ------------------------------------------------------------------ #
        # RecurringTransactionModel — FK → AccountModel                       #
        # ------------------------------------------------------------------ #
        migrations.CreateModel(
            name="RecurringTransactionModel",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.UUIDField(db_index=True)),
                (
                    "account",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="recurring_transactions",
                        to="life_admin.accountmodel",
                    ),
                ),
                ("type", models.CharField(max_length=20)),
                ("amount", models.DecimalField(decimal_places=6, max_digits=18)),
                ("currency", models.CharField(max_length=10)),
                ("description", models.CharField(max_length=500)),
                ("category_id", models.UUIDField(blank=True, null=True)),
                ("frequency", models.CharField(default="monthly", max_length=20)),
                ("day", models.IntegerField(default=1)),
                ("is_active", models.BooleanField(default=True)),
                ("last_generated", models.DateField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"db_table": "recurring_transactions"},
        ),
    ]


# =============================================================================
# FASE 2 & 3 — LIMPIEZA MANUAL DE LA BASE DE DATOS (ejecutar en psql)
#
# REQUISITOS PREVIOS:
#   1. Tomar backup desde la consola de Neon (Branch → "Create branch from main")
#   2. Descomentar DATABASE_URL en .env
#   3. Conectarse: psql "$DATABASE_URL"
#
# FASE 2 — Eliminar todos los usuarios excepto anasantossofiacerp@gmail.com
# y todos sus datos asociados (en orden de dependencia FK):
#
#   BEGIN;
#
#   -- Verificar qué usuarios serán eliminados ANTES de borrar
#   SELECT id, email, created_at FROM users
#   WHERE email <> 'anasantossofiacerp@gmail.com';
#
#   -- Borrar en orden hoja → raíz
#   DELETE FROM password_reset_tokens
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM monthly_snapshots
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM user_exchange_rates
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM planned_items
#     WHERE plan_id IN (
#       SELECT id FROM budget_plans
#       WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com')
#     );
#   DELETE FROM budget_plans
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM savings_distribution_items
#     WHERE plan_id IN (
#       SELECT id FROM savings_distribution_plans
#       WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com')
#     );
#   DELETE FROM savings_distribution_plans
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM savings_deposits
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM savings_goals
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM expenses
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM invoices
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM recurring_transactions
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM transactions
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM expense_categories
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM accounts
#     WHERE user_id IN (SELECT id FROM users WHERE email <> 'anasantossofiacerp@gmail.com');
#   DELETE FROM users WHERE email <> 'anasantossofiacerp@gmail.com';
#
#   -- Verificar resultado: debe devolver exactamente 1 fila
#   SELECT email FROM users;
#
#   COMMIT;  -- o ROLLBACK si algo no cuadra
#
# -----------------------------------------------------------------------------
#
# FASE 3 — Revisar si el usuario objetivo tiene datos de prueba
# (ejecutar después del COMMIT de Fase 2; borrar manualmente lo que confirmes):
#
#   -- Transacciones sospechosas (test / dummy / prueba / fecha futura lejana)
#   SELECT id, type, amount, currency, description, date
#   FROM transactions
#   WHERE user_id = (SELECT id FROM users WHERE email = 'anasantossofiacerp@gmail.com')
#     AND (
#       description ILIKE '%test%' OR description ILIKE '%dummy%'
#       OR description ILIKE '%prueba%'
#       OR date > CURRENT_DATE + INTERVAL '1 year'
#     )
#   ORDER BY date DESC;
#
#   -- Cuentas con nombres genéricos
#   SELECT id, name, type FROM accounts
#   WHERE user_id = (SELECT id FROM users WHERE email = 'anasantossofiacerp@gmail.com')
#     AND name ILIKE ANY(ARRAY['%test%','%demo%','%prueba%']);
#
#   -- Metas de ahorro placeholder
#   SELECT id, motive, target_amount_usd, is_completed FROM savings_goals
#   WHERE user_id = (SELECT id FROM users WHERE email = 'anasantossofiacerp@gmail.com')
#     AND motive ILIKE ANY(ARRAY['%test%','%demo%','%placeholder%','%prueba%']);
#
# -----------------------------------------------------------------------------
#
# DESPUÉS DE COMPLETAR FASES 2 & 3, registrar la nueva migración en la DB:
#
#   uv run python manage.py migrate --fake-initial
#
# =============================================================================
