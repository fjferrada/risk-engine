"""Risk attribution: marginal and component VaR per asset.

Uses the Gaussian (parametric) decomposition, for which the component VaRs sum
exactly to the total parametric VaR - a property that makes the attribution
easy to reason about and to display as a contribution breakdown.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


@dataclass(frozen=True)
class AssetContribution:
    """Risk contribution of a single asset to total portfolio VaR."""

    ticker: str
    weight: float
    marginal_var: float
    component_var: float
    contribution_pct: float


def component_var(
    asset_returns: pd.DataFrame, weights: pd.Series, confidence: float
) -> list[AssetContribution]:
    """Parametric marginal and component VaR (as return fractions) per asset."""
    tickers = list(asset_returns.columns)
    w = weights.reindex(tickers).fillna(0.0).to_numpy()
    cov = asset_returns.cov().to_numpy()

    port_var = float(w @ cov @ w)
    port_vol = float(np.sqrt(port_var))
    z = float(stats.norm.ppf(confidence))  # positive quantile

    if port_vol == 0:
        return [AssetContribution(t, float(w[i]), 0.0, 0.0, 0.0) for i, t in enumerate(tickers)]

    cov_w = cov @ w
    marginal = z * cov_w / port_vol  # dVaR / dw_i
    component = w * marginal  # sums to total parametric VaR
    total = float(component.sum())

    contributions = []
    for i, ticker in enumerate(tickers):
        pct = float(component[i] / total) if total != 0 else 0.0
        contributions.append(
            AssetContribution(
                ticker=ticker,
                weight=float(w[i]),
                marginal_var=float(marginal[i]),
                component_var=float(component[i]),
                contribution_pct=pct,
            )
        )
    return contributions
