export interface Asset {
  ticker: string;
  name: string;
  asset_class: string;
  currency: string;
}

export interface Position {
  ticker: string;
  usd_amount: number;
}

export interface AnalyzeRequest {
  positions: Position[];
  confidence_levels: number[];
  horizon_days: number;
  lookback_days: number | null;
  benchmark: string | null;
}

export interface VaRItem {
  method: string;
  confidence: number;
  horizon_days: number;
  var_pct: number;
  var_usd: number;
  cvar_pct: number;
  cvar_usd: number;
}

export interface Metrics {
  annualized_return: number;
  cagr: number;
  annualized_volatility: number;
  downside_deviation: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  calmar_ratio: number;
  max_drawdown: number;
  skewness: number;
  excess_kurtosis: number;
  diversification_ratio: number;
  positive_days_pct: number;
  best_day: number;
  worst_day: number;
  beta: number | null;
  benchmark_correlation: number | null;
}

export interface Component {
  ticker: string;
  weight: number;
  marginal_var: number;
  component_var_pct: number;
  component_var_usd: number;
  contribution_pct: number;
}

export interface PerAsset {
  ticker: string;
  weight: number;
  usd_amount: number;
  annualized_return: number;
  annualized_volatility: number;
}

export interface TimePoint {
  date: string;
  value: number;
}

export interface Histogram {
  bin_edges: number[];
  counts: number[];
  var_line: number;
  cvar_line: number;
}

export interface Correlation {
  tickers: string[];
  matrix: number[][];
}

export interface AnalyzeResponse {
  total_value: number;
  start_date: string;
  end_date: string;
  n_observations: number;
  horizon_days: number;
  weights: Record<string, number>;
  var: VaRItem[];
  metrics: Metrics;
  component_var: Component[];
  per_asset: PerAsset[];
  correlation: Correlation;
  return_histogram: Histogram;
  equity_curve: TimePoint[];
  drawdown_curve: TimePoint[];
}

export type ChatRole = "user" | "assistant";

export interface ChatMessage {
  role: ChatRole;
  content: string;
}

export interface PortfolioContext {
  positions: Position[];
  confidence_levels: number[];
  horizon_days: number;
  lookback_days: number | null;
  benchmark: string | null;
}

export interface AgentChatRequest {
  messages: ChatMessage[];
  context: PortfolioContext;
}

export type AgentEvent =
  | { type: "token"; text: string }
  | { type: "tool_call"; name: string; arguments: string }
  | { type: "tool_result"; name: string; ok: boolean; detail: string }
  | { type: "error"; message: string }
  | { type: "done" };
