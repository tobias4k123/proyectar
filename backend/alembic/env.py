# La configuración de Alembic: le dice cómo conectarse a la base y qué tablas tiene que conocer.
# Lo usa "alembic upgrade head": en desarrollo a mano, y en Render lo corre iniciar.sh al arrancar.

import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool, create_engine

from alembic import context

from app.database import Base

# Importamos los modelos para que queden registrados en Base.metadata (models.py).
# Sin esta línea, Alembic no ve las tablas. Por eso el noqa: parece un import sin usar, pero hace falta.
from app.models import Usuario, Materia, Correlatividad, HistorialAcademico  # noqa

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Contra esto compara Alembic cuando generamos una migración nueva con --autogenerate.
target_metadata = Base.metadata


# Modo "offline": en vez de tocar la base, escribe el SQL que correría. Casi no lo usamos.
def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


# El modo normal: se conecta a la base y aplica las migraciones que falten.
# La dirección sale de DATABASE_URL (docker-compose.yml en desarrollo, Render en producción);
# si no está, usa la base de docker compose en el puerto 5433.
def run_migrations_online() -> None:
    database_url = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg2://proyectar_user:proyectar_password@localhost:5433/proyectar_db",
    )
    connectable = create_engine(database_url)

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
