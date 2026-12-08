# Publicar ProyectAR en internet (Render, plan gratuito)

ProyectAR se publica como **un solo servicio web** más **una base PostgreSQL**, los dos gratis en [Render](https://render.com). El servicio atiende la API en `/api` y entrega la interfaz ya compilada en `/`, así que todo queda bajo una sola dirección (`https://….onrender.com`).

Todo está descripto en `render.yaml` (un *Blueprint*): Render lee ese archivo y crea el servicio y la base solo.

## Antes de empezar: los límites del plan gratuito

| Qué | Límite |
|---|---|
| Servicio web | Se **duerme** después de 15 minutos sin visitas. La primera visita después tarda **alrededor de un minuto** en despertarlo |
| Base de datos | **Vence a los 30 días** de creada. Después hay 14 días de gracia y Render la **borra con todos los datos** |
| Datos | Sin copias de seguridad. Para la exposición alcanza; no es para uso real |

Por eso conviene crearla **cerca de la fecha de la exposición** y darla de baja después.

## Paso 0 (recomendado): probar la imagen en tu compu

Con Docker Desktop abierto, desde la carpeta `proyectar`:

```powershell
docker compose up -d db
docker build -f Dockerfile.render -t proyectar-render .
docker run --rm -p 10000:10000 --network proyectar_default `
  -e DATABASE_URL=postgresql://proyectar_user:proyectar_password@db:5432/proyectar_db `
  -e SECRET_KEY=prueba-local -e ADMIN_EMAIL=admin@proyectar.app -e ADMIN_PASSWORD=Prueba1234 `
  proyectar-render
```

Abrí http://localhost:10000. Es exactamente lo que va a correr en Render. Para cortarlo: `Ctrl + C`.

Usa la base de tu `docker compose`, así que le agrega el usuario administrador de la prueba (no toca lo demás).

> Si `--network proyectar_default` da error, mirá el nombre real con `docker network ls` (es el nombre de la carpeta seguido de `_default`).

## Paso 1: crear la cuenta en Render

1. Entrá a https://render.com y tocá **Get Started**.
2. Registrate **con GitHub** (así Render ya puede ver los repositorios).

## Paso 2: darle acceso a Render al repositorio

Render tiene que poder leer `tobias4k123/proyectar`. Hay dos caminos:

- **A. Lo autoriza Tobías (el dueño del repo).** Cuando Render pida instalar su aplicación de GitHub, tiene que hacerlo una cuenta con permiso de administrador sobre el repo. Si la cuenta de Render es tuya, Tobías puede instalar la aplicación de Render desde su GitHub y darle acceso a `proyectar`.
- **B. Usar un fork propio.** En GitHub, en el repo, tocá **Fork** para copiarlo a tu cuenta (`Kumalodon/proyectar`) y conectá Render a ese fork. Ojo: cada vez que se mergee algo en el repo original, tenés que tocar **Sync fork** en tu copia para que Render lo publique.

## Paso 3: crear todo con el Blueprint

1. En el panel de Render: **New +** → **Blueprint**.
2. Elegí el repositorio y la rama **main**.
3. Render lee `render.yaml` y muestra lo que va a crear: el servicio **proyectar** y la base **proyectar-db**, los dos en plan **Free**.
4. Te pide dos valores. Son los datos del administrador inicial:
   - **ADMIN_EMAIL**: un email real con formato válido (no sirven dominios como `.test` o `localhost`).
   - **ADMIN_PASSWORD**: una contraseña que no uses en otro lado. **No la escribas en el repo ni en el chat.**
5. Tocá **Apply** (o **Deploy Blueprint**).

La primera publicación tarda unos **5 a 10 minutos**: Render compila la interfaz, instala el servidor, crea las tablas, carga las 7 carreras y crea el administrador. Lo podés seguir en **Logs** del servicio. Al final tiene que aparecer:

```
Administrador '…' creado.
Uvicorn running on http://0.0.0.0:10000
```

## Paso 4: probarlo

1. Arriba, en la página del servicio, está la dirección (`https://proyectar-xxxx.onrender.com`). Abrila.
2. Entrá con el administrador del paso 3 y revisá:
   - **Mi Carrera** muestra el mapa.
   - En **Administración**, **Importar desde PDF** funciona con los archivos de `docs/planes/para-importar/`.
3. Desde otra ventana (o el celular), registrá un alumno y probá el mapa, la ruta crítica y el simulador.

## El día de la exposición

- **Abrí la página 2 minutos antes** para despertar el servicio. Mientras despierta, Render muestra una pantalla de carga.
- Tené preparados los dos PDF para importar.
- Si algo falla, el plan B es la versión local con `docker compose`.

## Después: darla de baja

En el panel de Render:

1. Servicio **proyectar** → **Settings** → abajo de todo, **Delete Web Service**.
2. Base **proyectar-db** → **Settings** → **Delete Database**.
3. Si quedó el Blueprint, en **Blueprints** → **proyectar** → **Delete Blueprint**.

Si no hacés nada, la base vence sola a los 30 días y el servicio queda sin datos.

## Qué hay en el repo para esto

| Archivo | Para qué |
|---|---|
| `render.yaml` | El Blueprint: servicio web y base de datos, plan gratuito |
| `Dockerfile.render` | Compila la interfaz y arma la imagen del servidor con la interfaz adentro |
| `backend/iniciar.sh` | Al arrancar: migraciones, carga de los planes (solo la primera vez), administrador inicial y servidor |
| `backend/app/produccion.py` | La API bajo `/api` y la interfaz en `/`. Sin `SECRET_KEY` no arranca |
| `backend/app/crear_admin.py` | Crea el administrador desde `ADMIN_EMAIL` y `ADMIN_PASSWORD` |

La clave para firmar los tokens (`SECRET_KEY`) la genera Render: nadie la escribe ni queda en el repo.
