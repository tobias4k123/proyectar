# Este es el punto de entrada de la API: acá creamos la aplicación FastAPI y le enchufamos todos los routers.
# En desarrollo lo arranca Uvicorn (backend/Dockerfile). En Render, produccion.py lo monta bajo /api.

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import admin, alumnos, auth, carreras, grafo

# La aplicación en sí. Con el título y la versión, FastAPI arma solo la documentación en /docs.
app = FastAPI(title="ProyectAR API", version="1.0")

# CORS: le damos permiso a la interfaz (que en desarrollo corre en otro puerto) para leer nuestras respuestas.
# Son los puertos de Vite: 3000 cuando corre en Docker y 5173 cuando corre suelto.
# expose_headers deja que el navegador lea el nombre del PDF que se descarga desde Administración.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

# Enchufamos los cinco routers. Cada uno trae sus propias rutas desde la carpeta routers/.
app.include_router(auth.router)
app.include_router(carreras.router)
app.include_router(grafo.router)
app.include_router(alumnos.router)
app.include_router(admin.router)


# Ruta de prueba para saber si el servidor está vivo. Render la consulta como /api/ (render.yaml).
@app.get("/")
def read_root():
    return {"mensaje": "¡Hola, ProyectAR! El backend está funcionando perfectamente."}
