# Pruebas del generador de PDF (plan_pdf.py): lo que escribe se puede leer igual.

from io import BytesIO

import pdfplumber
import pytest

from app import models
from app.plan_pdf import (
    COLUMNAS,
    TODO_EL_PLAN,
    filas_del_plan,
    generar_pdf,
    nombre_de_archivo,
    plan_desde_carrera,
    plan_desde_definicion,
)
from app.planes_de_estudio import ANALISIS_DE_SISTEMAS, PLANES, PLANES_PARA_IMPORTAR
from app.seed_plan_estudios import cargar_planes_de_estudio


# Lee un PDF con pdfplumber y devuelve el texto y las filas de la tabla.
def _texto_y_filas(pdf_bytes):
    filas = []
    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        texto = pdf.pages[0].extract_text()
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [" ".join((c or "").split()) for c in fila]
                    if celdas != COLUMNAS:
                        filas.append(celdas)
    return texto, filas


# Para cada carrera: el PDF tiene los tres datos y una fila por materia, iguales a la definición.
@pytest.mark.parametrize("definicion", PLANES + PLANES_PARA_IMPORTAR, ids=lambda p: p["nombre"])
def test_el_pdf_se_lee_igual_a_como_se_escribio(definicion):
    plan = plan_desde_definicion(definicion)
    texto, filas = _texto_y_filas(generar_pdf(plan))
    assert f"Carrera: {plan['nombre']}" in texto
    assert filas == filas_del_plan(plan)


# La Práctica Profesionalizante II aparece con "Todo el plan" y no con la lista entera.
def test_la_practica_que_exige_todo_figura_como_todo_el_plan():
    filas = {f[0]: f for f in filas_del_plan(plan_desde_definicion(ANALISIS_DE_SISTEMAS))}
    assert filas["634-03-01"][-1] == TODO_EL_PLAN
    assert filas["634-02-08"][4] == "634-02-01, 634-02-04"


# Generar el PDF desde la base da el mismo plan que desde la definición.
def test_exportar_desde_la_base_da_el_mismo_plan(db):
    cargar_planes_de_estudio(db)
    for definicion in PLANES:
        carrera = db.query(models.Carrera).filter_by(nombre=definicion["nombre"]).one()
        desde_la_base = plan_desde_carrera(db, carrera)
        original = plan_desde_definicion(definicion)
        assert sorted(desde_la_base["materias"]) == sorted(original["materias"])
        assert set(desde_la_base["correlatividades"]) == set(original["correlatividades"])


# El nombre del archivo sale sin tildes ni espacios.
def test_nombre_de_archivo_sin_tildes_ni_espacios():
    assert nombre_de_archivo("Traductorado Público en Inglés") == "plan-traductorado-publico-en-ingles.pdf"
