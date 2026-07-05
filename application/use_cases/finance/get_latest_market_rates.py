"""BL3 — Retrieve the latest reference market rates for dashboard display."""

from domain.entities.finance import MarketRate
from domain.repositories.finance import MarketRateRepository


class GetLatestMarketRatesUseCase:
    def __init__(self, market_rate_repo: MarketRateRepository) -> None:
        self._repo = market_rate_repo

    def execute(self) -> list[MarketRate]:
        return self._repo.list_latest_all()
