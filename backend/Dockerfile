# La imagen del backend para desarrollo (la usa docker-compose.yml). En Render usamos Dockerfile.render.
FROM python:3.11-slim
WORKDIR /app
# Primero las dependencias, así Docker reusa este paso si solo cambió el código.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# --reload reinicia el servidor cada vez que guardamos un archivo. Es solo para desarrollo.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]