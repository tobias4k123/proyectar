# Las tablas de la base escritas como clases de Python (SQLAlchemy). Acá no calculamos nada:
# esto es solo cómo se guardan los datos. Lo que entra y sale de la API está en schemas.py.
# Si cambiamos algo acá, hay que hacer una migración nueva en alembic/versions/.

from sqlalchemy import Boolean, Column, Enum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base
import enum


# Los cuatro enums limitan los valores posibles de una columna. En PostgreSQL se guardan con el nombre
# en mayúsculas (ADMIN, CURSAR...).
# Rol del usuario: el registro siempre crea ALUMNO; el ADMIN se crea con crear_admin.py.
class RolEnum(enum.Enum):
    ADMIN = "admin"
    ALUMNO = "alumno"


# Para qué se exige una correlativa: para cursar la materia o para rendir el final.
class TipoCorrelatividad(enum.Enum):
    CURSAR = "cursar"
    FINAL = "final"


# Qué se le exige a la correlativa: que esté cursada (regular alcanza) o aprobada.
class RequisitoEnum(enum.Enum):
    CURSADA = "cursada"
    APROBADA = "aprobada"


# Los cuatro estados que guardamos del historial. "Sin cursar" no está porque es no tener fila,
# y "disponible" o "bloqueada" tampoco, porque los calcula grafo.py.
class EstadoHistorial(enum.Enum):
    CURSANDO = "cursando"
    REGULAR = "regular"
    APROBADA = "aprobada"
    LIBRE = "libre"


# Alumnos y administradores. La contraseña se guarda hasheada con bcrypt (security.py), nunca tal cual.
class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=False)
    rol = Column(Enum(RolEnum), default=RolEnum.ALUMNO, nullable=False)

    # La carrera del alumno. Con esto grafo.py sabe qué plan usar. Puede quedar vacía para un administrador.
    carrera_id = Column(Integer, ForeignKey("carreras.id"), nullable=True)

    historial = relationship("HistorialAcademico", back_populates="alumno")
    carrera = relationship("Carrera")


# Cada carrera con su plan. correlatividades_oficiales distingue las del plan real (Análisis de Sistemas)
# de las que armamos de ejemplo; la interfaz muestra un cartel ámbar cuando son de ejemplo.
class Carrera(Base):
    __tablename__ = "carreras"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, unique=True, nullable=False)
    plan = Column(String, nullable=True)
    correlatividades_oficiales = Column(Boolean, default=False, nullable=False)

    materias = relationship("Materia", back_populates="carrera")


# Las materias de cada carrera. El código y el nombre son únicos dentro de la carrera, no en todo
# el sistema: dos carreras pueden tener "Inglés I".
class Materia(Base):
    __tablename__ = "materias"
    __table_args__ = (
        UniqueConstraint("carrera_id", "codigo", name="uq_materia_codigo_por_carrera"),
        UniqueConstraint("carrera_id", "nombre", name="uq_materia_nombre_por_carrera"),
    )

    id = Column(Integer, primary_key=True, index=True)
    carrera_id = Column(Integer, ForeignKey("carreras.id"), nullable=False, index=True)
    codigo = Column(String, index=True, nullable=False)
    nombre = Column(String, nullable=False)
    anio_carrera = Column(Integer, nullable=False)

    carrera = relationship("Carrera", back_populates="materias")

    # Las correlatividades que esta materia exige. Si borramos la materia, se borran con ella (cascade).
    correlatividades = relationship(
        "Correlatividad",
        foreign_keys="Correlatividad.materia_id",
        back_populates="materia",
        cascade="all, delete-orphan",
    )


# Une una materia con otra: "para tipo, materia necesita tener requiere la correlativa".
# En grafo.py cada fila es una flecha que va de correlativa a materia.
# No puede haber dos filas iguales para el mismo par y el mismo tipo (uq_correlatividad).
class Correlatividad(Base):
    __tablename__ = "correlatividades"
    __table_args__ = (
        UniqueConstraint("materia_id", "correlativa_id", "tipo", name="uq_correlatividad"),
    )

    id = Column(Integer, primary_key=True, index=True)
    materia_id = Column(Integer, ForeignKey("materias.id"), nullable=False)
    correlativa_id = Column(Integer, ForeignKey("materias.id"), nullable=False)
    tipo = Column(Enum(TipoCorrelatividad), nullable=False)
    requiere = Column(Enum(RequisitoEnum), nullable=False)

    # Las dos columnas apuntan a la misma tabla materias, por eso le decimos a cada relación qué columna usar.
    materia = relationship("Materia", foreign_keys=[materia_id], back_populates="correlatividades")
    correlativa = relationship("Materia", foreign_keys=[correlativa_id])


# Una fila por cada materia que el alumno tocó. Si no hay fila, la materia está "sin cursar".
# La nota queda vacía hasta que la materia se aprueba.
# Mejora pendiente: no hay restricción única (alumno, materia); hoy lo cuida el PUT de alumnos.py.
class HistorialAcademico(Base):
    __tablename__ = "historial_academico"

    id = Column(Integer, primary_key=True, index=True)
    alumno_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    materia_id = Column(Integer, ForeignKey("materias.id"), nullable=False)
    estado = Column(Enum(EstadoHistorial), nullable=False)
    nota = Column(Integer, nullable=True)

    alumno = relationship("Usuario", back_populates="historial")
    materia = relationship("Materia")
