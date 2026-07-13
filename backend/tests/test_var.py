"""Unit tests for the VaR/CVaR estimators against known values."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from riskengine.domain.risk import var as var_mod


def test_historical_var_matches_empirical_quantile() -> None:
    # Deterministic series: returns from -0.10 to +0.10 in 0.001 steps.
    returns = pd.Series(np.arange(-0.10, 0.101, 0.001))
    result = var_mod.historical(returns, confidence=0.95)

    expected_var = -float(np.quantile(returns.to_numpy(), 0.05, method="linear"))
    assert result.var == pytest.approx(expected_var, rel=1e-9)
    # CVaR is the average loss in the worst 5% and must be >= VaR.
    assert result.cvar >= result.var


def test_parametric_var_matches_gaussian_closed_form() -> None:
    rng = np.random.default_rng(1)
    returns = pd.Series(rng.normal(0.0005, 0.02, 100_000))
    result = var_mod.parametric(returns, confidence=0.99)

    mu, sigma = returns.mean(), returns.std(ddof=1)
    z = stats.norm.ppf(0.01)
    expected_var = -(mu + sigma * z)
    assert result.var == pytest.approx(expected_var, rel=1e-9)


def test_var_increases_with_confidence() -> None:
    rng = np.random.default_rng(2)
    returns = pd.Series(rng.normal(0, 0.02, 50_000))
    v95 = var_mod.historical(returns, 0.95).var
    v99 = var_mod.historical(returns, 0.99).var
    assert v99 > v95


def test_monte_carlo_close_to_parametric_for_normal_data() -> None:
    rng = np.random.default_rng(3)
    n = 5000
    dates = pd.bdate_range("2020-01-01", periods=n)
    df = pd.DataFrame(
        {
            "X": rng.normal(0.0002, 0.01, n),
            "Y": rng.normal(0.0001, 0.015, n),
        },
        index=dates,
    )
    weights = pd.Series({"X": 0.5, "Y": 0.5})
    port_ret = (df * weights).sum(axis=1)

    mc = var_mod.monte_carlo(df, weights, 0.95, n_scenarios=200_000, seed=7)
    param = var_mod.parametric(port_ret, 0.95)
    # For normally-distributed inputs both methods should broadly agree.
    assert mc.var == pytest.approx(param.var, rel=0.1)


def test_invalid_confidence_raises() -> None:
    returns = pd.Series([0.01, -0.02, 0.0])
    with pytest.raises(ValueError):
        var_mod.historical(returns, confidence=1.5)
