# La aplicación tal como la publicamos en Render: un solo servicio con la API en /api y la interfaz en /.
# La arranca iniciar.sh. En desarrollo no se usa: ahí seguimos con main.py y docker compose.
# Como interfaz y API están en el mismo dominio, acá no hace falta CORS.

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

# Si falta la SECRET_KEY no arrancamos: la de desarrollo está escrita en el repositorio.
# Por eso importamos main.py recién después de este control.
if not os.environ.get("SECRET_KEY"):
    raise RuntimeError("Falta definir SECRET_KEY para publicar la aplicación")

from .main import app as api  # noqa: E402  (después del control de SECRET_KEY)

# Dónde está la interfaz ya compilada. La deja ahí Dockerfile.render.
CARPETA_INTERFAZ = Path(os.environ.get("CARPETA_INTERFAZ", "/app/interfaz"))


# Entrega los archivos de la interfaz. Si piden una ruta que no es un archivo (/admin, /mi-carrera),
# devolvemos index.html y React resuelve la ruta en el navegador. Sin esto, recargar en /admin daría 404.
class InterfazDeUnaSolaPagina(StaticFiles):
    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as error:
            if error.status_code != 404:
                raise
            return await super().get_response("index.html", scope)


# La aplicación publicada: montamos la API de main.py bajo /api y la interfaz en /.
# Swagger queda en /api/docs.
aplicacion = FastAPI(title="ProyectAR", docs_url=None, redoc_url=None, openapi_url=None)
aplicacion.mount("/api", api)
aplicacion.mount("/", InterfazDeUnaSolaPagina(directory=CARPETA_INTERFAZ, html=True), name="interfaz")
