import datetime
from decimal import Decimal, InvalidOperation
from http import HTTPStatus
from uuid import UUID

from django.http import HttpResponse
from ninja import Body, Router

from adapters.api.finance.schemas import (
    AccountBalanceHistoryResponseSchema,
    AccountDeletedResponseSchema,
    AccountRegisteredResponseSchema,
    AccountSummarySchema,
    AccountUpdatedResponseSchema,
    AddBudgetFundingRequest,
    AnnualReportSchema,
    BudgetFundingResponseSchema,
    BudgetPlanCreatedSchema,
    BudgetPlanDetailSchema,
    BudgetVsActualSummarySchema,
    CashflowCalendarSchema,
    CategorizeExpenseRequest,
    CreateBudgetPlanRequest,
    CreateExpenseCategoryRequest,
    CreateInvoiceRequest,
    CreateRecurringTransactionRequest,
    CreateSavingsDistributionRequest,
    CreateSavingsGoalRequest,
    CurrencyExchangeRegisteredResponseSchema,
    DateRangeReportSchema,
    DebtCreateRequest,
    DebtPaymentCreateRequest,
    DebtPaymentSchema,
    DebtProjectionItemSchema,
    DebtProjectionSchema,
    DebtSchema,
    DeleteTransactionRequest,
    DepositToSavingsRequest,
    EditSavingsGoalRequest,
    EditTransactionRequest,
    ExchangeRateSchema,
    ExecuteRecurringResponse,
    ExpenseBreakdownSchema,
    ExpenseCategorizedResponseSchema,
    ExpenseCategoryResponseSchema,
    ExpenseRegisteredResponseSchema,
    ExtendedMonthlyFinancialSummarySchema,
    FinanceDashboardSchema,
    FinanceTrendSchema,
    GenerateSnapshotRequest,
    IncomeRegisteredResponseSchema,
    InvoiceCreatedResponseSchema,
    InvoiceProcessedResponseSchema,
    MarketRateSchema,
    MonthlyFinancialSummarySchema,
    MonthlyReportResponseSchema,
    MonthlySnapshotSchema,
    MovePlannedItemRequest,
    NetWorthSchema,
    PlannedItemSchema,
    RecurringTransactionDeletedSchema,
    RecurringTransactionSchema,
    RegisterAccountRequest,
    RegisterCurrencyExchangeRequest,
    RegisterExpenseRequest,
    RegisterIncomeRequest,
    ReverseTransactionRequest,
    SavingsDashboardSchema,
    SavingsDepositContributionSchema,
    SavingsDepositDeletedResponseSchema,
    SavingsDepositResponseSchema,
    SavingsDistributionResponseSchema,
    SavingsGoalResponseSchema,
    SavingsGoalSummaryResponseSchema,
    SavingsProjectionSchema,
    SavingsRateResponseSchema,
    SetExchangeRateRequest,
    SetPlannedItemRequest,
    SuggestSavingsDistributionResponseSchema,
    TransactionDeletedResponseSchema,
    TransactionEditedResponseSchema,
    TransactionListItemSchema,
    TransactionReversedResponseSchema,
    UpcomingInvoicesSchema,
    UpdateAccountRequest,
    UpdateBudgetPlanRequest,
    UseSavingsForExpenseRequest,
    WithdrawFromSavingsRequest,
)
from adapters.api.users.schemas import ErrorResponse
from application.clock import local_date
from application.dtos.finance import (
    AddBudgetFundingCommand,
    CategorizeExpenseCommand,
    CopyBudgetPlanCommand,
    CreateBudgetPlanCommand,
    CreateExpenseCategoryCommand,
    CreateInvoiceCommand,
    CreateSavingsDistributionCommand,
    CreateSavingsGoalCommand,
    DateRangeReportQuery,
    DeleteAccountCommand,
    DeleteBudgetFundingCommand,
    DeleteBudgetPlanCommand,
    DeletePlannedItemCommand,
    DeleteSavingsDepositCommand,
    DeleteTransactionCommand,
    DepositToSavingsCommand,
    EditSavingsGoalCommand,
    EditTransactionCommand,
    GenerateMonthlyReportQuery,
    GetAccountBalanceHistoryQuery,
    GetAccountsByUserQuery,
    GetBudgetPlanQuery,
    GetExpenseCategoriesQuery,
    GetMonthlyFinancialSummaryQuery,
    GetSavingsGoalsQuery,
    GetSavingsRateQuery,
    GetTransactionsByUserQuery,
    MovePlannedItemCommand,
    ProcessInvoiceCommand,
    RegisterAccountCommand,
    RegisterCurrencyExchangeCommand,
    RegisterExpenseCommand,
    RegisterIncomeCommand,
    ReverseTransactionCommand,
    SavingsDistributionItemCommand,
    SetPlannedItemCommand,
    UpdateAccountCommand,
    UpdateBudgetFundingCommand,
    UpdateBudgetPlanCommand,
    UseSavingsForExpenseCommand,
    WithdrawFromSavingsCommand,
)
from domain.entities.finance import Currency
from domain.exceptions.finance import (
    AccountAccessForbiddenError,
    AccountAlreadyExistsError,
    AccountHasTransactionsError,
    AccountNotFoundError,
    BudgetFundingNotFoundError,
    BudgetPlanAccessForbiddenError,
    BudgetPlanAlreadyExistsError,
    BudgetPlanClosedError,
    BudgetPlanHasTransactionsError,
    BudgetPlanNotFoundError,
    DebtAlreadyPaidError,
    DebtNotFoundError,
    DebtNotOwnedByUserError,
    DebtPaymentExceedsBalanceError,
    DebtPaymentNotFoundError,
    DuplicateBaseSalaryError,
    ExchangePairIntegrityError,
    ExpenseCategoryAlreadyExistsError,
    ExpenseCategoryInUseError,
    ExpenseCategoryNotFoundError,
    InsufficientAccountFundsError,
    InvalidBudgetFundingReferenceError,
    InvalidBudgetPeriodError,
    InvalidCurrencyExchangeError,
    InvalidDateRangeError,
    InvalidEditionCredentialsError,
    InvalidMoneyAmountError,
    InvoiceAccessForbiddenError,
    InvoiceAlreadyPaidError,
    InvoiceNotFoundError,
    MissingMarketRateError,
    NoPreviousBudgetPlanError,
    PlannedItemAlreadyExistsError,
    PlannedItemAlreadyUsedError,
    PlannedItemNotFoundError,
    RecurringTransactionAccessForbiddenError,
    RecurringTransactionNotFoundError,
    SavingsDepositAccessForbiddenError,
    SavingsDepositCurrencyError,
    SavingsDepositNotFoundError,
    SavingsGoalInsufficientFundsError,
    SavingsGoalNotCompletedError,
    SavingsGoalNotFoundError,
    TransactionNotFoundError,
    TransactionReversalNotSupportedError,
    UnauthorizedEditError,
)
from infrastructure.di import (
    get_account_balance_history_use_case,
    get_accounts_by_user_use_case,
    get_add_budget_funding_use_case,
    get_annual_report_use_case,
    get_budget_plan_repository,
    get_budget_vs_actual_summary_use_case,
    get_cashflow_calendar_use_case,
    get_categorize_expense_use_case,
    get_copy_budget_plan_use_case,
    get_create_budget_plan_use_case,
    get_create_expense_category_use_case,
    get_create_invoice_use_case,
    get_create_recurring_transaction_use_case,
    get_create_savings_distribution_use_case,
    get_create_savings_goal_use_case,
    get_date_range_report_use_case,
    get_delete_account_use_case,
    get_delete_budget_funding_use_case,
    get_delete_budget_plan_use_case,
    get_delete_debt_payment_use_case,
    get_delete_debt_use_case,
    get_delete_expense_category_use_case,
    get_delete_planned_item_use_case,
    get_delete_recurring_transaction_use_case,
    get_delete_savings_deposit_use_case,
    get_delete_transaction_use_case,
    get_deposit_to_savings_use_case,
    get_edit_savings_goal_use_case,
    get_edit_transaction_use_case,
    get_execute_recurring_transactions_use_case,
    get_expense_breakdown_use_case,
    get_expense_categories_use_case,
    get_finance_dashboard_use_case,
    get_finance_trend_use_case,
    get_generate_monthly_report_use_case,
    get_generate_monthly_snapshot_use_case,
    get_get_budget_plan_use_case,
    get_get_debt_projection_use_case,
    get_get_debts_by_user_use_case,
    get_latest_market_rates_use_case,
    get_list_recurring_transactions_use_case,
    get_monthly_financial_summary_use_case,
    get_move_planned_item_use_case,
    get_net_worth_use_case,
    get_process_invoice_use_case,
    get_recent_transactions_use_case,
    get_register_account_use_case,
    get_register_currency_exchange_use_case,
    get_register_debt_payment_use_case,
    get_register_debt_use_case,
    get_register_expense_use_case,
    get_register_income_use_case,
    get_reverse_transaction_use_case,
    get_savings_dashboard_use_case,
    get_savings_goal_contributions_use_case,
    get_savings_goals_use_case,
    get_savings_projection_use_case,
    get_savings_rate_use_case,
    get_set_planned_item_use_case,
    get_set_user_exchange_rate_use_case,
    get_suggest_savings_distribution_use_case,
    get_transactions_by_user_use_case,
    get_upcoming_invoices_use_case,
    get_update_account_use_case,
    get_update_budget_funding_use_case,
    get_update_budget_plan_use_case,
    get_use_savings_for_expense_use_case,
    get_user_exchange_rate_use_case,
    get_withdraw_from_savings_use_case,
)

router = Router(tags=["Finance"])


@router.post(
    "/invoices",
    response={
        HTTPStatus.CREATED: InvoiceCreatedResponseSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Create a new invoice",
)
def create_invoice(request, payload: CreateInvoiceRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_create_invoice_use_case()
    result = uc.execute(
        CreateInvoiceCommand(
            user_id=user_id,
            vendor=payload.vendor,
            amount=payload.amount,
            currency=payload.currency,
            due_date=payload.due_date,
        )
    )
    return HTTPStatus.CREATED, result.model_dump()


@router.post(
    "/invoices/{invoice_id}/process",
    response={
        HTTPStatus.OK: InvoiceProcessedResponseSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.CONFLICT: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Mark an invoice as paid (creates an expense transaction if account_id is provided)",
)
def process_invoice(request, invoice_id: UUID, account_id: UUID = None):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_process_invoice_use_case()
    try:
        result = uc.execute(
            ProcessInvoiceCommand(
                user_id=user_id,
                invoice_id=invoice_id,
                account_id=account_id,
            )
        )
        return HTTPStatus.OK, result.model_dump()
    except InvoiceNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except InvoiceAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except InvoiceAlreadyPaidError as exc:
        return HTTPStatus.CONFLICT, ErrorResponse(detail=str(exc))
    except AccountNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except MissingMarketRateError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.post(
    "/expenses",
    response={
        HTTPStatus.CREATED: ExpenseCategorizedResponseSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Categorize and record an expense entry",
)
def categorize_expense(request, payload: CategorizeExpenseRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_categorize_expense_use_case()
    result = uc.execute(
        CategorizeExpenseCommand(
            user_id=user_id,
            description=payload.description,
            amount=payload.amount,
            currency=payload.currency,
            date=payload.date,
            category=payload.category,
            invoice_id=payload.invoice_id,
        )
    )
    return HTTPStatus.CREATED, result.model_dump()


@router.get("/reports/monthly", response=MonthlyReportResponseSchema)
def monthly_report(request, year: int, month: int):
    uc = get_generate_monthly_report_use_case()
    return uc.execute(GenerateMonthlyReportQuery(year=year, month=month)).model_dump()


@router.get(
    "/summary/current",
    response={
        HTTPStatus.OK: MonthlyFinancialSummarySchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Get the financial summary (income, expenses, savings) for a specific month (defaults to current month)",
)
def monthly_financial_summary(request, year: int = None, month: int = None):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    today = local_date()
    query_year = year if year is not None else today.year
    query_month = month if month is not None else today.month

    uc = get_monthly_financial_summary_use_case()
    result = uc.execute(
        GetMonthlyFinancialSummaryQuery(
            user_id=UUID(user_id_str),
            year=query_year,
            month=query_month,
        )
    )
    return HTTPStatus.OK, result.model_dump()


@router.get(
    "/transactions",
    response=list[TransactionListItemSchema],
    summary="List transactions for the current user with optional filters and pagination",
)
def list_transactions(
    request,
    year: int = None,
    month: int = None,
    account_id: UUID = None,
    tx_type: str = None,
    category_id: UUID = None,
    min_amount: str = None,
    max_amount: str = None,
    limit: int = 100,
    offset: int = 0,
):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return []

    from domain.entities.finance import TransactionType as TxType

    parsed_tx_type = TxType(tx_type) if tx_type else None
    parsed_min = Decimal(min_amount) if min_amount else None
    parsed_max = Decimal(max_amount) if max_amount else None

    uc = get_transactions_by_user_use_case()
    results = uc.execute(
        GetTransactionsByUserQuery(
            user_id=UUID(user_id_str),
            year=year,
            month=month,
            account_id=account_id,
            tx_type=parsed_tx_type,
            category_id=category_id,
            min_amount=parsed_min,
            max_amount=parsed_max,
            limit=limit,
            offset=offset,
        )
    )
    return [r.model_dump() for r in results]


# --- Accounts ---


@router.get(
    "/accounts",
    response=list[AccountSummarySchema],
    summary="List all accounts for the current user",
)
def list_accounts(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return []
    user_id = UUID(user_id_str)
    uc = get_accounts_by_user_use_case()
    results = uc.execute(GetAccountsByUserQuery(user_id=user_id))
    return [r.model_dump() for r in results]


# A1 — must be registered BEFORE /accounts/{account_id} to avoid 405
@router.post(
    "/accounts/refresh-balances",
    response={
        HTTPStatus.OK: list[AccountSummarySchema],
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Recalculate and persist balance cache for all user accounts",
)
def refresh_account_balances(request):
    """Force-recalculates the balance cache for every account owned by the current user.
    Useful when the cache is suspected to be stale. Returns updated account list.
    """

    from django.db.models import Sum

    from infrastructure.django_app.models.finance import AccountModel, TransactionModel

    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)

    INCOME_TYPES = ["income", "exchange_in", "savings_withdrawal"]  # noqa: N806
    EXPENSE_TYPES = ["expense", "exchange_out", "savings"]  # noqa: N806

    result = []
    for record in AccountModel.objects.filter(user_id=user_id):
        bal: dict[str, str] = {}
        for currency in record.supported_currencies:
            txs = TransactionModel.objects.filter(account_id=record.id, currency=currency)
            income = txs.filter(type__in=INCOME_TYPES).aggregate(t=Sum("amount"))["t"] or Decimal(
                "0"
            )
            expense = txs.filter(type__in=EXPENSE_TYPES).aggregate(t=Sum("amount"))["t"] or Decimal(
                "0"
            )
            bal[currency] = str((income - expense).quantize(Decimal("0.01")))
        AccountModel.objects.filter(pk=record.id).update(balance_cache=bal)
        result.append(
            {
                "account_id": record.id,
                "name": record.name,
                "type": record.type,
                "supported_currencies": record.supported_currencies,
                "default_currencies": record.default_currencies,
                "current_balance": bal,
            }
        )
    return HTTPStatus.OK, result


@router.patch(
    "/accounts/{account_id}",
    response={
        HTTPStatus.OK: AccountUpdatedResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
    },
    summary="Update an existing account",
)
def update_account(request, account_id: UUID, payload: UpdateAccountRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_update_account_use_case()
    try:
        result = uc.execute(
            UpdateAccountCommand(
                user_id=user_id,
                account_id=account_id,
                name=payload.name,
                type=payload.type,
                supported_currencies=payload.supported_currencies,
                default_currencies=payload.default_currencies,
            )
        )
        return HTTPStatus.OK, result.model_dump()
    except AccountNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))


@router.delete(
    "/accounts/{account_id}",
    response={
        HTTPStatus.OK: AccountDeletedResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.CONFLICT: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Delete an account (only allowed when it has no transactions)",
)
def delete_account(request, account_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_delete_account_use_case()
    try:
        result = uc.execute(DeleteAccountCommand(user_id=user_id, account_id=account_id))
        return HTTPStatus.OK, result.model_dump()
    except AccountNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except AccountHasTransactionsError as exc:
        return HTTPStatus.CONFLICT, ErrorResponse(detail=str(exc))


@router.get(
    "/accounts/{account_id}/balance-history",
    response={
        HTTPStatus.OK: AccountBalanceHistoryResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Get monthly balance history for an account (default: last 6 months)",
)
def get_account_balance_history(request, account_id: UUID, months: int = 6):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_account_balance_history_use_case()
    try:
        result = uc.execute(
            GetAccountBalanceHistoryQuery(user_id=user_id, account_id=account_id, months=months)
        )
        return HTTPStatus.OK, result.model_dump()
    except AccountNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))


@router.post(
    "/accounts",
    response={
        HTTPStatus.CREATED: AccountRegisteredResponseSchema,
        HTTPStatus.CONFLICT: ErrorResponse,
    },
    summary="Create a new account (wallet/cash/bank)",
)
def register_account(request, payload: RegisterAccountRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_register_account_use_case()
    try:
        result = uc.execute(
            RegisterAccountCommand(
                user_id=user_id,
                name=payload.name,
                type=payload.type,
                supported_currencies=payload.supported_currencies,
                default_currencies=payload.default_currencies,
            )
        )
        return HTTPStatus.CREATED, result.model_dump()
    except AccountAlreadyExistsError as exc:
        return HTTPStatus.CONFLICT, ErrorResponse(detail=str(exc))


# A1 — Balance cache refresh (recovery / admin endpoint)


# --- Income ---


@router.post(
    "/transactions/income",
    response={
        HTTPStatus.CREATED: IncomeRegisteredResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.CONFLICT: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Register an income transaction",
)
def register_income(request, payload: RegisterIncomeRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_register_income_use_case()
    try:
        result = uc.execute(
            RegisterIncomeCommand(
                user_id=user_id,
                account_id=payload.account_id,
                amount=payload.amount,
                currency=payload.currency,
                exchange_rate=payload.exchange_rate or Decimal("1"),
                category=payload.category,
                is_base_salary=payload.is_base_salary,
                date=payload.date,
                notes=payload.notes,
                budget_plan_id=payload.budget_plan_id,
            )
        )
        return HTTPStatus.CREATED, result.model_dump()
    except AccountNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))
    except PlannedItemNotFoundError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except DuplicateBaseSalaryError as exc:
        return HTTPStatus.CONFLICT, ErrorResponse(detail=str(exc))
    except MissingMarketRateError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


# --- Currency Exchange ---


@router.post(
    "/transactions/exchange",
    response={
        HTTPStatus.CREATED: CurrencyExchangeRegisteredResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Register a currency exchange (creates a linked pair of transactions)",
)
def register_currency_exchange(request, payload: RegisterCurrencyExchangeRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_register_currency_exchange_use_case()
    try:
        result = uc.execute(
            RegisterCurrencyExchangeCommand(
                user_id=user_id,
                source_account_id=payload.source_account_id,
                dest_account_id=payload.dest_account_id,
                amount_out=payload.amount_out,
                currency_out=payload.currency_out,
                amount_in=payload.amount_in,
                currency_in=payload.currency_in,
                exchange_rate=payload.exchange_rate or Decimal("1"),
                date=payload.date,
                notes=payload.notes,
            )
        )
        return HTTPStatus.CREATED, result.model_dump()
    except AccountNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except (InvalidCurrencyExchangeError, InsufficientAccountFundsError) as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.get(
    "/transactions/recent",
    response=list[TransactionListItemSchema],
    summary="Latest N transactions for the current user (DH6)",
)
def get_recent_transactions(request, limit: int = 10):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return []

    uc = get_recent_transactions_use_case()
    results = uc.execute(UUID(user_id_str), limit=limit)
    return [r.model_dump() for r in results]


# --- Edit Transaction ---


@router.patch(
    "/transactions/{transaction_id}",
    response={
        HTTPStatus.OK: TransactionEditedResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Edit transaction notes (requires password confirmation)",
)
def edit_transaction(request, transaction_id: UUID, payload: EditTransactionRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_edit_transaction_use_case()
    try:
        # Keep explicitly supplied nulls so the client can clear an existing
        # budget assignment with `budget_plan_id: null`.
        payload_dict = payload.model_dump(exclude_unset=True)
        # Convert date to ISO string if present
        if "date" in payload_dict and payload_dict["date"] is not None:
            if hasattr(payload_dict["date"], "isoformat"):
                payload_dict["date"] = payload_dict["date"].isoformat()

        result = uc.execute(
            EditTransactionCommand(user_id=user_id, transaction_id=transaction_id, **payload_dict)
        )
        return HTTPStatus.OK, result.model_dump()
    except TransactionNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except UnauthorizedEditError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except InvalidEditionCredentialsError as exc:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail=str(exc))
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))
    except ExchangePairIntegrityError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


# --- Delete Transaction ---


@router.delete(
    "/transactions/{transaction_id}",
    response={
        HTTPStatus.OK: TransactionDeletedResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Delete a transaction (requires password confirmation). Exchange pairs are deleted atomically.",
)
def delete_transaction(request, transaction_id: UUID, payload: DeleteTransactionRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_delete_transaction_use_case()
    try:
        result = uc.execute(
            DeleteTransactionCommand(
                user_id=user_id,
                transaction_id=transaction_id,
                password=payload.password,
            )
        )
        return HTTPStatus.OK, result.model_dump()
    except TransactionNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except UnauthorizedEditError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except InvalidEditionCredentialsError as exc:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail=str(exc))
    except ExchangePairIntegrityError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.post(
    "/transactions/{transaction_id}/reverse",
    response={
        HTTPStatus.CREATED: TransactionReversedResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Reverse an income, expense, or exchange transaction. Requires password.",
)
def reverse_transaction(request, transaction_id: UUID, payload: ReverseTransactionRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_reverse_transaction_use_case()
    try:
        result = uc.execute(
            ReverseTransactionCommand(
                user_id=user_id,
                transaction_id=transaction_id,
                password=payload.password,
            )
        )
        return HTTPStatus.CREATED, result.model_dump()
    except TransactionNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except UnauthorizedEditError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except InvalidEditionCredentialsError as exc:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail=str(exc))
    except TransactionReversalNotSupportedError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))
    except ExchangePairIntegrityError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


# --- Expense Categories ---


@router.post(
    "/categories",
    response={
        HTTPStatus.CREATED: ExpenseCategoryResponseSchema,
        HTTPStatus.CONFLICT: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
    },
    summary="Create a new expense category",
)
def create_expense_category(request, payload: CreateExpenseCategoryRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_create_expense_category_use_case()
    try:
        result = uc.execute(
            CreateExpenseCategoryCommand(
                user_id=user_id,
                name=payload.name,
                parent_category_id=payload.parent_category_id,
                is_fixed_expense=payload.is_fixed_expense,
                default_amount_usd=payload.default_amount_usd,
            )
        )
        return HTTPStatus.CREATED, result.model_dump()
    except ExpenseCategoryAlreadyExistsError as exc:
        return HTTPStatus.CONFLICT, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))


@router.get(
    "/categories",
    response=list[ExpenseCategoryResponseSchema],
    summary="List all expense categories for the current user",
)
def list_expense_categories(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return []
    user_id = UUID(user_id_str)
    uc = get_expense_categories_use_case()
    results = uc.execute(GetExpenseCategoriesQuery(user_id=user_id))
    return [r.model_dump() for r in results]


@router.delete(
    "/categories/{category_id}",
    response={
        HTTPStatus.NO_CONTENT: None,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.CONFLICT: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Delete an unused expense category",
)
def delete_expense_category(request, category_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        get_delete_expense_category_use_case().execute(UUID(user_id_str), category_id)
        return HTTPStatus.NO_CONTENT, None
    except ExpenseCategoryNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except PlannedItemNotFoundError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except ExpenseCategoryInUseError as exc:
        return HTTPStatus.CONFLICT, ErrorResponse(detail=str(exc))


# --- Expenses ---


@router.post(
    "/expenses/register",
    response={
        HTTPStatus.CREATED: ExpenseRegisteredResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Register an expense transaction",
)
def register_expense(request, expense_data: RegisterExpenseRequest = Body(...)):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_register_expense_use_case()
    try:
        result = uc.execute(
            RegisterExpenseCommand(
                user_id=user_id,
                account_id=expense_data.account_id,
                category_name=expense_data.category_name,
                category_id=expense_data.category_id,
                amount=expense_data.amount,
                currency=expense_data.currency,
                exchange_rate=expense_data.exchange_rate or Decimal("1"),
                date=expense_data.date,
                description=expense_data.description,
                notes=expense_data.notes,
                budget_plan_id=expense_data.budget_plan_id,
                planned_item_id=expense_data.planned_item_id,
            )
        )
        if expense_data.budget_plan_id is not None:
            from infrastructure.notifications.budget import notify_budget_overrun

            notify_budget_overrun(
                user_id,
                expense_data.budget_plan_id,
                result.category_id,
                expense_data.planned_item_id,
            )
        try:
            from domain.entities.notifications import NotificationType
            from infrastructure.di import get_create_notification_use_case
            from infrastructure.repositories.finance import DjangoAccountRepository

            create_notification = get_create_notification_use_case()
            if expense_data.budget_plan_id is None:
                create_notification.execute(
                    user_id=user_id,
                    type=NotificationType.EXPENSE_UNBUDGETED,
                    title="Gasto sin presupuesto",
                    body="Este gasto todavía no está asociado a un presupuesto.",
                    data={"destination": "transaction", "transaction_id": str(result.transaction_id)},
                )
            account = DjangoAccountRepository().get_by_id(expense_data.account_id)
            if account is not None:
                balance = Decimal(account.current_balance.get(expense_data.currency, "0"))
                if balance < 0:
                    create_notification.execute(
                        user_id=user_id,
                        type=NotificationType.ACCOUNT_NEGATIVE,
                        title="Cuenta con saldo negativo",
                        body=f"La cuenta {account.name} quedó con saldo negativo después de este gasto.",
                        data={"destination": "account", "account_id": str(account.id)},
                    )
        except Exception:
            # Notifications must never make an already registered expense fail.
            pass
        return HTTPStatus.CREATED, result.model_dump()
    except AccountNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except ExpenseCategoryNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except MissingMarketRateError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


# --- Savings Goals ---


@router.post(
    "/savings/goals",
    response={
        HTTPStatus.CREATED: SavingsGoalResponseSchema,
    },
    summary="Create a new savings goal",
)
def create_savings_goal(request, payload: CreateSavingsGoalRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_create_savings_goal_use_case()
    result = uc.execute(
        CreateSavingsGoalCommand(
            user_id=user_id,
            motive=payload.motive,
            target_amount_usd=payload.target_amount_usd,
            expected_monthly_contribution=payload.expected_monthly_contribution,
        )
    )
    return HTTPStatus.CREATED, result.model_dump()


@router.get(
    "/savings/goals",
    response=list[SavingsGoalSummaryResponseSchema],
    summary="List all savings goals for the current user",
)
def list_savings_goals(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return []
    user_id = UUID(user_id_str)
    uc = get_savings_goals_use_case()
    results = uc.execute(GetSavingsGoalsQuery(user_id=user_id))
    return [r.model_dump() for r in results]


@router.post(
    "/savings/deposits",
    response={
        HTTPStatus.CREATED: SavingsDepositResponseSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Deposit VES, USD, or USDT into a savings goal",
)
def deposit_to_savings(request, payload: DepositToSavingsRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_deposit_to_savings_use_case()
    try:
        result = uc.execute(
            DepositToSavingsCommand(
                user_id=user_id,
                goal_id=payload.goal_id,
                account_id=payload.account_id,
                amount=payload.amount,
                currency=payload.currency,
                date=payload.date,
                notes=payload.notes,
                budget_plan_id=payload.budget_plan_id,
                planned_item_id=payload.planned_item_id,
            )
        )
        return HTTPStatus.CREATED, result.model_dump()
    except SavingsGoalNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except (SavingsDepositCurrencyError, InvalidMoneyAmountError, MissingMarketRateError) as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.post(
    "/savings/withdrawals",
    response={
        HTTPStatus.CREATED: SavingsDepositResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Withdraw funds from a savings goal into an account",
)
def withdraw_from_savings(request, payload: WithdrawFromSavingsRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        result = get_withdraw_from_savings_use_case().execute(
            WithdrawFromSavingsCommand(
                user_id=UUID(user_id_str),
                goal_id=payload.goal_id,
                account_id=payload.account_id,
                amount=payload.amount,
                currency=payload.currency,
                date=payload.date,
                notes=payload.notes,
            )
        )
        return HTTPStatus.CREATED, result.model_dump()
    except SavingsGoalNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except (
        SavingsGoalInsufficientFundsError,
        SavingsGoalNotCompletedError,
        SavingsDepositCurrencyError,
        InvalidMoneyAmountError,
        MissingMarketRateError,
    ) as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.post(
    "/savings/goals/use-for-expense",
    response={
        HTTPStatus.CREATED: ExpenseRegisteredResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Release savings goal funds and register an expense atomically",
)
def use_savings_for_expense(request, payload: UseSavingsForExpenseRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        result = get_use_savings_for_expense_use_case().execute(
            UseSavingsForExpenseCommand(
                user_id=UUID(user_id_str),
                goal_id=payload.goal_id,
                account_id=payload.account_id,
                category_name=payload.category_name,
                amount=payload.amount,
                currency=payload.currency,
                date=payload.date,
                description=payload.description,
                notes=payload.notes,
            )
        )
        return HTTPStatus.CREATED, result.model_dump()
    except (SavingsGoalNotFoundError, AccountNotFoundError, ExpenseCategoryNotFoundError) as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except AccountAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except (
        SavingsGoalInsufficientFundsError,
        InvalidMoneyAmountError,
        MissingMarketRateError,
        InvalidCurrencyExchangeError,
    ) as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.put(
    "/savings/goals/{goal_id}",
    response={
        HTTPStatus.OK: SavingsGoalSummaryResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
    },
    summary="Edit a savings goal (motive, target amount, expected monthly contribution)",
)
def edit_savings_goal(request, goal_id: UUID, payload: EditSavingsGoalRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_edit_savings_goal_use_case()
    try:
        result = uc.execute(
            EditSavingsGoalCommand(
                user_id=user_id,
                goal_id=goal_id,
                motive=payload.motive,
                target_amount_usd=payload.target_amount_usd,
                expected_monthly_contribution=payload.expected_monthly_contribution,
            )
        )
        return HTTPStatus.OK, result.model_dump()
    except SavingsGoalNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))


@router.get(
    "/savings/goals/{goal_id}/contributions",
    response=list[SavingsDepositContributionSchema],
    summary="Get all contributions/deposits for a specific savings goal",
)
def get_savings_goal_contributions(request, goal_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return []
    user_id = UUID(user_id_str)
    uc = get_savings_goal_contributions_use_case()
    try:
        results = uc.execute(goal_id, user_id)
        return [r.model_dump() for r in results]
    except SavingsGoalNotFoundError:
        return []


@router.delete(
    "/savings/deposits/{deposit_id}",
    response={
        HTTPStatus.OK: SavingsDepositDeletedResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Delete a savings deposit by ID",
)
def delete_savings_deposit(request, deposit_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_delete_savings_deposit_use_case()
    try:
        uc.execute(DeleteSavingsDepositCommand(user_id=user_id, deposit_id=deposit_id))
        return HTTPStatus.OK, {"deposit_id": deposit_id, "deleted": True}
    except SavingsDepositNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except SavingsDepositAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))


# ─────────────────────────────────────────────
# Sprint 3 — Budget Plan
# ─────────────────────────────────────────────


@router.post(
    "/budget",
    response={
        HTTPStatus.CREATED: BudgetPlanCreatedSchema,
        HTTPStatus.CONFLICT: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Create a monthly budget plan (B2)",
)
def create_budget_plan(request, payload: CreateBudgetPlanRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_create_budget_plan_use_case()
    try:
        result = uc.execute(
            CreateBudgetPlanCommand(
                user_id=user_id,
                year=payload.year,
                month=payload.month,
                budget_usd=payload.budget_usd,
                income_usd=payload.income_usd,
                period_type=payload.period_type,
                biweekly_period=payload.biweekly_period,
                funding_reference_year=payload.funding_reference_year,
                funding_reference_month=payload.funding_reference_month,
            )
        )
        return HTTPStatus.CREATED, result.model_dump()
    except BudgetPlanAlreadyExistsError as exc:
        return HTTPStatus.CONFLICT, ErrorResponse(detail=str(exc))
    except InvalidBudgetPeriodError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))
    except InvalidBudgetFundingReferenceError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.get(
    "/budget/plans",
    response=list[BudgetPlanCreatedSchema],
    summary="List the current user's budget plans ordered by target period",
)
def list_budget_plans(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    plans = get_budget_plan_repository().list_by_user(user_id)
    return [
        BudgetPlanCreatedSchema(
            plan_id=plan.id,
            user_id=plan.user_id,
            year=plan.year,
            month=plan.month,
            budget_usd=plan.budget_usd,
            income_usd=plan.income_usd,
            period_type=plan.period_type,
            biweekly_period=plan.biweekly_period,
            funding_reference_year=plan.funding_reference_year,
            funding_reference_month=plan.funding_reference_month,
        )
        for plan in plans
    ]


@router.delete(
    "/budget/{plan_id}",
    response={
        HTTPStatus.NO_CONTENT: None,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Delete a budget plan without realized movements",
)
def delete_budget_plan(request, plan_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        get_delete_budget_plan_use_case().execute(
            DeleteBudgetPlanCommand(user_id=UUID(user_id_str), plan_id=plan_id)
        )
        return HTTPStatus.NO_CONTENT, None
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except BudgetPlanHasTransactionsError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.patch(
    "/budget/{plan_id}",
    response={
        HTTPStatus.OK: BudgetPlanCreatedSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Update an active budget amount",
)
def update_budget_plan(request, plan_id: UUID, payload: UpdateBudgetPlanRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        result = get_update_budget_plan_use_case().execute(
            UpdateBudgetPlanCommand(
                user_id=UUID(user_id_str),
                plan_id=plan_id,
                budget_usd=payload.budget_usd,
            )
        )
        return HTTPStatus.OK, result.model_dump()
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except (BudgetPlanClosedError, InvalidMoneyAmountError) as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.post(
    "/budget/{plan_id}/funding",
    response={
        HTTPStatus.CREATED: BudgetFundingResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Add a USD funding allocation to a budget plan",
)
def add_budget_funding(request, plan_id: UUID, payload: AddBudgetFundingRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        result = get_add_budget_funding_use_case().execute(
            AddBudgetFundingCommand(
                user_id=UUID(user_id_str),
                plan_id=plan_id,
                amount_usd=payload.amount_usd,
                source=payload.source,
                note=payload.note,
            )
        )
        return HTTPStatus.CREATED, result.model_dump()
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except InvalidMoneyAmountError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.put(
    "/budget/{plan_id}/funding/{allocation_id}",
    response={
        HTTPStatus.OK: BudgetFundingResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Update a USD funding allocation before period close",
)
def update_budget_funding(
    request, plan_id: UUID, allocation_id: UUID, payload: AddBudgetFundingRequest
):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        result = get_update_budget_funding_use_case().execute(
            UpdateBudgetFundingCommand(
                user_id=UUID(user_id_str),
                plan_id=plan_id,
                allocation_id=allocation_id,
                amount_usd=payload.amount_usd,
                source=payload.source,
                note=payload.note,
            )
        )
        return HTTPStatus.OK, result.model_dump()
    except BudgetFundingNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except InvalidMoneyAmountError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.delete(
    "/budget/{plan_id}/funding/{allocation_id}",
    response={
        HTTPStatus.NO_CONTENT: None,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Delete a USD funding allocation before period close",
)
def delete_budget_funding(request, plan_id: UUID, allocation_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        get_delete_budget_funding_use_case().execute(
            DeleteBudgetFundingCommand(
                user_id=UUID(user_id_str), plan_id=plan_id, allocation_id=allocation_id
            )
        )
        return HTTPStatus.NO_CONTENT, None
    except BudgetFundingNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))


@router.get(
    "/budget",
    response={
        HTTPStatus.OK: BudgetPlanDetailSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Get budget plan with planned vs actual breakdown (B3)",
)
def get_budget_plan(
    request,
    year: int = None,
    month: int = None,
    period_type: str = "monthly",
    biweekly_period: int = None,
):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    today = local_date()
    year = year or today.year
    month = month or today.month
    uc = get_get_budget_plan_use_case()
    try:
        result = uc.execute(
            GetBudgetPlanQuery(
                user_id=UUID(user_id_str),
                year=year,
                month=month,
                period_type=period_type,
                biweekly_period=biweekly_period,
            )
        )
        return HTTPStatus.OK, result.model_dump()
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))


@router.post(
    "/budget/{plan_id}/items",
    response={
        HTTPStatus.OK: PlannedItemSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Add or update a planned item in a budget plan (B4)",
)
def set_planned_item(request, plan_id: UUID, payload: SetPlannedItemRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_set_planned_item_use_case()
    try:
        result = uc.execute(
            SetPlannedItemCommand(
                user_id=user_id,
                plan_id=plan_id,
                category_id=payload.category_id,
                savings_goal_id=payload.savings_goal_id,
                planned_amount_usd=payload.planned_amount_usd,
                notes=payload.notes,
            )
        )
        from infrastructure.notifications.budget import notify_budget_overrun

        notify_budget_overrun(user_id, plan_id, payload.category_id)
        return HTTPStatus.OK, result.model_dump()
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except BudgetPlanClosedError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))
    except SavingsGoalNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))


@router.post(
    "/budget/{plan_id}/items/{item_id}/move",
    response={
        HTTPStatus.OK: PlannedItemSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Move a planned item to another budget plan",
)
def move_planned_item(request, plan_id: UUID, item_id: UUID, payload: MovePlannedItemRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        result = get_move_planned_item_use_case().execute(
            MovePlannedItemCommand(
                user_id=UUID(user_id_str),
                source_plan_id=plan_id,
                item_id=item_id,
                destination_plan_id=payload.destination_plan_id,
            )
        )
        return HTTPStatus.OK, result.model_dump()
    except (BudgetPlanNotFoundError, PlannedItemNotFoundError) as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except PlannedItemAlreadyExistsError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.delete(
    "/budget/{plan_id}/items/{category_id}",
    response={
        HTTPStatus.OK: dict,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Remove a planned item by category_id (B5)",
)
def delete_planned_item(request, plan_id: UUID, category_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_delete_planned_item_use_case()
    try:
        result = uc.execute(
            DeletePlannedItemCommand(user_id=user_id, plan_id=plan_id, category_id=category_id)
        )
        return HTTPStatus.OK, result
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except PlannedItemNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except PlannedItemAlreadyUsedError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.delete(
    "/budget/{plan_id}/planned-items/{item_id}",
    response={
        HTTPStatus.OK: dict,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
    },
    summary="Delete an unused planned budget item",
)
def delete_planned_item_by_id(request, plan_id: UUID, item_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        result = get_delete_planned_item_use_case().execute(
            DeletePlannedItemCommand(user_id=UUID(user_id_str), plan_id=plan_id, item_id=item_id)
        )
        return HTTPStatus.OK, result
    except (BudgetPlanNotFoundError, PlannedItemNotFoundError) as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except PlannedItemAlreadyUsedError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.delete(
    "/budget/{plan_id}/items/savings-bucket",
    response={
        HTTPStatus.OK: dict,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Remove the savings bucket planned item (category_id=null) (B5)",
)
def delete_savings_bucket_item(request, plan_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_delete_planned_item_use_case()
    try:
        result = uc.execute(
            DeletePlannedItemCommand(user_id=user_id, plan_id=plan_id, category_id=None)
        )
        return HTTPStatus.OK, result
    except (BudgetPlanNotFoundError, PlannedItemNotFoundError) as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except PlannedItemAlreadyUsedError as exc:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(detail=str(exc))


@router.post(
    "/budget/{plan_id}/copy-from-previous",
    response={
        HTTPStatus.OK: BudgetPlanCreatedSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Copy planned items from the previous month into this plan (B6)",
)
def copy_budget_plan_from_previous(request, plan_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_copy_budget_plan_use_case()
    try:
        result = uc.execute(CopyBudgetPlanCommand(user_id=user_id, plan_id=plan_id))
        return HTTPStatus.OK, result.model_dump()
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except BudgetPlanAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    except NoPreviousBudgetPlanError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))


@router.get(
    "/budget/summary",
    response={
        HTTPStatus.OK: BudgetVsActualSummarySchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Lightweight budget vs actual summary for the dashboard (B7)",
)
def get_budget_summary(request, year: int = None, month: int = None):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    today = local_date()
    year = year or today.year
    month = month or today.month
    uc = get_budget_vs_actual_summary_use_case()
    try:
        result = uc.execute(GetBudgetPlanQuery(user_id=UUID(user_id_str), year=year, month=month))
        return HTTPStatus.OK, result.model_dump()
    except BudgetPlanNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))


# ─────────────────────────────────────────────
# Sprint 5 — Savings Projections & Dashboard
# ─────────────────────────────────────────────


@router.get(
    "/savings/projection",
    response=list[SavingsProjectionSchema],
    summary="Projection for each active savings goal (SA1)",
)
def get_savings_projection(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return []

    uc = get_savings_projection_use_case()
    results = uc.execute(GetSavingsGoalsQuery(user_id=UUID(user_id_str)))
    return [r.model_dump() for r in results]


@router.get(
    "/savings/rate",
    response={
        HTTPStatus.OK: SavingsRateResponseSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Monthly savings rate for the last N months (SA4)",
)
def get_savings_rate(request, months: int = 6):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    uc = get_savings_rate_use_case()
    result = uc.execute(GetSavingsRateQuery(user_id=UUID(user_id_str), months=months))
    return HTTPStatus.OK, result.model_dump()


@router.get(
    "/savings/dashboard",
    response={
        HTTPStatus.OK: SavingsDashboardSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Aggregated savings dashboard widget data (SA2)",
)
def get_savings_dashboard(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    uc = get_savings_dashboard_use_case()
    result = uc.execute(GetSavingsGoalsQuery(user_id=UUID(user_id_str)))
    return HTTPStatus.OK, result.model_dump()


@router.post(
    "/savings/distribution",
    response={
        HTTPStatus.OK: SavingsDistributionResponseSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Define monthly savings distribution across goals (SA3)",
)
def create_savings_distribution(request, payload: CreateSavingsDistributionRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    user_id = UUID(user_id_str)
    uc = get_create_savings_distribution_use_case()
    try:
        result = uc.execute(
            CreateSavingsDistributionCommand(
                user_id=user_id,
                year=payload.year,
                month=payload.month,
                items=[
                    SavingsDistributionItemCommand(
                        goal_id=item.goal_id, planned_usd=item.planned_usd
                    )
                    for item in payload.items
                ],
            )
        )
        return HTTPStatus.OK, result.model_dump()
    except SavingsGoalNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))


@router.get(
    "/savings/distribution/suggest",
    response={
        HTTPStatus.OK: SuggestSavingsDistributionResponseSchema,
        HTTPStatus.BAD_REQUEST: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Suggest how to distribute a monthly savings budget (SA6)",
)
def suggest_savings_distribution(request, monthly_budget_usd: str):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    uc = get_suggest_savings_distribution_use_case()
    try:
        amount = Decimal(monthly_budget_usd)
    except (InvalidOperation, ValueError):
        return HTTPStatus.BAD_REQUEST, ErrorResponse(
            detail="El presupuesto mensual debe ser un monto decimal."
        )

    result = uc.execute(GetSavingsGoalsQuery(user_id=UUID(user_id_str)), monthly_budget_usd=amount)
    return HTTPStatus.OK, result.model_dump()


# ─────────────────────────────────────────────
# Sprint 6 — Dashboard Core
# ─────────────────────────────────────────────


@router.get(
    "/net-worth",
    response={
        HTTPStatus.OK: NetWorthSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Total net worth broken down by account type (DH2)",
)
def get_net_worth(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    uc = get_net_worth_use_case()
    result = uc.execute(UUID(user_id_str))
    return HTTPStatus.OK, result.model_dump()


@router.get(
    "/trend",
    response={
        HTTPStatus.OK: FinanceTrendSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Monthly income/expenses/savings trend for the last N months (DH3)",
)
def get_finance_trend(request, months: int = 6):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    uc = get_finance_trend_use_case()
    result = uc.execute(UUID(user_id_str), months=months)
    return HTTPStatus.OK, result.model_dump()


@router.get(
    "/expenses/breakdown",
    response={
        HTTPStatus.OK: ExpenseBreakdownSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Expense breakdown by category for a given month (DH4)",
)
def get_expense_breakdown(request, year: int = None, month: int = None):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    today = local_date()
    year = year or today.year
    month = month or today.month
    uc = get_expense_breakdown_use_case()
    result = uc.execute(UUID(user_id_str), year=year, month=month)
    return HTTPStatus.OK, result.model_dump()


@router.get(
    "/invoices/upcoming",
    response={
        HTTPStatus.OK: UpcomingInvoicesSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Upcoming unpaid invoices ordered by due date (DH5)",
)
def get_upcoming_invoices(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    uc = get_upcoming_invoices_use_case()
    result = uc.execute(UUID(user_id_str))
    return HTTPStatus.OK, result.model_dump()


@router.get(
    "/dashboard",
    response={
        HTTPStatus.OK: FinanceDashboardSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Main dashboard snapshot — all widgets in one call (DH1)",
)
def get_finance_dashboard(
    request,
    start_date: datetime.date = None,
    end_date: datetime.date = None,
):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    uc = get_finance_dashboard_use_case()
    try:
        result = uc.execute(UUID(user_id_str), start_date, end_date)
    except ValueError as exc:
        return HTTPStatus.BAD_REQUEST, ErrorResponse(detail=str(exc))
    return HTTPStatus.OK, result.model_dump()


# ─────────────────────────────────────────────
# Sprint 7 — Reports & Extensions
# ─────────────────────────────────────────────


@router.get(
    "/summary/current/extended",
    response={
        HTTPStatus.OK: ExtendedMonthlyFinancialSummarySchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Extended monthly summary with savings rate and budget execution % (DH9)",
)
def extended_monthly_financial_summary(request, year: int = None, month: int = None):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    today = local_date()
    year = year or today.year
    month = month or today.month
    user_id = UUID(user_id_str)

    summary_uc = get_monthly_financial_summary_use_case()
    summary = summary_uc.execute(
        GetMonthlyFinancialSummaryQuery(user_id=user_id, year=year, month=month)
    )

    rate_uc = get_savings_rate_use_case()
    rate_result = rate_uc.execute(GetSavingsRateQuery(user_id=user_id, months=1))
    savings_rate_pct = rate_result.months[0].rate_pct if rate_result.months else Decimal("0")

    budget_execution_pct = Decimal("0")
    try:
        budget_uc = get_budget_vs_actual_summary_use_case()
        budget_summary = budget_uc.execute(
            GetBudgetPlanQuery(user_id=user_id, year=year, month=month)
        )
        budget_execution_pct = budget_summary.pct_executed
    except BudgetPlanNotFoundError:
        pass

    goals_uc = get_savings_goals_use_case()
    goals = goals_uc.execute(GetSavingsGoalsQuery(user_id=user_id))
    active_count = sum(1 for g in goals if not g.is_completed)
    from infrastructure.django_app.models.finance import SavingsGoalModel

    completed_this_month = SavingsGoalModel.objects.filter(
        user_id=user_id,
        is_completed=True,
        updated_at__year=year,
        updated_at__month=month,
    ).count()

    return HTTPStatus.OK, {
        "year": summary.year,
        "month": summary.month,
        "total_income_usd": summary.total_income_usd,
        "total_expenses_usd": summary.total_expenses_usd,
        "total_savings_usd": summary.total_savings_usd,
        "budget_usd": summary.budget_usd,
        "balance_usd": summary.balance_usd,
        "savings_rate_pct": savings_rate_pct,
        "budget_execution_pct": budget_execution_pct,
        "goals_active_count": active_count,
        "goals_completed_this_month": completed_this_month,
    }


@router.get(
    "/reports/annual",
    response={
        HTTPStatus.OK: AnnualReportSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Annual report: monthly breakdown + peak months (DH7)",
)
def get_annual_report(request, year: int = None):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    year = year or local_date().year
    uc = get_annual_report_use_case()
    result = uc.execute(UUID(user_id_str), year=year)
    return HTTPStatus.OK, result.model_dump()


@router.get(
    "/reports/range",
    response={
        HTTPStatus.OK: DateRangeReportSchema,
        HTTPStatus.BAD_REQUEST: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Generate a report for a custom date range of up to one year",
)
def get_date_range_report(
    request,
    start_date: datetime.date,
    end_date: datetime.date,
    currency: Currency = Currency.USD,
):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        result = get_date_range_report_use_case().execute(
            DateRangeReportQuery(
                user_id=UUID(user_id_str),
                start_date=start_date,
                end_date=end_date,
                currency=currency,
            )
        )
        return HTTPStatus.OK, result.model_dump()
    except InvalidDateRangeError as exc:
        return HTTPStatus.BAD_REQUEST, ErrorResponse(detail=str(exc))


@router.get(
    "/reports/range.pdf",
    summary="Download the custom date-range financial report as PDF",
)
def download_date_range_report_pdf(
    request,
    start_date: datetime.date,
    end_date: datetime.date,
    currency: Currency = Currency.USD,
):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    try:
        report = get_date_range_report_use_case().execute(
            DateRangeReportQuery(
                user_id=UUID(user_id_str),
                start_date=start_date,
                end_date=end_date,
                currency=currency,
            )
        )
        from infrastructure.reporting.pdf import render_date_range_report_pdf

        pdf = render_date_range_report_pdf(report)
        response = HttpResponse(pdf, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="financial-report-{start_date}-to-{end_date}.pdf"'
        )
        return response
    except InvalidDateRangeError as exc:
        return HTTPStatus.BAD_REQUEST, ErrorResponse(detail=str(exc))


@router.get(
    "/cashflow/calendar",
    response={
        HTTPStatus.OK: CashflowCalendarSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Daily cashflow for a given month (DH8)",
)
def get_cashflow_calendar(request, year: int = None, month: int = None):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    today = local_date()
    year = year or today.year
    month = month or today.month
    uc = get_cashflow_calendar_use_case()
    result = uc.execute(UUID(user_id_str), year=year, month=month)
    return HTTPStatus.OK, result.model_dump()


# ─────────────────────────────────────────────────────────────────────────────
# DH10 — User exchange rates
# ─────────────────────────────────────────────────────────────────────────────


@router.get(
    "/exchange-rates",
    response={HTTPStatus.OK: list[ExchangeRateSchema], HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="List user-configured exchange rates (all months)",
)
def list_exchange_rates(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    uc = get_user_exchange_rate_use_case()
    rates = uc.list(UUID(user_id_str))
    return HTTPStatus.OK, [r.model_dump() for r in rates]


@router.put(
    "/exchange-rates",
    response={
        HTTPStatus.OK: ExchangeRateSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Set (upsert) exchange rate for a given year/month",
)
def set_exchange_rate(request, payload: SetExchangeRateRequest):
    from application.use_cases.finance.set_user_exchange_rate import SetUserExchangeRateCommand

    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    uc = get_set_user_exchange_rate_use_case()
    result = uc.execute(
        SetUserExchangeRateCommand(
            user_id=UUID(user_id_str),
            year=payload.year,
            month=payload.month,
            usd_ves=payload.usd_ves,
        )
    )
    return HTTPStatus.OK, result.model_dump()


# ─────────────────────────────────────────────────────────────────────────────
# F10 — Recurring transactions
# ─────────────────────────────────────────────────────────────────────────────


@router.get(
    "/recurring",
    response={
        HTTPStatus.OK: list[RecurringTransactionSchema],
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="List recurring transaction definitions",
)
def list_recurring_transactions(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    uc = get_list_recurring_transactions_use_case()
    rts = uc.execute(UUID(user_id_str))
    return HTTPStatus.OK, [r.model_dump() for r in rts]


@router.post(
    "/recurring",
    response={
        HTTPStatus.CREATED: RecurringTransactionSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.NOT_FOUND: ErrorResponse,
    },
    summary="Create a recurring transaction definition",
)
def create_recurring_transaction(request, payload: CreateRecurringTransactionRequest):
    from application.use_cases.finance.create_recurring_transaction import (
        CreateRecurringTransactionCommand,
    )

    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    uc = get_create_recurring_transaction_use_case()
    try:
        result = uc.execute(
            CreateRecurringTransactionCommand(
                user_id=UUID(user_id_str),
                account_id=payload.account_id,
                type=payload.type,
                amount=payload.amount,
                currency=payload.currency,
                description=payload.description,
                frequency=payload.frequency,
                day=payload.day,
                category_id=payload.category_id,
            )
        )
    except AccountNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    return HTTPStatus.CREATED, result.model_dump()


@router.delete(
    "/recurring/{rt_id}",
    response={
        HTTPStatus.OK: RecurringTransactionDeletedSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
    },
    summary="Delete a recurring transaction definition",
)
def delete_recurring_transaction(request, rt_id: UUID):
    from application.use_cases.finance.delete_recurring_transaction import (
        DeleteRecurringTransactionCommand,
    )

    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    uc = get_delete_recurring_transaction_use_case()
    try:
        uc.execute(DeleteRecurringTransactionCommand(user_id=UUID(user_id_str), rt_id=rt_id))
    except RecurringTransactionNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail=str(exc))
    except RecurringTransactionAccessForbiddenError as exc:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail=str(exc))
    return HTTPStatus.OK, RecurringTransactionDeletedSchema(id=rt_id)


@router.post(
    "/recurring/execute",
    response={
        HTTPStatus.OK: ExecuteRecurringResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Manually trigger generation of due recurring transactions",
)
def execute_recurring_transactions(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    uc = get_execute_recurring_transactions_use_case()
    created, skipped = uc.execute(local_date())
    return HTTPStatus.OK, ExecuteRecurringResponse(created=created, skipped=skipped)


# ─────────────────────────────────────────────
# DB7 — Monthly snapshots
# ─────────────────────────────────────────────


@router.post(
    "/snapshots/generate",
    response={
        HTTPStatus.OK: MonthlySnapshotSchema,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Generate (or refresh) a monthly financial snapshot",
)
def generate_monthly_snapshot(request, payload: GenerateSnapshotRequest):
    """Materialise aggregated financials for the given year/month into the snapshot cache.

    Idempotent — safe to call multiple times for the same period.
    Intended for back-filling past months or manual correction.
    """
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    uc = get_generate_monthly_snapshot_use_case()
    snapshot = uc.execute(
        user_id=UUID(user_id_str),
        year=payload.year,
        month=payload.month,
    )
    return HTTPStatus.OK, MonthlySnapshotSchema(
        year=snapshot.year,
        month=snapshot.month,
        income_usd=snapshot.income_usd,
        expenses_usd=snapshot.expenses_usd,
        savings_usd=snapshot.savings_usd,
        net_worth_usd=snapshot.net_worth_usd,
        computed_at=snapshot.computed_at,
    )


# BL3 — Reference market rates


@router.get(
    "/market-rates/latest",
    response={HTTPStatus.OK: list[MarketRateSchema], HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="Get latest reference market rates (BCV)",
)
def get_latest_market_rates(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")

    uc = get_latest_market_rates_use_case()
    rates = uc.execute()
    return HTTPStatus.OK, [
        MarketRateSchema(
            source=r.source.value,
            currency_pair=r.currency_pair,
            rate=r.rate,
            fetched_at=r.fetched_at,
            status=r.status,
            error=r.error,
        )
        for r in rates
    ]


# BL2 — Debt endpoints


def _debt_to_schema(d) -> DebtSchema:
    return DebtSchema(
        id=d.id,
        creditor=d.creditor,
        type=d.type,
        currency=d.currency,
        original_amount=d.original_amount,
        outstanding_balance=d.outstanding_balance,
        interest_rate=d.interest_rate,
        description=d.description,
        due_date=d.due_date,
        status=d.status,
        created_at=d.created_at,
        updated_at=d.updated_at,
    )


@router.post(
    "/debts",
    response={HTTPStatus.CREATED: DebtSchema, HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="Register a new debt",
)
def register_debt(request, payload: DebtCreateRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    from uuid import UUID

    user_id = UUID(user_id_str)
    uc = get_register_debt_use_case()
    debt = uc.execute(
        user_id=user_id,
        creditor=payload.creditor,
        type=payload.type,
        currency=payload.currency,
        original_amount=payload.original_amount,
        interest_rate=payload.interest_rate,
        description=payload.description,
        due_date=payload.due_date,
    )
    return HTTPStatus.CREATED, _debt_to_schema(debt)


@router.get(
    "/debts",
    response={HTTPStatus.OK: list[DebtSchema], HTTPStatus.UNAUTHORIZED: ErrorResponse},
    summary="List all debts for the authenticated user",
)
def list_debts(request):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    from uuid import UUID

    user_id = UUID(user_id_str)
    debts = get_get_debts_by_user_use_case().execute(user_id)
    return HTTPStatus.OK, [_debt_to_schema(d) for d in debts]


@router.delete(
    "/debts/{debt_id}",
    response={
        HTTPStatus.NO_CONTENT: None,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Delete a debt",
)
def delete_debt(request, debt_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    from uuid import UUID as _UUID

    user_id = _UUID(user_id_str)
    try:
        get_delete_debt_use_case().execute(debt_id, user_id)
        return HTTPStatus.NO_CONTENT, None
    except DebtNotFoundError:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail="No se encontró la deuda.")
    except DebtNotOwnedByUserError:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail="Access forbidden.")


@router.post(
    "/debts/{debt_id}/payments",
    response={
        HTTPStatus.CREATED: DebtPaymentSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.CONFLICT: ErrorResponse,
        HTTPStatus.UNPROCESSABLE_ENTITY: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Register a payment against a debt",
)
def register_debt_payment(request, debt_id: UUID, payload: DebtPaymentCreateRequest):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    from uuid import UUID as _UUID

    user_id = _UUID(user_id_str)
    try:
        payment = get_register_debt_payment_use_case().execute(
            debt_id=debt_id,
            user_id=user_id,
            amount=payload.amount,
            payment_date=payload.payment_date,
            note=payload.note,
        )
        return HTTPStatus.CREATED, DebtPaymentSchema(
            id=payment.id,
            debt_id=payment.debt_id,
            amount=payment.amount,
            payment_date=payment.payment_date,
            note=payment.note,
            created_at=payment.created_at,
        )
    except DebtNotFoundError:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail="No se encontró la deuda.")
    except DebtAlreadyPaidError:
        return HTTPStatus.CONFLICT, ErrorResponse(detail="La deuda ya está pagada.")
    except DebtPaymentExceedsBalanceError:
        return HTTPStatus.UNPROCESSABLE_ENTITY, ErrorResponse(
            detail="Payment exceeds outstanding balance."
        )
    except DebtNotOwnedByUserError:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail="Access forbidden.")


@router.get(
    "/debts/{debt_id}/payments",
    response={
        HTTPStatus.OK: list[DebtPaymentSchema],
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="List payments for a debt",
)
def list_debt_payments(request, debt_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    from infrastructure.repositories.finance import DjangoDebtPaymentRepository

    payments = DjangoDebtPaymentRepository().list_by_debt(debt_id)
    return HTTPStatus.OK, [
        DebtPaymentSchema(
            id=p.id,
            debt_id=p.debt_id,
            amount=p.amount,
            payment_date=p.payment_date,
            note=p.note,
            created_at=p.created_at,
        )
        for p in payments
    ]


@router.delete(
    "/debts/{debt_id}/payments/{payment_id}",
    response={
        HTTPStatus.NO_CONTENT: None,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Delete a debt payment and restore outstanding balance",
)
def delete_debt_payment(request, debt_id: UUID, payment_id: UUID):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    from uuid import UUID as _UUID

    user_id = _UUID(user_id_str)
    try:
        get_delete_debt_payment_use_case().execute(payment_id, user_id)
        return HTTPStatus.NO_CONTENT, None
    except DebtPaymentNotFoundError:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail="Payment not found.")
    except DebtNotOwnedByUserError:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail="Access forbidden.")


@router.get(
    "/debts/{debt_id}/projection",
    response={
        HTTPStatus.OK: DebtProjectionSchema,
        HTTPStatus.NOT_FOUND: ErrorResponse,
        HTTPStatus.FORBIDDEN: ErrorResponse,
        HTTPStatus.UNAUTHORIZED: ErrorResponse,
    },
    summary="Get compound-interest projection for a debt (default: 12 months)",
)
def get_debt_projection(request, debt_id: UUID, months: int = 12):
    user_id_str = request.session.get("user_id")
    if not user_id_str:
        return HTTPStatus.UNAUTHORIZED, ErrorResponse(detail="Inicia sesión para continuar.")
    from uuid import UUID as _UUID

    from infrastructure.repositories.finance import DjangoDebtRepository

    user_id = _UUID(user_id_str)
    try:
        uc = get_get_debt_projection_use_case()
        raw_items = uc.execute(debt_id, user_id, months)
        debt = DjangoDebtRepository().get_by_id(debt_id)
        if debt is None:
            return HTTPStatus.NOT_FOUND, ErrorResponse(detail="No se encontró la deuda.")
        projection_items = [
            DebtProjectionItemSchema(
                month=item["month"],
                year=item["year"],
                month_number=item["month_number"],
                opening_balance=item["opening_balance"],
                interest_accrued=item["interest_accrued"],
                closing_balance=item["closing_balance"],
            )
            for item in raw_items
        ]
        return HTTPStatus.OK, DebtProjectionSchema(
            debt_id=debt_id,
            creditor=debt.creditor,
            currency=debt.currency,
            items=projection_items,
        )
    except DebtNotFoundError:
        return HTTPStatus.NOT_FOUND, ErrorResponse(detail="No se encontró la deuda.")
    except DebtNotOwnedByUserError:
        return HTTPStatus.FORBIDDEN, ErrorResponse(detail="Access forbidden.")
