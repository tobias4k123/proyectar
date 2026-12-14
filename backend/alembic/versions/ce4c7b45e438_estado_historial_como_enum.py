"""Convertir historial_academico.estado de texto libre a Enum

Revision ID: ce4c7b45e438
Revises: eab77434ea59
Create Date: 2026-09-07 00:10:00.000000

"""
# Migración 3 de 4: el estado del historial pasa de texto libre a un enum. Así la base
# solo acepta CURSANDO, REGULAR, APROBADA o LIBRE (los mismos de EstadoHistorial en models.py).

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Va después de la migración 2 (eab77434ea59).
revision: str = 'ce4c7b45e438'
down_revision: Union[str, Sequence[str], None] = 'eab77434ea59'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# El tipo enum de PostgreSQL. Lo definimos una vez acá y lo usamos en upgrade y en downgrade.
estado_historial_enum = sa.Enum(
    'CURSANDO', 'REGULAR', 'APROBADA', 'LIBRE', name='estadohistorial'
)


# Primero creamos el tipo, después cambiamos la columna. Ojo: la columna se borra y se vuelve a crear,
# así que los estados que hubiera cargados se pierden.
def upgrade() -> None:
    estado_historial_enum.create(op.get_bind(), checkfirst=True)

    op.drop_column('historial_academico', 'estado')
    op.add_column(
        'historial_academico',
        sa.Column('estado', estado_historial_enum, nullable=False),
    )


# Volver atrás: la columna vuelve a ser texto y borramos el tipo.
def downgrade() -> None:
    op.drop_column('historial_academico', 'estado')
    op.add_column('historial_academico', sa.Column('estado', sa.String(), nullable=False))
    estado_historial_enum.drop(op.get_bind(), checkfirst=True)
