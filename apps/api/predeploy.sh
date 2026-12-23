#!/bin/sh
# Antes de cada despliegue (preDeployCommand de Render): migraciones.
# Pasa por docker-entrypoint.sh para convertir DATABASE_URL al driver asyncpg aunque la
# plataforma no aplique el ENTRYPOINT de la imagen (si ya lo aplicó, la conversión no cambia nada).
# La sincronización del currículo ocurre al arrancar el API, incluso en planes sin predeploy.
# Las migraciones deben ser compatibles con el código anterior.
set -e
exec ./docker-entrypoint.sh alembic upgrade head
