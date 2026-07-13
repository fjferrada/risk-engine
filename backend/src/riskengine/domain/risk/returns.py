"""Return computations shared by every risk calculation."""

from __future__ import annotations

import numpy as np
import pandas as pd


def simple_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Daily simple (arithmetic) returns, with all-NaN rows dropped.

    Parameters
    ----------
    prices:
        DataFrame indexed by date, one column per asset (adjusted close).
    """
    returns = prices.sort_index().pct_change()
    return returns.dropna(how="all")


def align_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Return the daily returns restricted to dates common to all assets.

    Historical simulation applies the *current* weights to a shared history, so
    we need one clean matrix with no missing observations.
    """
    returns = simple_returns(prices)
    return returns.dropna(how="any")


def weights_from_amounts(amounts: pd.Series) -> pd.Series:
    """Convert USD exposures into normalised portfolio weights (summing to 1)."""
    total = float(amounts.sum())
    if total <= 0:
        raise ValueError("Total portfolio value must be positive.")
    return amounts / total


def portfolio_returns(returns: pd.DataFrame, weights: pd.Series) -> pd.Series:
    """Weighted portfolio return series under fixed (non-rebalanced) weights."""
    aligned = weights.reindex(returns.columns).fillna(0.0)
    return returns.mul(aligned, axis=1).sum(axis=1)


def equity_curve(port_returns: pd.Series, start_value: float = 1.0) -> pd.Series:
    """Cumulative growth of one unit of capital (or ``start_value``)."""
    return (1.0 + port_returns).cumprod() * start_value


def drawdown_curve(equity: pd.Series) -> pd.Series:
    """Drawdown series: fractional distance below the running peak (<= 0)."""
    running_max = equity.cummax()
    return equity / running_max - 1.0


def scale_horizon(one_day_value: float, horizon_days: int) -> float:
    """Square-root-of-time scaling of a one-day risk figure to ``horizon_days``."""
    return one_day_value * np.sqrt(horizon_days)
