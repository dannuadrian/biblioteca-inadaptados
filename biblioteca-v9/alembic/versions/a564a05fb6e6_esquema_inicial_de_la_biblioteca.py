from alembic import op
import sqlalchemy as sa

revision = "a564a05fb6e6"
down_revision = None

def numero(nombre):
  return sa.Column(nombre, sa.Integer(), nullable=False)

def llave(nombre, destino):
  return sa.Column(nombre, sa.Integer(), sa.ForeignKey(destino), nullable=False)

def texto(nombre, largo, **opciones):
  return sa.Column(nombre, sa.String(largo), nullable=False, **opciones)

def upgrade():
  clave = lambda: sa.Column("id", sa.Integer(), primary_key=True)
  op.create_table("autores", clave(), texto("nombre", 100, unique=True))
  op.create_table("editoriales", clave(), texto("nombre", 100, unique=True))
  op.create_table("usuarios", clave(), texto("nombre", 100), numero("edad"), texto("direccion", 200))
  op.create_table("libros", clave(), texto("nombre", 200),
    llave("autor_id", "autores.id"), llave("editorial_id", "editoriales.id"))
  op.create_table("prestamos", clave(), llave("usuario_id", "usuarios.id"),
    llave("libro_id", "libros.id"), sa.Column("fecha_inicio", sa.Date(), nullable=False),
    sa.Column("fecha_entrega", sa.Date(), nullable=False))

def downgrade():
  for tabla in ("prestamos", "libros", "usuarios", "editoriales", "autores"):
    op.drop_table(tabla)
