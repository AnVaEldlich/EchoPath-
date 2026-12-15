#!/bin/sh
# Los proveedores (Render, Railway...) entregan postgres:// o postgresql://;
# SQLAlchemy async necesita el driver asyncpg.
set -e
case "$DATABASE_URL" in
  postgres://*)   DATABASE_URL="postgresql+asyncpg://${DATABASE_URL#postgres://}" ;;
  postgresql://*) DATABASE_URL="postgresql+asyncpg://${DATABASE_URL#postgresql://}" ;;
esac
export DATABASE_URL
exec "$@"
