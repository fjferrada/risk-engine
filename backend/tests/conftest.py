"""Shared fixtures: deterministic synthetic price data for the risk engine."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def rng() -> np.random.Generator:
    return np.random.default_rng(20240101)


@pytest.fixture
def price_frame(rng: np.random.Generator) -> pd.DataFrame:
    """Two correlated assets with a positive drift over ~4 years of trading."""
    n = 1000
    dates = pd.bdate_range("2020-01-01", periods=n)
    shared = rng.normal(0.0003, 0.008, n)
    a = shared + rng.normal(0.0, 0.004, n)
    b = 0.6 * shared + rng.normal(0.0002, 0.010, n)
    prices_a = 100 * np.cumprod(1 + a)
    prices_b = 50 * np.cumprod(1 + b)
    return pd.DataFrame({"AAA": prices_a, "BBB": prices_b}, index=dates)


@pytest.fixture
def amounts() -> pd.Series:
    return pd.Series({"AAA": 6000.0, "BBB": 4000.0})
