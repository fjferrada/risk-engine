import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  Cell,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Component, Histogram, TimePoint } from "../types";
import { pct, usd } from "../format";

const AXIS = "#8b93a7";
const GRID = "#242a3d";

export function ReturnDistribution({ hist }: { hist: Histogram }) {
  const data = hist.counts.map((count, i) => {
    const lo = hist.bin_edges[i];
    const hi = hist.bin_edges[i + 1];
    const mid = (lo + hi) / 2;
    return { mid, count, inTail: hi <= hist.var_line };
  });

  return (
    <div className="panel chart-panel">
      <h3>Daily return distribution</h3>
      <p className="muted small">
        Red bars are the loss tail beyond the 95% VaR cut. The dashed lines mark VaR and CVaR.
      </p>
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
          <CartesianGrid stroke={GRID} vertical={false} />
          <XAxis
            dataKey="mid"
            tickFormatter={(v) => pct(v, 0)}
            stroke={AXIS}
            fontSize={11}
            minTickGap={24}
          />
          <YAxis stroke={AXIS} fontSize={11} allowDecimals={false} />
          <Tooltip
            contentStyle={tooltipStyle}
            formatter={(value: number) => [value, "Days"]}
            labelFormatter={(v: number) => `Return ~ ${pct(v)}`}
          />
          <ReferenceLine x={hist.var_line} stroke="#f5a623" strokeDasharray="4 3" />
          <ReferenceLine x={hist.cvar_line} stroke="#e5484d" strokeDasharray="4 3" />
          <Bar dataKey="count" radius={[2, 2, 0, 0]}>
            {data.map((d, i) => (
              <Cell key={i} fill={d.inTail ? "#e5484d" : "#4c7dff"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function EquityCurve({ points }: { points: TimePoint[] }) {
  return (
    <div className="panel chart-panel">
      <h3>Portfolio equity curve</h3>
      <p className="muted small">Growth of the current portfolio through history (fixed weights).</p>
      <ResponsiveContainer width="100%" height={240}>
        <AreaChart data={points} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
          <defs>
            <linearGradient id="equityFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#4c7dff" stopOpacity={0.5} />
              <stop offset="100%" stopColor="#4c7dff" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke={GRID} vertical={false} />
          <XAxis dataKey="date" stroke={AXIS} fontSize={11} minTickGap={48} />
          <YAxis stroke={AXIS} fontSize={11} tickFormatter={(v) => usd(v)} width={72} />
          <Tooltip
            contentStyle={tooltipStyle}
            formatter={(value: number) => [usd(value), "Value"]}
          />
          <Area
            type="monotone"
            dataKey="value"
            stroke="#4c7dff"
            strokeWidth={2}
            fill="url(#equityFill)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function DrawdownCurve({ points }: { points: TimePoint[] }) {
  return (
    <div className="panel chart-panel">
      <h3>Drawdown</h3>
      <p className="muted small">Distance below the running peak over time.</p>
      <ResponsiveContainer width="100%" height={200}>
        <AreaChart data={points} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
          <defs>
            <linearGradient id="ddFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#e5484d" stopOpacity={0} />
              <stop offset="100%" stopColor="#e5484d" stopOpacity={0.5} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke={GRID} vertical={false} />
          <XAxis dataKey="date" stroke={AXIS} fontSize={11} minTickGap={48} />
          <YAxis stroke={AXIS} fontSize={11} tickFormatter={(v) => pct(v, 0)} width={48} />
          <Tooltip
            contentStyle={tooltipStyle}
            formatter={(value: number) => [pct(value), "Drawdown"]}
          />
          <Area
            type="monotone"
            dataKey="value"
            stroke="#e5484d"
            strokeWidth={2}
            fill="url(#ddFill)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ContributionChart({ components }: { components: Component[] }) {
  const data = [...components]
    .sort((a, b) => b.contribution_pct - a.contribution_pct)
    .map((c) => ({ ticker: c.ticker, contribution: c.contribution_pct, usd: c.component_var_usd }));

  return (
    <div className="panel chart-panel">
      <h3>Risk contribution by asset</h3>
      <p className="muted small">
        Component VaR: how much each position contributes to total portfolio risk.
      </p>
      <ResponsiveContainer width="100%" height={Math.max(180, data.length * 42)}>
        <BarChart
          data={data}
          layout="vertical"
          margin={{ top: 8, right: 24, left: 8, bottom: 4 }}
        >
          <CartesianGrid stroke={GRID} horizontal={false} />
          <XAxis type="number" tickFormatter={(v) => pct(v, 0)} stroke={AXIS} fontSize={11} />
          <YAxis type="category" dataKey="ticker" stroke={AXIS} fontSize={12} width={72} />
          <Tooltip
            contentStyle={tooltipStyle}
            formatter={(value: number) => [pct(value), "Contribution"]}
          />
          <Bar dataKey="contribution" radius={[0, 3, 3, 0]} fill="#7c5cff" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

const tooltipStyle = {
  background: "#141a2b",
  border: "1px solid #2a3350",
  borderRadius: 8,
  color: "#e8ecf5",
  fontSize: 12,
};
