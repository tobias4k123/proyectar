# ProyectAR — Sistema de Gestión de Éxito Académico

ProyectAR modela el plan de estudios de la **Tecnicatura en Análisis de Sistemas** (Plan 634, Resolución 1328, IFES Neuquén) como un grafo dirigido: cada materia es un nodo y cada correlatividad es una arista. A partir del historial del alumno calcula en tiempo real qué materias puede cursar, cuáles están bloqueadas y cuál es la **ruta crítica** hacia el egreso, y permite **simular** escenarios ("¿y si apruebo estas materias?") sin tocar el historial real.

Proyecto final de *Prácticas Profesionalizantes II* — IFES Neuquén. Integrantes: Jeremías Velasco, Dante Nicolás Mercado, Tobías Piflacs. Docente: Prof. Silvia Hoferek.

> ProyectAR es una herramienta de seguimiento personal: **no reemplaza al SIU-Guaraní** ni es el registro académico oficial.

## Qué incluye

| Para el alumno | Para el administrador |
|---|---|
| Registro, login y logout (JWT) | Alta, edición y baja de materias |
| **Mi Carrera**: el plan completo como mapa, con el estado de cada materia (aprobada, regular, cursando, disponible, bloqueada) | Alta y baja de correlatividades (tipo *cursar*/*final*, requiere *cursada*/*aprobada*) |
| Al tocar una materia, un panel explica en texto qué necesita, por qué está bloqueada y qué habilita, y permite cargar su estado y su nota | Validación de integridad: rechaza correlatividades que cerrarían una dependencia circular |
| **Ruta crítica** y **simulador**: dos capas sobre el mismo mapa; el simulador no toca el historial real | Acceso restringido por rol (el resto de los usuarios recibe 403) |
| **Vista de lista**: la misma información en tabla, para cargar varias materias seguidas | |
| **Inicio**: porcentaje de avance, promedio y conteos por estado | |
| **Modo claro y oscuro**: arranca según la preferencia del sistema y se cambia desde el encabezado | |

## Requisitos

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (incluye Docker Compose v2).
- Git.

No hace falta instalar Python, Node ni PostgreSQL: todo corre en contenedores.

## Puesta en marcha (menos de 5 minutos)

```bash
# 1. Clonar y entrar
git clone https://github.com/tobias4k123/proyectar.git
cd proyectar

# 2. Construir y levantar los tres servicios (base de datos, backend, frontend)
docker compose up --build -d

# 3. Crear las tablas
docker compose exec backend alembic upgrade head

# 4. Cargar los planes de estudio de las 7 carreras
docker compose exec backend python -m app.seed_plan_estudios
```

> El paso 4 se puede repetir sin duplicar nada: también sirve para sumar las carreras nuevas a una base que ya tenía cargada la Tecnicatura en Análisis de Sistemas.

### Carreras incluidas

| Carrera | Materias | Correlatividades |
|---|---|---|
| Tecnicatura en Análisis de Sistemas (Plan 634) | 23 | **oficiales** (Res. 1328) |
| Tecnicatura Superior en Soporte de Infraestructura de TI | 21 | de ejemplo |
| Traductorado Público en Inglés | 33 | de ejemplo |
| Tecnicatura Superior en Geología | 24 | de ejemplo |
| Tecnicatura Superior en Hidrocarburos | 25 | de ejemplo |
| Profesorado de Educación Física | 40 | de ejemplo |
| Tecnicatura Superior en Marketing | 27 | de ejemplo |

Las materias de todas las carreras son las del IFES. Las correlatividades de las seis carreras nuevas **no son las oficiales**: el instituto no las publica, así que el equipo las armó según el orden de cursada y el contenido de cada materia (ver `backend/app/planes_de_estudio.py`). La aplicación se lo avisa al alumno, y el administrador puede reemplazarlas por las reales desde el panel y marcar la carrera como oficial.

> Si el paso 3 falla con `connection refused`, la base de datos todavía estaba arrancando: esperá unos segundos y repetilo.

Listo. Abrí **http://localhost:3000**, tocá *Registrate* y creá tu cuenta.

| Servicio | URL |
|---|---|
| Aplicación (frontend) | http://localhost:3000 |
| API (backend) | http://localhost:8000 |
| Documentación de la API (Swagger UI) | http://localhost:8000/docs |
| PostgreSQL (desde tu máquina) | `localhost:5433` — usuario `proyectar_user`, base `proyectar_db` |

Para ver los logs: `docker compose logs -f`. Para apagar todo: `docker compose down`.

## Importar una carrera desde PDF

Desde **Administración**, cada carrera se puede descargar como PDF («Descargar PDF») y una carrera nueva se puede sumar importando su PDF («Importar desde PDF»). El PDF tiene que tener el formato de ProyectAR, que es justamente el que genera la descarga (ver `docs/planes/README.md`).

La importación tiene dos pasos: primero se lee el archivo y se muestra una vista previa con las materias por año y, si los hay, los errores con la fila donde están (una correlativa que no existe, un código repetido, un ciclo). Nada se guarda hasta que el administrador confirma, y al confirmar el servidor vuelve a leer y validar el archivo.

En `docs/planes/para-importar/` hay dos carreras listas para probarlo: Desarrollo de Software y Ciencia de Datos e IA.

Una carrera también se puede **eliminar** con todas sus materias y correlatividades, salvo que algún usuario la tenga elegida o haya historial cargado en sus materias.

## Publicar en internet

La aplicación se puede publicar gratis en Render como un solo servicio (API en `/api`, interfaz en `/`) con una base PostgreSQL, a partir de `render.yaml`. Paso a paso, límites del plan gratuito y cómo darla de baja: [`docs/publicar-en-render.md`](docs/publicar-en-render.md).

## Crear el primer administrador

`/auth/register` siempre crea cuentas de **alumno** (a propósito: nadie puede asignarse permisos de administrador desde la API). Para tener un administrador, registrá la cuenta normalmente desde la aplicación y después promovela:

```bash
docker compose exec backend python -m app.promover_admin tu_correo@ejemplo.com
```

El cambio es inmediato, sin volver a iniciar sesión (el rol se lee de la base en cada request). Al recargar, aparece el link **Administración** en el menú. El script es idempotente: correrlo de nuevo no hace nada.

## Tests y calidad

```bash
docker compose exec backend pytest -v
```

La suite (137 tests, `backend/tests/`) cubre autenticación y control de rol, la máquina de estados del historial, el cálculo del grafo, la ruta crítica, el simulador, la administración del plan, el aislamiento entre carreras, la validez de los planes incluidos (que ninguno tenga ciclos), la exportación e importación de planes en PDF y el arranque de la versión publicada, incluyendo casos borde. Usa su propia base SQLite en memoria, así que no toca los datos del contenedor de PostgreSQL.

GitHub Actions ejecuta `pytest`, el lint (`oxlint`) y el build del frontend en cada Pull Request hacia `main` (`.github/workflows/ci.yml`).

**Medición de rendimiento** (RNF-01, objetivo < 500 ms):

```bash
docker compose exec backend python -m app.medir_rendimiento
```

Con el plan real sobre PostgreSQL en Docker, el peor p95 medido fue de 73 ms.

## Arquitectura

```
proyectar/
├── docker-compose.yml        # db (PostgreSQL 15) + backend + frontend
├── backend/                  # API REST — Python 3.11, FastAPI
│   ├── app/
│   │   ├── main.py           # aplicación y CORS
│   │   ├── models.py         # Usuario, Carrera, Materia, Correlatividad, HistorialAcademico
│   │   ├── grafo.py          # grafo (NetworkX): estados, ruta crítica, simulación
│   │   ├── routers/          # auth, carreras, alumnos, grafo, admin
│   │   ├── planes_de_estudio.py    # materias y correlatividades de las 7 carreras
│   │   ├── seed_plan_estudios.py   # carga de los planes en la base
│   │   ├── plan_pdf.py             # genera el PDF de un plan
│   │   ├── importar_pdf.py         # lee y valida un plan desde su PDF
│   │   ├── promover_admin.py       # promueve un usuario a administrador
│   │   └── medir_rendimiento.py    # medición de tiempos de respuesta
│   ├── alembic/              # migraciones
│   └── tests/                # suite de pytest
└── frontend/                 # React 19 + Vite
    └── src/
        ├── pages/            # Dashboard, MiCarrera, Admin, Login, Register
        ├── components/mapa/   # mapa de materias, panel de detalle, vista de lista
        ├── components/admin/  # pantallas de administración
        ├── store/            # sesión (Zustand)
        └── lib/              # cliente de la API, layout del mapa, requisitos, estados
```

**Stack:** FastAPI · SQLAlchemy · Alembic · PostgreSQL · NetworkX · JWT (python-jose) · bcrypt (costo 12) · React · React Router · TanStack Query · Zustand · Tailwind CSS · Docker Compose.

El mapa de materias se dibuja con posiciones calculadas y un `<svg>` propio, sin librería de diagramas: así entra entero en pantalla, sin desplazamiento ni zoom, y acompaña el tamaño del resto de la interfaz.

### Variables de entorno

Las define `docker-compose.yml` para el backend y el frontend:

| Variable | Servicio | Descripción |
|---|---|---|
| `DATABASE_URL` | backend | Cadena de conexión a PostgreSQL (apunta al contenedor `db`) |
| `SECRET_KEY` | backend | Clave con la que se firman los JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | backend | Duración del token (60 por defecto) |
| `VITE_API_URL` | frontend | URL de la API que usa el navegador (`http://localhost:8000`) |

> **Atención:** los valores de `docker-compose.yml` son **solo para desarrollo**. En un despliegue real, `SECRET_KEY` y las credenciales de la base van en un `.env` que no se versiona.

### API

La referencia completa e interactiva está en http://localhost:8000/docs. Resumen:

| Grupo | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/logout` |
| Alumno | `GET /alumnos/me`, `PUT /alumnos/me/historial`, `DELETE /alumnos/me/historial/{materia_id}`, `GET /alumnos/me/dashboard` |
| Grafo | `GET /grafo`, `GET /grafo/ruta-critica`, `GET /grafo/simulacion` |
| Administración (solo rol admin) | `GET/POST /admin/materias`, `PUT/DELETE /admin/materias/{id}`, `GET/POST /admin/correlatividades`, `DELETE /admin/correlatividades/{id}` |

Rutas sin token → `401`. Rutas de administración con un usuario alumno → `403`.

## Problemas frecuentes

- **Hice un cambio en el frontend y no se ve.** Con el proyecto en un volumen montado desde Windows, el hot-reload a veces no se entera de los cambios. Probá `docker compose down && docker compose up --build -d` antes de sospechar del código.
- **El puerto 3000, 8000 o 5433 está ocupado.** Cerrá el programa que lo usa o cambiá el puerto de la izquierda en `docker-compose.yml` (por ejemplo `"3001:5173"`).
- **Quiero empezar de cero con la base de datos.** `docker compose down -v` borra los contenedores **y todos los datos**; después repetí los pasos 2 a 4.
- **Cambié los modelos y necesito una migración nueva.** `docker compose exec backend alembic revision --autogenerate -m "descripcion"` y luego `alembic upgrade head`.
- **Git marca archivos como modificados sin que los haya tocado.** Es un tema de fin de línea (Windows); el repo incluye un `.gitattributes` que lo normaliza. Si persiste, hacé `git add --renormalize .` y revisá `git status`.

## Trabajo en equipo

Cada integrante levanta su **propio** entorno con `docker compose`, por lo que cada uno tiene su propia base de datos local: los usuarios y los cambios hechos desde las herramientas de administración no se comparten entre máquinas por `git pull` (viaja el código, no los datos). Para compartir datos, todos deberían apuntar `DATABASE_URL` a una misma instancia de PostgreSQL accesible por red.

El flujo de trabajo es una rama por cambio y Pull Request hacia `main`; el CI debe estar en verde antes de mergear.

## Documentación adicional

- [Protocolo de la prueba de usabilidad](docs/prueba-de-usabilidad.md) (RNF-04).
