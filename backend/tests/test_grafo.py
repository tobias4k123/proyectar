# Pruebas de grafo.py a través de sus rutas: estados, ruta crítica y simulación.


# Busca una materia en la respuesta del grafo.
def _materia(grafo, materia_id):
    return next(n for n in grafo["nodos"] if n["materia_id"] == materia_id)


# Un alumno nuevo: solo la primera materia está disponible, las demás bloqueadas.
def test_grafo_sin_historial_todo_bloqueado_salvo_la_raiz(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    r = client.get("/grafo", headers=headers_de("alumno@test.com"))
    assert r.status_code == 200
    grafo = r.json()
    assert _materia(grafo, materias_basicas["m1"])["estado"] == "disponible"
    assert _materia(grafo, materias_basicas["m2"])["estado"] == "bloqueada"
    assert _materia(grafo, materias_basicas["m3"])["estado"] == "bloqueada"
    assert len(grafo["aristas"]) == 3


# puede_promocionar se prende cuando se cumplen las correlativas para el final.
def test_puede_promocionar_cuando_cumple_correlativas_finales(
    client, crear_usuario, headers_de, materias_basicas
):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m1"], "estado": "cursando"},
        headers=headers,
    )
    grafo = client.get("/grafo", headers=headers).json()
    nodo = _materia(grafo, materias_basicas["m1"])
    assert nodo["estado"] == "cursando"
    assert nodo["puede_promocionar"] is True


# puede_rendir_final queda apagado si falta la correlativa aprobada.
def test_no_puede_rendir_final_sin_la_correlativa_aprobada(
    client, crear_usuario, headers_de, materias_basicas
):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    for estado in ("cursando", "regular"):
        client.put(
            "/alumnos/me/historial",
            json={"materia_id": materias_basicas["m1"], "estado": estado},
            headers=headers,
        )
    client.put(
        "/alumnos/me/historial",
        json={"materia_id": materias_basicas["m2"], "estado": "cursando"},
        headers=headers,
    )
    grafo = client.get("/grafo", headers=headers).json()
    assert _materia(grafo, materias_basicas["m2"])["puede_promocionar"] is False


# Un alumno nuevo: la ruta crítica es la cadena entera.
def test_ruta_critica_nominal(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    r = client.get("/grafo/ruta-critica", headers=headers_de("alumno@test.com"))
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["longitud"] == 3
    assert [m["materia_id"] for m in cuerpo["materias"]] == [
        materias_basicas["m1"],
        materias_basicas["m2"],
        materias_basicas["m3"],
    ]


# Al aprobar materias, la ruta crítica se acorta.
def test_ruta_critica_se_achica_al_aprobar(client, crear_usuario, headers_de, materias_basicas):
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
    r = client.get("/grafo/ruta-critica", headers=headers)
    cuerpo = r.json()
    assert cuerpo["longitud"] == 2
    assert materias_basicas["m1"] not in [m["materia_id"] for m in cuerpo["materias"]]


# La simulación muestra materias aprobadas, pero el historial real sigue igual.
def test_simulacion_no_persiste_nada(client, crear_usuario, headers_de, materias_basicas):
    crear_usuario("alumno@test.com")
    headers = headers_de("alumno@test.com")
    r = client.get(
        "/grafo/simulacion",
        params={"materias_aprobadas": [materias_basicas["m1"]]},
        headers=headers,
    )
    assert r.status_code == 200
    cuerpo = r.json()
    nodo_simulado = _materia(cuerpo, materias_basicas["m1"])
    assert nodo_simulado["estado"] == "aprobada"
    assert nodo_simulado["simulado"] is True
    assert materias_basicas["m1"] not in [m["materia_id"] for m in cuerpo["ruta_critica"]]

    grafo_real = client.get("/grafo", headers=headers).json()
    assert _materia(grafo_real, materias_basicas["m1"])["estado"] == "disponible"
    assert _materia(grafo_real, materias_basicas["m1"])["simulado"] is False


# Simular una materia que no existe: 404.
def test_simulacion_materia_inexistente(client, crear_usuario, headers_de):
    crear_usuario("alumno@test.com")
    r = client.get(
        "/grafo/simulacion",
        params={"materias_aprobadas": [9999]},
        headers=headers_de("alumno@test.com"),
    )
    assert r.status_code == 404


# Sin token no hay grafo: 401.
def test_grafo_requiere_autenticacion(client):
    assert client.get("/grafo").status_code == 401
    assert client.get("/grafo/ruta-critica").status_code == 401
    assert client.get("/grafo/simulacion").status_code == 401
