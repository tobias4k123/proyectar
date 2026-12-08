"""
La aplicación tal como se publica en internet: un solo servicio que atiende
la API y también entrega la interfaz ya compilada.

- La API (la misma de `main.py`) queda bajo /api.
- Todo lo demás son los archivos de la interfaz. Una ruta que no es un
  archivo (/mi-carrera, /admin…) devuelve index.html y la resuelve React en
  el navegador, igual que cuando se usa la aplicación en desarrollo.

Así la interfaz y la API comparten dominio: no hace falta configurar CORS ni
saber de antemano la dirección del servidor. En desarrollo se sigue usando
`main.py` con docker compose, como siempre.
"""
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

# En internet la clave para firmar los tokens no puede ser la de desarrollo,
# que está escrita en el repositorio: si falta, el servidor no arranca.
if not os.environ.get("SECRET_KEY"):
    raise RuntimeError("Falta definir SECRET_KEY para publicar la aplicación")

from .main import app as api  # noqa: E402  (después del control de SECRET_KEY)

CARPETA_INTERFAZ = Path(os.environ.get("CARPETA_INTERFAZ", "/app/interfaz"))


class InterfazDeUnaSolaPagina(StaticFiles):
    """Archivos estáticos que, si no encuentran la ruta, devuelven index.html."""

    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as error:
            if error.status_code != 404:
                raise
            return await super().get_response("index.html", scope)


aplicacion = FastAPI(title="ProyectAR", docs_url=None, redoc_url=None, openapi_url=None)
aplicacion.mount("/api", api)
aplicacion.mount("/", InterfazDeUnaSolaPagina(directory=CARPETA_INTERFAZ, html=True), name="interfaz")
