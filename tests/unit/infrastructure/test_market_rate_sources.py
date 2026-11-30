from decimal import Decimal
from typing import Any
from unittest.mock import patch

from infrastructure.tasks.finance import fetch_market_rates_task


def test_bcv_uses_single_official_quotes_for_both_currencies() -> None:
    def response(url: str, params: dict[str, str] | None = None) -> Any:
        if url.endswith("/oficial"):
            return {"promedio": 100, "fuente": "oficial"}
        return [{"promedio": 100, "fuente": "oficial"}]

    with (
        patch("infrastructure.tasks.finance._fetch_json", side_effect=response) as fetch,
        patch("infrastructure.tasks.finance._binance_p2p_rate", return_value=Decimal("105")),
        patch("infrastructure.repositories.finance.DjangoMarketRateRepository") as repo,
        patch("infrastructure.tasks.finance._notify_users_rates_updated", return_value=1) as notify,
    ):
        repo.return_value.delete_older_than.return_value = 0
        result = fetch_market_rates_task.run()
    assert result["errors"] == []
    assert result["notified"] == 1
    notify.assert_called_once()
    assert {call.args[0] for call in fetch.call_args_list} == {
        "https://ve.dolarapi.com/v1/dolares/oficial",
        "https://ve.dolarapi.com/v1/euros/oficial",
    }
    assert "EUR/VES" in result["fetched"]
