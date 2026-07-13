"""Portfolio risk engine: orchestrates every calculation into one result."""

from __future__ import annotations

import numpy as np
import pandas as pd

from riskengine.domain.risk import metrics as m
from riskengine.domain.risk import var as var_mod
from riskengine.domain.risk.attribution import component_var
from riskengine.domain.risk.results import (
    ComponentContribution,
    CorrelationMatrix,
    Histogram,
    PerAssetStat,
    PortfolioAnalysis,
    RiskMetrics,
    TimePoint,
    VaRResult,
)
from riskengine.domain.risk.returns import (
    align_returns,
    drawdown_curve,
    equity_curve,
    portfolio_returns,
    scale_horizon,
    weights_from_amounts,
)

_VAR_METHODS = ("historical", "parametric", "monte_carlo")


def analyze_portfolio(
    prices: pd.DataFrame,
    amounts: pd.Series,
    confidence_levels: tuple[float, ...] = (0.95, 0.99),
    horizon_days: int = 1,
    periods_per_year: int = 252,
    risk_free_rate: float = 0.0,
    benchmark_returns: pd.Series | None = None,
    histogram_bins: int = 40,
) -> PortfolioAnalysis:
    """Compute VaR (3 methods), performance metrics and risk attribution.

    Parameters
    ----------
    prices:
        Adjusted-close prices, indexed by date with one column per ticker.
    amounts:
        USD exposure per ticker (index must match ``prices`` columns).
    confidence_levels:
        Confidence levels for VaR/CVaR (e.g. ``(0.95, 0.99)``).
    horizon_days:
        Risk horizon; one-day figures are scaled by sqrt(horizon_days).
    benchmark_returns:
        Optional benchmark daily returns to compute beta/correlation.
    """
    amounts = amounts[amounts > 0]
    if amounts.empty:
        raise ValueError("At least one position with a positive USD amount is required.")

    prices = prices[list(amounts.index)].dropna(how="all")
    returns = align_returns(prices)
    if returns.shape[0] < 2:
        raise ValueError("Not enough overlapping price history to compute risk metrics.")

    weights = weights_from_amounts(amounts)
    total_value = float(amounts.sum())
    port_ret = portfolio_returns(returns, weights)

    var_results = _compute_var(
        returns, port_ret, weights, confidence_levels, horizon_days, total_value
    )
    risk_metrics = _compute_metrics(
        returns, port_ret, weights, periods_per_year, risk_free_rate, benchmark_returns
    )
    contributions = _compute_component_var(
        returns, weights, confidence_levels[0], horizon_days, total_value
    )
    per_asset = _compute_per_asset(returns, weights, amounts, periods_per_year)
    correlation = _correlation_matrix(returns)
    histogram = _build_histogram(port_ret, confidence_levels[0], histogram_bins)
    equity = equity_curve(port_ret, total_value)
    dd = drawdown_curve(equity)

    return PortfolioAnalysis(
        total_value=total_value,
        start_date=str(pd.Timestamp(returns.index[0]).date()),
        end_date=str(pd.Timestamp(returns.index[-1]).date()),
        n_observations=int(returns.shape[0]),
        horizon_days=horizon_days,
        weights={str(t): float(w) for t, w in weights.items()},
        var=var_results,
        metrics=risk_metrics,
        component_var=contributions,
        per_asset=per_asset,
        correlation=correlation,
        return_histogram=histogram,
        equity_curve=_series_to_points(equity),
        drawdown_curve=_series_to_points(dd),
    )


def _compute_var(
    returns: pd.DataFrame,
    port_ret: pd.Series,
    weights: pd.Series,
    confidence_levels: tuple[float, ...],
    horizon_days: int,
    total_value: float,
) -> list[VaRResult]:
    results: list[VaRResult] = []
    for confidence in confidence_levels:
        estimates = {
            "historical": var_mod.historical(port_ret, confidence),
            "parametric": var_mod.parametric(port_ret, confidence),
            "monte_carlo": var_mod.monte_carlo(returns, weights, confidence),
        }
        for method in _VAR_METHODS:
            tail = estimates[method]
            var_pct = scale_horizon(tail.var, horizon_days)
            cvar_pct = scale_horizon(tail.cvar, horizon_days)
            results.append(
                VaRResult(
                    method=method,
                    confidence=confidence,
                    horizon_days=horizon_days,
                    var_pct=var_pct,
                    var_usd=var_pct * total_value,
                    cvar_pct=cvar_pct,
                    cvar_usd=cvar_pct * total_value,
                )
            )
    return results


def _compute_metrics(
    returns: pd.DataFrame,
    port_ret: pd.Series,
    weights: pd.Series,
    periods_per_year: int,
    risk_free_rate: float,
    benchmark_returns: pd.Series | None,
) -> RiskMetrics:
    beta_val: float | None = None
    corr_val: float | None = None
    if benchmark_returns is not None and not benchmark_returns.empty:
        beta_val = m.beta(port_ret, benchmark_returns)
        corr_val = m.correlation_to(port_ret, benchmark_returns)

    return RiskMetrics(
        annualized_return=m.annualized_return(port_ret, periods_per_year),
        cagr=m.cagr(port_ret, periods_per_year),
        annualized_volatility=m.annualized_volatility(port_ret, periods_per_year),
        downside_deviation=m.downside_deviation(port_ret, 0.0, periods_per_year),
        sharpe_ratio=m.sharpe_ratio(port_ret, risk_free_rate, periods_per_year),
        sortino_ratio=m.sortino_ratio(port_ret, risk_free_rate, periods_per_year),
        calmar_ratio=m.calmar_ratio(port_ret, periods_per_year),
        max_drawdown=m.max_drawdown(port_ret),
        skewness=m.skewness(port_ret),
        excess_kurtosis=m.excess_kurtosis(port_ret),
        diversification_ratio=m.diversification_ratio(returns, weights, periods_per_year),
        positive_days_pct=m.positive_period_ratio(port_ret),
        best_day=float(port_ret.max()),
        worst_day=float(port_ret.min()),
        beta=beta_val,
        benchmark_correlation=corr_val,
    )


def _compute_component_var(
    returns: pd.DataFrame,
    weights: pd.Series,
    confidence: float,
    horizon_days: int,
    total_value: float,
) -> list[ComponentContribution]:
    contributions = component_var(returns, weights, confidence)
    out: list[ComponentContribution] = []
    for c in contributions:
        comp_pct = scale_horizon(c.component_var, horizon_days)
        out.append(
            ComponentContribution(
                ticker=c.ticker,
                weight=c.weight,
                marginal_var=scale_horizon(c.marginal_var, horizon_days),
                component_var_pct=comp_pct,
                component_var_usd=comp_pct * total_value,
                contribution_pct=c.contribution_pct,
            )
        )
    return out


def _compute_per_asset(
    returns: pd.DataFrame,
    weights: pd.Series,
    amounts: pd.Series,
    periods_per_year: int,
) -> list[PerAssetStat]:
    ann_ret = returns.mean() * periods_per_year
    ann_vol = returns.std(ddof=1) * np.sqrt(periods_per_year)
    stats_list: list[PerAssetStat] = []
    for ticker in returns.columns:
        stats_list.append(
            PerAssetStat(
                ticker=ticker,
                weight=float(weights.get(ticker, 0.0)),
                usd_amount=float(amounts.get(ticker, 0.0)),
                annualized_return=float(ann_ret[ticker]),
                annualized_volatility=float(ann_vol[ticker]),
            )
        )
    return stats_list


def _correlation_matrix(returns: pd.DataFrame) -> CorrelationMatrix:
    corr = returns.corr().fillna(0.0)
    return CorrelationMatrix(
        tickers=list(corr.columns),
        matrix=[[round(float(v), 4) for v in row] for row in corr.to_numpy()],
    )


def _build_histogram(port_ret: pd.Series, confidence: float, bins: int) -> Histogram:
    tail = var_mod.historical(port_ret, confidence)
    counts, edges = np.histogram(port_ret.to_numpy(), bins=bins)
    return Histogram(
        bin_edges=[float(e) for e in edges],
        counts=[int(c) for c in counts],
        var_line=-tail.var,
        cvar_line=-tail.cvar,
    )


def _series_to_points(series: pd.Series) -> list[TimePoint]:
    index = pd.DatetimeIndex(series.index)
    values = series.to_numpy()
    return [
        TimePoint(date=str(index[i].date()), value=float(values[i])) for i in range(len(series))
    ]
