# Pruebas del lector de PDF (importar_pdf.py) y de la importación y eliminación de carreras en admin.py.

import pytest
from reportlab.pdfgen import canvas

from app import models
from app.importar_pdf import leer_plan_pdf
from app.models import RequisitoEnum, TipoCorrelatividad
from app.plan_pdf import generar_pdf, plan_desde_definicion
from app.planes_de_estudio import PLANES, PLANES_PARA_IMPORTAR

# Desarrollo de Software: la carrera que importamos en las pruebas (y en la demo).
DESARROLLO = PLANES_PARA_IMPORTAR[0]


# Un administrador con su token: importar y eliminar carreras es cosa del admin.
@pytest.fixture
def admin_headers(crear_usuario, headers_de):
    crear_usuario("admin@test.com", rol=models.RolEnum.ADMIN)
    return headers_de("admin@test.com")


# Genera el PDF de un plan con plan_pdf.py, como lo haría el botón Descargar PDF.
def _pdf(plan):
    return generar_pdf(plan)


# Sube un archivo a una ruta como lo haría el formulario (multipart, campo "archivo").
def _subir(client, ruta, contenido, headers):
    return client.post(
        ruta, files={"archivo": ("plan.pdf", contenido, "application/pdf")}, headers=headers
    )


# Le agrega correlatividades a un plan para romperlo a propósito.
def _con_correlatividades_extra(plan, *extra):
    return dict(plan, correlatividades=plan["correlatividades"] + list(extra))


# El PDF que genera el sistema se lee sin errores, para cada una de las 9 carreras.
@pytest.mark.parametrize("definicion", PLANES + PLANES_PARA_IMPORTAR, ids=lambda p: p["nombre"])
def test_lee_sin_errores_el_pdf_que_genera_el_sistema(definicion):
    plan = plan_desde_definicion(definicion)
    resultado = leer_plan_pdf(_pdf(plan))
    assert resultado["errores"] == []
    leido = resultado["plan"]
    assert leido["nombre"] == plan["nombre"]
    assert leido["plan"] == plan["plan"]
    assert leido["correlatividades_oficiales"] == plan["correlatividades_oficiales"]
    assert leido["materias"] == plan["materias"]
    assert set(leido["correlatividades"]) == set(plan["correlatividades"])


# Un ciclo en las correlatividades es error.
def test_detecta_un_ciclo():
    plan = plan_desde_definicion(DESARROLLO)
    con_ciclo = _con_correlatividades_extra(
        plan, ("DSW-01-05", "DSW-02-01", TipoCorrelatividad.CURSAR, RequisitoEnum.CURSADA)
    )
    errores = leer_plan_pdf(_pdf(con_ciclo))["errores"]
    assert any("ciclo" in e["mensaje"] for e in errores)


# Una correlativa con un código que no está en el plan es error, y dice en qué fila.
def test_detecta_una_correlativa_que_no_esta_en_el_plan():
    plan = _con_correlatividades_extra(
        plan_desde_definicion(DESARROLLO),
        ("DSW-02-05", "XYZ-99-99", TipoCorrelatividad.FINAL, RequisitoEnum.APROBADA),
    )
    errores = leer_plan_pdf(_pdf(plan))["errores"]
    assert any("XYZ-99-99" in e["mensaje"] and e["fila"] for e in errores)


# Un código repetido es error.
def test_detecta_un_codigo_repetido():
    plan = plan_desde_definicion(DESARROLLO)
    repetido = dict(plan, materias=plan["materias"] + [("DSW-01-01", "Otra materia", 1)])
    errores = leer_plan_pdf(_pdf(repetido))["errores"]
    assert any("ya aparece" in e["mensaje"] for e in errores)


# Una correlativa de un año posterior es advertencia, no error.
def test_avisa_una_correlativa_de_un_anio_posterior():
    plan = _con_correlatividades_extra(
        plan_desde_definicion(DESARROLLO),
        ("DSW-01-01", "DSW-02-06", TipoCorrelatividad.FINAL, RequisitoEnum.APROBADA),
    )
    resultado = leer_plan_pdf(_pdf(plan))
    assert resultado["errores"] == []
    assert resultado["advertencias"]


# Un PDF sin nuestra tabla (como un escaneo) no se importa.
def test_un_pdf_sin_la_tabla_no_se_puede_importar():
    from io import BytesIO

    buffer = BytesIO()
    hoja = canvas.Canvas(buffer)
    hoja.rect(100, 100, 300, 300)
    hoja.save()
    errores = leer_plan_pdf(buffer.getvalue())["errores"]
    assert any("tabla" in e["mensaje"] for e in errores)


# La vista previa no toca la base.
def test_vista_previa_no_guarda_nada(client, admin_headers, db):
    r = _subir(client, "/admin/carreras/importar/vista-previa", _pdf(plan_desde_definicion(DESARROLLO)), admin_headers)
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    assert cuerpo["se_puede_importar"] is True
    assert cuerpo["nombre"] == DESARROLLO["nombre"]
    assert len(cuerpo["materias"]) == 23
    assert db.query(models.Carrera).filter_by(nombre=DESARROLLO["nombre"]).count() == 0


# Importar crea la carrera con todas sus materias y correlatividades.
def test_importar_crea_la_carrera_con_su_plan(client, admin_headers, db):
    plan = plan_desde_definicion(DESARROLLO)
    r = _subir(client, "/admin/carreras/importar", _pdf(plan), admin_headers)
    assert r.status_code == 201, r.text
    carrera = r.json()
    assert carrera["cantidad_materias"] == 23
    assert carrera["correlatividades_oficiales"] is False
    correlatividades = (
        db.query(models.Correlatividad)
        .join(models.Materia, models.Correlatividad.materia_id == models.Materia.id)
        .filter(models.Materia.carrera_id == carrera["id"])
        .count()
    )
    assert correlatividades == len(plan["correlatividades"])


# La misma carrera dos veces no: 409.
def test_no_se_importa_dos_veces_la_misma_carrera(client, admin_headers):
    contenido = _pdf(plan_desde_definicion(DESARROLLO))
    assert _subir(client, "/admin/carreras/importar", contenido, admin_headers).status_code == 201
    vista = _subir(client, "/admin/carreras/importar/vista-previa", contenido, admin_headers).json()
    assert vista["se_puede_importar"] is False
    assert _subir(client, "/admin/carreras/importar", contenido, admin_headers).status_code == 400


# Un PDF con errores no se importa: 400, y no queda nada a medias en la base.
def test_no_se_importa_un_pdf_con_errores(client, admin_headers, db):
    plan = _con_correlatividades_extra(
        plan_desde_definicion(DESARROLLO),
        ("DSW-02-05", "XYZ-99-99", TipoCorrelatividad.FINAL, RequisitoEnum.APROBADA),
    )
    r = _subir(client, "/admin/carreras/importar", _pdf(plan), admin_headers)
    assert r.status_code == 400
    assert db.query(models.Carrera).filter_by(nombre=DESARROLLO["nombre"]).count() == 0


# Un archivo que no es PDF: 400.
def test_un_archivo_que_no_es_pdf(client, admin_headers):
    r = _subir(client, "/admin/carreras/importar/vista-previa", b"no soy un pdf", admin_headers)
    assert r.status_code == 400


# Un alumno no puede importar: 403.
def test_un_alumno_no_importa(client, crear_usuario, headers_de):
    crear_usuario("alumno@test.com")
    contenido = _pdf(plan_desde_definicion(DESARROLLO))
    r = _subir(client, "/admin/carreras/importar", contenido, headers_de("alumno@test.com"))
    assert r.status_code == 403


# Ida y vuelta: exportar una carrera y volver a importarla da exactamente lo mismo.
def test_exportar_y_volver_a_importar_da_la_misma_carrera(client, admin_headers, db):
    r = _subir(client, "/admin/carreras/importar", _pdf(plan_desde_definicion(DESARROLLO)), admin_headers)
    carrera_id = r.json()["id"]

    exportado = client.get(f"/admin/carreras/{carrera_id}/pdf", headers=admin_headers)
    assert exportado.status_code == 200
    assert exportado.headers["content-type"] == "application/pdf"
    assert "plan-tecnicatura-en-desarrollo-de-software.pdf" in exportado.headers["content-disposition"]

    assert client.delete(f"/admin/carreras/{carrera_id}", headers=admin_headers).status_code == 204
    r = _subir(client, "/admin/carreras/importar", exportado.content, admin_headers)
    assert r.status_code == 201
    assert r.json()["cantidad_materias"] == 23


# Eliminar una carrera se lleva sus materias y correlatividades.
def test_eliminar_carrera_borra_materias_y_correlatividades(client, admin_headers, db):
    carrera_id = _subir(
        client, "/admin/carreras/importar", _pdf(plan_desde_definicion(DESARROLLO)), admin_headers
    ).json()["id"]
    assert client.delete(f"/admin/carreras/{carrera_id}", headers=admin_headers).status_code == 204
    assert db.query(models.Carrera).filter_by(id=carrera_id).count() == 0
    assert db.query(models.Materia).filter_by(carrera_id=carrera_id).count() == 0


# No se elimina una carrera que tiene alumnos: 409.
def test_no_se_elimina_una_carrera_con_alumnos(client, admin_headers, carrera):
    r = client.delete(f"/admin/carreras/{carrera.id}", headers=admin_headers)
    assert r.status_code == 409


# Tampoco si algún alumno tiene historial en sus materias, aunque ya se haya cambiado de carrera: 409.
def test_no_se_elimina_una_carrera_con_historial(client, admin_headers, crear_usuario, headers_de, db):
    carrera_id = _subir(
        client, "/admin/carreras/importar", _pdf(plan_desde_definicion(DESARROLLO)), admin_headers
    ).json()["id"]
    alumno = crear_usuario("alumno@test.com", carrera_id=carrera_id)
    materia = db.query(models.Materia).filter_by(carrera_id=carrera_id, codigo="DSW-01-01").one()
    db.add(models.HistorialAcademico(alumno_id=alumno.id, materia_id=materia.id, estado=models.EstadoHistorial.CURSANDO))
    alumno.carrera_id = db.query(models.Carrera).filter(models.Carrera.id != carrera_id).first().id
    db.commit()
    r = client.delete(f"/admin/carreras/{carrera_id}", headers=admin_headers)
    assert r.status_code == 409
    assert "historial" in r.json()["detail"]


# Eliminar una que no existe: 404.
def test_eliminar_carrera_inexistente(client, admin_headers):
    assert client.delete("/admin/carreras/9999", headers=admin_headers).status_code == 404
