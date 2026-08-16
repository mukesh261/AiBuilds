#!/bin/sh
set -e

echo "Running database migrations..."
alembic upgrade head

if [ "${SEED_ON_STARTUP:-true}" = "true" ]; then
  # Seeds only when the database has no login yet, so restarts keep your data.
  if python -c "
import sys
from sqlalchemy import select
from app.db import SessionLocal
from app.models import User

with SessionLocal() as db:
    sys.exit(0 if db.scalars(select(User)).first() is None else 1)
"; then
    echo "Empty database detected - loading seed + synthetic sample data..."
    python -m app.seed
  else
    echo "Database already seeded - skipping seed."
  fi
fi

exec "$@"
