"""Tests for the agent tool schemas, dispatcher and result summarisation."""

from __future__ import annotations

import pytest

from riskengine.agent import tools
from riskengine.agent.tools import ToolContext, ToolError, dispatch
from riskengine.schemas.agent import PortfolioContext
from riskengine.schemas.portfolio import (
    AnalyzeResponse,
    ComponentOut,
    CorrelationOut,
    HistogramOut,
    MetricsOut,
    PerAssetOut,
    TimePointOut,
    VaRItem,
)


def _dummy_ctx() -> ToolContext:
    return ToolContext(session=None, portfolio=PortfolioContext())  # type: ignore[arg-type]


async def test_dispatch_invalid_json_raises() -> None:
    with pytest.raises(ToolError):
        await dispatch(tools.ANALYZE_PORTFOLIO, "{not json", _dummy_ctx())


async def test_dispatch_unknown_tool_raises() -> None:
    with pytest.raises(ToolError):
        await dispatch("does_not_exist", "{}", _dummy_ctx())


async def test_analyze_without_positions_raises() -> None:
    # Empty portfolio context and no override -> nothing to analyse.
    with pytest.raises(ToolError):
        await dispatch(tools.ANALYZE_PORTFOLIO, "{}", _dummy_ctx())


def _sample_response() -> AnalyzeResponse:
    return AnalyzeResponse(
        total_value=10_000.0,
        start_date="2020-01-01",
        end_date="2024-01-01",
        n_observations=1000,
        horizon_days=1,
        weights={"AAA": 0.6, "BBB": 0.4},
        var=[
            VaRItem(
                method="historical",
                confidence=0.95,
                horizon_days=1,
                var_pct=0.02,
                var_usd=200.0,
                cvar_pct=0.03,
                cvar_usd=300.0,
            )
        ],
        metrics=MetricsOut(
            annualized_return=0.1,
            cagr=0.09,
            annualized_volatility=0.2,
            downside_deviation=0.15,
            sharpe_ratio=0.5,
            sortino_ratio=0.6,
            calmar_ratio=0.4,
            max_drawdown=-0.25,
            skewness=-0.3,
            excess_kurtosis=1.2,
            diversification_ratio=1.3,
            positive_days_pct=0.53,
            best_day=0.08,
            worst_day=-0.07,
            beta=0.9,
            benchmark_correlation=0.8,
        ),
        component_var=[
            ComponentOut(
                ticker="AAA",
                weight=0.6,
                marginal_var=0.1,
                component_var_pct=0.012,
                component_var_usd=120.0,
                contribution_pct=0.6,
            )
        ],
        per_asset=[
            PerAssetOut(
                ticker="AAA",
                weight=0.6,
                usd_amount=6000.0,
                annualized_return=0.12,
                annualized_volatility=0.22,
            )
        ],
        correlation=CorrelationOut(tickers=["AAA", "BBB"], matrix=[[1.0, 0.5], [0.5, 1.0]]),
        return_histogram=HistogramOut(
            bin_edges=[-0.05, 0.0, 0.05], counts=[10, 20], var_line=-0.02, cvar_line=-0.03
        ),
        equity_curve=[TimePointOut(date="2020-01-01", value=1.0)],
        drawdown_curve=[TimePointOut(date="2020-01-01", value=0.0)],
    )


def test_summarize_drops_bulky_fields_and_keeps_key_numbers() -> None:
    summary = tools._summarize(_sample_response())

    assert summary["total_value"] == 10_000.0
    assert summary["var"][0]["method"] == "historical"
    assert summary["metrics"]["sharpe_ratio"] == 0.5
    assert summary["component_var"][0]["ticker"] == "AAA"
    assert summary["correlation"]["tickers"] == ["AAA", "BBB"]
    # Bulky series are not forwarded to the model.
    assert "return_histogram" not in summary
    assert "equity_curve" not in summary
    assert "drawdown_curve" not in summary


def test_tool_schemas_expose_expected_tools() -> None:
    names = {t["function"]["name"] for t in tools.TOOL_SCHEMAS}
    assert names == {tools.ANALYZE_PORTFOLIO, tools.LIST_ASSETS}


def test_parse_positions_accepts_list_of_dicts() -> None:
    positions = tools._parse_positions([{"ticker": "aapl", "usd_amount": 100}])
    assert positions[0].ticker == "AAPL"
    assert positions[0].usd_amount == 100.0


def test_parse_positions_recovers_from_stringified_json() -> None:
    # Small models sometimes pass the whole list as a JSON string.
    positions = tools._parse_positions('[{"ticker": "MSFT", "usd_amount": 250}]')
    assert positions[0].ticker == "MSFT"


def test_parse_positions_rejects_malformed_items() -> None:
    with pytest.raises(ToolError):
        tools._parse_positions("just a string")
    with pytest.raises(ToolError):
        tools._parse_positions([{"ticker": "AAPL"}])  # missing usd_amount


def test_parse_positions_accepts_ticker_amount_mapping() -> None:
    positions = tools._parse_positions({"AAPL": 1000, "MSFT": 2000})
    by_ticker = {p.ticker: p.usd_amount for p in positions}
    assert by_ticker == {"AAPL": 1000.0, "MSFT": 2000.0}


def test_parse_positions_unwraps_nested_positions_key() -> None:
    positions = tools._parse_positions({"positions": [{"ticker": "AAPL", "usd_amount": 500}]})
    assert positions[0].ticker == "AAPL"


def test_parse_positions_accepts_pairs() -> None:
    positions = tools._parse_positions([["AAPL", 300], ["MSFT", 700]])
    assert positions[1].ticker == "MSFT"
    assert positions[1].usd_amount == 700.0
