"""Tools the AI Risk Analyst can call.

Each tool is exposed to the model as an OpenAI-style function schema and mapped
to a coroutine that runs against the existing services. Tools reuse the current
portfolio context as defaults so the model can answer "what-if" questions by
overriding only the fields that change.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from riskengine.logging import get_logger
from riskengine.repositories import assets as asset_repo
from riskengine.schemas.agent import PortfolioContext
from riskengine.schemas.portfolio import AnalyzeRequest, AnalyzeResponse, Position
from riskengine.services import portfolio as portfolio_service

log = get_logger(__name__)

ANALYZE_PORTFOLIO = "analyze_portfolio"
LIST_ASSETS = "list_assets"


TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": ANALYZE_PORTFOLIO,
            "description": (
                "Run the risk engine on a portfolio and return VaR (historical, "
                "parametric, Monte Carlo), CVaR, risk/return metrics, per-asset risk "
                "attribution and the correlation matrix. Omit any field to reuse the "
                "user's current portfolio; override fields to explore what-if scenarios."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "positions": {
                        "type": "array",
                        "description": "Override positions. Each item is a ticker and USD amount.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "ticker": {"type": "string"},
                                "usd_amount": {"type": "number"},
                            },
                            "required": ["ticker", "usd_amount"],
                        },
                    },
                    "confidence_levels": {
                        "type": "array",
                        "items": {"type": "number"},
                        "description": "Confidence levels between 0 and 1, e.g. [0.95, 0.99].",
                    },
                    "horizon_days": {
                        "type": "integer",
                        "description": "VaR horizon in trading days (1-250).",
                    },
                    "lookback_days": {
                        "type": "integer",
                        "description": "Restrict analysis to the most recent N calendar days.",
                    },
                    "benchmark": {
                        "type": "string",
                        "description": "Benchmark ticker for beta/correlation (e.g. SPY).",
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": LIST_ASSETS,
            "description": "List the tickers available in the catalogue to build a portfolio.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


@dataclass
class ToolContext:
    """Everything a tool needs to execute a single chat turn."""

    session: AsyncSession
    portfolio: PortfolioContext


class ToolError(Exception):
    """Raised when a tool cannot run with the supplied arguments."""


async def dispatch(name: str, arguments: str, ctx: ToolContext) -> dict[str, Any]:
    """Execute a tool by name and return a JSON-serialisable result."""
    try:
        args = json.loads(arguments) if arguments.strip() else {}
    except json.JSONDecodeError as exc:
        raise ToolError(f"Invalid tool arguments: {exc}") from exc

    if name == ANALYZE_PORTFOLIO:
        return await _analyze(args, ctx)
    if name == LIST_ASSETS:
        return await _list_assets(ctx)
    raise ToolError(f"Unknown tool: {name}")


async def _list_assets(ctx: ToolContext) -> dict[str, Any]:
    assets = await asset_repo.list_assets(ctx.session)
    return {
        "assets": [
            {"ticker": a.ticker, "name": a.name, "asset_class": a.asset_class} for a in assets
        ]
    }


def _coerce_json(value: Any) -> Any:
    """Small models sometimes stringify nested JSON; parse it back when needed."""
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


def _position_from(item: Any) -> Position:
    """Build a Position from the various shapes small models emit."""
    if isinstance(item, dict):
        ticker = item.get("ticker") or item.get("symbol") or item.get("asset")
        amount = item.get("usd_amount", item.get("amount", item.get("value")))
        if ticker is None or amount is None:
            raise ToolError("Each position needs a 'ticker' and a 'usd_amount'.")
        return Position(ticker=ticker, usd_amount=amount)
    if isinstance(item, list | tuple) and len(item) == 2:
        return Position(ticker=item[0], usd_amount=item[1])
    raise ToolError("Each position must be an object with 'ticker' and 'usd_amount'.")


def _parse_positions(raw: Any) -> list[Position]:
    raw = _coerce_json(raw)
    # Unwrap {"positions": [...]} if the model nested it.
    if isinstance(raw, dict) and "positions" in raw:
        raw = _coerce_json(raw["positions"])
    # Accept a {ticker: amount} mapping.
    if isinstance(raw, dict):
        raw = [{"ticker": k, "usd_amount": v} for k, v in raw.items()]
    if not isinstance(raw, list):
        raise ToolError("'positions' must be a list of {ticker, usd_amount} objects.")
    try:
        return [_position_from(item) for item in raw]
    except (TypeError, ValueError) as exc:
        raise ToolError(f"Invalid positions: {exc}") from exc


async def _analyze(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    base = ctx.portfolio
    base_positions = [Position(ticker=p.ticker, usd_amount=p.usd_amount) for p in base.positions]

    raw_positions = args.get("positions")
    parsed: list[Position] = []
    if raw_positions:
        try:
            parsed = _parse_positions(raw_positions)
        except ToolError as exc:
            # A malformed override is common with small models. If the user
            # already has a portfolio, fall back to it instead of failing.
            if not base_positions:
                raise
            log.warning("agent_positions_override_ignored", error=str(exc))
    if not parsed:
        parsed = base_positions

    if not parsed:
        raise ToolError("No positions to analyse. Ask the user to add at least one position.")

    try:
        request = AnalyzeRequest(
            positions=parsed,
            confidence_levels=_coerce_json(args.get("confidence_levels")) or base.confidence_levels,
            horizon_days=args.get("horizon_days") or base.horizon_days,
            lookback_days=args.get("lookback_days", base.lookback_days),
            benchmark=args.get("benchmark", base.benchmark),
        )
    except ValueError as exc:
        raise ToolError(f"Invalid analysis parameters: {exc}") from exc

    try:
        result = await portfolio_service.analyze(ctx.session, request)
    except portfolio_service.AnalysisError as exc:
        raise ToolError(str(exc)) from exc

    return _summarize(result)


def _summarize(result: AnalyzeResponse) -> dict[str, Any]:
    """Compact the analysis for the model (drop bulky curves/histograms)."""
    return {
        "total_value": round(result.total_value, 2),
        "period": {
            "start_date": result.start_date,
            "end_date": result.end_date,
            "n_observations": result.n_observations,
        },
        "horizon_days": result.horizon_days,
        "weights": {k: round(v, 4) for k, v in result.weights.items()},
        "var": [
            {
                "method": v.method,
                "confidence": v.confidence,
                "var_pct": round(v.var_pct, 5),
                "var_usd": round(v.var_usd, 2),
                "cvar_pct": round(v.cvar_pct, 5),
                "cvar_usd": round(v.cvar_usd, 2),
            }
            for v in result.var
        ],
        "metrics": {
            "annualized_return": round(result.metrics.annualized_return, 5),
            "cagr": round(result.metrics.cagr, 5),
            "annualized_volatility": round(result.metrics.annualized_volatility, 5),
            "sharpe_ratio": round(result.metrics.sharpe_ratio, 4),
            "sortino_ratio": round(result.metrics.sortino_ratio, 4),
            "calmar_ratio": round(result.metrics.calmar_ratio, 4),
            "max_drawdown": round(result.metrics.max_drawdown, 5),
            "skewness": round(result.metrics.skewness, 4),
            "excess_kurtosis": round(result.metrics.excess_kurtosis, 4),
            "diversification_ratio": round(result.metrics.diversification_ratio, 4),
            "beta": result.metrics.beta,
            "benchmark_correlation": result.metrics.benchmark_correlation,
        },
        "component_var": [
            {
                "ticker": c.ticker,
                "weight": round(c.weight, 4),
                "component_var_usd": round(c.component_var_usd, 2),
                "contribution_pct": round(c.contribution_pct, 4),
            }
            for c in result.component_var
        ],
        "correlation": {
            "tickers": result.correlation.tickers,
            "matrix": [[round(x, 3) for x in row] for row in result.correlation.matrix],
        },
    }
