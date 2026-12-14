# Pruebas de lo que publicamos en Render: produccion.py y crear_admin.py.

import importlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app import crear_admin, models


# Arma una interfaz falsa en una carpeta temporal y carga produccion.py con una SECRET_KEY de prueba.
@pytest.fixture
def produccion(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<html>interfaz</html>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log('hola')")
    monkeypatch.setenv("SECRET_KEY", "clave-de-prueba")
    monkeypatch.setenv("CARPETA_INTERFAZ", str(tmp_path))
    import app.produccion

    return TestClient(importlib.reload(app.produccion).aplicacion)


# La API responde bajo /api.
def test_la_api_queda_bajo_api(produccion, carrera):
    r = produccion.get("/api/carreras")
    assert r.status_code == 200
    assert r.json()[0]["nombre"] == "Carrera de prueba"


# Los archivos de la interfaz se entregan tal cual.
def test_los_archivos_de_la_interfaz_se_entregan_tal_cual(produccion):
    assert produccion.get("/assets/app.js").text == "console.log('hola')"


# Las rutas de React devuelven index.html (corre una vez por ruta).
@pytest.mark.parametrize("ruta", ["/", "/mi-carrera", "/admin", "/registro"])
def test_las_rutas_de_la_interfaz_devuelven_index(produccion, ruta):
    r = produccion.get(ruta)
    assert r.status_code == 200
    assert "interfaz" in r.text


# Sin SECRET_KEY, produccion.py no arranca.
def test_sin_secret_key_no_arranca(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    import app.produccion

    with pytest.raises(RuntimeError):
        importlib.reload(app.produccion)


# Las variables ADMIN_EMAIL y ADMIN_PASSWORD de prueba.
@pytest.fixture
def entorno_admin(monkeypatch, db):
    monkeypatch.setattr(crear_admin, "SessionLocal", sessionmaker(bind=db.get_bind()))
    monkeypatch.setenv("ADMIN_EMAIL", "admin@proyectar.app")
    monkeypatch.setenv("ADMIN_PASSWORD", "una-clave")


# crear_admin crea el administrador y puede iniciar sesión.
def test_crea_el_admin_y_puede_entrar(entorno_admin, client, db):
    assert "creado" in crear_admin.crear_admin_inicial()
    usuario = db.query(models.Usuario).filter_by(email="admin@proyectar.app").one()
    assert usuario.rol == models.RolEnum.ADMIN
    r = client.post("/auth/login", data={"username": "admin@proyectar.app", "password": "una-clave"})
    assert r.status_code == 200


# Correrlo dos veces no duplica nada.
def test_crear_admin_es_idempotente(entorno_admin, db):
    crear_admin.crear_admin_inicial()
    assert "ya es administrador" in crear_admin.crear_admin_inicial()
    assert db.query(models.Usuario).filter_by(email="admin@proyectar.app").count() == 1


# Si el usuario ya existía, le da el rol de admin.
def test_promueve_un_usuario_que_ya_existia(entorno_admin, crear_usuario, db):
    crear_usuario("admin@proyectar.app")
    assert "ahora es administrador" in crear_admin.crear_admin_inicial()


# Sin las variables, no hace nada.
def test_sin_variables_no_hace_nada(monkeypatch, db):
    monkeypatch.delenv("ADMIN_EMAIL", raising=False)
    assert "sin definir" in crear_admin.crear_admin_inicial()


# Con un email inválido, no crea nada.
def test_rechaza_un_email_invalido(entorno_admin, monkeypatch, db):
    monkeypatch.setenv("ADMIN_EMAIL", "admin@localhost")
    assert "no es un email válido" in crear_admin.crear_admin_inicial()
    assert db.query(models.Usuario).count() == 0
