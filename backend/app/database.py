# Acá armamos la conexión con PostgreSQL. Todos los routers piden la base a través de get_db.

import os

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# La dirección de la base sale de la variable DATABASE_URL: la pone docker-compose.yml en desarrollo
# y Render cuando está publicado. El valor de acá es solo para correrlo fuera de Docker.
SQLALCHEMY_DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg2://proyectar_user:proyectar_password@localhost:5433/proyectar_db",
)

# engine es la conexión con el motor; SessionLocal fabrica sesiones. autocommit=False quiere decir
# que nada se guarda hasta que hacemos db.commit() en el router.
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base es la clase madre de todos los modelos de models.py.
Base = declarative_base()

# Le presta una sesión a cada pedido y la cierra al final, pase lo que pase (por eso el finally).
# Los endpoints la piden con Depends(get_db). En las pruebas, conftest.py la reemplaza por una SQLite.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
