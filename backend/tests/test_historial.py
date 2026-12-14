# Pruebas de las reglas del historial (routers/alumnos.py): cambios de estado, notas mínimas,
# correlatividades y el panel de avance.


# Una materia sin correlativas se puede cursar.
def test_cursar_materia_disponible(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    r = client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "cursando"},
        headers=headers,
    )
    assert r.status_code == 200, r.text
    assert r.json()["estado"] == "cursando"


# Una materia bloqueada no: 400.
def test_cursar_materia_bloqueada(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    r = client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m2"], "estado": "cursando"},
        headers=headers,
    )
    assert r.status_code == 400


# Aprobar sin nota: 400.
def test_aprobar_sin_nota_falla(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "cursando"},
        headers=headers,
    )
    r = client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "aprobada"},
        headers=headers,
    )
    assert r.status_code == 400


# De cursando a aprobada con buena nota: es una promoción y funciona.
def test_promocion_directa_desde_cursando(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "cursando"},
        headers=headers,
    )
    r = client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "aprobada", "nota": 8},
        headers=headers,
    )
    assert r.status_code == 200, r.text
    assert r.json() == {"materia_id": materias_basicas["m1"], "estado": "aprobada", "nota": 8}


# No se puede aprobar si faltan las correlativas para el final.
def test_aprobar_sin_cumplir_correlativas_de_final(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "cursando"},
        headers=headers,
    )
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "regular"},
        headers=headers,
    )
    r = client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m2"], "estado": "cursando"},
        headers=headers,
    )
    assert r.status_code == 200, r.text

    r = client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m2"], "estado": "aprobada", "nota": 8},
        headers=headers,
    )
    assert r.status_code == 400


# Una aprobada no se cambia: 409.
def test_materia_aprobada_no_se_puede_modificar(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "cursando"},
        headers=headers,
    )
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "aprobada", "nota": 9},
        headers=headers,
    )
    r = client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "libre"},
        headers=headers,
    )
    assert r.status_code == 409


# De sin cursar a regular no se puede: 400.
def test_transicion_invalida(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    r = client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "regular"},
        headers=headers,
    )
    assert r.status_code == 400


# Una materia que no existe (o no es de su carrera): 404.
def test_materia_inexistente(client, crear_usuario, headers_de):
    crear_usuario("alumno@test.com")
    r = client.put(
        "/alumnos/me/historial",
        json={"materia_id": 9999, "estado": "cursando"},
        headers=headers_de("alumno@test.com"),
    )
    assert r.status_code == 404


# El DELETE vuelve la materia a sin cursar.
def test_corregir_carga_borra_el_registro(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "cursando"},
        headers=headers,
    )
    r = client.delete(f"/alumnos/me/historial/{materias_basicas['m1']}", headers=headers)
    assert r.status_code == 204

    grafo = client.get("/grafo", headers=headers).json()
    nodo = next(n for n in grafo["nodos"] if n["materia_id"] == materias_basicas["m1"])
    assert nodo["estado"] == "disponible"


# El DELETE funciona aunque la materia esté aprobada.
def test_corregir_carga_funciona_incluso_ya_aprobada(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "cursando"},
        headers=headers,
    )
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "aprobada", "nota": 10},
        headers=headers,
    )
    r = client.delete(f"/alumnos/me/historial/{materias_basicas['m1']}", headers=headers)
    assert r.status_code == 204


# Borrar algo que no se cargó: 404.
def test_eliminar_historial_sin_registro(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    r = client.delete(
        f"/alumnos/me/historial/{materias_basicas['m1']}", headers=headers_de("alumno@test.com")
    )
    assert r.status_code == 404


# El panel de avance de un alumno nuevo: todo en cero y sin promedio.
def test_dashboard_alumno_recien_registrado(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    r = client.get("/alumnos/me/dashboard", headers=headers_de("alumno@test.com"))
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["total_materias"] == 3
    assert cuerpo["aprobadas"] == 0
    assert cuerpo["porcentaje_avance"] == 0.0
    assert cuerpo["promedio"] is None


# Con una aprobada, el porcentaje y el promedio se calculan bien.
def test_dashboard_con_una_materia_aprobada(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "cursando"},
        headers=headers,
    )
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "aprobada", "nota": 8},
        headers=headers,
    )
    r = client.get("/alumnos/me/dashboard", headers=headers)
    cuerpo = r.json()
    assert cuerpo["aprobadas"] == 1
    assert cuerpo["porcentaje_avance"] == round(1 / 3 * 100, 1)
    assert cuerpo["promedio"] == 8.0


# Atajo: cargar una materia como cursando.
def _cursar(client, headers, materia_id):
    return client.put(
        "/alumnos/me/historial",
        json={"materia_id": materia_id, "estado": "cursando"},
        headers=headers,
    )


# Atajo: cargar una materia como aprobada con una nota.
def _aprobar(client, headers, materia_id, nota):
    return client.put(
        "/alumnos/me/historial",
        json={"materia_id": materia_id, "estado": "aprobada", "nota": nota},
        headers=headers,
    )


# Promocionar con 6: 400. Si alguien baja el mínimo de 7, esta prueba falla.
def test_promocionar_con_menos_de_siete_falla(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    _cursar(client, headers, materias_basicas["m1"])
    r = _aprobar(client, headers, materias_basicas["m1"], 6)
    assert r.status_code == 400
    assert "promocionar" in r.json()["detail"]


# Promocionar con 7 funciona. Si alguien sube el mínimo, esta prueba falla.
def test_promocionar_con_siete_funciona(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    _cursar(client, headers, materias_basicas["m1"])
    r = _aprobar(client, headers, materias_basicas["m1"], 7)
    assert r.status_code == 200, r.text
    assert r.json()["nota"] == 7


# El final con 3: 400.
def test_aprobar_el_final_con_menos_de_cuatro_falla(
    client, crear_usuario, headers_de, materias_basicas
):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    _cursar(client, headers, materias_basicas["m1"])
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "regular"},
        headers=headers,
    )
    r = _aprobar(client, headers, materias_basicas["m1"], 3)
    assert r.status_code == 400
    assert "final" in r.json()["detail"]


# El final con 4 funciona.
def test_aprobar_el_final_con_cuatro_funciona(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    _cursar(client, headers, materias_basicas["m1"])
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "regular"},
        headers=headers,
    )
    r = _aprobar(client, headers, materias_basicas["m1"], 4)
    assert r.status_code == 200, r.text
    assert r.json()["nota"] == 4
