#!/usr/bin/env bash
# Sobe PostgreSQL/Redis e valida API, Processing Service e Queue Service.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

PG_USER="${POSTGRES_USER:-flowlab}"
PG_DB="${POSTGRES_DB:-flowlab}"
TEST_DB="${TEST_DB_NAME:-flowlab_test}"

docker compose up -d --wait postgres redis

if ! docker compose exec -T postgres psql -U "$PG_USER" -d "$PG_DB" -tAc \
  "SELECT 1 FROM pg_database WHERE datname = '$TEST_DB'" | grep -q 1; then
  docker compose exec -T postgres psql -U "$PG_USER" -d "$PG_DB" -c "CREATE DATABASE $TEST_DB"
fi

cd services/api
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/python -m pip install -q -e ".[dev]"

.venv/bin/ruff check app tests migrations
.venv/bin/mypy app
.venv/bin/pytest -q --cov=app --cov-report=term-missing

cd "$ROOT/services/queue-service"
npm ci
npm run typecheck
npm run build
npm test

cd "$ROOT/services/provider-adapter"
go test -race -cover ./...
go vet ./...
