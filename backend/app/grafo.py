# El corazón del proyecto: acá armamos el plan de estudios como un grafo con NetworkX y calculamos,
# para cada alumno, qué materias puede cursar y cuál es su ruta crítica.
# Nada de esto se guarda: se calcula en cada pedido, así nunca queda desactualizado.
# Lo usan routers/grafo.py (el mapa), routers/alumnos.py (las reglas al cargar una materia) y el dashboard.

import networkx as nx
from sqlalchemy.orm import Session

from . import models


# Todo se calcula con la carrera del alumno: esto nos dice cuál es.
def carrera_del_alumno(db: Session, alumno_id: int) -> int | None:
    alumno = db.query(models.Usuario).filter(models.Usuario.id == alumno_id).first()
    return alumno.carrera_id if alumno else None


# Las materias de una carrera: van a ser los nodos del grafo.
def _materias_de(db: Session, carrera_id: int | None):
    return db.query(models.Materia).filter(models.Materia.carrera_id == carrera_id).all()


# Las correlatividades de una carrera: van a ser las flechas. Como una correlatividad siempre une
# materias de la misma carrera, alcanza con filtrar por la carrera de la materia que la exige.
def _correlatividades_de(db: Session, carrera_id: int | None):
    return (
        db.query(models.Correlatividad)
        .join(models.Materia, models.Correlatividad.materia_id == models.Materia.id)
        .filter(models.Materia.carrera_id == carrera_id)
        .all()
    )


# Arma el grafo: una materia por nodo y una flecha por correlatividad, que va de la correlativa
# a la materia que la pide (de Programación I a Programación II).
# Usamos MultiDiGraph y no DiGraph porque entre dos materias suele haber dos flechas, una para cursar
# y otra para el final, y un DiGraph pisaría la segunda sin avisar.
def construir_grafo(db: Session, carrera_id: int | None) -> nx.MultiDiGraph:
    G = nx.MultiDiGraph()
    for m in _materias_de(db, carrera_id):
        G.add_node(m.id, codigo=m.codigo, nombre=m.nombre, anio_carrera=m.anio_carrera)

    for c in _correlatividades_de(db, carrera_id):
        G.add_edge(c.correlativa_id, c.materia_id, tipo=c.tipo, requiere=c.requiere)

    return G


# Mira el historial del alumno y arma dos bolsas: lo aprobado (más lo simulado, si estamos simulando)
# y lo que ya tiene la cursada (aprobado o regular). La simulación no toca la base: solo cambia estas bolsas.
def _contexto_historial(db: Session, alumno_id: int, simulacion_aprobadas: set[int] | None = None):
    historial = (
        db.query(models.HistorialAcademico)
        .filter(models.HistorialAcademico.alumno_id == alumno_id)
        .all()
    )
    historial_por_materia = {h.materia_id: h for h in historial}

    aprobadas_reales_ids = {
        h.materia_id for h in historial if h.estado == models.EstadoHistorial.APROBADA
    }
    simuladas_ids = (simulacion_aprobadas or set()) - aprobadas_reales_ids
    aprobadas_ids = aprobadas_reales_ids | simuladas_ids

    cursada_satisfecha_ids = aprobadas_ids | {
        h.materia_id for h in historial if h.estado == models.EstadoHistorial.REGULAR
    }

    return historial_por_materia, aprobadas_ids, cursada_satisfecha_ids, simuladas_ids


# Las "llaves" de una materia: mira las flechas que le llegan del tipo pedido (cursar o final).
# Si la flecha pide la correlativa aprobada, la busca en aprobadas; si pide cursada, alcanza con regular.
# Tienen que cumplirse todas; si no hay flechas, se cumple sola. Es una función pura: no toca la base.
def _cumple_requisitos(G, materia_id, tipo, aprobadas_ids, cursada_satisfecha_ids) -> bool:
    requisitos = [
        (origen, attrs)
        for origen, _, attrs in G.in_edges(materia_id, data=True)
        if attrs["tipo"] == tipo
    ]
    return all(
        (origen in aprobadas_ids)
        if attrs["requiere"] == models.RequisitoEnum.APROBADA
        else (origen in cursada_satisfecha_ids)
        for origen, attrs in requisitos
    )


# Si el alumno ya puede aprobar la materia: cumple las correlatividades para el final.
# Lo usa routers/alumnos.py antes de guardar una aprobación, venga por final o por promoción.
def puede_aprobar(db: Session, alumno_id: int, materia_id: int) -> bool:
    G = construir_grafo(db, carrera_del_alumno(db, alumno_id))
    _, aprobadas_ids, cursada_satisfecha_ids, _ = _contexto_historial(db, alumno_id)
    return _cumple_requisitos(
        G, materia_id, models.TipoCorrelatividad.FINAL, aprobadas_ids, cursada_satisfecha_ids
    )


# El estado de cada materia para un alumno: aprobada, cursando, regular, disponible o bloqueada.
# Lo usan GET /grafo y /grafo/simulacion (routers/grafo.py), el dashboard y las reglas de alumnos.py.
def calcular_estados(
    db: Session, alumno_id: int, simulacion_aprobadas: set[int] | None = None
) -> list[dict]:
    G = construir_grafo(db, carrera_del_alumno(db, alumno_id))
    historial_por_materia, aprobadas_ids, cursada_satisfecha_ids, simuladas_ids = (
        _contexto_historial(db, alumno_id, simulacion_aprobadas)
    )

    resultado = []
    for materia_id, datos in G.nodes(data=True):
        h = historial_por_materia.get(materia_id)
        simulado = materia_id in simuladas_ids

        # Si tiene historial, mostramos ese estado. Si no tiene (o está libre), decidimos con las llaves para cursar.
        if simulado:
            estado_visual = "aprobada"
        elif h and h.estado == models.EstadoHistorial.APROBADA:
            estado_visual = "aprobada"
        elif h and h.estado == models.EstadoHistorial.CURSANDO:
            estado_visual = "cursando"
        elif h and h.estado == models.EstadoHistorial.REGULAR:
            estado_visual = "regular"
        else:
            cumple_todos = _cumple_requisitos(
                G, materia_id, models.TipoCorrelatividad.CURSAR, aprobadas_ids, cursada_satisfecha_ids
            )
            estado_visual = "disponible" if cumple_todos else "bloqueada"

        # Además avisamos si ya puede rendir el final (si está regular) o promocionar (si la está cursando).
        puede_rendir_final = None
        puede_promocionar = None
        if estado_visual == "regular":
            puede_rendir_final = _cumple_requisitos(
                G, materia_id, models.TipoCorrelatividad.FINAL, aprobadas_ids, cursada_satisfecha_ids
            )
        elif estado_visual == "cursando":
            puede_promocionar = _cumple_requisitos(
                G, materia_id, models.TipoCorrelatividad.FINAL, aprobadas_ids, cursada_satisfecha_ids
            )

        resultado.append(
            {
                "materia_id": materia_id,
                "codigo": datos["codigo"],
                "nombre": datos["nombre"],
                "anio_carrera": datos["anio_carrera"],
                "estado": estado_visual,
                "nota": h.nota if (h and not simulado) else None,
                "puede_rendir_final": puede_rendir_final,
                "puede_promocionar": puede_promocionar,
                "simulado": simulado,
            }
        )

    return resultado


# La ruta crítica: la cadena más larga de materias que le faltan, cada una dependiendo de la anterior.
# Si se atrasa una, se atrasa la carrera. Mide el mínimo de cuatrimestres que quedan.
def calcular_ruta_critica(
    db: Session, alumno_id: int, simulacion_aprobadas: set[int] | None = None
) -> list[dict]:
    _, aprobadas_ids, _, _ = _contexto_historial(db, alumno_id, simulacion_aprobadas)

    carrera_id = carrera_del_alumno(db, alumno_id)

    # Armamos otro grafo solo con lo pendiente. Acá no importa si la flecha es de cursar o de final,
    # solo qué depende de qué, así que alcanza con un DiGraph (una flecha por par).
    pendientes = nx.DiGraph()
    for m in _materias_de(db, carrera_id):
        if m.id in aprobadas_ids:
            continue
        pendientes.add_node(m.id, codigo=m.codigo, nombre=m.nombre, anio_carrera=m.anio_carrera)

    for c in _correlatividades_de(db, carrera_id):
        if c.correlativa_id in aprobadas_ids or c.materia_id in aprobadas_ids:
            continue
        pendientes.add_edge(c.correlativa_id, c.materia_id)

    if len(pendientes) == 0:
        return []

    # NetworkX nos da el camino más largo. Funciona porque no hay ciclos: admin.py e importar_pdf.py los impiden.
    camino_ids = nx.dag_longest_path(pendientes)

    estados_por_materia = {
        n["materia_id"]: n
        for n in calcular_estados(db, alumno_id, simulacion_aprobadas)
    }
    return [estados_por_materia[materia_id] for materia_id in camino_ids]


# Las flechas en un formato simple para que la interfaz las dibuje en el mapa.
def listar_aristas(db: Session, carrera_id: int | None) -> list[dict]:
    return [
        {
            "origen_id": c.correlativa_id,
            "destino_id": c.materia_id,
            "tipo": c.tipo.value,
            "requiere": c.requiere.value,
        }
        for c in _correlatividades_de(db, carrera_id)
    ]
