# Pruebas de varias carreras: aislamiento entre carreras, cambio de carrera, el ABM y los 9 planes.

import networkx as nx
import pytest

from app import models
from app.planes_de_estudio import PLANES, PLANES_PARA_IMPORTAR, correlatividades_resueltas
from app.seed_plan_estudios import cargar_planes_de_estudio


# Una segunda carrera, para probar que lo de una no se mezcla con la otra.
@pytest.fixture
def otra_carrera(db):
    c = models.Carrera(nombre="Otra carrera", correlatividades_oficiales=False)
    db.add(c)
    db.commit()
    m = models.Materia(carrera_id=c.id, codigo="M1", nombre="Materia Uno", anio_carrera=1)
    db.add(m)
    db.commit()
    return {"carrera": c.id, "materia": m.id}


# Un administrador con su token.
@pytest.fixture
def admin_headers(crear_usuario, headers_de):
    crear_usuario("admin@test.com", rol=models.RolEnum.ADMIN)
    return headers_de("admin@test.com")


# /carreras no pide token y trae la cantidad de materias de cada una.
def test_listar_carreras_es_publico_y_cuenta_materias(client, carrera, materias_basicas, otra_carrera):
    r = client.get("/carreras")
    assert r.status_code == 200
    por_nombre = {c["nombre"]: c for c in r.json()}
    assert por_nombre["Carrera de prueba"]["cantidad_materias"] == 3
    assert por_nombre["Otra carrera"]["cantidad_materias"] == 1
    assert por_nombre["Otra carrera"]["correlatividades_oficiales"] is False


# Registrarse sin carrera: 422 (lo frena Pydantic).
def test_registro_sin_carrera_falla(client):
    r = client.post(
        "/auth/register",
        json={"nombre": "Sin Carrera", "email": "sin@test.com", "password": "clave123"},
    )
    assert r.status_code == 422


# Registrarse con una carrera que no existe: 400 (lo frena auth.py).
def test_registro_con_carrera_inexistente_falla(client):
    r = client.post(
        "/auth/register",
        json={"nombre": "X", "email": "x@test.com", "password": "clave123", "carrera_id": 999},
    )
    assert r.status_code == 400


# /auth/me trae la carrera del alumno.
def test_me_devuelve_la_carrera(client, crear_usuario, headers_de, carrera):
    crear_usuario("alumno@test.com")
    r = client.get("/auth/me", headers=headers_de("alumno@test.com"))
    assert r.json()["carrera"] == {
        "id": carrera.id,
        "nombre": "Carrera de prueba",
        "correlatividades_oficiales": True,
    }


# El grafo solo tiene las materias de su carrera.
def test_el_grafo_solo_trae_la_carrera_del_alumno(
    client, crear_usuario, headers_de, materias_basicas, otra_carrera
):
    crear_usuario("alumno@test.com")
    grafo = client.get("/grafo", headers=headers_de("alumno@test.com")).json()
    ids = {n["materia_id"] for n in grafo["nodos"]}
    assert ids == set(materias_basicas.values())
    assert otra_carrera["materia"] not in ids


# No se puede cargar una materia de otra carrera: 404.
def test_no_se_carga_historial_de_otra_carrera(
    client, crear_usuario, headers_de, materias_basicas, otra_carrera
):
    crear_usuario("alumno@test.com")
    r = client.put(
        "/alumnos/me/historial",
        json={"materia_id": otra_carrera["materia"], "estado": "cursando"},
        headers=headers_de("alumno@test.com"),
    )
    assert r.status_code == 404


# Tampoco se puede simular con una materia de otra carrera.
def test_no_se_simula_una_materia_de_otra_carrera(
    client, crear_usuario, headers_de, materias_basicas, otra_carrera
):
    crear_usuario("alumno@test.com")
    r = client.get(
        "/grafo/simulacion",
        params={"materias_aprobadas": [otra_carrera["materia"]]},
        headers=headers_de("alumno@test.com"),
    )
    assert r.status_code == 404


# Cambiar de carrera y volver: el historial sigue ahí.
def test_cambiar_de_carrera_conserva_el_historial(
    client, crear_usuario, headers_de, carrera, materias_basicas, otra_carrera
):
    crear_usuario("alumno@test.com")
    h = headers_de("alumno@test.com")
    client.put("/alumnos/me/historial", json={"materia_id": materias_basicas["m1"], "estado": "cursando"}, headers=h)

    r = client.put("/alumnos/me/carrera", json={"carrera_id": otra_carrera["carrera"]}, headers=h)
    assert r.status_code == 200
    assert r.json()["carrera"]["nombre"] == "Otra carrera"
    assert client.get("/alumnos/me/dashboard", headers=h).json()["cursando"] == 0

    client.put("/alumnos/me/carrera", json={"carrera_id": carrera.id}, headers=h)
    assert client.get("/alumnos/me/dashboard", headers=h).json()["cursando"] == 1


# Cambiar a una carrera que no existe: 404.
def test_cambiar_a_carrera_inexistente(client, crear_usuario, headers_de):
    crear_usuario("alumno@test.com")
    r = client.put("/alumnos/me/carrera", json={"carrera_id": 999}, headers=headers_de("alumno@test.com"))
    assert r.status_code == 404


# El panel filtra las materias por carrera.
def test_admin_filtra_materias_por_carrera(client, admin_headers, materias_basicas, otra_carrera):
    r = client.get("/admin/materias", params={"carrera_id": otra_carrera["carrera"]}, headers=admin_headers)
    assert [m["id"] for m in r.json()] == [otra_carrera["materia"]]


# Dos carreras pueden tener una materia con el mismo nombre.
def test_mismo_nombre_en_dos_carreras_se_permite(client, admin_headers, otra_carrera, carrera):
    r = client.post(
        "/admin/materias",
        json={"carrera_id": carrera.id, "codigo": "M1", "nombre": "Materia Uno", "anio_carrera": 1},
        headers=admin_headers,
    )
    assert r.status_code == 201, r.text


# Una correlatividad entre materias de dos carreras distintas: 400.
def test_correlatividad_entre_carreras_se_rechaza(client, admin_headers, materias_basicas, otra_carrera):
    r = client.post(
        "/admin/correlatividades",
        json={
            "materia_id": materias_basicas["m2"],
            "correlativa_id": otra_carrera["materia"],
            "tipo": "cursar",
            "requiere": "cursada",
        },
        headers=admin_headers,
    )
    assert r.status_code == 400


# Crear una carrera y marcarla como oficial.
def test_admin_crea_y_marca_oficial_una_carrera(client, admin_headers):
    r = client.post("/admin/carreras", json={"nombre": "Carrera nueva"}, headers=admin_headers)
    assert r.status_code == 201, r.text
    nueva = r.json()
    assert nueva["correlatividades_oficiales"] is False
    assert nueva["cantidad_materias"] == 0

    r = client.put(
        f"/admin/carreras/{nueva['id']}",
        json={"nombre": "Carrera nueva", "plan": "Plan 999", "correlatividades_oficiales": True},
        headers=admin_headers,
    )
    assert r.status_code == 200
    assert r.json()["correlatividades_oficiales"] is True


# Una carrera con un nombre que ya existe: 409.
def test_carrera_con_nombre_repetido(client, admin_headers, carrera):
    r = client.post("/admin/carreras", json={"nombre": "Carrera de prueba"}, headers=admin_headers)
    assert r.status_code == 409


# Un alumno no puede crear carreras: 403.
def test_alumno_no_crea_carreras(client, crear_usuario, headers_de):
    crear_usuario("alumno@test.com")
    r = client.post("/admin/carreras", json={"nombre": "X"}, headers=headers_de("alumno@test.com"))
    assert r.status_code == 403


# Cada uno de los 9 planes no tiene ciclos (corre una vez por plan).
@pytest.mark.parametrize("plan", PLANES + PLANES_PARA_IMPORTAR, ids=lambda p: p["nombre"])
def test_cada_plan_es_un_grafo_sin_ciclos(plan):
    correlatividades = correlatividades_resueltas(plan)
    G = nx.DiGraph()
    G.add_nodes_from(codigo for codigo, _, _ in plan["materias"])
    G.add_edges_from((correlativa, materia) for materia, correlativa, _, _ in correlatividades)
    assert nx.is_directed_acyclic_graph(G)
    claves = [(m, c, t) for m, c, t, _ in correlatividades]
    assert len(claves) == len(set(claves)), "hay una correlatividad repetida"


# Análisis de Sistemas conserva sus 45 correlatividades oficiales.
def test_el_plan_oficial_conserva_sus_45_correlatividades():
    oficial = next(p for p in PLANES if p["correlatividades_oficiales"])
    assert len(oficial["materias"]) == 23
    assert len(correlatividades_resueltas(oficial)) == 45


# Cargar los planes dos veces no duplica nada.
def test_la_carga_de_planes_es_idempotente(db):
    primera = cargar_planes_de_estudio(db)
    segunda = cargar_planes_de_estudio(db)
    assert len(primera) == 7
    assert all(r["materias_nuevas"] == 0 and r["correlatividades_nuevas"] == 0 for r in segunda)
    assert db.query(models.Carrera).count() == 7


# La ruta crítica se calcula con el plan de la carrera del alumno.
def test_ruta_critica_de_otra_carrera(client, db, headers_de):
    cargar_planes_de_estudio(db)
    hidrocarburos = db.query(models.Carrera).filter_by(nombre="Tecnicatura Superior en Hidrocarburos").one()
    client.post(
        "/auth/register",
        json={"nombre": "A", "email": "hid@test.com", "password": "clave123", "carrera_id": hidrocarburos.id},
    )
    ruta = client.get("/grafo/ruta-critica", headers=headers_de("hid@test.com")).json()["materias"]
    assert ruta, "la ruta crítica no puede estar vacía para un alumno que recién empieza"

    codigos = [m["codigo"] for m in ruta]
    assert all(c.startswith("HID-") for c in codigos)
    pares = {
        (c.correlativa.codigo, c.materia.codigo)
        for c in db.query(models.Correlatividad).all()
        if c.materia.carrera_id == hidrocarburos.id
    }
    assert all((a, b) in pares for a, b in zip(codigos, codigos[1:]))
