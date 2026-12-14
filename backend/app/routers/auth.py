# Todo lo de cuentas y sesión: registro, login, cerrar sesión y "quién soy".
# Acá también están get_current_user y get_current_admin, que usan todos los routers para proteger sus rutas.

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .. import models, schemas, security
from ..database import get_db

router = APIRouter(prefix="/auth", tags=["Auth"])

# Saca el token del encabezado "Authorization: Bearer ...". tokenUrl le dice a Swagger dónde iniciar sesión.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# Se repite en cada pedido protegido: verifica el token (security.py), saca el email y busca al usuario.
# Si algo falla, 401. Los endpoints la piden con Depends(get_current_user).
def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> models.Usuario:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciales inválidas",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = security.decode_access_token(token)
    if payload is None:
        raise credentials_exception

    email = payload.get("sub")
    if email is None:
        raise credentials_exception

    usuario = db.query(models.Usuario).filter(models.Usuario.email == email).first()
    if usuario is None:
        raise credentials_exception

    return usuario


# Primero pide get_current_user, y después mira el rol en la base. Si no es admin, 403.
# Como el rol se lee de la base y no del token, si a alguien le sacan el rol, pierde el acceso al instante.
def get_current_admin(
    current_user: models.Usuario = Depends(get_current_user),
) -> models.Usuario:
    if current_user.rol != models.RolEnum.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere rol de administrador",
        )
    return current_user


@router.post(
    "/register", response_model=schemas.UsuarioOut, status_code=status.HTTP_201_CREATED
)

# Registro: email repetido o carrera inexistente dan 400. Guardamos el hash, nunca la contraseña,
# y el rol lo ponemos nosotros: siempre ALUMNO. Responde 201 sin la contraseña (UsuarioOut).
def register(datos: schemas.UsuarioCreate, db: Session = Depends(get_db)):
    ya_existe = db.query(models.Usuario).filter(models.Usuario.email == datos.email).first()
    if ya_existe:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="El correo electrónico ya está registrado"
        )

    carrera = db.query(models.Carrera).filter(models.Carrera.id == datos.carrera_id).first()
    if carrera is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="La carrera elegida no existe"
        )

    nuevo_usuario = models.Usuario(
        nombre=datos.nombre,
        email=datos.email,
        password=security.hash_password(datos.password),
        rol=models.RolEnum.ALUMNO,
        carrera_id=carrera.id,
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return nuevo_usuario


# Login: OAuth2PasswordRequestForm manda los datos como formulario y en "username" va el email.
# Si el email no existe o la contraseña no coincide, el mismo mensaje y 401, así no revelamos qué emails existen.
# Si está todo bien, devolvemos un JWT nuevo (security.py).
@router.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    usuario = (
        db.query(models.Usuario).filter(models.Usuario.email == form_data.username).first()
    )
    if not usuario or not security.verify_password(form_data.password, usuario.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo electrónico o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = security.create_access_token(data={"sub": usuario.email})
    return schemas.Token(access_token=access_token)


# El JWT no guarda estado en el servidor, así que acá no hay nada que borrar: la interfaz descarta el token.
# Un token copiado sigue sirviendo hasta que vence. Pide token para confirmar quién cierra su sesión.
@router.post("/logout")
def logout(current_user: models.Usuario = Depends(get_current_user)):
    return {"mensaje": "Sesión cerrada"}


# "¿Quién soy?": la interfaz lo pide justo después del login para saber el nombre, el rol y la carrera.
@router.get("/me", response_model=schemas.UsuarioOut)
def leer_usuario_actual(current_user: models.Usuario = Depends(get_current_user)):
    return current_user
