import type { Correlation } from "../types";

function color(v: number): string {
  // Blue (negative) -> neutral -> red (positive) diverging scale.
  const t = Math.max(-1, Math.min(1, v));
  if (t >= 0) {
    const a = 0.15 + t * 0.7;
    return `rgba(229, 72, 77, ${a})`;
  }
  const a = 0.15 + -t * 0.7;
  return `rgba(76, 125, 255, ${a})`;
}

export function CorrelationHeatmap({ correlation }: { correlation: Correlation }) {
  const { tickers, matrix } = correlation;
  if (tickers.length < 2) return null;

  return (
    <div className="panel chart-panel">
      <h3>Correlation matrix</h3>
      <p className="muted small">Pearson correlation of daily asset returns.</p>
      <div className="heatmap-wrap">
        <table className="heatmap">
          <thead>
            <tr>
              <th></th>
              {tickers.map((t) => (
                <th key={t}>{t}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {tickers.map((rowTicker, i) => (
              <tr key={rowTicker}>
                <th>{rowTicker}</th>
                {tickers.map((colTicker, j) => (
                  <td
                    key={colTicker}
                    style={{ background: color(matrix[i][j]) }}
                    title={`${rowTicker} / ${colTicker}: ${matrix[i][j].toFixed(2)}`}
                  >
                    {matrix[i][j].toFixed(2)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
