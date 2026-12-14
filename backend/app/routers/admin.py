# El panel de administración: carreras, materias, correlatividades y los planes en PDF.
# Todas las rutas piden get_current_admin (auth.py): un alumno recibe 403 aunque tenga un token válido.

import networkx as nx
from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..importar_pdf import TAMANIO_MAXIMO, PdfIlegible, leer_plan_pdf
from ..plan_pdf import generar_pdf, nombre_de_archivo, plan_desde_carrera
from ..seed_plan_estudios import cargar_plan
from .auth import get_current_admin
from .carreras import carreras_con_cantidad

router = APIRouter(prefix="/admin", tags=["Admin"])


# Busca una carrera o responde 404.
def _carrera_o_404(db: Session, carrera_id: int) -> models.Carrera:
    carrera = db.query(models.Carrera).filter(models.Carrera.id == carrera_id).first()
    if not carrera:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La carrera no existe")
    return carrera


# Devuelve una carrera con su cantidad de materias, reusando lo de routers/carreras.py.
def _salida_carrera(db: Session, carrera_id: int) -> schemas.CarreraOut:
    return next(c for c in carreras_con_cantidad(db) if c.id == carrera_id)


# Crea una carrera vacía. Nombre repetido: 409.
@router.post("/carreras", response_model=schemas.CarreraOut, status_code=status.HTTP_201_CREATED)
def crear_carrera(
    datos: schemas.CarreraCreate,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if db.query(models.Carrera).filter(models.Carrera.nombre == datos.nombre).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe una carrera con ese nombre")
    carrera = models.Carrera(**datos.model_dump())
    db.add(carrera)
    db.commit()
    return _salida_carrera(db, carrera.id)


# Corrige nombre y plan, o marca la carrera como oficial cuando se cargan las correlatividades reales.
@router.put("/carreras/{carrera_id}", response_model=schemas.CarreraOut)
def actualizar_carrera(
    carrera_id: int,
    datos: schemas.CarreraCreate,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    carrera = _carrera_o_404(db, carrera_id)
    duplicada = (
        db.query(models.Carrera)
        .filter(models.Carrera.nombre == datos.nombre, models.Carrera.id != carrera_id)
        .first()
    )
    if duplicada:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe otra carrera con ese nombre")
    carrera.nombre = datos.nombre
    carrera.plan = datos.plan
    carrera.correlatividades_oficiales = datos.correlatividades_oficiales
    db.commit()
    return _salida_carrera(db, carrera.id)


# Borra una carrera con sus materias y correlatividades, pero nunca si alguien la usa.
@router.delete("/carreras/{carrera_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_carrera(
    carrera_id: int,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    carrera = _carrera_o_404(db, carrera_id)

    # Si algún usuario la tiene elegida o hay historial en sus materias, 409: no borramos el avance de nadie.
    usuarios = db.query(models.Usuario).filter(models.Usuario.carrera_id == carrera_id).count()
    if usuarios:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"No se puede eliminar: {usuarios} usuario(s) tienen elegida esta carrera.",
        )

    materia_ids = [
        m.id for m in db.query(models.Materia.id).filter(models.Materia.carrera_id == carrera_id)
    ]
    con_historial = (
        db.query(models.HistorialAcademico)
        .filter(models.HistorialAcademico.materia_id.in_(materia_ids))
        .count()
    )
    if con_historial:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "No se puede eliminar: hay alumnos con historial cargado en materias de esta carrera.",
        )

    # Borramos en orden por las claves foráneas: correlatividades, materias y carrera, con un solo commit.
    # synchronize_session=False borra directo en la base; es seguro porque enseguida confirmamos.
    db.query(models.Correlatividad).filter(
        models.Correlatividad.materia_id.in_(materia_ids)
    ).delete(synchronize_session=False)
    db.query(models.Materia).filter(models.Materia.carrera_id == carrera_id).delete(
        synchronize_session=False
    )
    db.delete(carrera)
    db.commit()


# Descargar PDF: arma el plan desde la base y lo genera con plan_pdf.py.
# Content-Disposition hace que el navegador lo baje con nombre (por eso expose_headers en main.py).
@router.get("/carreras/{carrera_id}/pdf")
def descargar_plan_pdf(
    carrera_id: int,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    carrera = _carrera_o_404(db, carrera_id)
    return Response(
        content=generar_pdf(plan_desde_carrera(db, carrera)),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{nombre_de_archivo(carrera.nombre)}"'
        },
    )


# Lo compartido por la vista previa y la importación: lee como máximo 5 MB y un byte, se lo pasa
# a importar_pdf.py y suma el único control que necesita la base: si ya existe una carrera con ese nombre.
def _leer_archivo(db: Session, archivo: UploadFile) -> dict:
    contenido = archivo.file.read(TAMANIO_MAXIMO + 1)
    try:
        resultado = leer_plan_pdf(contenido)
    except PdfIlegible as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error

    nombre = resultado["plan"]["nombre"]
    ya_existe = (
        nombre
        and db.query(models.Carrera)
        .filter(func.lower(models.Carrera.nombre) == nombre.lower())
        .first()
    )
    if ya_existe:
        resultado["errores"].append({
            "fila": None,
            "mensaje": f"Ya existe una carrera llamada «{ya_existe.nombre}». Si desea "
                       "reemplazarla, elimínela primero.",
        })
    return resultado


# Vista previa: lee y valida el PDF sin guardar nada, y le dice a la interfaz si se puede importar.
@router.post("/carreras/importar/vista-previa", response_model=schemas.VistaPreviaImportacion)
def vista_previa_importacion(
    archivo: UploadFile = File(...),
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    resultado = _leer_archivo(db, archivo)
    plan = resultado["plan"]
    return schemas.VistaPreviaImportacion(
        nombre=plan["nombre"],
        plan=plan["plan"],
        correlatividades_oficiales=plan["correlatividades_oficiales"],
        materias=[
            schemas.MateriaImportada(codigo=c, nombre=n, anio_carrera=a) for c, n, a in plan["materias"]
        ],
        cantidad_correlatividades=len(plan["correlatividades"]),
        errores=resultado["errores"],
        advertencias=resultado["advertencias"],
        se_puede_importar=not resultado["errores"],
    )


@router.post(
    "/carreras/importar", response_model=schemas.CarreraOut, status_code=status.HTTP_201_CREATED
)

# Importar: volvemos a leer y validar todo. No confiamos en la vista previa: el archivo pudo cambiar
# o alguien pudo llamar directo acá. Si está bien, lo guardamos con cargar_plan (seed_plan_estudios.py).
def importar_carrera(
    archivo: UploadFile = File(...),
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    resultado = _leer_archivo(db, archivo)
    if resultado["errores"]:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "El PDF tiene errores y no se importó: " + resultado["errores"][0]["mensaje"],
        )
    cargar_plan(db, resultado["plan"])
    db.commit()
    carrera = db.query(models.Carrera).filter(models.Carrera.nombre == resultado["plan"]["nombre"]).one()
    return _salida_carrera(db, carrera.id)


# Las materias, filtradas por carrera, para la pestaña Materias.
@router.get("/materias", response_model=list[schemas.MateriaOut])
def listar_materias(
    carrera_id: int | None = Query(default=None, description="Filtra por carrera"),
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    consulta = db.query(models.Materia)
    if carrera_id is not None:
        consulta = consulta.filter(models.Materia.carrera_id == carrera_id)
    return consulta.order_by(models.Materia.anio_carrera, models.Materia.codigo).all()


# Crea una materia. Código o nombre repetido dentro de la carrera: 409.
@router.post("/materias", response_model=schemas.MateriaOut, status_code=status.HTTP_201_CREATED)
def crear_materia(
    datos: schemas.MateriaCreate,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    _carrera_o_404(db, datos.carrera_id)
    de_la_carrera = db.query(models.Materia).filter(models.Materia.carrera_id == datos.carrera_id)
    if de_la_carrera.filter(models.Materia.codigo == datos.codigo).first():
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Ya existe una materia con ese código en esta carrera"
        )
    if de_la_carrera.filter(models.Materia.nombre == datos.nombre).first():
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Ya existe una materia con ese nombre en esta carrera"
        )

    materia = models.Materia(**datos.model_dump())
    db.add(materia)
    db.commit()
    db.refresh(materia)
    return materia


# Edita una materia, con los mismos controles de repetidos.
@router.put("/materias/{materia_id}", response_model=schemas.MateriaOut)
def actualizar_materia(
    materia_id: int,
    datos: schemas.MateriaUpdate,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    materia = db.query(models.Materia).filter(models.Materia.id == materia_id).first()
    if not materia:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La materia no existe")

    otras_de_la_carrera = db.query(models.Materia).filter(
        models.Materia.carrera_id == materia.carrera_id, models.Materia.id != materia_id
    )
    duplicado_codigo = otras_de_la_carrera.filter(models.Materia.codigo == datos.codigo).first()
    if duplicado_codigo:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe otra materia con ese código")

    duplicado_nombre = otras_de_la_carrera.filter(models.Materia.nombre == datos.nombre).first()
    if duplicado_nombre:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe otra materia con ese nombre")

    materia.codigo = datos.codigo
    materia.nombre = datos.nombre
    materia.anio_carrera = datos.anio_carrera
    db.commit()
    db.refresh(materia)
    return materia


# Borra una materia, salvo que otras la tengan de correlativa o haya alumnos con historial en ella (409).
# Sus propias correlatividades se borran solas (cascade en models.py).
@router.delete("/materias/{materia_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_materia(
    materia_id: int,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    materia = db.query(models.Materia).filter(models.Materia.id == materia_id).first()
    if not materia:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La materia no existe")

    la_requieren = (
        db.query(models.Correlatividad)
        .filter(models.Correlatividad.correlativa_id == materia_id)
        .first()
    )
    if la_requieren:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "No se puede borrar: otras materias la tienen como correlativa. "
            "Borrá esas correlatividades primero.",
        )

    tiene_historial = (
        db.query(models.HistorialAcademico)
        .filter(models.HistorialAcademico.materia_id == materia_id)
        .first()
    )
    if tiene_historial:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "No se puede borrar: hay alumnos con historial cargado para esta materia.",
        )

    db.delete(materia)
    db.commit()


# ¿La correlatividad nueva cerraría un círculo? Si vamos a agregar la flecha correlativa → materia,
# preguntamos con NetworkX si ya existe un camino de materia a correlativa. Si existe, sería un ciclo.
def _crearia_ciclo(db: Session, materia_id: int, correlativa_id: int) -> bool:
    G = nx.DiGraph()
    for c in db.query(models.Correlatividad).all():
        G.add_edge(c.correlativa_id, c.materia_id)
    if not G.has_node(materia_id):
        return False
    return nx.has_path(G, materia_id, correlativa_id)


# Las correlatividades, filtradas por carrera, para la pestaña Correlatividades.
@router.get("/correlatividades", response_model=list[schemas.CorrelatividadOut])
def listar_correlatividades(
    carrera_id: int | None = Query(default=None, description="Filtra por carrera"),
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    consulta = db.query(models.Correlatividad)
    if carrera_id is not None:
        consulta = consulta.join(
            models.Materia, models.Correlatividad.materia_id == models.Materia.id
        ).filter(models.Materia.carrera_id == carrera_id)
    return consulta.all()


@router.post(
    "/correlatividades",
    response_model=schemas.CorrelatividadOut,
    status_code=status.HTTP_201_CREATED,
)

# Crea una correlatividad con todos sus controles: no puede ser de sí misma (400), las dos materias
# tienen que existir (404) y ser de la misma carrera (400), no puede repetirse (409) ni crear un ciclo (400).
def crear_correlatividad(
    datos: schemas.CorrelatividadCreate,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if datos.materia_id == datos.correlativa_id:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Una materia no puede ser correlativa de sí misma"
        )

    materia = db.query(models.Materia).filter(models.Materia.id == datos.materia_id).first()
    if not materia:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La materia no existe")
    correlativa = (
        db.query(models.Materia).filter(models.Materia.id == datos.correlativa_id).first()
    )
    if not correlativa:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La materia correlativa no existe")
    if materia.carrera_id != correlativa.carrera_id:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Las dos materias tienen que ser de la misma carrera",
        )

    ya_existe = (
        db.query(models.Correlatividad)
        .filter_by(
            materia_id=datos.materia_id,
            correlativa_id=datos.correlativa_id,
            tipo=datos.tipo,
        )
        .first()
    )
    if ya_existe:
        raise HTTPException(status.HTTP_409_CONFLICT, "Esa correlatividad ya existe")

    if _crearia_ciclo(db, datos.materia_id, datos.correlativa_id):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Esto crearía una dependencia circular: '{correlativa.nombre}' ya depende "
            f"(directa o indirectamente) de '{materia.nombre}'",
        )

    correlatividad = models.Correlatividad(**datos.model_dump())
    db.add(correlatividad)
    db.commit()
    db.refresh(correlatividad)
    return correlatividad


# Borra una correlatividad.
@router.delete("/correlatividades/{correlatividad_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_correlatividad(
    correlatividad_id: int,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    correlatividad = (
        db.query(models.Correlatividad)
        .filter(models.Correlatividad.id == correlatividad_id)
        .first()
    )
    if not correlatividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La correlatividad no existe")
    db.delete(correlatividad)
    db.commit()
