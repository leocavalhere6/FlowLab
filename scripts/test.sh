#!/usr/bin/env bash
# Sobe o PostgreSQL, garante o banco de testes e executa lint, typecheck e pytest da API.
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

docker compose up -d --wait postgres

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
.venv/bin/pytest -q
