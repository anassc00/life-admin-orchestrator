# Legacy finance data policy

This policy applies while migrations `0008` through `0019` are being introduced.

## Operational currencies

- New accounts, income, expenses, savings movements, and exchanges use VES, USD, or USDT.
- USD and USDT use fixed 1:1 normalization for USD reporting.
- VES requires the latest persisted BCV USD/VES rate whenever a new operation needs normalization.

## Historical records

- Finance records may use only VES, USD, and USDT. Unsupported historic currency values must be reviewed and resolved before applying the currency-enforcement migration.
- Existing USD and USDT records can be backfilled to `amount_usd` with fixed parity.
- Existing VES records are backfilled only when a valid historical exchange rate is already stored on the record.
- Existing VES records without a valid rate remain unmapped. The system must report them through `audit_finance_legacy --json`; it must never infer a rate from a current quote.
- No legacy record is deleted until the audit output has been reviewed and an explicit archive decision is recorded.

## Verification sequence

1. Apply migrations in a disposable database.
2. Run `python manage.py audit_finance_legacy --json`.
3. Review unmapped VES amounts and unsupported currency counts.
4. Decide whether historical values remain visible, are archived, or receive a manually approved correction.
5. Only then remove compatibility fields or models, accompanied by a new migration and a data verification report.
