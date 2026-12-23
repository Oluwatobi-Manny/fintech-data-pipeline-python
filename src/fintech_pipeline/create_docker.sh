#!/bin/env bash

set -euo pipefail

echo "Creating fintech-pg container"

docker run --name fintech-pg \
  -e POSTGRES_PASSWORD=devpass \
  -e POSTGRES_DB=fintech \
  -p 5433:5432 \
  -d postgres:16

# docker start fintech-pg
# docker exec -i fintech-pg psql -U postgres -d fintech < sql/schema.sql --to create table
# docker exec fintech-pg psql -U postgres -d fintech -c "\d transactions" --to confirm table
# docker exec -it fintech-pg psql -U postgres -d fintech --to open the interactive sql