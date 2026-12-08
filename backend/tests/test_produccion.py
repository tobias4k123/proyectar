"""La aplicación publicada: API bajo /api, interfaz en /, y el administrador inicial."""
import importlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app import crear_admin, models


@pytest.fixture
def produccion(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<html>interfaz</html>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log('hola')")
    monkeypatch.setenv("SECRET_KEY", "clave-de-prueba")
    monkeypatch.setenv("CARPETA_INTERFAZ", str(tmp_path))
    import app.produccion

    return TestClient(importlib.reload(app.produccion).aplicacion)


def test_la_api_queda_bajo_api(produccion, carrera):
    r = produccion.get("/api/carreras")
    assert r.status_code == 200
    assert r.json()[0]["nombre"] == "Carrera de prueba"


def test_los_archivos_de_la_interfaz_se_entregan_tal_cual(produccion):
    assert produccion.get("/assets/app.js").text == "console.log('hola')"


@pytest.mark.parametrize("ruta", ["/", "/mi-carrera", "/admin", "/registro"])
def test_las_rutas_de_la_interfaz_devuelven_index(produccion, ruta):
    # Al recargar /mi-carrera el navegador pide esa ruta al servidor: tiene
    # que recibir la interfaz, no un 404.
    r = produccion.get(ruta)
    assert r.status_code == 200
    assert "interfaz" in r.text


def test_sin_secret_key_no_arranca(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    import app.produccion

    with pytest.raises(RuntimeError):
        importlib.reload(app.produccion)


# ---------- Administrador inicial ----------


@pytest.fixture
def entorno_admin(monkeypatch, db):
    # El script abre su propia sesión: se la apunta a la base de los tests.
    monkeypatch.setattr(crear_admin, "SessionLocal", sessionmaker(bind=db.get_bind()))
    monkeypatch.setenv("ADMIN_EMAIL", "admin@proyectar.app")
    monkeypatch.setenv("ADMIN_PASSWORD", "una-clave")


def test_crea_el_admin_y_puede_entrar(entorno_admin, client, db):
    assert "creado" in crear_admin.crear_admin_inicial()
    usuario = db.query(models.Usuario).filter_by(email="admin@proyectar.app").one()
    assert usuario.rol == models.RolEnum.ADMIN
    r = client.post("/auth/login", data={"username": "admin@proyectar.app", "password": "una-clave"})
    assert r.status_code == 200


def test_crear_admin_es_idempotente(entorno_admin, db):
    crear_admin.crear_admin_inicial()
    assert "ya es administrador" in crear_admin.crear_admin_inicial()
    assert db.query(models.Usuario).filter_by(email="admin@proyectar.app").count() == 1


def test_promueve_un_usuario_que_ya_existia(entorno_admin, crear_usuario, db):
    crear_usuario("admin@proyectar.app")
    assert "ahora es administrador" in crear_admin.crear_admin_inicial()


def test_sin_variables_no_hace_nada(monkeypatch, db):
    monkeypatch.delenv("ADMIN_EMAIL", raising=False)
    assert "sin definir" in crear_admin.crear_admin_inicial()


def test_rechaza_un_email_invalido(entorno_admin, monkeypatch, db):
    monkeypatch.setenv("ADMIN_EMAIL", "admin@localhost")
    assert "no es un email válido" in crear_admin.crear_admin_inicial()
    assert db.query(models.Usuario).count() == 0
