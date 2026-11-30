# Finance Restructuring Plan

## Purpose

This document defines the proposed restructuring of the finance module. The “Current implementation observed” section is the pre-implementation baseline captured during planning; the live implementation status is maintained in [`docs/finance-restructuring-progress.md`](finance-restructuring-progress.md).

The target is a multi-currency personal finance workflow that can:

- record income, expenses, balances, and savings in VES, USD, and USDT;
- plan spending monthly or biweekly and compare planned amounts with executed expenses;
- record currency exchanges as auditable, atomic operations;
- display BCV and Binance reference rates, refreshed three times per day;
- provide period-based spending reports and a finance dashboard.

## Current implementation observed

The current finance model already supports `VES`, `USD`, and `USDT` in `Currency`, but the representation is inconsistent:

- `Transaction` stores one `amount`, one `currency`, and one `exchange_rate`; the meaning and direction of the rate are not explicit.
- `BudgetPlan`, `PlannedItem`, savings goals, categories, and several report DTOs are denominated in USD and keyed only by `year`/`month`.
- Invoice and expense entities use only the requested VES/USD/USDT currencies.
- Income uses an `IncomeCategory` field named `category`, while expenses use `category_id`; the transaction model therefore has two different categorisation paths.
- Currency exchange creates an `EXCHANGE_OUT` and an `EXCHANGE_IN` pair, but the current command has one generic `exchange_rate` and the validation accepts either of two mathematical directions.
- A `MarketRate` entity and repository existed in the baseline. The implemented target now records BCV USD/VES, BCV EUR/VES, and Binance USDT/VES BUY/SELL observations, with explicit failure status and scheduled Caracas refreshes; see the progress ledger for validation status.
- Monthly, annual, trend, cash-flow, and expense-breakdown use cases already exist, but their outputs use USD-oriented names and need a clear conversion and historical-rate policy.

These observations are starting points for comparison, not final migration rules.

## Confirmed rules: income and expenses

The first domain slice will use the following rules:

- Supported operational currencies are VES, USD, and USDT.
- Income and expense records keep the original amount and currency, plus a normalized USD amount.
- USD and USDT use a fixed 1:1 conversion to USD for this normalization.
- VES uses the latest BCV observation already persisted in the database at the time the record is created.
- The external rate provider is DolarAPI's official Venezuela feed, whose official values are sourced from BCV. The scheduled rate workflow is responsible for populating the database; transaction registration reads from the database and does not call the provider synchronously.
- A missing BCV observation must be reported as an explicit error and the income or expense must not be persisted with an incomplete or fabricated USD value.
- An expense reduces the account balance in its original currency. Its USD equivalent is used for normalized totals, budgets, and reports.
- Income and expense registration remain separate from currency exchange. They do not create exchange legs.
- Expense classification has two levels: a fixed or user-managed parent category and a child subcategory. Initial parent categories are Condominio, Servicios, Transporte, Salud, Farmacia, Estética, Compras, Comida, and Otros. A subcategory can be selected from existing children or created for the relevant parent.
- Expense records need a human-readable description/detail in addition to their category and subcategory.

The exact behavior for a missing rate, category deletion/renaming, and subcategory ownership will be specified when Phase 1 is implemented.

## Confirmed rules: budgets and execution

- Every budget period is denominated in USD.
- A budget is explicitly either `monthly` or `biweekly`.
- A monthly budget identifies the month to which spending applies.
- A biweekly budget identifies the target month and the first or second half of that month.
- The budget records the funds made available in USD for that period. These funds may come from a previous salary payment, savings, or another reserve; they are not necessarily new income.
- Budget funding is recorded as a breakdown of one or more USD allocations, each with an amount, source type, and optional note. The budget's total available funds is derived from the sum of those allocations.
- Planned allocations use the same category and subcategory structure as expenses.
- Expenses should be assignable to a budget during registration through a simple selector. The active/current period can be preselected, while an unbudgeted option remains available for expenses that do not belong to a plan.
- The system compares planned amount, executed amount, remaining amount, and residual income for each budget period.
- A planned expense can be moved to a future period by changing its applicable date and/or budget assignment, subject to an auditable update.
- The expense's original currency and USD conversion remain independent from the budget's USD planning currency.
- The applicable budget period is derived automatically from the expense date: a monthly expense suggests the monthly budget for that month; a biweekly expense suggests the first period for days 1–15 and the second period for days 16 through the end of the month.
- When a user enters a future expense date, the suggested budget is derived from that future date. The user can override the suggestion when the expense belongs to another plan.
- A monthly budget for November represents spending during November. Its available funds are entered manually and may be allocated from the October payment, savings, or another reserve; they are not inferred from previous transactions.
- The UI should surface both residuals: available funds minus planned budget, and available funds minus executed expenses.
- The budget menu and dashboard should expose the active period, available funds, planned total, executed total, both residuals, unbudgeted expenses, and over-budget categories.
- The budget UI should expose the funding breakdown and allow funding allocations to be added, edited, or removed before the period is closed.

## Confirmed rules: currency exchanges

- An exchange always has a different source account and destination account.
- The source and destination currencies must be different and, for now, are limited to VES, USD, and USDT.
- The source-account selector must only expose accounts that have a positive available balance in the selected source currency.
- The outgoing amount cannot exceed the available source balance; the exchange must be rejected otherwise.
- The user enters the outgoing amount and incoming amount. The system calculates and stores the effective rate from those two amounts; no manual rate is required.
- Any difference between the outgoing and incoming values is represented by the effective rate. No separate commission leg is recorded.
- One date applies to the complete exchange operation and both linked movements.
- The operation updates both account balances in their respective currencies atomically and remains separate from income and expense records.
- Editing, deleting, or reversing an exchange must update or compensate both linked movements together.

## Confirmed rules: VES bank-fee review reminder

- At the end of each month, the system sends a push notification asking the user to review whether VES accounts incurred bank fees or other differences that were not recorded.
- This reminder applies only to VES accounts for now.
- The notification is a review prompt; it must not invent a transaction or change an account balance automatically.

## Confirmed rules: reference-rate jobs

- The rate refresh workflow runs three times per day at 09:00, 14:00, and 21:00 in the user's `America/Caracas` timezone.
- The BCV source is DolarAPI's official Venezuela feed. The workflow stores the official USD/VES and EUR/VES observations it can obtain.
- The Binance reference is the public C2C/P2P USDT/VES market feed. It is reference data for display and analysis, not an authoritative BCV rate and not a transaction execution mechanism.
- The initial Binance adapter will use the documented public C2C quote query with `fiat=VES`, `asset=USDT`, and `tradeType=BUY` or `SELL`; an ad-list query can be used when a robust aggregation is needed.
- Binance BUY and SELL observations are stored and displayed separately as VES per 1 USDT; the dashboard does not collapse them into one value.

## Confirmed rules: savings goals

- A savings goal represents something the user wants to fund, such as a piece of furniture.
- A goal has a name/motive, a target amount in USD, a current accumulated amount, and an optional note or target date.
- Contributions may be made in VES, USD, or USDT. The original amount and currency are retained, and the USD equivalent follows the same conversion rules as income and expenses.
- A contribution reduces the money available for the applicable budget period and increases the goal's accumulated amount.
- The goal must expose contribution history, remaining amount, and progress toward the target.
- The target amount and contribution amounts can be edited when circumstances change.
- Removing or using money from a goal must create an explicit adjustment/withdrawal record so that the goal balance and budget residual remain explainable; historical contributions should not disappear silently.
- Savings movements are separate from currency exchanges. If money is moved between currencies while contributing to a goal, the exchange and the savings contribution remain distinct records.
- The user can choose “use money from this goal to register an expense”. This flow creates a linked goal withdrawal/release and expense atomically, reducing the goal balance and recording the spending without deleting the original contribution history.

## Confirmed rules: period reports and PDF export

- The user can request a report for a custom date range.
- The maximum report range is one year (365/366 calendar days, depending on the dates selected).
- The report has a currency selector and defaults to USD.
- Every report shows the selected currency alongside the original-currency totals where relevant.
- Converted totals use the stored conversion snapshot when one exists. The report must identify the rate/source used for values converted at read time.
- The PDF must be organized into clear sections: period and filters, income, expenses, net cash flow, budget versus actual, savings goals and contributions/withdrawals, currency exchanges, account balances, and rate/reference information when applicable.
- The report must distinguish expenses assigned to a budget from unbudgeted expenses and identify over-budget categories.
- The export should be generated from the same report query/use case as the dashboard so both views use identical totals and conversion rules.

## Dashboard proposal for the restructured finance module

The dashboard should be organized around decisions the user makes during the period rather than around isolated entity lists:

1. **Period and currency controls**: selected date range, active monthly/biweekly budget, reporting currency (USD by default), and PDF export.
2. **Financial summary**: available budget funds, total income, total expenses, actual residual, planned residual, savings contributions, and net cash flow.
3. **Budget execution**: planned versus executed by category/subcategory, remaining amounts, over-budget indicators, and unbudgeted expenses.
4. **Account balances**: balances grouped by VES, USD, and USDT, with an optional USD-converted view and last conversion-rate timestamp.
5. **Savings goals**: progress bars, amount remaining, recent contributions, and the action to use goal funds for a linked expense.
6. **Currency and market references**: latest BCV USD/VES and EUR/VES observations, plus Binance P2P USDT/VES BUY and SELL values with timestamps.
7. **Review alerts**: missing/stale BCV rates, failed market-rate jobs, unbudgeted expenses, over-budget categories, and the month-end VES bank-fee review reminder.
8. **Recent activity**: income, expenses, savings movements, and exchanges with clear currency and USD equivalents.

The visual direction applies to the entire application UI, not only the finance module. The updated Cherry Cola `#681D3D` has a pinker hue and anchors navigation, headers, and backgrounds. Apple Green `#8DB600` is the contrasting action color for buttons, links, selections, positive balances, confirmations, and savings progress. Action buttons use dark text on green in dark themes; the light theme uses a darker green with white text for contrast. Web CSS and Expo use matching tokens. This supersedes the earlier Cherry Cola `#4A0B18` selection.
- Rate collection must persist the source, pair, direction, fetched timestamp, value, and fetch status/error. A failed source must not overwrite the last successful observation.
- The application should keep the Binance source behind an adapter because public C2C endpoints and available offers can change independently of the finance domain.

## Desired conceptual model

The restructured model should distinguish these concepts:

1. **Money value**: amount plus its currency, with decimal precision and validation.
2. **Conversion snapshot**: the source, pair, direction, rate, timestamp, and optional reference transaction used when a value is converted for planning or reporting.
3. **Financial transaction**: an income, expense, transfer, saving, or exchange leg recorded in its original currency.
4. **Exchange operation**: one atomic operation containing an outgoing leg, an incoming leg, the effective rate, fees/spread, and audit metadata.
5. **Budget period**: an explicit start/end date and cadence (`monthly` or `biweekly`), with its budget currency and planned category allocations.
6. **Executed spending**: expenses assigned to a budget period by transaction date, with original amount and a stored conversion snapshot when aggregation requires a common currency.
7. **Market-rate observation**: one source/pair observation with fetch time, status, raw source metadata, and the normalized rate shown in the UI.

## Implementation order

### Phase 0 — Baseline and data contract

Before changing behavior, inventory the existing API payloads, frontend forms, database rows, fixtures, and tests for accounts, transactions, budgets, reports, and rates. Define migration rules for existing finance data.

**Deliverables**

- current-to-target field mapping;
- list of endpoints and screens affected;
- migration assumptions and data-quality exceptions;
- agreed terminology for amount, currency, rate, period, and exchange.

### Phase 1 — Multi-currency money and income

Make currency explicit and consistent at the domain boundary. Replace USD-specific names where the value can be in any supported currency, while preserving a separate reporting/base currency concept where conversion is required.

**Scope**

- income, expense, savings, invoice, category, budget, and debt currency fields;
- validation of supported currencies per account;
- decimal scale and positive/negative amount rules;
- income category naming and transaction categorisation;
- conversion snapshots for values converted at write time;
- API schemas, frontend forms, repositories, ORM fields, migrations, and tests.

**Outcome**: a new income or expense is stored in its original currency without silently assuming a currency.

### Phase 2 — Exchange operations and audit trail

Redesign currency exchange around an explicit operation rather than two loosely related transactions.

**Scope**

- source and destination accounts and currencies;
- outgoing amount, incoming amount, effective rate direction, inverse display rate;
- fees, spread, provider/source, and optional notes;
- atomic persistence and ownership validation;
- edit, delete, reverse, and reporting behavior for both exchange legs;
- migration of existing `related_transaction_id` pairs.

**Outcome**: every exchange can be reconstructed exactly, including what left an account, what arrived, and how the result was calculated.

### Phase 3 — Budget periods and expense execution

Replace the month-only USD budget with an explicit budget-period model supporting monthly and biweekly cadences.

**Scope**

- period start/end dates and cadence;
- budget currency and optional reporting/base currency;
- planned allocations by expense category;
- actual execution derived from expense transactions in the period;
- partial periods, overlapping-period prevention, late transactions, and corrections;
- recurring expenses and income aligned with the selected cadence;
- rollover policy and treatment of unallocated or over-budget spending.

**Outcome**: the user can see planned, executed, remaining, and over-budget amounts for each category and period, without mixing currencies or calendar boundaries.

### Phase 4 — Reference-rate collection jobs

Implement a source-adapter boundary for free market-rate providers and schedule a single refresh workflow three times daily.

**Scope**

- BCV USD/VES and EUR/VES observations;
- Binance reference pair selected for the product (for example USDT/VES, subject to source availability);
- normalized pair and quote/base direction;
- timeout, retries, validation, duplicate protection, and stale-data status;
- persistence of fetch time, source, raw response metadata, and error state;
- Celery task and beat schedule in the project timezone;
- visual read-only display of latest values and last successful refresh.

**Outcome**: rates are reference data only; they never silently rewrite historical transactions or budgets.

### Phase 5 — Reports and finance dashboard

Build reporting on top of the period and conversion contracts instead of adding more USD-only aggregates.

**Scope**

- arbitrary date-range reports;
- totals by original currency and optional common reporting currency;
- income, expenses, exchanges, savings, and net cash flow separated clearly;
- category and account breakdowns;
- budget versus actual by period and category;
- daily/weekly/monthly trend data;
- rate freshness and conversion provenance shown alongside converted totals;
- API DTOs, endpoints, dashboard widgets, loading/error states, and tests.

**Outcome**: a report can answer what was spent, where, when, in which currency, and how any converted total was calculated.

### Phase 6 — Migration, compatibility, and cleanup

Apply hand-written migrations, backfill only values that can be determined safely, and preserve an audit path for ambiguous legacy records.

**Scope**

- database migrations and indexes;
- repository and fake-repository updates;
- API deprecation/compatibility window;
- frontend migration of forms and filters;
- documentation, fixtures, and full test suite;
- removal of obsolete manual currency-rate fields after consumers are migrated.

## Historical decision matrix

These choices were open during planning and are now resolved by the user's approved rules and ADR 007. The table remains as context; use the ADR and progress ledger as the authoritative decisions and implementation status.

| Decision | Options to choose from | Why it matters |
|---|---|---|
| Reporting/base currency | VES, USD, or user-configurable | Determines conversion and dashboard totals. |
| Historical conversion | Store a rate snapshot on each transaction/report line, or recalculate using current rates | Historical reports should not change unexpectedly. |
| Supported currencies | VES, USD, and USDT only | Determines validation and migration scope. |
| Budget currency | One currency per budget period, or allocations allowed in multiple currencies | Determines planning UX and aggregation rules. |
| Biweekly definition | Fixed 1–15 and 16–end, or rolling 14-day periods | Determines period boundaries and recurring scheduling. |
| Budget rollover | No rollover, positive remainder only, or full surplus/deficit carry-over | Determines period closing behavior. |
| Exchange fees | Included in the effective rate, or stored as a separate fee leg | Affects reconciliation and reports. |
| Rate sources | Exact BCV endpoint and Binance pair/provider | Determines adapter implementation and legal/operational reliability. |
| Refresh timezone | America/Caracas or another configured timezone | Determines the three daily execution windows. |
| Report conversion | Show original-currency totals plus converted totals, or only converted totals | Affects transparency and user trust. |

## Files and layers expected to change

| Layer | Expected areas |
|---|---|
| Domain | `domain/entities/finance.py`, `domain/repositories/finance.py`, `domain/exceptions/finance.py` |
| Application | finance DTOs, income/expense/exchange/budget/report/rate use cases, unit-of-work boundaries |
| Adapters | `adapters/api/finance/schemas.py`, `views.py`, endpoint filters and responses |
| Infrastructure | Django finance models, repositories, hand-written migrations, Celery tasks, rate source clients, DI |
| Frontend | finance forms, currency selectors, budget-period UI, exchange form, reports/dashboard and API types |
| Tests | domain, application, repository, API, task, migration and frontend tests/fixtures |
| Documentation | `docs/api.md`, `docs/architecture.md`, README, ADRs, and this plan |

## How we will work point by point

For each phase, the next review will follow this sequence:

1. You provide or approve the current behavior and any business rules that are not visible in code.
2. We compare the current entities, DTOs, use cases, endpoints, UI, persistence, and tests with the target behavior.
3. We identify data migration risks and choose the smallest compatible change.
4. We record the decision and affected files.
5. We implement the phase, update tests and documentation, and verify it before moving to the next phase.

The recommended starting point is **Phase 0**, followed by **Phase 1 (multi-currency money and income)**. Budget calculations and reports should depend on the currency contract, so implementing them first would create another migration later.

## Historical planning note

When this document was created it did not change the domain model, database schema, API, jobs, or frontend. The approved decisions are now recorded in ADR 007 and the implementation state is tracked in [`docs/finance-restructuring-progress.md`](finance-restructuring-progress.md). Do not use the baseline observations above as evidence that a feature is still missing.

## Cleanup candidates identified during the review

These are candidates for removal or consolidation after the replacement flow is implemented and legacy data is migrated. They should not be deleted immediately.

### High-confidence candidates after migration

| Candidate | Evidence | Reason |
|---|---|---|
| Manual user exchange rates | `UserExchangeRate`, `UserExchangeRateModel`, `set_user_exchange_rate.py`, `get_user_exchange_rate.py`, `/finance/exchange-rates` | Conflicts with the new automatic BCV/Binance observations. Keep only if a manual fallback is explicitly approved. |
| Manual `exchange_rate` inputs for income and expenses | `RegisterIncomeCommand`, `RegisterExpenseCommand`, API schemas, mobile transaction form | Rates must be resolved from the latest stored observation and persisted as conversion metadata, not typed by the user. |
| USD-only budget fields | `budget_usd`, `income_usd`, `BudgetPlan` keyed only by year/month, `PlannedItem` | Replaced by budget periods, funding allocations, and category/subcategory plans. |
| 50/30/20-specific budget output | `rule_50_30_20` DTO fields and dashboard pills | This rule was not part of the requested budgeting model and can mislead users unless explicitly retained. |
| Monthly savings distribution plans | `SavingsDistributionPlan`, `SavingsDistributionItem`, distribution endpoints and suggestion use case | The new budget funding breakdown and savings-goal contributions cover this need with a simpler model. |
| Currency values outside VES/USD/USDT | Historical records and obsolete rate fields | These values are unsupported; review existing records before enforcing the database constraints. |

### Approved removals

The following removals are approved for the restructuring, subject to the migration and compatibility steps below:

1. Manual user-configured exchange rates.
2. The duplicate `Expense`/`ExpenseModel` flow after its consumers are migrated to canonical transactions.
3. Savings distribution plans and their suggestion endpoints.
4. The 50/30/20-specific budget rule and output fields.
5. The legacy month-only/USD-only budget fields and plan contract.
6. Any operational currency beyond VES, USD, and USDT.

The implementation order is migration first, compatibility or deprecation where required, data verification, and deletion last. Existing historical records must remain queryable or be explicitly archived before their old fields or tables are removed.

### Consolidate, do not delete blindly

| Area | Current concern | Recommended action |
|---|---|---|
| Separate `Expense`/`ExpenseModel` flow | It duplicates `Transaction` and stores category/amount/currency separately. It is still used by the finance-document agent and monthly invoice report. | Migrate the agent and reports to the canonical transaction/expense model, then remove the duplicate entity, repository, model, and endpoint. |
| Invoices | Invoice tracking is not part of the new core requirements, but it may be useful for pending bills and can create an expense when paid. | Keep only if you actively use pending invoices; otherwise migrate paid invoices to expenses and retire the module. |
| Monthly snapshots | `MonthlySnapshot` is USD-only and month-only, while the new report allows arbitrary ranges and currencies. | Keep as an optional read optimization, but regenerate it from the new report contract; do not use it as the source of truth. |
| Existing monthly/annual/trend/cash-flow reports | They overlap with the new date-range PDF report and use USD-specific DTOs. | Keep compatibility during migration, then consolidate behind one report query/use case. |
| Recurring transactions | Current frequencies are monthly/weekly and do not understand biweekly budgets. | Keep the feature, but adapt scheduling and budget-period assignment rather than deleting it. |
| Finance document agent | It may still be useful for importing invoices or receipts, but it currently targets the duplicate expense model. | Keep the agent only after its output is mapped to the canonical expense flow. |
| Debt module | Not related to the requested restructuring. | Keep unchanged unless debt reporting is intentionally included in the new dashboard. |

### Frontend and delivery cleanup

- The project will keep both Expo Router screens and the server-rendered Django template UI. They are separate presentation clients over the same backend domain/application layer and API contract; business rules must not be duplicated in either client.
- The web and mobile clients should share a versioned API contract, generated or centrally maintained request/response types, shared validation examples, and the same Cherry Cola/Apple Green design tokens where the platforms allow it.
- Each client should have feature modules for transactions, budgets, savings, reports, rates, and accounts, with contract tests against the same API. The backend remains the source of truth for conversion, balances, budget periods, and report totals.
- `frontend/package.json` uses `expo-router/entry`; the unused legacy `frontend/index.ts` and placeholder `frontend/App.tsx` have been removed. `frontend/app/` is the single Expo Router entry for mobile and web.
- Existing theme keys (`dark-purple`, `light`, `midnight`) remain for compatibility, while their labels and default palette now expose Cherry Cola/Apple Green consistently across web and mobile.

### Data that must be preserved before removal

Before deleting any candidate, export or migrate its data: old exchange-rate records, unsupported currency rows, duplicate expense rows, budget plans, savings distribution plans, invoices, snapshots, and manual user rates. The migration must define how duplicates are matched and how ambiguous records are marked for review.
