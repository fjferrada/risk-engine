"""Integration tests for the end-to-end portfolio analysis."""

from __future__ import annotations

import pandas as pd
import pytest

from riskengine.domain.risk import analyze_portfolio


def test_analyze_portfolio_shape(price_frame: pd.DataFrame, amounts: pd.Series) -> None:
    result = analyze_portfolio(price_frame, amounts, confidence_levels=(0.95, 0.99))

    assert result.total_value == pytest.approx(10_000.0)
    assert set(result.weights) == {"AAA", "BBB"}
    assert result.weights["AAA"] == pytest.approx(0.6)
    # 3 methods x 2 confidence levels = 6 VaR results.
    assert len(result.var) == 6
    assert len(result.component_var) == 2
    assert len(result.per_asset) == 2
    assert result.correlation.tickers == ["AAA", "BBB"]
    assert len(result.equity_curve) == result.n_observations


def test_var_scales_with_horizon(price_frame: pd.DataFrame, amounts: pd.Series) -> None:
    one_day = analyze_portfolio(price_frame, amounts, horizon_days=1)
    ten_day = analyze_portfolio(price_frame, amounts, horizon_days=10)

    v1 = next(v for v in one_day.var if v.method == "historical" and v.confidence == 0.95)
    v10 = next(v for v in ten_day.var if v.method == "historical" and v.confidence == 0.95)
    assert v10.var_pct == pytest.approx(v1.var_pct * (10**0.5), rel=1e-9)


def test_var_usd_consistent_with_pct(price_frame: pd.DataFrame, amounts: pd.Series) -> None:
    result = analyze_portfolio(price_frame, amounts)
    for v in result.var:
        assert v.var_usd == pytest.approx(v.var_pct * result.total_value)
        assert v.cvar_usd == pytest.approx(v.cvar_pct * result.total_value)


def test_zero_total_value_raises(price_frame: pd.DataFrame) -> None:
    with pytest.raises(ValueError):
        analyze_portfolio(price_frame, pd.Series({"AAA": 0.0, "BBB": 0.0}))


def test_benchmark_beta_populated(price_frame: pd.DataFrame, amounts: pd.Series) -> None:
    benchmark = price_frame["AAA"].pct_change().dropna()
    result = analyze_portfolio(price_frame, amounts, benchmark_returns=benchmark)
    assert result.metrics.beta is not None
    assert result.metrics.benchmark_correlation is not None
