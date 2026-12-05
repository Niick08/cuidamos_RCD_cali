#!/bin/sh
# Preparación antes de arrancar la API
set -e
if [ "${MODO_DEMO:-0}" = "1" ]; then
  flask --app api claves-demo     # usuarios de prueba con clave demo1234
fi
exec "$@"                         # luego ejecuta el CMD del Dockerfile (gunicorn)