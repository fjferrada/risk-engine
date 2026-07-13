"""Portfolio analysis request/response schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class Position(BaseModel):
    """A single portfolio position: USD exposure to a ticker."""

    ticker: str = Field(..., examples=["AAPL"])
    usd_amount: float = Field(..., gt=0, examples=[5000.0])

    @field_validator("ticker")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.strip().upper()


class AnalyzeRequest(BaseModel):
    """Request body for a portfolio risk analysis."""

    positions: list[Position] = Field(..., min_length=1)
    confidence_levels: list[float] = Field(default=[0.95, 0.99])
    horizon_days: int = Field(default=1, ge=1, le=250)
    lookback_days: int | None = Field(
        default=None,
        ge=30,
        description="Restrict analysis to the most recent N calendar days.",
    )
    benchmark: str | None = Field(
        default="SPY", description="Benchmark ticker for beta/correlation (null to disable)."
    )

    @field_validator("confidence_levels")
    @classmethod
    def _valid_confidences(cls, v: list[float]) -> list[float]:
        if not v:
            raise ValueError("At least one confidence level is required.")
        for c in v:
            if not 0.0 < c < 1.0:
                raise ValueError("Confidence levels must be strictly between 0 and 1.")
        return sorted(set(v))


class VaRItem(BaseModel):
    method: str
    confidence: float
    horizon_days: int
    var_pct: float
    var_usd: float
    cvar_pct: float
    cvar_usd: float


class MetricsOut(BaseModel):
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


class ComponentOut(BaseModel):
    ticker: str
    weight: float
    marginal_var: float
    component_var_pct: float
    component_var_usd: float
    contribution_pct: float


class PerAssetOut(BaseModel):
    ticker: str
    weight: float
    usd_amount: float
    annualized_return: float
    annualized_volatility: float


class TimePointOut(BaseModel):
    date: str
    value: float


class HistogramOut(BaseModel):
    bin_edges: list[float]
    counts: list[int]
    var_line: float
    cvar_line: float


class CorrelationOut(BaseModel):
    tickers: list[str]
    matrix: list[list[float]]


class AnalyzeResponse(BaseModel):
    """Full portfolio analysis result."""

    total_value: float
    start_date: str
    end_date: str
    n_observations: int
    horizon_days: int
    weights: dict[str, float]
    var: list[VaRItem]
    metrics: MetricsOut
    component_var: list[ComponentOut]
    per_asset: list[PerAssetOut]
    correlation: CorrelationOut
    return_histogram: HistogramOut
    equity_curve: list[TimePointOut]
    drawdown_curve: list[TimePointOut]


class IngestRequest(BaseModel):
    """On-demand ingestion trigger."""

    tickers: list[str] = Field(..., min_length=1)
    history_days: int = Field(default=1825, ge=30, le=7300)


class IngestResponse(BaseModel):
    status: str
    ingested: dict[str, int]
    errors: dict[str, str] = Field(default_factory=dict)
