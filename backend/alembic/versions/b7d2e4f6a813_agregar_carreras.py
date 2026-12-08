"""Agregar carreras: cada materia y cada alumno pasan a pertenecer a una

Revision ID: b7d2e4f6a813
Revises: ce4c7b45e438
Create Date: 2026-12-08 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7d2e4f6a813'
down_revision: Union[str, Sequence[str], None] = 'ce4c7b45e438'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CARRERA_EXISTENTE = "Tecnicatura en Análisis de Sistemas"


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'carreras',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('nombre', sa.String(), nullable=False),
        sa.Column('plan', sa.String(), nullable=True),
        sa.Column('correlatividades_oficiales', sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('nombre'),
    )
    op.create_index(op.f('ix_carreras_id'), 'carreras', ['id'], unique=False)

    # Hasta ahora el sistema tenía un solo plan: el de Análisis de Sistemas.
    # Se crea esa carrera y se le asignan las materias y los alumnos que ya
    # existen, así una base con datos migra sin perder nada.
    conexion = op.get_bind()
    carrera_id = conexion.execute(
        sa.text(
            "INSERT INTO carreras (nombre, plan, correlatividades_oficiales) "
            "VALUES (:nombre, :plan, true) RETURNING id"
        ),
        {"nombre": CARRERA_EXISTENTE, "plan": "Plan 634 — Resolución 1328"},
    ).scalar_one()

    op.add_column('materias', sa.Column('carrera_id', sa.Integer(), nullable=True))
    conexion.execute(sa.text("UPDATE materias SET carrera_id = :id"), {"id": carrera_id})
    op.alter_column('materias', 'carrera_id', nullable=False)
    op.create_foreign_key(
        'fk_materias_carrera', 'materias', 'carreras', ['carrera_id'], ['id']
    )
    op.create_index(op.f('ix_materias_carrera_id'), 'materias', ['carrera_id'], unique=False)

    # El código y el nombre dejan de ser únicos en todo el sistema y pasan a
    # serlo dentro de cada carrera (Inglés I existe en varias).
    op.drop_index('ix_materias_codigo', table_name='materias')
    op.create_index(op.f('ix_materias_codigo'), 'materias', ['codigo'], unique=False)
    op.drop_constraint('materias_nombre_key', 'materias', type_='unique')
    op.create_unique_constraint(
        'uq_materia_codigo_por_carrera', 'materias', ['carrera_id', 'codigo']
    )
    op.create_unique_constraint(
        'uq_materia_nombre_por_carrera', 'materias', ['carrera_id', 'nombre']
    )

    op.add_column('usuarios', sa.Column('carrera_id', sa.Integer(), nullable=True))
    op.create_foreign_key(
        'fk_usuarios_carrera', 'usuarios', 'carreras', ['carrera_id'], ['id']
    )
    conexion.execute(sa.text("UPDATE usuarios SET carrera_id = :id"), {"id": carrera_id})


def downgrade() -> None:
    """Downgrade schema."""
    # Volver atrás solo es posible con una sola carrera cargada: con varias,
    # los códigos y nombres de materias dejan de ser únicos.
    op.drop_constraint('fk_usuarios_carrera', 'usuarios', type_='foreignkey')
    op.drop_column('usuarios', 'carrera_id')

    op.drop_constraint('uq_materia_nombre_por_carrera', 'materias', type_='unique')
    op.drop_constraint('uq_materia_codigo_por_carrera', 'materias', type_='unique')
    op.create_unique_constraint('materias_nombre_key', 'materias', ['nombre'])
    op.drop_index(op.f('ix_materias_codigo'), table_name='materias')
    op.create_index('ix_materias_codigo', 'materias', ['codigo'], unique=True)

    op.drop_index(op.f('ix_materias_carrera_id'), table_name='materias')
    op.drop_constraint('fk_materias_carrera', 'materias', type_='foreignkey')
    op.drop_column('materias', 'carrera_id')

    op.drop_index(op.f('ix_carreras_id'), table_name='carreras')
    op.drop_table('carreras')
