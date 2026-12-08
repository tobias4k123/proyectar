"""
Crea el administrador inicial a partir de las variables de entorno
ADMIN_EMAIL y ADMIN_PASSWORD. Se usa al publicar la aplicación: en el plan
gratuito de Render no hay una consola para correr `promover_admin`.

Es idempotente: si el usuario ya existe solo se asegura de que sea
administrador, sin tocarle la contraseña. Si las variables no están
definidas, no hace nada.
"""
import os

from email_validator import EmailNotValidError, validate_email

from . import models, security
from .database import SessionLocal
from .planes_de_estudio import ANALISIS_DE_SISTEMAS


def crear_admin_inicial() -> str:
    email = os.environ.get("ADMIN_EMAIL", "").strip()
    password = os.environ.get("ADMIN_PASSWORD", "")
    if not email or not password:
        return "ADMIN_EMAIL o ADMIN_PASSWORD sin definir: no se crea administrador."
    try:
        # El mismo control que hace el registro: un email que la API después
        # no puede devolver dejaría al administrador sin poder entrar.
        validate_email(email, check_deliverability=False)
    except EmailNotValidError as error:
        return f"ADMIN_EMAIL no es un email válido ({error}): no se crea administrador."

    db = SessionLocal()
    try:
        usuario = db.query(models.Usuario).filter(models.Usuario.email == email).first()
        if usuario:
            if usuario.rol == models.RolEnum.ADMIN:
                return f"'{email}' ya es administrador."
            usuario.rol = models.RolEnum.ADMIN
            db.commit()
            return f"'{email}' ahora es administrador."

        carrera = (
            db.query(models.Carrera)
            .filter(models.Carrera.nombre == ANALISIS_DE_SISTEMAS["nombre"])
            .first()
        )
        db.add(
            models.Usuario(
                nombre="Administración",
                email=email,
                password=security.hash_password(password),
                rol=models.RolEnum.ADMIN,
                carrera_id=carrera.id if carrera else None,
            )
        )
        db.commit()
        return f"Administrador '{email}' creado."
    finally:
        db.close()


if __name__ == "__main__":
    print(crear_admin_inicial())
