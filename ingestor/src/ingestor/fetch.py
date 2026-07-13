"""Market data fetching via yfinance with retries."""

from __future__ import annotations

import pandas as pd
import yfinance as yf
from tenacity import retry, stop_after_attempt, wait_exponential

from ingestor.logging import get_logger

log = get_logger(__name__)


class FetchError(Exception):
    """Raised when price data cannot be fetched for a ticker."""


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=15),
    reraise=True,
)
def fetch_prices(ticker: str, history_days: int) -> pd.DataFrame:
    """Fetch daily close/adj-close for ``ticker`` over the last ``history_days``.

    Returns a DataFrame indexed by date with ``close`` and ``adj_close`` columns.
    Retries with exponential backoff on transient failures.
    """
    period = f"{max(history_days, 30)}d"
    data = yf.download(
        ticker,
        period=period,
        interval="1d",
        auto_adjust=False,
        progress=False,
        threads=False,
    )

    if data is None or data.empty:
        raise FetchError(f"No data returned for {ticker}")

    # yfinance may return MultiIndex columns; flatten to the ticker's columns.
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    close_col = "Close"
    adj_col = "Adj Close" if "Adj Close" in data.columns else "Close"

    frame = pd.DataFrame(
        {
            "close": data[close_col].astype(float),
            "adj_close": data[adj_col].astype(float),
        }
    )
    frame = frame.dropna()
    if frame.empty:
        raise FetchError(f"Only NaN data returned for {ticker}")
    return frame
