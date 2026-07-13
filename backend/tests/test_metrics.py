"""Unit tests for the performance/risk metrics."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from riskengine.domain.risk import metrics as m
from riskengine.domain.risk.attribution import component_var


def test_annualized_volatility_scaling() -> None:
    rng = np.random.default_rng(0)
    returns = pd.Series(rng.normal(0, 0.01, 100_000))
    daily_std = returns.std(ddof=1)
    assert m.annualized_volatility(returns, 252) == pytest.approx(daily_std * np.sqrt(252))


def test_max_drawdown_known_path() -> None:
    # +10%, then -50%, then flat. Peak 1.1 -> trough 0.55 => -50% drawdown.
    returns = pd.Series([0.10, -0.50, 0.0])
    assert m.max_drawdown(returns) == pytest.approx(-0.5, rel=1e-9)


def test_sharpe_zero_when_no_volatility() -> None:
    returns = pd.Series([0.001] * 100)
    assert m.sharpe_ratio(returns) == 0.0


def test_sortino_ignores_upside_volatility() -> None:
    returns = pd.Series([0.02, 0.03, -0.01, 0.04, -0.02])
    # Sortino uses only downside deviation, which is smaller than total std,
    # so Sortino should exceed Sharpe for an upward-skewed series.
    assert m.sortino_ratio(returns) > m.sharpe_ratio(returns)


def test_diversification_ratio_at_least_one() -> None:
    rng = np.random.default_rng(5)
    n = 2000
    dates = pd.bdate_range("2020-01-01", periods=n)
    df = pd.DataFrame(
        {
            "A": rng.normal(0, 0.01, n),
            "B": rng.normal(0, 0.01, n),  # independent -> diversification benefit
        },
        index=dates,
    )
    weights = pd.Series({"A": 0.5, "B": 0.5})
    assert m.diversification_ratio(df, weights) > 1.0


def test_component_var_sums_to_total_parametric_var() -> None:
    rng = np.random.default_rng(9)
    n = 3000
    dates = pd.bdate_range("2020-01-01", periods=n)
    df = pd.DataFrame(
        {
            "A": rng.normal(0, 0.012, n),
            "B": rng.normal(0, 0.008, n),
            "C": rng.normal(0, 0.020, n),
        },
        index=dates,
    )
    weights = pd.Series({"A": 0.5, "B": 0.3, "C": 0.2})
    contributions = component_var(df, weights, confidence=0.95)

    total_component = sum(c.component_var for c in contributions)
    # Parametric VaR with zero mean equals z * portfolio sigma.
    from scipy import stats

    cov = df.cov().to_numpy()
    w = weights.reindex(df.columns).to_numpy()
    port_vol = float(np.sqrt(w @ cov @ w))
    expected_total = float(stats.norm.ppf(0.95)) * port_vol

    assert total_component == pytest.approx(expected_total, rel=1e-9)
    assert sum(c.contribution_pct for c in contributions) == pytest.approx(1.0, rel=1e-9)
