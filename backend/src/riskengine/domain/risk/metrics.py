"""Risk/return performance metrics beyond VaR."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from riskengine.domain.risk.returns import drawdown_curve, equity_curve

# Volatility/deviation below this threshold is treated as effectively zero to
# avoid division blow-ups from floating-point noise on constant series.
_EPS = 1e-12


def annualized_return(port_returns: pd.Series, periods_per_year: int = 252) -> float:
    """Arithmetic annualised mean return."""
    return float(np.mean(port_returns.to_numpy())) * periods_per_year


def cagr(port_returns: pd.Series, periods_per_year: int = 252) -> float:
    """Compound annual growth rate implied by the return series."""
    n = len(port_returns)
    if n == 0:
        return 0.0
    total_growth = float(np.prod((1.0 + port_returns).to_numpy()))
    if total_growth <= 0:
        return -1.0
    return total_growth ** (periods_per_year / n) - 1.0


def annualized_volatility(port_returns: pd.Series, periods_per_year: int = 252) -> float:
    """Annualised standard deviation of returns."""
    return float(port_returns.std(ddof=1)) * np.sqrt(periods_per_year)


def downside_deviation(
    port_returns: pd.Series, target: float = 0.0, periods_per_year: int = 252
) -> float:
    """Annualised deviation of returns falling below ``target``."""
    downside = np.minimum(port_returns.to_numpy() - target, 0.0)
    dd = np.sqrt(np.mean(np.square(downside)))
    return float(dd) * np.sqrt(periods_per_year)


def sharpe_ratio(
    port_returns: pd.Series, risk_free_rate: float = 0.0, periods_per_year: int = 252
) -> float:
    """Annualised Sharpe ratio."""
    vol = annualized_volatility(port_returns, periods_per_year)
    if vol < _EPS:
        return 0.0
    return (annualized_return(port_returns, periods_per_year) - risk_free_rate) / vol


def sortino_ratio(
    port_returns: pd.Series, risk_free_rate: float = 0.0, periods_per_year: int = 252
) -> float:
    """Annualised Sortino ratio (excess return over downside deviation)."""
    dd = downside_deviation(port_returns, 0.0, periods_per_year)
    if dd < _EPS:
        return 0.0
    return (annualized_return(port_returns, periods_per_year) - risk_free_rate) / dd


def max_drawdown(port_returns: pd.Series) -> float:
    """Maximum peak-to-trough drawdown (a negative number)."""
    if len(port_returns) == 0:
        return 0.0
    return float(drawdown_curve(equity_curve(port_returns)).min())


def calmar_ratio(port_returns: pd.Series, periods_per_year: int = 252) -> float:
    """CAGR divided by the absolute maximum drawdown."""
    mdd = max_drawdown(port_returns)
    if mdd == 0:
        return 0.0
    return cagr(port_returns, periods_per_year) / abs(mdd)


def skewness(port_returns: pd.Series) -> float:
    """Skewness of the return distribution."""
    if len(port_returns) < 3:
        return 0.0
    return float(stats.skew(port_returns.to_numpy(), bias=False))


def excess_kurtosis(port_returns: pd.Series) -> float:
    """Excess kurtosis (0 for a normal distribution) of returns."""
    if len(port_returns) < 4:
        return 0.0
    return float(stats.kurtosis(port_returns.to_numpy(), fisher=True, bias=False))


def beta(port_returns: pd.Series, benchmark_returns: pd.Series) -> float:
    """Market beta of the portfolio against a benchmark return series."""
    joined = pd.concat([port_returns, benchmark_returns], axis=1, join="inner").dropna()
    if len(joined) < 2:
        return 0.0
    p = joined.iloc[:, 0].to_numpy()
    b = joined.iloc[:, 1].to_numpy()
    var_b = float(np.var(b, ddof=1))
    if var_b == 0:
        return 0.0
    return float(np.cov(p, b, ddof=1)[0, 1] / var_b)


def correlation_to(port_returns: pd.Series, benchmark_returns: pd.Series) -> float:
    """Pearson correlation of the portfolio with a benchmark."""
    joined = pd.concat([port_returns, benchmark_returns], axis=1, join="inner").dropna()
    if len(joined) < 2:
        return 0.0
    return float(joined.iloc[:, 0].corr(joined.iloc[:, 1]))


def diversification_ratio(
    asset_returns: pd.DataFrame, weights: pd.Series, periods_per_year: int = 252
) -> float:
    """Weighted average asset volatility divided by portfolio volatility.

    A value above 1 quantifies the volatility reduction obtained from
    diversification; 1 means no benefit.
    """
    w = weights.reindex(asset_returns.columns).fillna(0.0).to_numpy()
    asset_vols = asset_returns.std(ddof=1).to_numpy() * np.sqrt(periods_per_year)
    cov = asset_returns.cov().to_numpy() * periods_per_year
    port_vol = float(np.sqrt(w @ cov @ w))
    if port_vol == 0:
        return 1.0
    return float((w @ asset_vols) / port_vol)


def positive_period_ratio(port_returns: pd.Series) -> float:
    """Fraction of periods with a strictly positive return."""
    if len(port_returns) == 0:
        return 0.0
    return float((port_returns > 0).mean())
