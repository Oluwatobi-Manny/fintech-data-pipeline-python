#!/usr/bin/env bash
set -euo pipefail

CONTAINER_NAME="${CONTAINER_NAME:-fintech-pg}"
DB_NAME="${DB_NAME:-fintech_test}"
MAX_WAIT="${MAX_WAIT:-30}"

# 1. Fail fast if Docker Desktop / daemon isn't running
if ! docker info >/dev/null 2>&1; then
  echo "Error: Docker is not running. Start Docker first." >&2
  exit 1
fi

# 2. Fail fast if the container doesn't exist or isn't started
if ! docker container inspect -f '{{.State.Running}}' "${CONTAINER_NAME}" 2>/dev/null | grep -q true; then
  echo "Error: Container '${CONTAINER_NAME}' is not running." >&2
  exit 1
fi

# 3. Wait for PostgreSQL with a bounded timeout
echo "Waiting for PostgreSQL in '${CONTAINER_NAME}' (timeout: ${MAX_WAIT}s)..."
elapsed=0
until docker exec "${CONTAINER_NAME}" pg_isready -U postgres >/dev/null 2>&1; do
  if (( elapsed >= MAX_WAIT )); then
    echo "Error: Timed out after ${MAX_WAIT}s waiting for PostgreSQL." >&2
    exit 1
  fi
  sleep 1
  ((elapsed++))
done

echo "Ensuring database '${DB_NAME}' exists..."
docker exec "${CONTAINER_NAME}" psql -U postgres -tc \
  "SELECT 1 FROM pg_database WHERE datname = '${DB_NAME}'" | grep -q 1 \
  || docker exec "${CONTAINER_NAME}" psql -U postgres -c "CREATE DATABASE \"${DB_NAME}\";"

echo "Database '${DB_NAME}' is ready"
