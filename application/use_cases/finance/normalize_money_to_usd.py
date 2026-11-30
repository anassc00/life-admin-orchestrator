from decimal import ROUND_HALF_UP, Decimal

from application.dtos.finance import NormalizedMoneyResponse, NormalizeMoneyToUsdCommand
from domain.entities.finance import ConversionSource, Currency, MoneyConversion, RateSource
from domain.exceptions.finance import (
    InvalidMoneyAmountError,
    MissingMarketRateError,
    UnsupportedOperationalCurrencyError,
)
from domain.repositories.finance import MarketRateRepository


class NormalizeMoneyToUsdUseCase:
    """Resolve the persisted rate used to express a money value in USD."""

    _USD_SCALE = Decimal("0.000001")

    def __init__(self, market_rate_repo: MarketRateRepository) -> None:
        self._market_rate_repo = market_rate_repo

    def execute(self, command: NormalizeMoneyToUsdCommand) -> NormalizedMoneyResponse:
        if command.amount < 0:
            raise InvalidMoneyAmountError()

        if command.currency in (Currency.USD, Currency.USDT):
            conversion = MoneyConversion(
                original_amount=command.amount,
                original_currency=command.currency,
                amount_usd=self._round(command.amount),
                rate_to_usd=Decimal("1"),
                source=ConversionSource.FIXED_PARITY,
            )
            return NormalizedMoneyResponse.from_conversion(conversion)

        if command.currency is not Currency.VES:
            raise UnsupportedOperationalCurrencyError(str(command.currency))

        market_rate = self._market_rate_repo.get_latest(RateSource.BCV, "USD/VES")
        if market_rate is None or market_rate.rate is None or market_rate.rate <= 0:
            raise MissingMarketRateError("USD/VES")

        conversion = MoneyConversion(
            original_amount=command.amount,
            original_currency=command.currency,
            amount_usd=self._round(command.amount / market_rate.rate),
            rate_to_usd=self._round(Decimal("1") / market_rate.rate),
            source=ConversionSource.BCV,
            observed_at=market_rate.fetched_at,
        )
        return NormalizedMoneyResponse.from_conversion(conversion)

    @classmethod
    def _round(cls, value: Decimal) -> Decimal:
        return value.quantize(cls._USD_SCALE, rounding=ROUND_HALF_UP)
