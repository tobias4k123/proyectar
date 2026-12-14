# La lista de carreras. Es la única ruta pública de datos: la necesita el formulario de registro.

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(tags=["Carreras"])


# Cada carrera con cuántas materias tiene. También la usa admin.py para devolver una carrera.
def carreras_con_cantidad(db: Session) -> list[schemas.CarreraOut]:
    cantidades = dict(
        db.query(models.Materia.carrera_id, func.count(models.Materia.id))
        .group_by(models.Materia.carrera_id)
        .all()
    )
    return [
        schemas.CarreraOut(
            id=c.id,
            nombre=c.nombre,
            plan=c.plan,
            correlatividades_oficiales=c.correlatividades_oficiales,
            cantidad_materias=cantidades.get(c.id, 0),
        )
        for c in db.query(models.Carrera).order_by(models.Carrera.nombre).all()
    ]


# Pública a propósito: quien se está registrando todavía no tiene token.
@router.get("/carreras", response_model=list[schemas.CarreraOut])
def listar_carreras(db: Session = Depends(get_db)):
    return carreras_con_cantidad(db)
