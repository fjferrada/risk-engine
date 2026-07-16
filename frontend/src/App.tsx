import { useEffect, useState } from "react";
import { analyzePortfolio, fetchAssets } from "./api";
import type { AnalyzeResponse, Asset, Position } from "./types";
import { PortfolioBuilder } from "./components/PortfolioBuilder";
import { MetricsGrid } from "./components/MetricsGrid";
import { VarTable } from "./components/VarTable";
import {
  ContributionChart,
  DrawdownCurve,
  EquityCurve,
  ReturnDistribution,
} from "./components/Charts";
import { CorrelationHeatmap } from "./components/CorrelationHeatmap";
import { PositionsTable } from "./components/PositionsTable";
import { AgentChat } from "./components/AgentChat";
import { usd } from "./format";

const DEFAULT_POSITIONS: Position[] = [
  { ticker: "AAPL", usd_amount: 4000 },
  { ticker: "GC=F", usd_amount: 3000 },
  { ticker: "BTC-USD", usd_amount: 2000 },
  { ticker: "TLT", usd_amount: 1000 },
];

export function App() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [positions, setPositions] = useState<Position[]>(DEFAULT_POSITIONS);
  const [confidenceLevels, setConfidenceLevels] = useState<number[]>([0.95, 0.99]);
  const [horizonDays, setHorizonDays] = useState(1);
  const [lookbackYears, setLookbackYears] = useState(5);
  const [benchmark, setBenchmark] = useState("SPY");

  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchAssets()
      .then(setAssets)
      .catch((e) => setError(`Could not load assets: ${e.message}`));
  }, []);

  const onAnalyze = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await analyzePortfolio({
        positions,
        confidence_levels: confidenceLevels,
        horizon_days: horizonDays,
        lookback_days: lookbackYears * 365,
        benchmark: benchmark || null,
      });
      setResult(response);
    } catch (e) {
      setError((e as Error).message);
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <div className="brand">
          <span className="logo">◭</span>
          <div>
            <h1>RiskEngine</h1>
            <p className="muted small">Historical VaR & portfolio risk analytics</p>
          </div>
        </div>
        <a className="docs-link" href="/api/docs" target="_blank" rel="noreferrer">
          API docs ↗
        </a>
      </header>

      <div className="layout">
        <aside>
          <PortfolioBuilder
            assets={assets}
            positions={positions}
            setPositions={setPositions}
            confidenceLevels={confidenceLevels}
            setConfidenceLevels={setConfidenceLevels}
            horizonDays={horizonDays}
            setHorizonDays={setHorizonDays}
            lookbackYears={lookbackYears}
            setLookbackYears={setLookbackYears}
            benchmark={benchmark}
            setBenchmark={setBenchmark}
            onAnalyze={onAnalyze}
            loading={loading}
          />
          <AgentChat
            context={{
              positions,
              confidence_levels: confidenceLevels,
              horizon_days: horizonDays,
              lookback_days: lookbackYears * 365,
              benchmark: benchmark || null,
            }}
          />
        </aside>

        <main>
          {error && <div className="alert">{error}</div>}

          {!result && !error && (
            <div className="empty-state">
              <h2>Build a portfolio and hit Analyze</h2>
              <p className="muted">
                Pick assets, set how many dollars you hold in each, and RiskEngine computes VaR
                (historical, parametric and Monte Carlo), Conditional VaR and a full suite of
                risk/return metrics. First-time tickers are fetched automatically.
              </p>
            </div>
          )}

          {loading && !result && (
            <div className="empty-state">
              <div className="spinner" />
              <p className="muted">Fetching market data and crunching the numbers…</p>
            </div>
          )}

          {result && (
            <div className="results">
              <div className="results-summary">
                <div>
                  <span className="muted small">Portfolio value</span>
                  <h2>{usd(result.total_value)}</h2>
                </div>
                <div className="muted small period">
                  {result.n_observations} trading days · {result.start_date} → {result.end_date}
                </div>
              </div>

              <VarTable items={result.var} horizonDays={result.horizon_days} />
              <MetricsGrid metrics={result.metrics} />

              <div className="chart-grid">
                <ReturnDistribution hist={result.return_histogram} />
                <ContributionChart components={result.component_var} />
                <EquityCurve points={result.equity_curve} />
                <DrawdownCurve points={result.drawdown_curve} />
              </div>

              <div className="chart-grid">
                <CorrelationHeatmap correlation={result.correlation} />
                <PositionsTable perAsset={result.per_asset} />
              </div>
            </div>
          )}
        </main>
      </div>

      <footer className="app-footer">
        <span className="muted small">
          RiskEngine · FastAPI + PostgreSQL + React · data via yfinance. For demonstration only —
          not investment advice.
        </span>
      </footer>
    </div>
  );
}
