#!/usr/bin/env sh
set -e

echo "[entrypoint] Applying database migrations..."
alembic upgrade head

echo "[entrypoint] Starting RiskEngine API on :8000"
exec uvicorn riskengine.main:app --host 0.0.0.0 --port 8000 --proxy-headers
