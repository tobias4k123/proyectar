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


# ---------- Carreras ----------


def _carrera_o_404(db: Session, carrera_id: int) -> models.Carrera:
    carrera = db.query(models.Carrera).filter(models.Carrera.id == carrera_id).first()
    if not carrera:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La carrera no existe")
    return carrera


def _salida_carrera(db: Session, carrera_id: int) -> schemas.CarreraOut:
    return next(c for c in carreras_con_cantidad(db) if c.id == carrera_id)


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


@router.put("/carreras/{carrera_id}", response_model=schemas.CarreraOut)
def actualizar_carrera(
    carrera_id: int,
    datos: schemas.CarreraCreate,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Además de corregir el nombre, sirve para marcar la carrera como oficial
    cuando el administrador termina de cargar el régimen de correlatividades
    real en reemplazo del de ejemplo.
    """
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


@router.delete("/carreras/{carrera_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_carrera(
    carrera_id: int,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Borra la carrera con todas sus materias y correlatividades. Para no
    llevarse puesto el avance de nadie, se rechaza si algún usuario la tiene
    elegida o si hay historial cargado en alguna de sus materias.
    """
    carrera = _carrera_o_404(db, carrera_id)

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

    # Primero las correlatividades, que apuntan a las materias, después las
    # materias y por último la carrera: todo en la misma transacción.
    db.query(models.Correlatividad).filter(
        models.Correlatividad.materia_id.in_(materia_ids)
    ).delete(synchronize_session=False)
    db.query(models.Materia).filter(models.Materia.carrera_id == carrera_id).delete(
        synchronize_session=False
    )
    db.delete(carrera)
    db.commit()


# ---------- Planes en PDF ----------


@router.get("/carreras/{carrera_id}/pdf")
def descargar_plan_pdf(
    carrera_id: int,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """El plan de la carrera con el formato que después se puede importar."""
    carrera = _carrera_o_404(db, carrera_id)
    return Response(
        content=generar_pdf(plan_desde_carrera(db, carrera)),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{nombre_de_archivo(carrera.nombre)}"'
        },
    )


def _leer_archivo(db: Session, archivo: UploadFile) -> dict:
    """Lee el PDF subido y le suma lo que solo se sabe mirando la base."""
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
            "mensaje": f"Ya existe una carrera llamada «{ya_existe.nombre}». Si querés "
                       "reemplazarla, eliminala primero.",
        })
    return resultado


@router.post("/carreras/importar/vista-previa", response_model=schemas.VistaPreviaImportacion)
def vista_previa_importacion(
    archivo: UploadFile = File(...),
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Lee el PDF y muestra qué se importaría, sin guardar nada. El
    administrador revisa y recién después confirma con /importar.
    """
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
def importar_carrera(
    archivo: UploadFile = File(...),
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Crea la carrera del PDF. Se vuelve a leer y validar el archivo: el
    servidor no confía en una vista previa que pudo haber cambiado.
    """
    resultado = _leer_archivo(db, archivo)
    if resultado["errores"]:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "El PDF tiene errores y no se importó: " + resultado["errores"][0]["mensaje"],
        )
    # La misma función que carga los planes que trae el sistema.
    cargar_plan(db, resultado["plan"])
    db.commit()
    carrera = db.query(models.Carrera).filter(models.Carrera.nombre == resultado["plan"]["nombre"]).one()
    return _salida_carrera(db, carrera.id)


# ---------- CU-06: Materias ----------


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

    # Los duplicados se buscan dentro de la misma carrera. La carrera de una
    # materia no se cambia: sus correlatividades e historial son de esa.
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


@router.delete("/materias/{materia_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_materia(
    materia_id: int,
    current_admin: models.Usuario = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    materia = db.query(models.Materia).filter(models.Materia.id == materia_id).first()
    if not materia:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La materia no existe")

    # Si otra materia la tiene como correlativa (es decir, "materia" es
    # prerequisito de otra) no se puede borrar sin dejar esa
    # correlatividad huérfana -- el cascade del modelo solo cubre sus
    # PROPIAS correlatividades (donde "materia" es la que exige algo),
    # no las que otras materias le exigen a ella.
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

    db.delete(materia)  # cascade borra sus propias correlatividades (donde es materia_id)
    db.commit()


# ---------- CU-07: Correlatividades ----------


def _crearia_ciclo(db: Session, materia_id: int, correlativa_id: int) -> bool:
    """
    True si agregar la arista correlativa_id -> materia_id (la relacion
    de dependencia: "correlativa_id" prerequisito de "materia_id")
    cerraria un ciclo -- es decir, si "materia_id" ya es (directa o
    transitivamente) prerequisito de "correlativa_id". Se ignora a
    propósito el `tipo`/`requiere`: una dependencia circular es un
    problema estructural sin importar si las aristas involucradas son
    de cursada o de final.
    """
    G = nx.DiGraph()
    for c in db.query(models.Correlatividad).all():
        G.add_edge(c.correlativa_id, c.materia_id)
    if not G.has_node(materia_id):
        return False
    return nx.has_path(G, materia_id, correlativa_id)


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
