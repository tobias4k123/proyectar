# Crea el administrador inicial con las variables ADMIN_EMAIL y ADMIN_PASSWORD. Lo corre iniciar.sh en Render,
# porque en el plan gratuito no hay una consola para usar promover_admin.py.
# Es idempotente: si el usuario ya existe solo le da el rol, sin tocar su contraseña.

import os

from email_validator import EmailNotValidError, validate_email

from . import models, security
from .database import SessionLocal
from .planes_de_estudio import ANALISIS_DE_SISTEMAS


# Devuelve un mensaje que dice qué hizo. Si faltan las variables, no hace nada.
def crear_admin_inicial() -> str:
    email = os.environ.get("ADMIN_EMAIL", "").strip()
    password = os.environ.get("ADMIN_PASSWORD", "")
    if not email or not password:
        return "ADMIN_EMAIL o ADMIN_PASSWORD sin definir: no se crea administrador."
    try:
        # Validamos el email igual que el registro: si no, el admin quedaría creado pero la API no podría devolverlo.
        validate_email(email, check_deliverability=False)
    except EmailNotValidError as error:
        return f"ADMIN_EMAIL no es un email válido ({error}): no se crea administrador."

    db = SessionLocal()
    try:
        usuario = db.query(models.Usuario).filter(models.Usuario.email == email).first()

        # Si ya existe, solo nos aseguramos de que sea administrador.
        if usuario:
            if usuario.rol == models.RolEnum.ADMIN:
                return f"'{email}' ya es administrador."
            usuario.rol = models.RolEnum.ADMIN
            db.commit()
            return f"'{email}' ahora es administrador."

        # Si no existe, lo creamos con la carrera de Análisis de Sistemas y la contraseña hasheada (security.py).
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


# Se corre con: python -m app.crear_admin
if __name__ == "__main__":
    print(crear_admin_inicial())
