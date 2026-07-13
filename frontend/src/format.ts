export const pct = (v: number, digits = 2): string => `${(v * 100).toFixed(digits)}%`;

export const signedPct = (v: number, digits = 2): string =>
  `${v >= 0 ? "+" : ""}${(v * 100).toFixed(digits)}%`;

export const usd = (v: number): string =>
  v.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });

export const usd2 = (v: number): string =>
  v.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 2 });

export const num = (v: number, digits = 2): string => v.toFixed(digits);

export const ASSET_CLASS_LABELS: Record<string, string> = {
  equity: "Equities",
  etf: "ETFs",
  commodity: "Commodities",
  crypto: "Crypto",
  fx: "FX",
  index: "Indices",
};
