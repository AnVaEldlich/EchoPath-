#!/bin/sh
# Antes de cada despliegue (preDeployCommand de Render): migraciones y currículo.
# Pasa por docker-entrypoint.sh para convertir DATABASE_URL al driver asyncpg aunque la
# plataforma no aplique el ENTRYPOINT de la imagen (si ya lo aplicó, la conversión no cambia nada).
# Ambos pasos son idempotentes. Las migraciones deben ser compatibles con el código anterior.
set -e
exec ./docker-entrypoint.sh sh -c "alembic upgrade head && echopath content sync"
