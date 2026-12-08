#!/bin/sh
# Arranque del servicio publicado (ver Dockerfile.render y render.yaml).
set -e

# 1. Crea o actualiza las tablas.
alembic upgrade head

# 2. Carga los planes de estudio solo la primera vez, con la base vacía. Si
#    se corriera en cada arranque, una carrera eliminada desde el panel
#    volvería a aparecer cada vez que el servicio se despierta.
python -m app.seed_plan_estudios --solo-si-esta-vacia

# 3. Administrador inicial, desde ADMIN_EMAIL y ADMIN_PASSWORD.
python -m app.crear_admin

# 4. El servidor. Render indica el puerto en la variable PORT.
exec uvicorn app.produccion:aplicacion --host 0.0.0.0 --port "${PORT:-10000}" \
  --proxy-headers --forwarded-allow-ips="*"
