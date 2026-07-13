import type { AnalyzeRequest, AnalyzeResponse, Asset } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "/api";

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (body?.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      /* ignore parse errors */
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

export async function fetchAssets(): Promise<Asset[]> {
  return handle<Asset[]>(await fetch(`${API_BASE}/assets`));
}

export async function analyzePortfolio(request: AnalyzeRequest): Promise<AnalyzeResponse> {
  const response = await fetch(`${API_BASE}/portfolio/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  return handle<AnalyzeResponse>(response);
}
