# Lo del propio alumno: su carrera, su historial y su avance. Todas las rutas son /alumnos/me/...:
# el id del alumno sale del token, nunca de la dirección, así nadie puede tocar el historial de otro.

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import grafo, models, schemas
from ..database import get_db
from .auth import get_current_user

router = APIRouter(prefix="/alumnos", tags=["Alumnos"])

# Las notas mínimas del régimen de IFES: 4 para aprobar el final y 7 para promocionar.
# Con menos, no se puede cargar como aprobada.
NOTA_MINIMA_FINAL = 4
NOTA_MINIMA_PROMOCION = 7

# Desde qué estados se puede llegar a cada estado (None es "sin cursar"). Es una máquina de estados:
# a cursando se llega desde la nada, libre o cursando; a regular, desde cursando; a aprobada, desde cursando
# (promoción) o regular (final); a libre, desde cursando o regular.
_ORIGENES_VALIDOS = {
    models.EstadoHistorial.CURSANDO: {None, models.EstadoHistorial.LIBRE, models.EstadoHistorial.CURSANDO},
    models.EstadoHistorial.REGULAR: {models.EstadoHistorial.CURSANDO},
    models.EstadoHistorial.APROBADA: {models.EstadoHistorial.CURSANDO, models.EstadoHistorial.REGULAR},
    models.EstadoHistorial.LIBRE: {models.EstadoHistorial.CURSANDO, models.EstadoHistorial.REGULAR},
}


# Los datos del alumno, igual que /auth/me.
@router.get("/me", response_model=schemas.UsuarioOut)
def leer_alumno_actual(current_user: models.Usuario = Depends(get_current_user)):
    return current_user


# Cambia la carrera del alumno. El historial no se borra: si vuelve a la carrera anterior, lo encuentra igual.
@router.put("/me/carrera", response_model=schemas.UsuarioOut)
def cambiar_carrera(
    datos: schemas.CambiarCarrera,
    current_user: models.Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    carrera = db.query(models.Carrera).filter(models.Carrera.id == datos.carrera_id).first()
    if carrera is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La carrera no existe")
    current_user.carrera_id = carrera.id
    db.commit()
    db.refresh(current_user)
    return current_user


# Cargar una materia: el PUT del historial. Es PUT porque es idempotente: mandarlo dos veces deja lo mismo.
# Los controles van en orden: 404, 409, 400 por el cambio, y 400 por correlativas o nota.
@router.put("/me/historial", response_model=schemas.HistorialOut)
def actualizar_historial(
    datos: schemas.HistorialUpdate,
    current_user: models.Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # La materia tiene que ser de la carrera del alumno. Si no, 404, aunque exista en otra.
    materia = (
        db.query(models.Materia)
        .filter(
            models.Materia.id == datos.materia_id,
            models.Materia.carrera_id == current_user.carrera_id,
        )
        .first()
    )
    if not materia:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La materia no pertenece a su carrera")

    # ¿Ya hay una fila para esta materia? Si no hay, estado_actual queda en None: "sin cursar".
    registro = (
        db.query(models.HistorialAcademico)
        .filter_by(alumno_id=current_user.id, materia_id=materia.id)
        .first()
    )
    estado_actual = registro.estado if registro else None
    nuevo_estado = datos.estado

    # Una aprobada no se modifica (409). Para corregirla hay que borrarla con el DELETE de abajo.
    if estado_actual == models.EstadoHistorial.APROBADA:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "La materia ya está aprobada y no puede modificarse"
        )

    # ¿Se puede pasar de este estado al nuevo? Si no, 400.
    if estado_actual not in _ORIGENES_VALIDOS[nuevo_estado]:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"No es posible pasar del estado '{estado_actual.value if estado_actual else 'sin cursar'}' "
            f"al estado '{nuevo_estado.value}'",
        )

    # Para cursar, le preguntamos a grafo.py si la materia está bloqueada.
    if nuevo_estado == models.EstadoHistorial.CURSANDO:
        estados = {n["materia_id"]: n for n in grafo.calcular_estados(db, current_user.id)}
        if estados[materia.id]["estado"] == "bloqueada":
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "No cumple las correlatividades requeridas para cursar esta materia",
            )

    elif nuevo_estado == models.EstadoHistorial.APROBADA:
        if datos.nota is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Debe indicar la nota para registrar la aprobación")

        # Para aprobar: desde cursando es promoción (7), desde regular es el final (4).
        # Y en los dos casos tiene que cumplir las correlatividades para el final (grafo.puede_aprobar).
        promociona = estado_actual == models.EstadoHistorial.CURSANDO
        nota_minima = NOTA_MINIMA_PROMOCION if promociona else NOTA_MINIMA_FINAL
        if datos.nota < nota_minima:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"Para promocionar se requiere una nota de {nota_minima} o superior; con una nota "
                "menor deberá rendir el examen final"
                if promociona
                else f"Para aprobar el examen final se requiere una nota de {nota_minima} o superior",
            )

        if not grafo.puede_aprobar(db, current_user.id, materia.id):
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "Aún no cumple las correlatividades requeridas para aprobar esta materia",
            )

    # Si había fila la actualizamos; si no, la creamos. Recién con el commit se guarda en la base.
    if registro:
        registro.estado = nuevo_estado
        registro.nota = datos.nota
    else:
        registro = models.HistorialAcademico(
            alumno_id=current_user.id,
            materia_id=materia.id,
            estado=nuevo_estado,
            nota=datos.nota,
        )
        db.add(registro)

    db.commit()
    db.refresh(registro)
    return registro


# Deshace la carga de una materia, aunque esté aprobada, y vuelve a "sin cursar".
# ProyectAR no es el registro oficial (eso es el SIU-Guaraní): si el alumno se equivocó, borra y carga de nuevo.
@router.delete("/me/historial/{materia_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_historial(
    materia_id: int,
    current_user: models.Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    registro = (
        db.query(models.HistorialAcademico)
        .filter_by(alumno_id=current_user.id, materia_id=materia_id)
        .first()
    )
    if not registro:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "No tiene un registro cargado para esa materia"
        )
    db.delete(registro)
    db.commit()


# Los números de la pantalla de inicio: cuántas aprobadas, cursando y regulares, el avance y el promedio.
# El promedio solo cuenta las notas de las aprobadas de su carrera.
@router.get("/me/dashboard", response_model=schemas.DashboardResponse)
def dashboard(
    current_user: models.Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    estados = grafo.calcular_estados(db, current_user.id)
    total = len(estados)
    aprobadas = sum(1 for e in estados if e["estado"] == "aprobada")
    cursando = sum(1 for e in estados if e["estado"] == "cursando")
    regulares = sum(1 for e in estados if e["estado"] == "regular")
    porcentaje_avance = round(aprobadas / total * 100, 1) if total else 0.0

    notas = (
        db.query(models.HistorialAcademico.nota)
        .join(models.Materia, models.HistorialAcademico.materia_id == models.Materia.id)
        .filter(
            models.Materia.carrera_id == current_user.carrera_id,
            models.HistorialAcademico.alumno_id == current_user.id,
            models.HistorialAcademico.estado == models.EstadoHistorial.APROBADA,
            models.HistorialAcademico.nota.isnot(None),
        )
        .all()
    )
    valores = [n[0] for n in notas]
    promedio = round(sum(valores) / len(valores), 2) if valores else None

    return schemas.DashboardResponse(
        total_materias=total,
        aprobadas=aprobadas,
        cursando=cursando,
        regulares=regulares,
        porcentaje_avance=porcentaje_avance,
        promedio=promedio,
    )
