import { Fragment } from "react";
import type { VaRItem } from "../types";
import { pct, usd2 } from "../format";

const METHOD_LABELS: Record<string, string> = {
  historical: "Historical",
  parametric: "Parametric",
  monte_carlo: "Monte Carlo",
};

export function VarTable({ items, horizonDays }: { items: VaRItem[]; horizonDays: number }) {
  const confidences = [...new Set(items.map((i) => i.confidence))].sort((a, b) => a - b);
  const methods = ["historical", "parametric", "monte_carlo"];

  const get = (method: string, confidence: number) =>
    items.find((i) => i.method === method && i.confidence === confidence);

  return (
    <div className="panel">
      <h3>
        Value-at-Risk & CVaR <span className="muted small">({horizonDays}-day horizon)</span>
      </h3>
      <p className="muted small">
        Estimated maximum loss (VaR) and expected loss beyond it (CVaR / Expected Shortfall).
      </p>
      <div className="table-wrap">
        <table className="var-table">
          <thead>
            <tr>
              <th>Method</th>
              {confidences.map((c) => (
                <th key={c} colSpan={2}>
                  {(c * 100).toFixed(0)}% confidence
                </th>
              ))}
            </tr>
            <tr className="subhead">
              <th></th>
              {confidences.map((c) => (
                <Fragment key={c}>
                  <th>VaR</th>
                  <th>CVaR</th>
                </Fragment>
              ))}
            </tr>
          </thead>
          <tbody>
            {methods.map((m) => (
              <tr key={m}>
                <td className="method">{METHOD_LABELS[m]}</td>
                {confidences.map((c) => {
                  const item = get(m, c);
                  return (
                    <Fragment key={`${m}-${c}`}>
                      <td>
                        <span className="loss">{item ? usd2(item.var_usd) : "—"}</span>
                        <span className="muted small">{item ? pct(item.var_pct) : ""}</span>
                      </td>
                      <td>
                        <span className="loss">{item ? usd2(item.cvar_usd) : "—"}</span>
                        <span className="muted small">{item ? pct(item.cvar_pct) : ""}</span>
                      </td>
                    </Fragment>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
