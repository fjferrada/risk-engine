import type { PerAsset } from "../types";
import { pct, signedPct, usd2 } from "../format";

export function PositionsTable({ perAsset }: { perAsset: PerAsset[] }) {
  const rows = [...perAsset].sort((a, b) => b.weight - a.weight);
  return (
    <div className="panel">
      <h3>Per-asset breakdown</h3>
      <div className="table-wrap">
        <table className="var-table">
          <thead>
            <tr>
              <th>Asset</th>
              <th>Amount</th>
              <th>Weight</th>
              <th>Ann. return</th>
              <th>Ann. volatility</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.ticker}>
                <td className="method">{r.ticker}</td>
                <td>{usd2(r.usd_amount)}</td>
                <td>{pct(r.weight, 1)}</td>
                <td className={r.annualized_return >= 0 ? "pos" : "neg"}>
                  {signedPct(r.annualized_return)}
                </td>
                <td>{pct(r.annualized_volatility)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
