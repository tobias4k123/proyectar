# Lo que preparan todas las pruebas. pytest lee este archivo solo, antes de correr cualquier prueba.
# La idea: usar una base SQLite en memoria en vez de PostgreSQL, así no hace falta Docker
# y cada prueba arranca de una base vacía.

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models, security
from app.database import Base, get_db
from app.main import app

# La base de prueba: SQLite en memoria. StaticPool y check_same_thread=False hacen falta porque FastAPI
# corre nuestros endpoints en otro hilo, y SQLite se queja si la conexión se usa desde otro hilo.
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Igual que get_db de database.py, pero con la base de prueba.
def _override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# El cambiazo: cuando un endpoint pida get_db, FastAPI le da la de prueba. Los routers no se enteran.
app.dependency_overrides[get_db] = _override_get_db


# autouse=True: corre sola en cada prueba. Crea las tablas antes y las borra después,
# así ninguna prueba depende de otra ni del orden.
@pytest.fixture(autouse=True)
def _base_limpia():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


# Una sesión para que la prueba prepare datos directo en la base.
@pytest.fixture
def db():
    sesion = TestingSessionLocal()
    try:
        yield sesion
    finally:
        sesion.close()


# Un cliente que le hace pedidos HTTP a la aplicación sin levantar un servidor.
@pytest.fixture
def client():
    return TestClient(app)


# La carrera de las pruebas. Todo usuario y materia de prueba es de esta carrera, salvo que la prueba arme otra.
@pytest.fixture
def carrera(db):
    c = models.Carrera(nombre="Carrera de prueba", correlatividades_oficiales=True)
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


# Crea usuarios directo en la base, sin pasar por el registro. Así también podemos crear administradores,
# que /auth/register nunca crea.
@pytest.fixture
def crear_usuario(db, carrera):
    # La función que devuelve la fixture: la llamamos en cada prueba con el email y, si hace falta, el rol.
    def _crear(email, password="clave123", rol=models.RolEnum.ALUMNO, nombre="Usuario de prueba",
               carrera_id=None):
        usuario = models.Usuario(
            nombre=nombre,
            email=email,
            password=security.hash_password(password),
            rol=rol,
            carrera_id=carrera_id or carrera.id,
        )
        db.add(usuario)
        db.commit()
        db.refresh(usuario)
        return usuario

    return _crear


# Hace un login de verdad y devuelve el encabezado con el token, listo para usar en los pedidos.
@pytest.fixture
def headers_de(client):
    # Igual: la fixture devuelve esta función y la prueba la llama con el email del usuario.
    def _headers(email, password="clave123"):
        r = client.post("/auth/login", data={"username": email, "password": password})
        assert r.status_code == 200, r.text
        token = r.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _headers


# Un plan chiquito: M1 → M2 → M3. M2 pide M1 cursada para cursar y aprobada para el final;
# M3 pide M2 aprobada para cursar. Alcanza para probar todas las reglas.
@pytest.fixture
def materias_basicas(db, carrera):
    m1 = models.Materia(carrera_id=carrera.id, codigo="M1", nombre="Materia Uno", anio_carrera=1)
    m2 = models.Materia(carrera_id=carrera.id, codigo="M2", nombre="Materia Dos", anio_carrera=1)
    m3 = models.Materia(carrera_id=carrera.id, codigo="M3", nombre="Materia Tres", anio_carrera=2)
    db.add_all([m1, m2, m3])
    db.commit()

    db.add_all(
        [
            models.Correlatividad(
                materia_id=m2.id,
                correlativa_id=m1.id,
                tipo=models.TipoCorrelatividad.CURSAR,
                requiere=models.RequisitoEnum.CURSADA,
            ),
            models.Correlatividad(
                materia_id=m2.id,
                correlativa_id=m1.id,
                tipo=models.TipoCorrelatividad.FINAL,
                requiere=models.RequisitoEnum.APROBADA,
            ),
            models.Correlatividad(
                materia_id=m3.id,
                correlativa_id=m2.id,
                tipo=models.TipoCorrelatividad.CURSAR,
                requiere=models.RequisitoEnum.APROBADA,
            ),
        ]
    )
    db.commit()

    return {"m1": m1.id, "m2": m2.id, "m3": m3.id}
