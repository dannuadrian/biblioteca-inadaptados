"""agrega fecha_devolucion a prestamos

Revision ID: 1d002046c432
Revises: a564a05fb6e6
Create Date: 2026-12-25 23:48:34.400376

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1d002046c432'
down_revision: Union[str, Sequence[str], None] = 'a564a05fb6e6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('prestamos', sa.Column('fecha_devolucion', sa.Date(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('prestamos', 'fecha_devolucion')
