# RiskEngine

**Historical Value-at-Risk (VaR) and portfolio risk analytics for a multi-asset portfolio.**

RiskEngine lets you build a portfolio (dollars invested per asset) and instantly get a
professional-grade risk report: VaR by three methodologies, Conditional VaR (Expected
Shortfall), a full suite of risk/return metrics, per-asset risk attribution, a correlation
matrix and interactive charts. Market data is ingested from
[Yahoo Finance](https://finance.yahoo.com/) via `yfinance`.

> Demonstration project. Not investment advice.

---

## Table of contents

- [Architecture](#architecture)
- [What it computes](#what-it-computes)
- [Tech stack](#tech-stack)
- [Quickstart (local)](#quickstart-local)
- [Production deploy (Hetzner + Traefik + TLS)](#production-deploy-hetzner--traefik--tls)
- [API](#api)
- [Project layout](#project-layout)
- [Development & quality gates](#development--quality-gates)

---

## Architecture

Five containers orchestrated with Docker Compose:

```mermaid
flowchart LR
    User -->|HTTPS| Proxy["proxy - Traefik<br/>TLS + request routing"]
    Proxy -->|"/"| Frontend["frontend - React + Vite<br/>served by nginx"]
    Proxy -->|"/api"| Backend["backend - FastAPI<br/>VaR + metrics + OpenAPI docs"]
    Backend -->|"SQLAlchemy async"| DB[("postgres")]
    Backend -->|"trigger on-demand"| Ingestor
    Ingestor["ingestor - yfinance + APScheduler"] -->|"upsert prices"| DB
```

| Service     | Role                                                                                          |
| ----------- | --------------------------------------------------------------------------------------------- |
| `proxy`     | Traefik reverse proxy. Terminates TLS (Let's Encrypt) and routes requests. "Controls request flow." |
| `frontend`  | React + Vite + TypeScript SPA, built to static files and served by nginx.                      |
| `backend`   | FastAPI. Computes VaR and metrics. Auto-generated OpenAPI/Swagger docs at `/api/docs`.         |
| `ingestor`  | Fetches market data via `yfinance` (retry with backoff) on demand and on a daily schedule.    |
| `postgres`  | PostgreSQL 16. Stores the asset catalogue and historical prices.                              |

### Analysis data flow

```mermaid
sequenceDiagram
    participant U as User (UI)
    participant B as Backend (FastAPI)
    participant I as Ingestor
    participant D as Postgres
    U->>B: POST /api/portfolio/analyze (positions, params)
    B->>D: latest price dates for tickers
    alt data missing or stale
        B->>I: POST /ingest (tickers)
        I->>I: yfinance download (with retries)
        I->>D: upsert prices
    end
    B->>D: load price history
    B->>B: run risk engine (VaR, metrics, attribution)
    B-->>U: full analysis (JSON)
```

---

## What it computes

The pure, framework-independent risk engine lives in
[`backend/src/riskengine/domain/risk/`](backend/src/riskengine/domain/risk/) and is fully
unit-tested.

### Value-at-Risk & Conditional VaR (3 methodologies)

- **Historical simulation** — non-parametric empirical quantile of past returns (the primary method).
- **Parametric (variance-covariance)** — Gaussian closed form.
- **Monte Carlo** — multivariate-normal simulation of the joint asset returns.

Each is reported at multiple confidence levels (e.g. 95% and 99%), scaled to a chosen horizon
via square-root-of-time, and expressed both as a percentage and in dollars. **CVaR / Expected
Shortfall** (the average loss beyond VaR) accompanies every VaR figure.

### Risk / return metrics

| Metric | Meaning |
| --- | --- |
| Annualized return / CAGR | Arithmetic and compound growth |
| Annualized volatility | Standard deviation of returns, annualized |
| Downside deviation | Volatility of losses only |
| Sharpe ratio | Excess return per unit of total risk |
| Sortino ratio | Excess return per unit of downside risk |
| Calmar ratio | CAGR divided by max drawdown |
| Maximum drawdown | Worst peak-to-trough decline |
| Skewness / excess kurtosis | Shape and fat-tailedness of returns |
| Beta / benchmark correlation | Sensitivity and co-movement vs a benchmark (e.g. SPY) |
| Diversification ratio | Volatility reduction from diversification (>1 is good) |

### Risk attribution

- **Marginal VaR** and **Component VaR** per asset (Gaussian decomposition): how much each
  position contributes to total portfolio risk. Component VaRs sum exactly to the total.
- **Correlation matrix** of asset returns.

### Visualizations (frontend)

Return distribution with VaR/CVaR cut lines, equity curve, drawdown curve, risk-contribution
bar chart, and a correlation heatmap.

---

## AI Risk Analyst (agent)

A conversational agent that turns the risk engine into a tool it can call. The user asks a
question in natural language ("what is driving my risk?", "what if I move $5k from BTC to
TLT?"); the LLM decides to call `analyze_portfolio` (reusing the current portfolio as
defaults, or overriding fields for what-if scenarios), receives the analysis JSON and
replies with a narrative plus actionable takeaways. The answer is streamed token by token.

```mermaid
flowchart LR
    UI["Chat panel"] -->|"POST /api/agent/chat (SSE)"| Router["agent router"]
    Router --> Loop["agent loop"]
    Loop -->|"tool: analyze_portfolio"| Svc["portfolio service"]
    Loop -->|"chat + tools"| LLM["LLMProvider"]
    Loop -->|"SSE: token / tool_call / done"| UI
```

The LLM layer is provider-agnostic ([`backend/src/riskengine/agent/provider.py`](backend/src/riskengine/agent/provider.py)):
a single OpenAI-compatible client serves both **Ollama** (default, local) and **OpenAI**.

- **Ollama (default, no API key):** install [Ollama](https://ollama.com), then
  `ollama pull llama3.1` and make sure `ollama serve` is running. Leave
  `LLM_PROVIDER=ollama`. The backend reaches it at `OLLAMA_BASE_URL` (from Docker,
  `http://host.docker.internal:11434/v1`; running natively, `http://localhost:11434/v1`).
- **OpenAI:** set `LLM_PROVIDER=openai`, `LLM_MODEL=gpt-4o-mini` and `OPENAI_API_KEY`.

All agent settings live in [`.env.example`](.env.example) (`LLM_PROVIDER`, `LLM_MODEL`,
`LLM_TEMPERATURE`, `OLLAMA_BASE_URL`, `OPENAI_API_KEY`, `AGENT_MAX_TOOL_CALLS`). Use a
model that supports tool/function calling.

---

## Tech stack

- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async) + asyncpg, Alembic,
  NumPy / pandas / SciPy, structlog. Managed with `uv`.
- **AI agent:** OpenAI-compatible tool-calling over an LLM provider abstraction
  (Ollama or OpenAI), streamed to the browser via SSE.
- **Ingestor:** FastAPI, `yfinance`, `tenacity` (retries), APScheduler (daily refresh).
- **Frontend:** React 18, Vite, TypeScript, Recharts.
- **Infra:** PostgreSQL 16, Traefik v3 (TLS via Let's Encrypt), Docker Compose.
- **Quality:** pytest, ruff, mypy, GitHub Actions CI.

---

## Quickstart (local)

The fastest way to iterate is to run Postgres + backend + ingestor in Docker and the frontend
with Vite's dev server.

```bash
# 1. Start the backend stack (Postgres :5433, backend :8000, ingestor :8001)
docker compose -f docker-compose.dev.yml up -d --build

# 2. Run the frontend dev server (proxies /api -> http://localhost:8000)
cd frontend
npm install
npm run dev        # http://localhost:5173
```

- App: http://localhost:5173
- API docs (Swagger): http://localhost:5173/api/docs (through the Vite proxy)
- Health: http://localhost:8000/health

> The Docker dev backend runs with `API_ROOT_PATH=/api` to mirror production, so
> reach Swagger via the proxied URL above rather than `http://localhost:8000/docs`.

Prefer running the backend natively? (docs then live at http://localhost:8000/docs)

```bash
cd backend
uv sync --extra dev
uv run uvicorn riskengine.main:app --reload
```

---

## Production deploy (Hetzner + Traefik + TLS)

Designed for a small Hetzner VM. Everything runs from a single `docker-compose.yml` with
Traefik handling TLS and routing by subdomain.

1. **DNS**: point an `A` record for `riskengine.fjferrada.com` at the server's public IP.
2. **Configure environment**:

   ```bash
   cp .env.example .env
   # edit .env: set DOMAIN, ACME_EMAIL, POSTGRES_PASSWORD, etc.
   ```

3. **Launch**:

   ```bash
   docker compose up -d --build
   ```

Traefik will obtain a Let's Encrypt certificate automatically and serve:

- `https://riskengine.fjferrada.com/` — the app
- `https://riskengine.fjferrada.com/api/docs` — the API docs

Notes:

- HTTP is redirected to HTTPS. Ports 80 and 443 must be open.
- Postgres is not exposed publicly; only Traefik binds host ports.
- The ingestor refreshes all catalogued prices daily (configurable via `INGEST_SCHEDULE_HOUR`).
- Prices are also fetched on demand the first time a ticker is analysed.

---

## API

Base path behind the proxy: `/api`. Interactive docs at `/api/docs` (Swagger) and `/api/redoc`.

| Method | Path                      | Description                                              |
| ------ | ------------------------- | ------------------------------------------------------- |
| GET    | `/api/assets`             | List assets available to build a portfolio.             |
| POST   | `/api/portfolio/analyze`  | Compute VaR, CVaR, metrics and attribution.             |
| POST   | `/api/agent/chat`         | AI Risk Analyst chat (tool-calling, streamed via SSE).  |
| POST   | `/api/ingest`             | Trigger on-demand price ingestion for tickers.          |
| GET    | `/api/health`             | Liveness probe.                                         |
| GET    | `/api/health/db`          | Readiness probe (checks the database).                  |

Example:

```bash
curl -X POST http://localhost:8000/portfolio/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "positions": [
      {"ticker": "AAPL", "usd_amount": 4000},
      {"ticker": "GC=F", "usd_amount": 3000},
      {"ticker": "BTC-USD", "usd_amount": 3000}
    ],
    "confidence_levels": [0.95, 0.99],
    "horizon_days": 1,
    "benchmark": "SPY"
  }'
```

---

## Project layout

```
.
├── backend/            FastAPI service + risk engine + Alembic migrations + tests
│   └── src/riskengine/
│       ├── domain/risk/   pure risk analytics (VaR, metrics, attribution, engine)
│       ├── agent/         AI Risk Analyst (LLM provider, tools, agent loop)
│       ├── api/           routers + dependencies
│       ├── services/      orchestration (portfolio analysis, ingestor client)
│       ├── repositories/  data access
│       ├── db/            ORM models + async session
│       └── schemas/       Pydantic request/response models
├── ingestor/           yfinance ingestion service (FastAPI + APScheduler)
├── frontend/           React + Vite + TypeScript SPA
├── docker-compose.yml       production stack (Traefik + TLS)
├── docker-compose.dev.yml   local stack (Postgres + backend + ingestor)
└── .github/workflows/ci.yml CI: lint, type-check, tests, image builds
```

---

## Development & quality gates

```bash
# Backend
cd backend
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest

# Frontend
cd frontend
npm run build     # runs tsc --noEmit + vite build
```

CI runs all of the above plus Docker image builds on every push and pull request.

## Available assets

Equities (AAPL, MSFT, AMZN, GOOGL, NVDA, JPM, XOM, TSLA), ETFs (SPY, QQQ, TLT, GLD),
commodity futures (Gold `GC=F`, Silver `SI=F`, WTI `CL=F`, Brent `BZ=F`, Nat. gas `NG=F`,
Copper `HG=F`, Wheat `ZW=F`, Corn `ZC=F`), crypto (`BTC-USD`, `ETH-USD`) and FX
(`EURUSD=X`, `JPY=X`). Extend the catalogue in
[`backend/src/riskengine/seed.py`](backend/src/riskengine/seed.py).

## License

MIT
