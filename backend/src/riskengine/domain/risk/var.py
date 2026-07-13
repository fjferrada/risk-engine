"""Value-at-Risk and Conditional VaR estimators.

Three methodologies are provided, all returning results as *positive loss
fractions* of portfolio value (e.g. ``0.031`` means a 3.1% loss):

* Historical simulation - non-parametric, empirical quantile of past returns.
* Parametric (variance-covariance) - Gaussian closed form.
* Monte Carlo - multivariate-normal simulation of the asset returns.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


@dataclass(frozen=True)
class TailRisk:
    """A VaR/CVaR pair expressed as positive loss fractions."""

    var: float
    cvar: float


def historical(port_returns: pd.Series, confidence: float) -> TailRisk:
    """Historical-simulation VaR/CVaR at ``confidence`` (e.g. 0.95)."""
    _validate_confidence(confidence)
    r = np.asarray(port_returns, dtype=float)
    if r.size == 0:
        raise ValueError("Return series is empty.")
    alpha = 1.0 - confidence
    # Left-tail quantile (a negative number for a loss).
    q = float(np.quantile(r, alpha, method="linear"))
    var = -q
    tail = r[r <= q]
    cvar = -float(tail.mean()) if tail.size > 0 else var
    return TailRisk(var=max(var, 0.0), cvar=max(cvar, var))


def parametric(port_returns: pd.Series, confidence: float) -> TailRisk:
    """Gaussian (variance-covariance) VaR/CVaR at ``confidence``."""
    _validate_confidence(confidence)
    r = np.asarray(port_returns, dtype=float)
    mu = float(r.mean())
    sigma = float(r.std(ddof=1))
    alpha = 1.0 - confidence
    z = float(stats.norm.ppf(alpha))  # negative
    var = -(mu + sigma * z)
    # Closed-form Gaussian expected shortfall.
    es = -mu + sigma * float(stats.norm.pdf(z)) / alpha
    return TailRisk(var=max(var, 0.0), cvar=max(es, var))


def monte_carlo(
    asset_returns: pd.DataFrame,
    weights: pd.Series,
    confidence: float,
    n_scenarios: int = 50_000,
    seed: int | None = 42,
) -> TailRisk:
    """Monte-Carlo VaR/CVaR from a multivariate-normal fit of asset returns.

    A covariance matrix is estimated from the joint asset returns, scenarios are
    drawn from ``N(mu, Sigma)`` and collapsed into portfolio returns with the
    supplied weights before taking the empirical tail.
    """
    _validate_confidence(confidence)
    w = weights.reindex(asset_returns.columns).fillna(0.0).to_numpy()
    mu = asset_returns.mean().to_numpy()
    cov = asset_returns.cov().to_numpy()

    rng = np.random.default_rng(seed)
    draws = rng.multivariate_normal(mean=mu, cov=cov, size=n_scenarios)
    sim_port = draws @ w

    alpha = 1.0 - confidence
    q = float(np.quantile(sim_port, alpha))
    var = -q
    tail = sim_port[sim_port <= q]
    cvar = -float(tail.mean()) if tail.size > 0 else var
    return TailRisk(var=max(var, 0.0), cvar=max(cvar, var))


def _validate_confidence(confidence: float) -> None:
    if not 0.0 < confidence < 1.0:
        raise ValueError("Confidence must be strictly between 0 and 1.")
