# Todo lo de seguridad en un solo lugar: hashear contraseñas (bcrypt) y armar y leer tokens (JWT).
# Lo usan routers/auth.py (login y get_current_user) y crear_admin.py.

import os
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from jose import JWTError, jwt

# La clave con la que firmamos los tokens. En Render la genera la plataforma y produccion.py no arranca sin ella.
# El valor de acá es de desarrollo: está en el repositorio, así que no sirve para internet.
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-cambiar-en-produccion")
ALGORITHM = "HS256"

# El token dura 60 minutos desde que se emite.
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

# Factor de costo 12 (RNF-06): bcrypt es lento a propósito para que no se puedan probar millones de claves.
BCRYPT_ROUNDS = 12


# Hashea una contraseña. gensalt le agrega una sal al azar, así dos contraseñas iguales dan hashes distintos.
# La usamos en el registro (auth.py) y en crear_admin.py.
def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


# Compara lo que escribió el usuario con el hash guardado: vuelve a calcular el hash y compara.
# El hash no se puede "desarmar". La usa el login en auth.py.
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


# Arma el JWT: le ponemos el email (sub) y el vencimiento (exp), y lo firmamos con la SECRET_KEY.
# El contenido se puede leer; lo que no se puede es modificarlo sin romper la firma.
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# Verifica la firma y el vencimiento de un token. Si algo falla devuelve None,
# y get_current_user (auth.py) responde 401. Fijamos el algoritmo para no aceptar tokens con otro.
def decode_access_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
