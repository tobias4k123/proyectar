# Carga los planes de estudio de planes_de_estudio.py en la base. La corre iniciar.sh en Render, y en
# desarrollo la corremos a mano: docker compose exec backend python -m app.seed_plan_estudios

from .database import SessionLocal
from .models import Carrera, Correlatividad, Materia
from .planes_de_estudio import PLANES, correlatividades_resueltas


# Carga una carrera con sus materias y correlatividades. Es idempotente: antes de crear algo, busca si ya existe,
# así que correrla dos veces no duplica nada. La usa también la importación de PDF (routers/admin.py).
def cargar_plan(db, plan) -> dict:
    carrera = db.query(Carrera).filter(Carrera.nombre == plan["nombre"]).first()
    carrera_nueva = carrera is None
    if carrera_nueva:
        carrera = Carrera(
            nombre=plan["nombre"],
            plan=plan["plan"],
            correlatividades_oficiales=plan["correlatividades_oficiales"],
        )
        db.add(carrera)

        # flush manda la carrera a la base sin confirmar todavía: así ya tiene id para colgarle las materias.
        db.flush()

    # Las materias: si no existen, las creamos, y con flush cada una tiene su id para las correlatividades.
    materias_por_codigo, materias_creadas = {}, 0
    for codigo, nombre, anio in plan["materias"]:
        materia = (
            db.query(Materia).filter(Materia.carrera_id == carrera.id, Materia.codigo == codigo).first()
        )
        if materia is None:
            materia = Materia(carrera_id=carrera.id, codigo=codigo, nombre=nombre, anio_carrera=anio)
            db.add(materia)
            db.flush()
            materias_creadas += 1
        materias_por_codigo[codigo] = materia

    # Las correlatividades: correlatividades_resueltas expande el "todo el plan" de la Práctica Profesionalizante II.
    correlatividades = correlatividades_resueltas(plan)
    correlatividades_creadas = 0
    for codigo_materia, codigo_correlativa, tipo, requiere in correlatividades:
        materia = materias_por_codigo[codigo_materia]
        correlativa = materias_por_codigo[codigo_correlativa]
        ya_existe = (
            db.query(Correlatividad)
            .filter_by(materia_id=materia.id, correlativa_id=correlativa.id, tipo=tipo)
            .first()
        )
        if ya_existe:
            continue
        db.add(
            Correlatividad(
                materia_id=materia.id, correlativa_id=correlativa.id, tipo=tipo, requiere=requiere
            )
        )
        correlatividades_creadas += 1

    # Devolvemos un resumen de lo que hizo, para mostrarlo por consola.
    return {
        "carrera": plan["nombre"],
        "carrera_nueva": carrera_nueva,
        "materias_nuevas": materias_creadas,
        "materias": len(materias_por_codigo),
        "correlatividades_nuevas": correlatividades_creadas,
        "correlatividades": len(correlatividades),
    }


# Carga los 7 planes que vienen de fábrica, todos en un solo commit.
def cargar_planes_de_estudio(db=None) -> list[dict]:
    propia = db is None
    db = db or SessionLocal()
    try:
        resumen = [cargar_plan(db, plan) for plan in PLANES]
        db.commit()
        return resumen
    finally:
        if propia:
            db.close()


# Sirve para la opción --solo-si-esta-vacia.
def hay_materias_cargadas() -> bool:
    db = SessionLocal()
    try:
        return db.query(Materia).first() is not None
    finally:
        db.close()


# Con --solo-si-esta-vacia no hace nada si la base ya tiene materias. La usa iniciar.sh en Render: si no,
# una carrera borrada desde el panel volvería a aparecer cada vez que el servicio se despierta.
if __name__ == "__main__":
    import sys

    if "--solo-si-esta-vacia" in sys.argv and hay_materias_cargadas():
        print("La base ya tiene materias: no se cargan los planes de fábrica.")
        sys.exit(0)
    for r in cargar_planes_de_estudio():
        print(
            f"{r['carrera']}: materias nuevas {r['materias_nuevas']} (total {r['materias']}), "
            f"correlatividades nuevas {r['correlatividades_nuevas']} (total {r['correlatividades']})"
        )
