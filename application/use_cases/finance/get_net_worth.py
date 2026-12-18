from decimal import Decimal
from uuid import UUID

from application.dtos.finance import NetWorthBreakdownItem, NetWorthResponse
from domain.entities.finance import AccountType, RateSource
from domain.repositories.finance import AccountRepository, DebtRepository, MarketRateRepository


class GetNetWorthUseCase:
    """Sum all account balances minus USD/USDT liabilities (BL2). Breakdown by account type."""

    def __init__(
        self,
        account_repo: AccountRepository,
        debt_repo: DebtRepository,
        market_rate_repo: MarketRateRepository | None = None,
    ) -> None:
        self._repo = account_repo
        self._debt_repo = debt_repo
        self._market_rate_repo = market_rate_repo

    def execute(self, user_id: UUID, bcv_rate: Decimal | None = None) -> NetWorthResponse:
        accounts = self._repo.list_by_user(user_id)
        gross_assets_usd = Decimal("0")
        by_type: dict[str, Decimal] = {
            AccountType.CASH.value: Decimal("0"),
            AccountType.BANK.value: Decimal("0"),
            AccountType.WALLET.value: Decimal("0"),
        }
        items = []
        if bcv_rate is None and self._market_rate_repo is not None:
            market_rate = self._market_rate_repo.get_latest(RateSource.BCV, "USD/VES")
            if market_rate is not None and market_rate.rate is not None and market_rate.rate > 0:
                bcv_rate = market_rate.rate

        for account in accounts:
            account_total_usd = Decimal("0")
            for currency, balance_str in account.current_balance.items():
                balance = Decimal(balance_str)
                # USD and USDT are treated as 1:1. VES is converted with the
                # latest persisted BCV USD/VES rate, matching transaction snapshots.
                if currency in ("USD", "USDT"):
                    account_total_usd += balance
                elif currency == "VES" and bcv_rate is not None:
                    account_total_usd += balance / bcv_rate

            gross_assets_usd += account_total_usd
            by_type[account.type.value] = (
                by_type.get(account.type.value, Decimal("0")) + account_total_usd
            )
            items.append(
                NetWorthBreakdownItem(
                    account_id=account.id,
                    name=account.name,
                    type=account.type,
                    balances=account.current_balance,
                    usd_equivalent=account_total_usd,
                )
            )

        # BL2: subtract USD/USDT outstanding debts (non-USD excluded per ADR-006)
        active_debts = self._debt_repo.list_active_by_user(user_id)
        liabilities_usd = sum(
            (d.outstanding_balance for d in active_debts if d.currency in ("USD", "USDT")),
            Decimal("0"),
        )

        return NetWorthResponse(
            total_usd=gross_assets_usd - liabilities_usd,
            gross_assets_usd=gross_assets_usd,
            liabilities_usd=liabilities_usd,
            cash_usd=by_type[AccountType.CASH.value],
            bank_usd=by_type[AccountType.BANK.value],
            wallet_usd=by_type[AccountType.WALLET.value],
            accounts=items,
        )
