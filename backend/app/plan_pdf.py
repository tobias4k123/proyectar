"""
El plan de estudios de una carrera en PDF, con un formato fijo.

Ese formato es el que ProyectAR sabe leer para importar una carrera nueva:
el PDF que genera esta función se puede volver a importar y da exactamente
el mismo plan. Por eso el formato no tiene adornos que confundan al lector:

- Arriba, tres datos con la forma «Etiqueta: valor»: la carrera, el plan y
  si las correlatividades son oficiales o de ejemplo.
- Abajo, una sola tabla con una fila por materia y estas columnas:

  Código | Materia | Año | Para cursar: cursada | Para cursar: aprobada | Para el final: aprobada

  Las tres últimas listan los códigos de las correlativas, separados por
  comas. «Todo el plan» en la última significa todas las demás materias de
  la carrera (es el caso de la Práctica Profesionalizante II).

Las tablas largas siguen en la página siguiente repitiendo el encabezado.
"""
import unicodedata
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

from . import models
from .models import RequisitoEnum, TipoCorrelatividad
from .planes_de_estudio import correlatividades_resueltas

VERSION_FORMATO = 1

ETIQUETA_CARRERA = "Carrera"
ETIQUETA_PLAN = "Plan"
ETIQUETA_CORRELATIVIDADES = "Correlatividades"
OFICIALES = "oficiales"
DE_EJEMPLO = "de ejemplo"
SIN_PLAN = "-"
TODO_EL_PLAN = "Todo el plan"

COLUMNAS = [
    "Código",
    "Materia",
    "Año",
    "Para cursar: cursada",
    "Para cursar: aprobada",
    "Para el final: aprobada",
]
# Qué (tipo, requiere) va en cada una de las tres columnas de correlativas.
COLUMNAS_DE_CORRELATIVAS = [
    (TipoCorrelatividad.CURSAR, RequisitoEnum.CURSADA),
    (TipoCorrelatividad.CURSAR, RequisitoEnum.APROBADA),
    (TipoCorrelatividad.FINAL, RequisitoEnum.APROBADA),
]


# ---------- De dónde sale el plan ----------


def plan_desde_definicion(definicion: dict) -> dict:
    """Un plan de `planes_de_estudio.py`, con las correlatividades por código."""
    return {
        "nombre": definicion["nombre"],
        "plan": definicion["plan"],
        "correlatividades_oficiales": definicion["correlatividades_oficiales"],
        "materias": list(definicion["materias"]),
        "correlatividades": correlatividades_resueltas(definicion),
    }


def plan_desde_carrera(db, carrera: models.Carrera) -> dict:
    """Una carrera tal como está cargada en la base."""
    materias = (
        db.query(models.Materia)
        .filter(models.Materia.carrera_id == carrera.id)
        .order_by(models.Materia.anio_carrera, models.Materia.codigo)
        .all()
    )
    codigo_de = {m.id: m.codigo for m in materias}
    correlatividades = (
        db.query(models.Correlatividad)
        .filter(models.Correlatividad.materia_id.in_(codigo_de))
        .all()
    )
    return {
        "nombre": carrera.nombre,
        "plan": carrera.plan,
        "correlatividades_oficiales": carrera.correlatividades_oficiales,
        "materias": [(m.codigo, m.nombre, m.anio_carrera) for m in materias],
        "correlatividades": [
            (codigo_de[c.materia_id], codigo_de[c.correlativa_id], c.tipo, c.requiere)
            for c in correlatividades
        ],
    }


# ---------- Armado de las filas ----------


def filas_del_plan(plan: dict) -> list[list[str]]:
    """Las filas de la tabla, como texto: lo mismo que el lector espera encontrar."""
    codigos = [codigo for codigo, _, _ in plan["materias"]]
    orden = {codigo: i for i, codigo in enumerate(codigos)}
    por_columna = {codigo: [[] for _ in COLUMNAS_DE_CORRELATIVAS] for codigo in codigos}
    for materia, correlativa, tipo, requiere in plan["correlatividades"]:
        columna = COLUMNAS_DE_CORRELATIVAS.index((tipo, requiere))
        por_columna[materia][columna].append(correlativa)

    filas = []
    for codigo, nombre, anio in plan["materias"]:
        celdas = []
        for indice, correlativas in enumerate(por_columna[codigo]):
            es_final = indice == len(COLUMNAS_DE_CORRELATIVAS) - 1
            todas_las_demas = set(codigos) - {codigo}
            if es_final and len(todas_las_demas) > 1 and set(correlativas) == todas_las_demas:
                celdas.append(TODO_EL_PLAN)
            else:
                celdas.append(", ".join(sorted(correlativas, key=lambda c: orden.get(c, len(orden)))))
        filas.append([codigo, nombre, str(anio), *celdas])
    return filas


# ---------- PDF ----------

_GRIS = colors.HexColor("#64748b")
_BORDE = colors.HexColor("#94a3b8")
_FONDO_ENCABEZADO = colors.HexColor("#1e3a5f")
# Un fondo apenas distinto para años alternados ayuda a leer, y no es
# información: el año está en su columna.
_FONDO_ANIO_PAR = colors.HexColor("#eef2f7")

_ESTILO_CELDA = ParagraphStyle("celda", fontName="Helvetica", fontSize=8.5, leading=10.5, alignment=TA_LEFT)
_ESTILO_TITULO_COLUMNA = ParagraphStyle(
    "titulo_columna", parent=_ESTILO_CELDA, fontName="Helvetica-Bold", textColor=colors.white
)
_ESTILO_DATO = ParagraphStyle("dato", fontName="Helvetica", fontSize=11, leading=15)
_ESTILO_NOTA = ParagraphStyle("nota", fontName="Helvetica", fontSize=8, leading=10, textColor=_GRIS)


def _escapar(texto: str) -> str:
    return texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def generar_pdf(plan: dict) -> bytes:
    buffer = BytesIO()
    documento = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.3 * cm,
        bottomMargin=1.3 * cm,
        title=f"Plan de estudios — {plan['nombre']}",
        author="ProyectAR",
    )

    correlatividades = OFICIALES if plan["correlatividades_oficiales"] else DE_EJEMPLO
    contenido = [
        Paragraph("ProyectAR · Plan de estudios", _ESTILO_NOTA),
        Spacer(1, 0.2 * cm),
        Paragraph(f"<b>{ETIQUETA_CARRERA}:</b> {_escapar(plan['nombre'])}", _ESTILO_DATO),
        Paragraph(f"<b>{ETIQUETA_PLAN}:</b> {_escapar(plan['plan'] or SIN_PLAN)}", _ESTILO_DATO),
        Paragraph(f"<b>{ETIQUETA_CORRELATIVIDADES}:</b> {correlatividades}", _ESTILO_DATO),
        Spacer(1, 0.4 * cm),
    ]

    filas = filas_del_plan(plan)
    datos = [[Paragraph(titulo, _ESTILO_TITULO_COLUMNA) for titulo in COLUMNAS]]
    datos += [[Paragraph(_escapar(celda), _ESTILO_CELDA) for celda in fila] for fila in filas]

    estilo = [
        ("BACKGROUND", (0, 0), (-1, 0), _FONDO_ENCABEZADO),
        ("GRID", (0, 0), (-1, -1), 0.5, _BORDE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for numero_fila, fila in enumerate(filas, start=1):
        if int(fila[2]) % 2 == 0:
            estilo.append(("BACKGROUND", (0, numero_fila), (-1, numero_fila), _FONDO_ANIO_PAR))

    # Anchos pensados para que los códigos de correlativas no se corten a la
    # mitad: el renglón solo se parte en los espacios, después de cada coma.
    anchos = [2.3 * cm, 7.2 * cm, 1.1 * cm, 5.2 * cm, 5.2 * cm, 5.7 * cm]
    tabla = LongTable(datos, colWidths=anchos, repeatRows=1)
    tabla.setStyle(TableStyle(estilo))
    contenido.append(tabla)

    contenido += [
        Spacer(1, 0.4 * cm),
        Paragraph(
            f"Formato de importación de ProyectAR, versión {VERSION_FORMATO}. Las correlativas se "
            f"indican por código, separadas por comas. «{TODO_EL_PLAN}» significa todas las demás "
            "materias de la carrera.",
            _ESTILO_NOTA,
        ),
    ]

    documento.build(contenido)
    return buffer.getvalue()


def nombre_de_archivo(nombre_carrera: str) -> str:
    """Sin tildes ni espacios: «Traductorado Público en Inglés» → plan-traductorado-publico-en-ingles.pdf"""
    sin_tildes = unicodedata.normalize("NFKD", nombre_carrera).encode("ascii", "ignore").decode()
    palabras = "".join(c if c.isalnum() else " " for c in sin_tildes.lower()).split()
    return "plan-" + "-".join(palabras) + ".pdf"
