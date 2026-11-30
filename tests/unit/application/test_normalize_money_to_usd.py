from datetime import UTC, datetime
from decimal import Decimal

import pytest

from application.dtos.finance import NormalizeMoneyToUsdCommand
from application.use_cases.finance.normalize_money_to_usd import NormalizeMoneyToUsdUseCase
from domain.entities.finance import ConversionSource, Currency, MarketRate, RateSource
from domain.exceptions.finance import MissingMarketRateError
from domain.repositories.finance import MarketRateRepository


class FakeMarketRateRepository(MarketRateRepository):
    def __init__(self, rates: list[MarketRate] | None = None) -> None:
        self.rates = rates or []

    def save(self, rate: MarketRate) -> None:
        self.rates.append(rate)

    def get_latest(self, source: RateSource, currency_pair: str) -> MarketRate | None:
        matches = [
            r for r in self.rates if r.source == source and r.currency_pair == currency_pair
        ]
        return max(matches, key=lambda r: r.fetched_at) if matches else None

    def list_latest_all(self) -> list[MarketRate]:
        return self.rates

    def delete_older_than(self, cutoff: datetime) -> int:
        return 0


def test_usd_and_usdt_use_fixed_parity() -> None:
    uc = NormalizeMoneyToUsdUseCase(FakeMarketRateRepository())

    usd = uc.execute(NormalizeMoneyToUsdCommand(amount=Decimal("10.25"), currency=Currency.USD))
    usdt = uc.execute(NormalizeMoneyToUsdCommand(amount=Decimal("8"), currency=Currency.USDT))

    assert usd.amount_usd == Decimal("10.250000")
    assert usdt.amount_usd == Decimal("8.000000")
    assert usd.rate_to_usd == Decimal("1")


def test_ves_uses_latest_persisted_bcv_rate() -> None:
    observed_at = datetime(2026, 11, 28, 14, 0, tzinfo=UTC)
    repo = FakeMarketRateRepository(
        [
            MarketRate(
                source=RateSource.BCV,
                currency_pair="USD/VES",
                rate=Decimal("400"),
                fetched_at=observed_at,
            )
        ]
    )

    result = NormalizeMoneyToUsdUseCase(repo).execute(
        NormalizeMoneyToUsdCommand(amount=Decimal("800"), currency=Currency.VES)
    )

    assert result.amount_usd == Decimal("2.000000")
    assert result.source == "bcv"
    assert result.observed_at == observed_at


def test_ves_fails_without_a_persisted_rate() -> None:
    with pytest.raises(MissingMarketRateError):
        NormalizeMoneyToUsdUseCase(FakeMarketRateRepository()).execute(
            NormalizeMoneyToUsdCommand(amount=Decimal("100"), currency=Currency.VES)
        )


def test_legacy_snapshot_source_is_readable() -> None:
    assert ConversionSource("legacy_exchange_rate") is ConversionSource.LEGACY_EXCHANGE_RATE
