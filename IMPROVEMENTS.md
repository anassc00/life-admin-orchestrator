# Mejoras — Life Admin Orchestrator

Última actualización: 2026-05-17.

---

## Completado ✅

### Backend (sprints anteriores)
- ✅ **S1–S4** — `user_id` en Invoice/Expense, ownership checks
- ✅ **U1–U5** — RBAC, profile update, change password, reset flow
- ✅ **F1–F9** — Paginación, filtros, base salary único, category_id en edit, delete account, balance history, reverse transaction
- ✅ **A2, A3** — Índices compuestos, BudgetPlanRepository
- ✅ **Sprint 3 (B2–B7)** — CRUD completo de presupuesto mensual con plan vs real
- ✅ **Sprint 4 (SA5, SA7, SA8, SA9)** — `deadline`, `priority`, `category` en SavingsGoal; FK PROTECT
- ✅ **Sprint 5 (SA1–SA6)** — Proyecciones, distribución, suggest, savings dashboard
- ✅ **Sprint 6 (DH1–DH6)** — net-worth, trend, expenses/breakdown, invoices/upcoming, transactions/recent, dashboard snapshot
- ✅ **Sprint 7 (DH7–DH9)** — Reporte anual, cashflow calendar, extended summary
- ✅ **Sprint 8 (B8, B9)** — `income_usd` en BudgetPlan + regla 50/30/20, flag `over_budget`
- ✅ **SD1** — `DELETE /api/finance/savings/deposits/{id}` con ownership check
- ✅ **A6** — Eliminado código muerto en `signals.py`

### Frontend / UI (sprints 9–11)
- ✅ **V1** — Página de presupuesto completamente reescrita con API real (plan vs real, ítems editables inline, 50/30/20, copiar mes anterior)
- ✅ **V2** — Página de metas de ahorro mejorada (eliminar depósito, proyección por meta, campos deadline/priority/category)
- ✅ **V3** — Nueva página `/finance/reports/` — reporte anual con tabla y gráfico Canvas
- ✅ **V4** — Nueva página `/finance/cashflow/` — calendario de flujo de caja mensual
- ✅ **V5** — Gráfico de balance histórico por cuenta en `/finance/accounts/` (Canvas, línea, modal)
- ✅ **E1** — Filtros por cuenta y categoría en vista de transacciones
- ✅ **E2** — Botón eliminar cuenta con modal de confirmación
- ✅ **E3** — Nueva página `/finance/invoices/` — facturas pendientes/pagadas, crear y procesar pago
- ✅ **E4** — Botón "Revertir" por transacción en historial
- ✅ **D1** — Widget de proyección en dashboard (meses restantes + badge ⚠️ Atrasada)
- ✅ **D2** — Gráfico de tasa de ahorro histórica en dashboard (Canvas, línea morada)
- ✅ **D3** — Visualización 50/30/20 en tarjeta de presupuesto del dashboard
- ✅ **D4** — Link "Gestionar aportes →" en widget de ahorros del dashboard
- ✅ **D5** — Estados vacíos con CTA por widget en el dashboard
- ✅ **D6** — Desglose por tipo (cash/banco/wallet) ya presente en net-worth

### Backend técnico (sprint 10)
- ✅ **DH10** — `UserExchangeRate`: entidad, modelo, migración, CRUD (`GET/PUT /api/finance/exchange-rates`)
- ✅ **F10** — `RecurringTransaction`: entidad, modelo, migración, CRUD + Celery beat task (`GET/POST/DELETE /api/finance/recurring`, tarea `generate_recurring_transactions_task`)
- ✅ **F11** — Onboarding de usuario nuevo: `OnboardUserUseCase` crea 2 cuentas, 6 categorías y 1 meta al registrarse
- ✅ **A1** — Balance cache materializado en `AccountModel.balance_cache` (JSONField), actualizado en cada escritura de transacción; `POST /api/finance/accounts/refresh-balances` para recuperación manual
- ✅ **A4** — N/A: `GetMonthlyFinancialSummaryUseCase` y `GenerateMonthlyReportUseCase` usan repositorios completamente distintos; no hay duplicación real que extraer

### Documentación
- ✅ **DOC1** — README completamente reescrito con stack real, páginas y endpoints
- ✅ **DOC2** — Guía detallada de la API (`docs/api.md`) con los ~46 endpoints
- ✅ **DOC3** — 4 ADRs en `docs/adr/` (Clean Architecture, migraciones manuales, Ninja vs DRF, Pydantic v2 entities)

- ✅ **DB1** — `NOT NULL` en `Invoice.user_id` y `Expense.user_id` + RunPython de backfill (migración 0013)
- ✅ **DB2** — Guard de idempotencia en `ExecuteRecurringTransactionsUseCase` + 6 tests unitarios
- ✅ **DB3** — Comentarios de deprecación en `TransactionModel.category` y `Transaction` entity
- ✅ **DB4** — FK `expense_category_id` en `ExpenseModel`; resolución automática en `CategorizeExpenseUseCase`; migración 0014 con backfill
- ✅ **DB5** — Índice compuesto `(account_id, user_id)` en `TransactionModel` (incluido en migración 0013)
- ✅ **DB6** — ADR `docs/adr/005-balance-cache.md` con contexto, decisión y consecuencias

---

## Auditoría de base de datos — 2026-05-17

### Estado general

El esquema tiene **13 modelos** (2 de usuario, 11 de finanzas), **12 migraciones** lineales, 4 índices compuestos y ningún campo verdaderamente muerto. No hay problemas críticos. Las recomendaciones a continuación son mejoras de robustez, limpieza de deuda técnica y preparación para escalar.

---

## Implementado en este sprint — Alta prioridad ✅

> DB1–DB6 implementados el 2026-05-17. Ver sección "Completado" arriba.

---

## Pendiente — Backlog técnico (baja prioridad)

### DB7 — Tabla de snapshot mensual para reportes

| Atributo | Detalle |
|----------|---------|
| **Problema** | `GetMonthlyFinancialSummaryUseCase` y `GenerateMonthlyReportUseCase` agregan transacciones desde cero cada vez que se llaman. Para usuarios con años de historial, este costo crece linealmente. |
| **Propuesta** | Añadir modelo `MonthlySnapshotModel(user_id, year, month, income_usd, expenses_usd, savings_usd, net_worth_usd, computed_at)`. Generado por tarea Celery beat a fin de mes. Los reportes anuales leerían de la snapshot en vez de agregar en tiempo real. Los meses incompletos (mes actual) siguen usando agregación dinámica. |
| **Cuando implementar** | Cuando un usuario tenga >18 meses de datos o el endpoint de reporte tarde >500 ms. |

---

### DB8 — Squash de migraciones 0001–0008

| Atributo | Detalle |
|----------|---------|
| **Problema** | Las migraciones 0001–0008 representan la construcción incremental del esquema inicial (creación de modelos, campos adicionales, user_id, índices). Para nuevos desarrolladores, aplicar 12 migraciones en vez de 1 squash ralentiza el setup y añade ruido de depuración. |
| **Acción** | Cuando el esquema esté estable (después de implementar DB1–DB4), ejecutar `python manage.py squashmigrations 0001 0008` para generar un single `0001_squashed_0008.py`. Mantener las migraciones originales hasta que todos los entornos hayan aplicado el squash. |
| **Cuando hacer** | Q3 2026, después de que DB1–DB4 estén en producción. |

---

### DB9 — Soft delete / audit trail

| Atributo | Detalle |
|----------|---------|
| **Problema** | Todos los modelos usan hard delete directo vía ORM. No hay audit trail ni posibilidad de recuperar datos eliminados accidentalmente. |
| **Propuesta** | Añadir `deleted_at` (DateTimeField nullable) a los modelos críticos: `SavingsGoalModel`, `AccountModel`, `InvoiceModel`. Modificar repositorios para filtrar `deleted_at__isnull=True` en lecturas. Añadir endpoint `PATCH /api/finance/accounts/{id}/restore` para recuperación. |
| **Cuando implementar** | Solo si hay requisito de retención de datos (compliance, legal) o usuarios reportan pérdida accidental. |

---

## Resumen del estado del esquema (2026-05-17, post DB1–DB6)

| Categoría | Total | Estado | Notas |
|-----------|-------|--------|-------|
| Modelos | 13 | Maduros | 2 usuario, 11 finanzas; todos activos |
| Tablas | 13 | Normalizadas | Sin redundancia |
| Migraciones | 14 | Limpias | 0013 (NOT NULL + índice), 0014 (FK expense_category) aplicadas |
| Índices compuestos | 5 | Óptimos | Nuevo: `tx_account_user_idx` (DB5) |
| FK constraints | 11 | Correctas | Nueva FK: `expense_category_id` en Expense (DB4) |
| Unique constraints | 7 | Correctas | Sin cambios |
| Campos nullable incorrectos | 0 | Resuelto | `Invoice.user_id` y `Expense.user_id` ahora NOT NULL (DB1) |
| Campos muertos | 0 | Ninguno | `Transaction.category` marcado deprecated con plan de eliminación (DB3) |
| Riesgo de datos duplicados | 0 | Resuelto | Guard de idempotencia en recurring transactions (DB2) |

---

*Para implementar un ítem, referenciarlo por ID (ej. "implementa DB1").*
