"""BL3 — Unit tests for GetLatestMarketRatesUseCase."""

from datetime import UTC, datetime
from decimal import Decimal

from application.use_cases.finance.get_latest_market_rates import GetLatestMarketRatesUseCase
from domain.entities.finance import MarketRate, RateSource
from domain.repositories.finance import MarketRateRepository


class FakeMarketRateRepository(MarketRateRepository):
    def __init__(self) -> None:
        self._store: list[MarketRate] = []

    def save(self, rate: MarketRate) -> None:
        self._store.append(rate)

    def get_latest(self, source: RateSource, currency_pair: str) -> MarketRate | None:
        matches = [
            r for r in self._store if r.source == source and r.currency_pair == currency_pair
        ]
        if not matches:
            return None
        return max(matches, key=lambda r: r.fetched_at)

    def list_latest_all(self) -> list[MarketRate]:
        seen: dict[tuple, MarketRate] = {}
        for rate in self._store:
            key = (rate.source, rate.currency_pair)
            if key not in seen or rate.fetched_at > seen[key].fetched_at:
                seen[key] = rate
        return list(seen.values())

    def delete_older_than(self, cutoff: datetime) -> int:
        before = len(self._store)
        self._store = [r for r in self._store if r.fetched_at >= cutoff]
        return before - len(self._store)


_NOW = datetime(2026, 7, 4, 12, 0, tzinfo=UTC)


class TestGetLatestMarketRatesUseCase:
    def test_returns_empty_when_no_rates(self) -> None:
        repo = FakeMarketRateRepository()
        uc = GetLatestMarketRatesUseCase(repo)
        assert uc.execute() == []

    def test_returns_single_rate(self) -> None:
        repo = FakeMarketRateRepository()
        repo.save(
            MarketRate(
                source=RateSource.BCV,
                currency_pair="USD/VES",
                rate=Decimal("60.50"),
                fetched_at=_NOW,
            )
        )
        result = GetLatestMarketRatesUseCase(repo).execute()
        assert len(result) == 1
        assert result[0].currency_pair == "USD/VES"
        assert result[0].rate == Decimal("60.50")
        assert result[0].source == RateSource.BCV

    def test_returns_multiple_pairs(self) -> None:
        repo = FakeMarketRateRepository()
        repo.save(
            MarketRate(
                source=RateSource.BCV,
                currency_pair="USD/VES",
                rate=Decimal("60.50"),
                fetched_at=_NOW,
            )
        )
        repo.save(
            MarketRate(
                source=RateSource.BCV,
                currency_pair="EUR/VES",
                rate=Decimal("66.80"),
                fetched_at=_NOW,
            )
        )
        result = GetLatestMarketRatesUseCase(repo).execute()
        assert len(result) == 2
        assert {r.currency_pair for r in result} == {"USD/VES", "EUR/VES"}
