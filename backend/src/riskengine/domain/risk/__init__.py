"""Pure risk analytics: returns, VaR, portfolio metrics and risk attribution.

This package contains no I/O and no framework dependencies. Every function
operates on numpy arrays / pandas objects, which makes the maths trivial to
unit-test against known values.
"""

from riskengine.domain.risk.engine import analyze_portfolio
from riskengine.domain.risk.results import (
    ComponentContribution,
    PerAssetStat,
    PortfolioAnalysis,
    RiskMetrics,
    VaRResult,
)

__all__ = [
    "ComponentContribution",
    "PerAssetStat",
    "PortfolioAnalysis",
    "RiskMetrics",
    "VaRResult",
    "analyze_portfolio",
]
