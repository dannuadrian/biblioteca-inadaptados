from alembic import op
import sqlalchemy as sa

revision = "1d002046c432"
down_revision = "a564a05fb6e6"

def upgrade():
  op.add_column("prestamos", sa.Column("fecha_devolucion", sa.Date(), nullable=True))

def downgrade():
  op.drop_column("prestamos", "fecha_devolucion")
