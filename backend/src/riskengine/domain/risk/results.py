"""Result value objects returned by the risk engine.

These are plain dataclasses (no framework coupling). The API layer maps them to
Pydantic response models.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class VaRResult:
    """VaR/CVaR for a given method, confidence level and horizon."""

    method: str
    confidence: float
    horizon_days: int
    var_pct: float
    var_usd: float
    cvar_pct: float
    cvar_usd: float


@dataclass(frozen=True)
class RiskMetrics:
    """Portfolio-level performance and risk metrics."""

    annualized_return: float
    cagr: float
    annualized_volatility: float
    downside_deviation: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    max_drawdown: float
    skewness: float
    excess_kurtosis: float
    diversification_ratio: float
    positive_days_pct: float
    best_day: float
    worst_day: float
    beta: float | None = None
    benchmark_correlation: float | None = None


@dataclass(frozen=True)
class ComponentContribution:
    """Per-asset contribution to total portfolio VaR."""

    ticker: str
    weight: float
    marginal_var: float
    component_var_pct: float
    component_var_usd: float
    contribution_pct: float


@dataclass(frozen=True)
class PerAssetStat:
    """Standalone annualised stats for an individual asset."""

    ticker: str
    weight: float
    usd_amount: float
    annualized_return: float
    annualized_volatility: float


@dataclass(frozen=True)
class TimePoint:
    """A single (date, value) observation for a time series."""

    date: str
    value: float


@dataclass(frozen=True)
class Histogram:
    """Histogram of portfolio returns plus tail cut lines for plotting."""

    bin_edges: list[float]
    counts: list[int]
    var_line: float
    cvar_line: float


@dataclass(frozen=True)
class CorrelationMatrix:
    """Asset return correlation matrix."""

    tickers: list[str]
    matrix: list[list[float]]


@dataclass(frozen=True)
class PortfolioAnalysis:
    """Full result of a portfolio risk analysis."""

    total_value: float
    start_date: str
    end_date: str
    n_observations: int
    horizon_days: int
    weights: dict[str, float]
    var: list[VaRResult]
    metrics: RiskMetrics
    component_var: list[ComponentContribution]
    per_asset: list[PerAssetStat]
    correlation: CorrelationMatrix
    return_histogram: Histogram
    equity_curve: list[TimePoint] = field(default_factory=list)
    drawdown_curve: list[TimePoint] = field(default_factory=list)
