import type { Metrics } from "../types";
import { num, pct, signedPct } from "../format";

interface Card {
  label: string;
  value: string;
  hint: string;
  tone?: "good" | "bad" | "neutral";
}

export function MetricsGrid({ metrics }: { metrics: Metrics }) {
  const cards: Card[] = [
    {
      label: "Annualized return",
      value: signedPct(metrics.annualized_return),
      hint: "Mean daily return × 252",
      tone: metrics.annualized_return >= 0 ? "good" : "bad",
    },
    {
      label: "CAGR",
      value: signedPct(metrics.cagr),
      hint: "Compound annual growth rate",
      tone: metrics.cagr >= 0 ? "good" : "bad",
    },
    {
      label: "Volatility (ann.)",
      value: pct(metrics.annualized_volatility),
      hint: "Std. dev × √252",
    },
    {
      label: "Sharpe ratio",
      value: num(metrics.sharpe_ratio),
      hint: "Return per unit of total risk",
      tone: metrics.sharpe_ratio >= 1 ? "good" : "neutral",
    },
    {
      label: "Sortino ratio",
      value: num(metrics.sortino_ratio),
      hint: "Return per unit of downside risk",
      tone: metrics.sortino_ratio >= 1 ? "good" : "neutral",
    },
    {
      label: "Calmar ratio",
      value: num(metrics.calmar_ratio),
      hint: "CAGR ÷ |max drawdown|",
    },
    {
      label: "Max drawdown",
      value: pct(metrics.max_drawdown),
      hint: "Worst peak-to-trough decline",
      tone: "bad",
    },
    {
      label: "Downside deviation",
      value: pct(metrics.downside_deviation),
      hint: "Volatility of losses only (ann.)",
    },
    {
      label: "Diversification ratio",
      value: num(metrics.diversification_ratio),
      hint: ">1 means diversification benefit",
      tone: metrics.diversification_ratio > 1 ? "good" : "neutral",
    },
    {
      label: "Skewness",
      value: num(metrics.skewness),
      hint: "Asymmetry of returns",
    },
    {
      label: "Excess kurtosis",
      value: num(metrics.excess_kurtosis),
      hint: "Fat-tailedness (0 = normal)",
    },
    {
      label: "Positive days",
      value: pct(metrics.positive_days_pct, 1),
      hint: "Share of up days",
    },
    {
      label: "Best day",
      value: signedPct(metrics.best_day),
      hint: "Largest daily gain",
      tone: "good",
    },
    {
      label: "Worst day",
      value: signedPct(metrics.worst_day),
      hint: "Largest daily loss",
      tone: "bad",
    },
  ];

  if (metrics.beta !== null) {
    cards.push({ label: "Beta", value: num(metrics.beta), hint: "Sensitivity to benchmark" });
  }
  if (metrics.benchmark_correlation !== null) {
    cards.push({
      label: "Benchmark corr.",
      value: num(metrics.benchmark_correlation),
      hint: "Correlation to benchmark",
    });
  }

  return (
    <div className="metrics-grid">
      {cards.map((c) => (
        <div className={`metric-card ${c.tone ?? "neutral"}`} key={c.label}>
          <span className="metric-label">{c.label}</span>
          <span className="metric-value">{c.value}</span>
          <span className="metric-hint">{c.hint}</span>
        </div>
      ))}
    </div>
  );
}
