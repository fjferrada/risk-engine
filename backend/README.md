# RiskEngine Backend

FastAPI service that computes historical Value-at-Risk (VaR) and a suite of
portfolio risk/return metrics. See the [root README](../README.md) for the full
architecture and quickstart.

## Local development

```bash
uv sync --extra dev
uv run uvicorn riskengine.main:app --reload
```

Interactive API docs: http://localhost:8000/docs

## Tests

```bash
uv run pytest
uv run ruff check .
uv run mypy
```
