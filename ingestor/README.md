# RiskEngine Ingestor

Fetches historical market data via [`yfinance`](https://github.com/ranaroussi/yfinance)
and upserts adjusted-close prices into PostgreSQL. Exposes an on-demand
`POST /ingest` endpoint and runs a daily scheduled refresh (APScheduler).

See the [root README](../README.md) for the full architecture.
