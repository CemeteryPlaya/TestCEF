#!/bin/sh
set -e

# ждём БД: asyncpg-драйвер не умеет ретраить коннект на старте,
# а compose healthcheck иногда пропускает первую секунду недоступности
until python -c "import asyncio, asyncpg, os; asyncio.run(asyncpg.connect(os.environ['DATABASE_URL'].replace('+asyncpg','')))" 2>/dev/null; do
  echo "waiting for postgres..."
  sleep 1
done

alembic upgrade head

exec "$@"
