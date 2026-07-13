"""Seed catalogue of assets available in the RiskEngine demo.

Tickers follow Yahoo Finance conventions so the ingestor can fetch them via
`yfinance` (e.g. commodity futures like ``GC=F``, crypto ``BTC-USD``).
"""

from __future__ import annotations

from dataclasses import dataclass

BENCHMARK_TICKER = "SPY"


@dataclass(frozen=True)
class SeedAsset:
    ticker: str
    name: str
    asset_class: str
    currency: str = "USD"


SEED_ASSETS: tuple[SeedAsset, ...] = (
    # Equities
    SeedAsset("AAPL", "Apple Inc.", "equity"),
    SeedAsset("MSFT", "Microsoft Corp.", "equity"),
    SeedAsset("AMZN", "Amazon.com Inc.", "equity"),
    SeedAsset("GOOGL", "Alphabet Inc.", "equity"),
    SeedAsset("NVDA", "NVIDIA Corp.", "equity"),
    SeedAsset("JPM", "JPMorgan Chase & Co.", "equity"),
    SeedAsset("XOM", "Exxon Mobil Corp.", "equity"),
    SeedAsset("TSLA", "Tesla Inc.", "equity"),
    # ETFs / indices
    SeedAsset("SPY", "SPDR S&P 500 ETF", "etf"),
    SeedAsset("QQQ", "Invesco QQQ (Nasdaq 100)", "etf"),
    SeedAsset("TLT", "iShares 20+ Year Treasury Bond ETF", "etf"),
    SeedAsset("GLD", "SPDR Gold Shares", "etf"),
    # Commodities (futures)
    SeedAsset("GC=F", "Gold Futures", "commodity"),
    SeedAsset("SI=F", "Silver Futures", "commodity"),
    SeedAsset("CL=F", "WTI Crude Oil Futures", "commodity"),
    SeedAsset("BZ=F", "Brent Crude Oil Futures", "commodity"),
    SeedAsset("NG=F", "Natural Gas Futures", "commodity"),
    SeedAsset("HG=F", "Copper Futures", "commodity"),
    SeedAsset("ZW=F", "Wheat Futures", "commodity"),
    SeedAsset("ZC=F", "Corn Futures", "commodity"),
    # Crypto
    SeedAsset("BTC-USD", "Bitcoin", "crypto"),
    SeedAsset("ETH-USD", "Ethereum", "crypto"),
    # FX
    SeedAsset("EURUSD=X", "Euro / US Dollar", "fx"),
    SeedAsset("JPY=X", "US Dollar / Japanese Yen", "fx"),
)
