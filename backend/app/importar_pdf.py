"""
Lee un plan de estudios desde un PDF con el formato de `plan_pdf.py`.

No adivina nada: busca los datos de la carrera con la forma «Etiqueta: valor»
y una tabla con las seis columnas del formato. Si algo no está donde tiene
que estar, no lo inventa: lo informa como error, con la fila donde está,
para que el administrador lo corrija antes de importar.

Devuelve el plan con la misma forma que usan los planes de fábrica
(`planes_de_estudio.py`), así la carga en la base es la misma función.
"""
import re
from io import BytesIO

import networkx as nx
import pdfplumber

from .plan_pdf import (
    COLUMNAS,
    COLUMNAS_DE_CORRELATIVAS,
    DE_EJEMPLO,
    ETIQUETA_CARRERA,
    ETIQUETA_CORRELATIVIDADES,
    ETIQUETA_PLAN,
    OFICIALES,
    SIN_PLAN,
    TODO_EL_PLAN,
)

TAMANIO_MAXIMO = 5 * 1024 * 1024  # 5 MB: un plan de estudios ocupa unos pocos kB
PAGINAS_MAXIMAS = 20


class PdfIlegible(Exception):
    """El archivo no se puede leer como PDF (no es un PDF, o está dañado)."""


def _normalizar(celda: str | None) -> str:
    # Una celda con texto largo viene partida en renglones: se une con espacios.
    return " ".join((celda or "").split())


def _dato(texto: str, etiqueta: str) -> str | None:
    encontrado = re.search(rf"^{re.escape(etiqueta)}:\s*(.+?)\s*$", texto, re.MULTILINE)
    return encontrado.group(1) if encontrado else None


def _extraer(contenido: bytes):
    if len(contenido) > TAMANIO_MAXIMO:
        raise PdfIlegible("El archivo supera los 5 MB: no parece un plan de estudios.")
    try:
        with pdfplumber.open(BytesIO(contenido)) as pdf:
            if len(pdf.pages) > PAGINAS_MAXIMAS:
                raise PdfIlegible(f"El PDF tiene más de {PAGINAS_MAXIMAS} páginas.")
            texto = (pdf.pages[0].extract_text() or "") if pdf.pages else ""
            filas = []
            for pagina in pdf.pages:
                for tabla in pagina.extract_tables():
                    filas += [[_normalizar(celda) for celda in fila] for fila in tabla]
            return texto, filas
    except PdfIlegible:
        raise
    except Exception as error:  # pdfplumber no tiene una excepción propia: falla de muchas formas
        raise PdfIlegible("El archivo no es un PDF válido o está dañado.") from error


def leer_plan_pdf(contenido: bytes) -> dict:
    """
    Devuelve:
      plan: nombre, plan, correlatividades_oficiales, materias, correlatividades
            (lo que se pudo leer, aunque haya errores, para mostrarlo)
      errores: lista de {fila, mensaje}; si no está vacía, no se puede importar
      advertencias: cosas raras que no impiden importar

    Lanza PdfIlegible si el archivo directamente no se puede abrir.
    """
    texto, filas = _extraer(contenido)
    errores, advertencias = [], []

    def error(mensaje, fila=None):
        errores.append({"fila": fila, "mensaje": mensaje})

    # ---------- Datos de la carrera ----------
    nombre = _dato(texto, ETIQUETA_CARRERA)
    plan = _dato(texto, ETIQUETA_PLAN)
    tipo_correlatividades = _dato(texto, ETIQUETA_CORRELATIVIDADES)
    if not nombre:
        error(f"No se encontró el renglón «{ETIQUETA_CARRERA}: …» con el nombre de la carrera.")
    if tipo_correlatividades not in (OFICIALES, DE_EJEMPLO, None):
        error(
            f"«{ETIQUETA_CORRELATIVIDADES}» tiene que decir «{OFICIALES}» o «{DE_EJEMPLO}», "
            f"no «{tipo_correlatividades}»."
        )

    # ---------- Tabla ----------
    # El encabezado se repite en cada página: se descarta donde aparezca.
    filas = [fila for fila in filas if fila != COLUMNAS and any(fila)]
    if not filas:
        error(
            "No se encontró la tabla del plan. El PDF tiene que tener el formato de ProyectAR; "
            "un papel escaneado (una imagen) no se puede leer."
        )

    materias, vistos_codigo, vistos_nombre = [], {}, {}
    celdas_de_correlativas = []
    for numero, fila in enumerate(filas, start=1):
        if len(fila) != len(COLUMNAS):
            error(f"La fila tiene {len(fila)} columnas y el formato pide {len(COLUMNAS)}.", numero)
            continue
        codigo, nombre_materia, anio_texto, *correlativas = fila
        if not codigo or not nombre_materia:
            error("Falta el código o el nombre de la materia.", numero)
            continue
        if codigo in vistos_codigo:
            error(f"El código {codigo} ya aparece en la fila {vistos_codigo[codigo]}.", numero)
            continue
        if nombre_materia in vistos_nombre:
            error(f"«{nombre_materia}» ya aparece en la fila {vistos_nombre[nombre_materia]}.", numero)
            continue
        if not anio_texto.isdigit() or int(anio_texto) < 1:
            error(f"El año de {codigo} tiene que ser un número entero mayor que cero, no «{anio_texto}».", numero)
            continue
        vistos_codigo[codigo] = numero
        vistos_nombre[nombre_materia] = numero
        materias.append((codigo, nombre_materia, int(anio_texto)))
        celdas_de_correlativas.append((numero, codigo, correlativas))

    # ---------- Correlatividades ----------
    codigos = [codigo for codigo, _, _ in materias]
    anio_de = {codigo: anio for codigo, _, anio in materias}
    nombre_de = {codigo: nombre for codigo, nombre, _ in materias}

    def materia(codigo):
        # Con el nombre al lado, el error se entiende sin buscar el código.
        return f"{codigo} ({nombre_de[codigo]})" if codigo in nombre_de else codigo
    correlatividades = []
    for numero, codigo, celdas in celdas_de_correlativas:
        for (tipo, requiere), celda in zip(COLUMNAS_DE_CORRELATIVAS, celdas):
            if not celda:
                continue
            if celda == TODO_EL_PLAN:
                if tipo != COLUMNAS_DE_CORRELATIVAS[-1][0] or requiere != COLUMNAS_DE_CORRELATIVAS[-1][1]:
                    error(f"«{TODO_EL_PLAN}» solo vale en la columna «{COLUMNAS[-1]}».", numero)
                    continue
                lista = [otro for otro in codigos if otro != codigo]
            else:
                lista = [parte.strip() for parte in celda.split(",") if parte.strip()]
            for correlativa in lista:
                if correlativa == codigo:
                    error(f"{materia(codigo)} figura como correlativa de sí misma.", numero)
                elif correlativa not in anio_de:
                    error(f"{materia(codigo)} pide la correlativa {correlativa}, que no está en el plan.", numero)
                elif (codigo, correlativa, tipo, requiere) not in correlatividades:
                    correlatividades.append((codigo, correlativa, tipo, requiere))
                    if anio_de[correlativa] > anio_de[codigo]:
                        advertencias.append({
                            "fila": numero,
                            "mensaje": f"{materia(codigo)}, de {anio_de[codigo]}.º año, pide "
                                       f"{materia(correlativa)}, que es de {anio_de[correlativa]}.º.",
                        })

    # Una dependencia circular haría imposible cursar la carrera: es la misma
    # regla que aplica el panel al cargar correlatividades una por una.
    grafo = nx.DiGraph()
    grafo.add_nodes_from(codigos)
    grafo.add_edges_from((correlativa, materia) for materia, correlativa, _, _ in correlatividades)
    if not nx.is_directed_acyclic_graph(grafo):
        ciclo = [origen for origen, _ in nx.find_cycle(grafo)]
        error(
            "Las correlatividades forman un ciclo, y así ninguna de estas materias se podría "
            "cursar: " + " → ".join(materia(c) for c in ciclo + ciclo[:1]) + "."
        )

    return {
        "plan": {
            "nombre": nombre or "",
            "plan": None if plan in (None, SIN_PLAN) else plan,
            "correlatividades_oficiales": tipo_correlatividades == OFICIALES,
            "materias": materias,
            "correlatividades": correlatividades,
            "final_requiere_todo": None,
        },
        "errores": errores,
        "advertencias": advertencias,
    }
