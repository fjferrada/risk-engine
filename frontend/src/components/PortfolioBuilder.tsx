import { useMemo, useState } from "react";
import type { Asset, Position } from "../types";
import { ASSET_CLASS_LABELS, usd } from "../format";

interface Props {
  assets: Asset[];
  positions: Position[];
  setPositions: (p: Position[]) => void;
  confidenceLevels: number[];
  setConfidenceLevels: (c: number[]) => void;
  horizonDays: number;
  setHorizonDays: (h: number) => void;
  lookbackYears: number;
  setLookbackYears: (y: number) => void;
  benchmark: string;
  setBenchmark: (b: string) => void;
  onAnalyze: () => void;
  loading: boolean;
}

const CONFIDENCE_OPTIONS = [0.9, 0.95, 0.99];

export function PortfolioBuilder(props: Props) {
  const {
    assets,
    positions,
    setPositions,
    confidenceLevels,
    setConfidenceLevels,
    horizonDays,
    setHorizonDays,
    lookbackYears,
    setLookbackYears,
    benchmark,
    setBenchmark,
    onAnalyze,
    loading,
  } = props;

  const [selected, setSelected] = useState<string>("");

  const grouped = useMemo(() => {
    const byClass: Record<string, Asset[]> = {};
    for (const a of assets) {
      (byClass[a.asset_class] ??= []).push(a);
    }
    return byClass;
  }, [assets]);

  const tickerName = useMemo(
    () => Object.fromEntries(assets.map((a) => [a.ticker, a.name])),
    [assets],
  );

  const usedTickers = new Set(positions.map((p) => p.ticker));
  const total = positions.reduce((s, p) => s + (p.usd_amount || 0), 0);

  const addPosition = () => {
    if (!selected || usedTickers.has(selected)) return;
    setPositions([...positions, { ticker: selected, usd_amount: 5000 }]);
    setSelected("");
  };

  const updateAmount = (ticker: string, amount: number) => {
    setPositions(positions.map((p) => (p.ticker === ticker ? { ...p, usd_amount: amount } : p)));
  };

  const removePosition = (ticker: string) => {
    setPositions(positions.filter((p) => p.ticker !== ticker));
  };

  const toggleConfidence = (c: number) => {
    setConfidenceLevels(
      confidenceLevels.includes(c)
        ? confidenceLevels.filter((x) => x !== c)
        : [...confidenceLevels, c].sort((a, b) => a - b),
    );
  };

  return (
    <div className="panel builder">
      <h2>Build your portfolio</h2>

      <div className="add-row">
        <select value={selected} onChange={(e) => setSelected(e.target.value)}>
          <option value="">Select an asset...</option>
          {Object.entries(grouped).map(([cls, items]) => (
            <optgroup key={cls} label={ASSET_CLASS_LABELS[cls] ?? cls}>
              {items.map((a) => (
                <option key={a.ticker} value={a.ticker} disabled={usedTickers.has(a.ticker)}>
                  {a.ticker} — {a.name}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
        <button className="btn-secondary" onClick={addPosition} disabled={!selected}>
          Add
        </button>
      </div>

      <div className="positions">
        {positions.length === 0 && <p className="muted">No positions yet. Add some assets above.</p>}
        {positions.map((p) => (
          <div className="position-row" key={p.ticker}>
            <div className="position-info">
              <span className="ticker">{p.ticker}</span>
              <span className="muted small">{tickerName[p.ticker]}</span>
            </div>
            <div className="position-amount">
              <span className="prefix">$</span>
              <input
                type="number"
                min={0}
                step={500}
                value={p.usd_amount}
                onChange={(e) => updateAmount(p.ticker, Number(e.target.value))}
              />
            </div>
            <button className="btn-remove" onClick={() => removePosition(p.ticker)} title="Remove">
              ×
            </button>
          </div>
        ))}
      </div>

      {positions.length > 0 && (
        <div className="total-row">
          <span>Total invested</span>
          <strong>{usd(total)}</strong>
        </div>
      )}

      <div className="params">
        <label>
          Confidence levels
          <div className="chip-row">
            {CONFIDENCE_OPTIONS.map((c) => (
              <button
                key={c}
                className={`chip ${confidenceLevels.includes(c) ? "chip-on" : ""}`}
                onClick={() => toggleConfidence(c)}
              >
                {(c * 100).toFixed(0)}%
              </button>
            ))}
          </div>
        </label>

        <label>
          Horizon (days)
          <input
            type="number"
            min={1}
            max={250}
            value={horizonDays}
            onChange={(e) => setHorizonDays(Number(e.target.value))}
          />
        </label>

        <label>
          Lookback (years)
          <input
            type="number"
            min={1}
            max={20}
            value={lookbackYears}
            onChange={(e) => setLookbackYears(Number(e.target.value))}
          />
        </label>

        <label>
          Benchmark
          <select value={benchmark} onChange={(e) => setBenchmark(e.target.value)}>
            <option value="SPY">SPY (S&P 500)</option>
            <option value="QQQ">QQQ (Nasdaq 100)</option>
            <option value="">None</option>
          </select>
        </label>
      </div>

      <button
        className="btn-primary"
        onClick={onAnalyze}
        disabled={loading || positions.length === 0 || total <= 0 || confidenceLevels.length === 0}
      >
        {loading ? "Analyzing…" : "Analyze portfolio"}
      </button>
    </div>
  );
}
