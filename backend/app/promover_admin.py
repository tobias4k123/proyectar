# Convierte en administrador a un usuario que ya se registró. Lo usamos en desarrollo:
# docker compose exec backend python -m app.promover_admin correo@ejemplo.com

import sys

from .database import SessionLocal
from .models import RolEnum, Usuario


# Busca el usuario por email y le cambia el rol a ADMIN.
def promover(email: str) -> None:
    db = SessionLocal()
    try:
        usuario = db.query(Usuario).filter(Usuario.email == email).first()
        if not usuario:
            print(f"No existe ningún usuario registrado con el email '{email}'.")
            return

        if usuario.rol == RolEnum.ADMIN:
            print(f"'{email}' ya es administrador, no hay nada para hacer.")
            return

        usuario.rol = RolEnum.ADMIN
        db.commit()
        print(f"'{email}' ahora es administrador.")
    finally:
        db.close()


# Recibe el email por la línea de comandos.
if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python -m app.promover_admin correo@ejemplo.com")
        sys.exit(1)
    promover(sys.argv[1])
