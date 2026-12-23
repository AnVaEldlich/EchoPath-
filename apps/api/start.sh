#!/bin/sh
# Arranque "todo en uno" para planes gratuitos: migra, lanza el worker de arq
# sincroniza el currículo, lanza el worker de arq en segundo plano y deja al API
# como proceso principal.
#   RUN_WORKER=0  -> solo API (si despliegas el worker como servicio aparte)
#   RUN_MIGRATIONS=0 -> omite alembic
set -e
if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
  alembic upgrade head
fi
echopath content sync
if [ "${RUN_WORKER:-1}" = "1" ]; then
  arq echopath.worker.WorkerSettings &
fi
exec fastapi run src/echopath/main.py --host 0.0.0.0 --port "${PORT:-8000}"
