#!/bin/sh
# Lo que corre el servidor de Render cada vez que arranca (lo llama el CMD de Dockerfile.render).
# set -e: si un paso falla, se corta todo. Mejor no arrancar que arrancar con la base a medias.
set -e

# Paso 1: creamos o actualizamos las tablas con las migraciones de alembic/versions/.
alembic upgrade head

# Paso 2: cargamos los planes de estudio (seed_plan_estudios.py), pero solo si la base está vacía.
# Si lo corriéramos siempre, una carrera que borramos desde el panel volvería a aparecer
# cada vez que el servicio se despierta.
python -m app.seed_plan_estudios --solo-si-esta-vacia

# Paso 3: el administrador inicial, con ADMIN_EMAIL y ADMIN_PASSWORD (crear_admin.py).
python -m app.crear_admin

# Paso 4: el servidor. exec hace que uvicorn reemplace a este script, así recibe directo las señales de Render.
# Render nos dice el puerto en PORT. --proxy-headers es porque adelante está el proxy de Render (que maneja el HTTPS).
exec uvicorn app.produccion:aplicacion --host 0.0.0.0 --port "${PORT:-10000}" \
  --proxy-headers --forwarded-allow-ips="*"
