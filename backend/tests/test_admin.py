# Pruebas del panel de administración (routers/admin.py): materias, correlatividades y el 403 para alumnos.

import pytest

from app import models


# Un administrador con su token, listo para los pedidos.
@pytest.fixture
def admin_headers(crear_usuario, headers_de):
    crear_usuario("admin@test.com", rol=models.RolEnum.ADMIN)
    return headers_de("admin@test.com")


# Un alumno con su token, para probar que la administración lo frena.
@pytest.fixture
def alumno_headers(crear_usuario, headers_de):
    crear_usuario("alumno@test.com", rol=models.RolEnum.ALUMNO)
    return headers_de("alumno@test.com")


# Un plan chiquito A → B → C para probar correlatividades y ciclos.
@pytest.fixture
def cadena_abc(db, carrera):
    a = models.Materia(carrera_id=carrera.id, codigo="A", nombre="Materia A", anio_carrera=1)
    b = models.Materia(carrera_id=carrera.id, codigo="B", nombre="Materia B", anio_carrera=1)
    c = models.Materia(carrera_id=carrera.id, codigo="C", nombre="Materia C", anio_carrera=2)
    db.add_all([a, b, c])
    db.commit()

    corr_ab = models.Correlatividad(
        materia_id=b.id, correlativa_id=a.id,
        tipo=models.TipoCorrelatividad.CURSAR, requiere=models.RequisitoEnum.APROBADA,
    )
    corr_bc = models.Correlatividad(
        materia_id=c.id, correlativa_id=b.id,
        tipo=models.TipoCorrelatividad.CURSAR, requiere=models.RequisitoEnum.APROBADA,
    )
    db.add_all([corr_ab, corr_bc])
    db.commit()

    return {"a": a.id, "b": b.id, "c": c.id, "corr_ab": corr_ab.id, "corr_bc": corr_bc.id}


# Sin token: 401.
def test_sin_token_401(client):
    assert client.get("/admin/materias").status_code == 401


# Un alumno en la administración de materias: 403.
def test_alumno_403_en_materias(client, alumno_headers, carrera):
    assert client.get("/admin/materias", headers=alumno_headers).status_code == 403
    assert (
        client.post(
            "/admin/materias", json={"carrera_id": carrera.id, "codigo": "X", "nombre": "X", "anio_carrera": 1}, headers=alumno_headers
        ).status_code
        == 403
    )


# Un alumno creando una correlatividad: 403.
def test_alumno_403_en_correlatividades(client, alumno_headers, cadena_abc):
    datos = {
        "materia_id": cadena_abc["a"],
        "correlativa_id": cadena_abc["b"],
        "tipo": "cursar",
        "requiere": "aprobada",
    }
    assert client.post("/admin/correlatividades", json=datos, headers=alumno_headers).status_code == 403


# El admin ve las materias.
def test_admin_lista_materias(client, admin_headers, cadena_abc):
    r = client.get("/admin/materias", headers=admin_headers)
    assert r.status_code == 200
    assert len(r.json()) == 3


# Crear una materia: 201.
def test_crear_materia_nominal(client, admin_headers, carrera):
    r = client.post(
        "/admin/materias", json={"carrera_id": carrera.id, "codigo": "D", "nombre": "Materia D", "anio_carrera": 2}, headers=admin_headers
    )
    assert r.status_code == 201, r.text
    assert r.json()["codigo"] == "D"


# Código repetido en la misma carrera: 409.
def test_crear_materia_codigo_duplicado(client, admin_headers, cadena_abc, carrera):
    r = client.post(
        "/admin/materias", json={"carrera_id": carrera.id, "codigo": "A", "nombre": "Otro nombre", "anio_carrera": 1}, headers=admin_headers
    )
    assert r.status_code == 409


# Nombre repetido en la misma carrera: 409.
def test_crear_materia_nombre_duplicado(client, admin_headers, cadena_abc, carrera):
    r = client.post(
        "/admin/materias", json={"carrera_id": carrera.id, "codigo": "Z", "nombre": "Materia A", "anio_carrera": 1}, headers=admin_headers
    )
    assert r.status_code == 409


# Editar una materia funciona.
def test_actualizar_materia_nominal(client, admin_headers, cadena_abc, carrera):
    r = client.put(
        f"/admin/materias/{cadena_abc['a']}",
        json={"codigo": "A2", "nombre": "Materia A renombrada", "anio_carrera": 3},
        headers=admin_headers,
    )
    assert r.status_code == 200
    assert r.json() == {"id": cadena_abc["a"], "carrera_id": carrera.id, "codigo": "A2", "nombre": "Materia A renombrada", "anio_carrera": 3}


# Editar una materia que no existe: 404.
def test_actualizar_materia_inexistente(client, admin_headers):
    r = client.put(
        "/admin/materias/9999", json={"codigo": "X", "nombre": "X", "anio_carrera": 1}, headers=admin_headers
    )
    assert r.status_code == 404


# Ponerle a una materia el código de otra: 409.
def test_actualizar_a_codigo_de_otra_materia(client, admin_headers, cadena_abc):
    r = client.put(
        f"/admin/materias/{cadena_abc['a']}",
        json={"codigo": "B", "nombre": "Materia A", "anio_carrera": 1},
        headers=admin_headers,
    )
    assert r.status_code == 409


# Una materia sin dependencias se borra.
def test_borrar_materia_sin_dependencias(client, admin_headers, carrera):
    creada = client.post(
        "/admin/materias", json={"carrera_id": carrera.id, "codigo": "D", "nombre": "Materia D", "anio_carrera": 2}, headers=admin_headers
    ).json()
    r = client.delete(f"/admin/materias/{creada['id']}", headers=admin_headers)
    assert r.status_code == 204


# No se borra si otra la tiene de correlativa: 409.
def test_borrar_materia_que_es_correlativa_de_otra(client, admin_headers, cadena_abc):
    r = client.delete(f"/admin/materias/{cadena_abc['a']}", headers=admin_headers)
    assert r.status_code == 409


# No se borra si algún alumno la tiene cargada en su historial: 409.
def test_borrar_materia_con_historial_cargado(client, admin_headers, cadena_abc, crear_usuario, db):
    alumno = crear_usuario("alumno@test.com")
    db.add(
        models.HistorialAcademico(
            alumno_id=alumno.id, materia_id=cadena_abc["c"], estado=models.EstadoHistorial.CURSANDO
        )
    )
    db.commit()

    r = client.delete(f"/admin/materias/{cadena_abc['c']}", headers=admin_headers)
    assert r.status_code == 409


# Borrar una que no existe: 404.
def test_borrar_materia_inexistente(client, admin_headers):
    r = client.delete("/admin/materias/9999", headers=admin_headers)
    assert r.status_code == 404


# El admin ve las correlatividades.
def test_admin_lista_correlatividades(client, admin_headers, cadena_abc):
    r = client.get("/admin/correlatividades", headers=admin_headers)
    assert r.status_code == 200
    assert len(r.json()) == 2


# Una materia correlativa de sí misma: 400.
def test_correlatividad_autocorrelativa(client, admin_headers, cadena_abc):
    datos = {
        "materia_id": cadena_abc["a"],
        "correlativa_id": cadena_abc["a"],
        "tipo": "cursar",
        "requiere": "aprobada",
    }
    r = client.post("/admin/correlatividades", json=datos, headers=admin_headers)
    assert r.status_code == 400


# Una correlatividad con una materia que no existe: 404.
def test_correlatividad_materia_inexistente(client, admin_headers, cadena_abc):
    datos = {
        "materia_id": 9999,
        "correlativa_id": cadena_abc["a"],
        "tipo": "cursar",
        "requiere": "aprobada",
    }
    r = client.post("/admin/correlatividades", json=datos, headers=admin_headers)
    assert r.status_code == 404


# La misma correlatividad dos veces: 409 (B ya pide A en cadena_abc).
def test_correlatividad_duplicada(client, admin_headers, cadena_abc):
    datos = {
        "materia_id": cadena_abc["b"],
        "correlativa_id": cadena_abc["a"],
        "tipo": "cursar",
        "requiere": "aprobada",
    }
    r = client.post("/admin/correlatividades", json=datos, headers=admin_headers)
    assert r.status_code == 409


# Agregar C → A cuando ya hay A → B → C cerraría un ciclo: 400 (_crearia_ciclo).
def test_correlatividad_crearia_ciclo(client, admin_headers, cadena_abc):
    datos = {
        "materia_id": cadena_abc["a"],
        "correlativa_id": cadena_abc["c"],
        "tipo": "final",
        "requiere": "aprobada",
    }
    r = client.post("/admin/correlatividades", json=datos, headers=admin_headers)
    assert r.status_code == 400
    assert "circular" in r.json()["detail"].lower()


# Una flecha que no cierra un círculo sí se acepta.
def test_correlatividad_consistente_no_es_ciclo(client, admin_headers, cadena_abc):
    datos = {
        "materia_id": cadena_abc["c"],
        "correlativa_id": cadena_abc["a"],
        "tipo": "final",
        "requiere": "aprobada",
    }
    r = client.post("/admin/correlatividades", json=datos, headers=admin_headers)
    assert r.status_code == 201, r.text


# Borrar una correlatividad funciona.
def test_borrar_correlatividad_nominal(client, admin_headers, cadena_abc):
    r = client.delete(f"/admin/correlatividades/{cadena_abc['corr_ab']}", headers=admin_headers)
    assert r.status_code == 204


# Borrar una correlatividad que no existe: 404.
def test_borrar_correlatividad_inexistente(client, admin_headers):
    r = client.delete("/admin/correlatividades/9999", headers=admin_headers)
    assert r.status_code == 404


# Después de tocar el plan desde el panel, el grafo y /alumnos/me siguen andando.
def test_sin_regresion_en_grafo_y_me(client, admin_headers, alumno_headers, cadena_abc):
    assert client.get("/grafo", headers=alumno_headers).status_code == 200
    r_alumno = client.get("/auth/me", headers=alumno_headers)
    assert r_alumno.json()["rol"] == "alumno"
    r_admin = client.get("/auth/me", headers=admin_headers)
    assert r_admin.json()["rol"] == "admin"
