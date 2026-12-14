# La imagen del frontend para desarrollo (la usa docker-compose.yml): corre el servidor de Vite.
# En Render no se usa: ahí la interfaz se compila dentro de Dockerfile.render.
FROM node:22-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
# --host deja entrar desde fuera del contenedor; si no, Vite solo escucha adentro.
CMD ["npm", "run", "dev", "--", "--host"]