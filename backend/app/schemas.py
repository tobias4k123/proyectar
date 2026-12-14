# El contrato con el exterior: qué datos entran y qué salen de la API (Pydantic).
# Si lo que entra no cumple, FastAPI responde 422 antes de llegar al router.
# models.py es cómo se guarda; esto es lo que mostramos y lo que pedimos.

from pydantic import BaseModel, EmailStr, Field

from .models import EstadoHistorial, RolEnum, RequisitoEnum, TipoCorrelatividad


# Lo mínimo de una carrera, para mostrarla junto al usuario.
class CarreraResumen(BaseModel):
    id: int
    nombre: str
    correlatividades_oficiales: bool

    # from_attributes deja armar el esquema directo desde un objeto de models.py.
    class Config:
        from_attributes = True


# Una carrera con la cantidad de materias. La usan /carreras y el panel de administración.
class CarreraOut(CarreraResumen):
    plan: str | None = None
    cantidad_materias: int = 0


# Un error o una advertencia de la importación de un PDF, con la fila donde está.
class ProblemaImportacion(BaseModel):
    fila: int | None = None
    mensaje: str


# Una materia tal como la leímos del PDF, para la vista previa.
class MateriaImportada(BaseModel):
    codigo: str
    nombre: str
    anio_carrera: int


# Lo que devuelve la vista previa (routers/admin.py): qué se importaría y si se puede importar.
class VistaPreviaImportacion(BaseModel):
    nombre: str
    plan: str | None = None
    correlatividades_oficiales: bool
    materias: list[MateriaImportada]
    cantidad_correlatividades: int
    errores: list[ProblemaImportacion]
    advertencias: list[ProblemaImportacion]
    se_puede_importar: bool


# Lo que pedimos para crear o editar una carrera desde Administración.
class CarreraCreate(BaseModel):
    nombre: str = Field(min_length=1)
    plan: str | None = None
    correlatividades_oficiales: bool = False


# Lo que pedimos en el registro. No tiene rol: el rol lo pone el servidor, así nadie se registra como admin.
# Mejora pendiente: no pedimos un largo mínimo de contraseña.
class UsuarioCreate(BaseModel):
    nombre: str
    email: EmailStr
    password: str
    carrera_id: int


# Lo que devolvemos de un usuario. No tiene password: así el hash nunca sale en una respuesta.
class UsuarioOut(BaseModel):
    id: int
    nombre: str
    email: EmailStr
    rol: RolEnum
    carrera: CarreraResumen | None = None

    class Config:
        from_attributes = True


# Para cambiar de carrera desde Mi Carrera (PUT /alumnos/me/carrera).
class CambiarCarrera(BaseModel):
    carrera_id: int


# Lo que devuelve el login: el JWT y su tipo.
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Una materia con su estado calculado. Nada de esto está en una tabla: lo arma grafo.calcular_estados.
class MateriaEstado(BaseModel):
    materia_id: int
    codigo: str
    nombre: str
    anio_carrera: int
    estado: str
    nota: int | None = None
    puede_rendir_final: bool | None = None
    puede_promocionar: bool | None = None
    simulado: bool = False


# Una flecha del grafo, para que la interfaz la dibuje.
class AristaGrafo(BaseModel):
    origen_id: int
    destino_id: int
    tipo: str
    requiere: str


# Lo que devuelve GET /grafo: las materias con su estado y las flechas.
class GrafoResponse(BaseModel):
    nodos: list[MateriaEstado]
    aristas: list[AristaGrafo]


# Lo que devuelve GET /grafo/ruta-critica.
class RutaCriticaResponse(BaseModel):
    longitud: int
    materias: list[MateriaEstado]


# Lo que devuelve GET /grafo/simulacion: todo junto. Es lo que pide Mi Carrera.
class SimulacionResponse(BaseModel):
    nodos: list[MateriaEstado]
    aristas: list[AristaGrafo]
    ruta_critica: list[MateriaEstado]

# Lo que manda la interfaz para cargar una materia. La nota tiene que estar entre 1 y 10 (si no, 422).
# Las notas mínimas para aprobar (4 y 7) no van acá sino en alumnos.py, porque dependen del estado anterior.
class HistorialUpdate(BaseModel):
    materia_id: int
    estado: EstadoHistorial
    nota: int | None = Field(default=None, ge=1, le=10)


# Lo que devolvemos después de cargar una materia.
class HistorialOut(BaseModel):
    materia_id: int
    estado: EstadoHistorial
    nota: int | None = None

    class Config:
        from_attributes = True


# Los números de la pantalla de inicio (GET /alumnos/me/dashboard).
class DashboardResponse(BaseModel):
    total_materias: int
    aprobadas: int
    cursando: int
    regulares: int
    porcentaje_avance: float
    promedio: float | None = None


# Lo que pedimos para crear una materia desde Administración.
class MateriaCreate(BaseModel):
    carrera_id: int
    codigo: str = Field(min_length=1)
    nombre: str = Field(min_length=1)
    anio_carrera: int = Field(ge=1)


# Lo que pedimos para editar una materia. No se puede cambiar de carrera.
class MateriaUpdate(BaseModel):
    codigo: str = Field(min_length=1)
    nombre: str = Field(min_length=1)
    anio_carrera: int = Field(ge=1)


# Una materia tal como la devolvemos en Administración.
class MateriaOut(BaseModel):
    id: int
    carrera_id: int
    codigo: str
    nombre: str
    anio_carrera: int

    class Config:
        from_attributes = True


# Lo que pedimos para crear una correlatividad. Los controles (ciclos, misma carrera) están en admin.py.
class CorrelatividadCreate(BaseModel):
    materia_id: int
    correlativa_id: int
    tipo: TipoCorrelatividad
    requiere: RequisitoEnum


# Una correlatividad tal como la devolvemos en Administración.
class CorrelatividadOut(BaseModel):
    id: int
    materia_id: int
    correlativa_id: int
    tipo: TipoCorrelatividad
    requiere: RequisitoEnum

    class Config:
        from_attributes = True
