#!/bin/sh
# Preparación antes de arrancar la API
set -e
if [ "${MODO_DEMO:-0}" = "1" ]; then
  flask --app api claves-demo     # usuarios de prueba con clave demo1234
fi
if [ "${CARGAR_DATOS_REALES:-1}" = "1" ]; then
  if python -c "import os,psycopg,sys; c=psycopg.connect(os.environ['DATABASE_URL']); sys.exit(0 if c.execute('select count(*) from rcd.comuna').fetchone()[0] <= 3 else 1)"; then
    python scripts/cargar_datos_reales.py || echo "No se pudieron cargar los datos de la IDESC; sigue con los de prueba"
  fi
fi
exec "$@"                         