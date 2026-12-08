from sqlalchemy import Boolean, Column, Enum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base
import enum


class RolEnum(enum.Enum):
    ADMIN = "admin"
    ALUMNO = "alumno"


class TipoCorrelatividad(enum.Enum):
    CURSAR = "cursar"
    FINAL = "final"


class RequisitoEnum(enum.Enum):
    CURSADA = "cursada"
    APROBADA = "aprobada"


class EstadoHistorial(enum.Enum):
    CURSANDO = "cursando"
    REGULAR = "regular"  # curso aprobado, pendiente de rendir el final
    APROBADA = "aprobada"
    LIBRE = "libre"  # perdio la regularidad, tiene que recursar


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=False)
    rol = Column(Enum(RolEnum), default=RolEnum.ALUMNO, nullable=False)

    # La carrera que cursa el alumno: define qué plan ve en el mapa. Puede
    # quedar vacía para un administrador que no cursa ninguna.
    carrera_id = Column(Integer, ForeignKey("carreras.id"), nullable=True)

    historial = relationship("HistorialAcademico", back_populates="alumno")
    carrera = relationship("Carrera")


class Carrera(Base):
    """
    Una carrera del instituto con su plan de estudios. Las materias
    pertenecen a una carrera, así que dos carreras pueden tener una
    materia con el mismo nombre (Inglés I, por ejemplo) sin chocar.
    """

    __tablename__ = "carreras"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, unique=True, nullable=False)
    # Identificación del plan oficial (número y resolución), si se conoce.
    plan = Column(String, nullable=True)
    # False cuando las correlatividades cargadas son de ejemplo y no las
    # del régimen oficial: la interfaz lo avisa al alumno.
    correlatividades_oficiales = Column(Boolean, default=False, nullable=False)

    materias = relationship("Materia", back_populates="carrera")


class Materia(Base):
    __tablename__ = "materias"
    # El código y el nombre se repiten entre carreras, no dentro de una.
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

    correlatividades = relationship(
        "Correlatividad",
        foreign_keys="Correlatividad.materia_id",
        back_populates="materia",
        cascade="all, delete-orphan",
    )


class Correlatividad(Base):
    """
    Representa UNA condicion de correlatividad: "para <tipo> la materia
    <materia_id> necesito tener <requiere> la materia <correlativa_id>".

    Reemplaza a la vieja tabla materia_correlativa (M2M simple) porque el
    plan real distingue "para cursar" de "para rendir el final", y
    "necesita cursada" de "necesita aprobada" -- una relacion M2M plana
    no puede representar esas dos dimensiones.
    """

    __tablename__ = "correlatividades"
    __table_args__ = (
        UniqueConstraint("materia_id", "correlativa_id", "tipo", name="uq_correlatividad"),
    )

    id = Column(Integer, primary_key=True, index=True)
    materia_id = Column(Integer, ForeignKey("materias.id"), nullable=False)
    correlativa_id = Column(Integer, ForeignKey("materias.id"), nullable=False)
    tipo = Column(Enum(TipoCorrelatividad), nullable=False)
    requiere = Column(Enum(RequisitoEnum), nullable=False)

    materia = relationship("Materia", foreign_keys=[materia_id], back_populates="correlatividades")
    correlativa = relationship("Materia", foreign_keys=[correlativa_id])


class HistorialAcademico(Base):
    __tablename__ = "historial_academico"

    id = Column(Integer, primary_key=True, index=True)
    alumno_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    materia_id = Column(Integer, ForeignKey("materias.id"), nullable=False)
    estado = Column(Enum(EstadoHistorial), nullable=False)
    nota = Column(Integer, nullable=True)

    alumno = relationship("Usuario", back_populates="historial")
    materia = relationship("Materia")
