#!/bin/sh
# Normaliza DATABASE_URL para SQLAlchemy async (driver asyncpg):
#  - postgres:// y postgresql:// -> postgresql+asyncpg://
#  - sslmode=require (Neon, Render...) -> ssl=require; asyncpg no entiende sslmode
#  - channel_binding=... se descarta (asyncpg no lo admite)
set -e
case "$DATABASE_URL" in
  postgres://*)   DATABASE_URL="postgresql+asyncpg://${DATABASE_URL#postgres://}" ;;
  postgresql://*) DATABASE_URL="postgresql+asyncpg://${DATABASE_URL#postgresql://}" ;;
esac
DATABASE_URL=$(printf '%s' "$DATABASE_URL" \
  | sed -e 's/sslmode=/ssl=/' -e 's/[&?]channel_binding=[a-z]*//' )
export DATABASE_URL
exec "$@"
