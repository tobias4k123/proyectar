# Genera el PDF de un plan de estudios con nuestro formato fijo, usando reportlab.
# Es el mismo formato que después sabe leer importar_pdf.py: lo que exportamos se puede volver a importar igual.
# Arriba van tres datos (Carrera, Plan, Correlatividades) y abajo una tabla con una fila por materia.
# Lo usan el botón Descargar PDF (routers/admin.py) y generar_pdfs_planes.py.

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

# Las etiquetas y las columnas del formato. importar_pdf.py importa estas mismas constantes,
# así el que escribe y el que lee nunca se desincronizan.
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

# Qué combinación de tipo y requiere va en cada una de las tres columnas de correlativas.
COLUMNAS_DE_CORRELATIVAS = [
    (TipoCorrelatividad.CURSAR, RequisitoEnum.CURSADA),
    (TipoCorrelatividad.CURSAR, RequisitoEnum.APROBADA),
    (TipoCorrelatividad.FINAL, RequisitoEnum.APROBADA),
]


# Arma el plan desde una definición de planes_de_estudio.py (para generar los PDF del repositorio).
def plan_desde_definicion(definicion: dict) -> dict:
    return {
        "nombre": definicion["nombre"],
        "plan": definicion["plan"],
        "correlatividades_oficiales": definicion["correlatividades_oficiales"],
        "materias": list(definicion["materias"]),
        "correlatividades": correlatividades_resueltas(definicion),
    }


# Arma el plan desde la base, con lo que haya hoy: lo usa Descargar PDF en Administración.
def plan_desde_carrera(db, carrera: models.Carrera) -> dict:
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


# Convierte el plan en filas de la tabla: cada materia con sus correlativas separadas por columna.
# Si una materia pide todas las demás para el final, escribimos "Todo el plan" en vez de la lista.
def filas_del_plan(plan: dict) -> list[list[str]]:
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


# Colores y estilos del PDF.
_GRIS = colors.HexColor("#64748b")
_BORDE = colors.HexColor("#94a3b8")
_FONDO_ENCABEZADO = colors.HexColor("#1e3a5f")
_FONDO_ANIO_PAR = colors.HexColor("#eef2f7")

_ESTILO_CELDA = ParagraphStyle("celda", fontName="Helvetica", fontSize=8.5, leading=10.5, alignment=TA_LEFT)
_ESTILO_TITULO_COLUMNA = ParagraphStyle(
    "titulo_columna", parent=_ESTILO_CELDA, fontName="Helvetica-Bold", textColor=colors.white
)
_ESTILO_DATO = ParagraphStyle("dato", fontName="Helvetica", fontSize=11, leading=15)
_ESTILO_NOTA = ParagraphStyle("nota", fontName="Helvetica", fontSize=8, leading=10, textColor=_GRIS)


# reportlab interpreta algunos símbolos como formato, así que los escapamos.
def _escapar(texto: str) -> str:
    return texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# Arma el PDF y devuelve sus bytes. A4 apaisado, con la tabla en una LongTable que sigue en la
# página siguiente y repite el encabezado.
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

    # Los tres datos de arriba, con la forma "Etiqueta: valor" que busca el lector.
    contenido = [
        Paragraph("ProyectAR · Plan de estudios", _ESTILO_NOTA),
        Spacer(1, 0.2 * cm),
        Paragraph(f"<b>{ETIQUETA_CARRERA}:</b> {_escapar(plan['nombre'])}", _ESTILO_DATO),
        Paragraph(f"<b>{ETIQUETA_PLAN}:</b> {_escapar(plan['plan'] or SIN_PLAN)}", _ESTILO_DATO),
        Paragraph(f"<b>{ETIQUETA_CORRELATIVIDADES}:</b> {correlatividades}", _ESTILO_DATO),
        Spacer(1, 0.4 * cm),
    ]

    # La tabla: el encabezado y una fila por materia. Los años pares van con fondo, para leer mejor.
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

    anchos = [2.3 * cm, 7.2 * cm, 1.1 * cm, 5.2 * cm, 5.2 * cm, 5.7 * cm]
    tabla = LongTable(datos, colWidths=anchos, repeatRows=1)
    tabla.setStyle(TableStyle(estilo))
    contenido.append(tabla)

    # Una nota al pie que explica el formato.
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


# El nombre del archivo, sin tildes ni espacios: plan-tecnicatura-en-....pdf
def nombre_de_archivo(nombre_carrera: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", nombre_carrera).encode("ascii", "ignore").decode()
    palabras = "".join(c if c.isalnum() else " " for c in sin_tildes.lower()).split()
    return "plan-" + "-".join(palabras) + ".pdf"
