from alembic import op
import sqlalchemy as sa

revision = "e5f4cf1bbd04"
down_revision = "1d002046c432"

def upgrade():
  textos = {"nombre": 100, "turno": 20, "correo": 120, "huella_de_contrasena": 80}
  op.create_table("bibliotecarios",
    sa.Column("id", sa.Integer(), primary_key=True),
    *[sa.Column(n, sa.String(largo), nullable=False) for n, largo in textos.items()],
    sa.UniqueConstraint("correo"))

def downgrade():
  op.drop_table("bibliotecarios")
