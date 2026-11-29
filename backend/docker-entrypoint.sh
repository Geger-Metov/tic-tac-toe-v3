#!/bin/sh
set -e

# compose.yaml delays this container until the DB is healthy
# (depends_on: db: condition: service_healthy), so no wait-for-postgres is needed.
echo "Applying database migrations..."
alembic upgrade head

echo "Starting server..."
exec uvicorn tic_tac_toe.main:app --host 0.0.0.0 --port 8000
