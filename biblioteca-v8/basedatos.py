from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

URL_BASE_DE_DATOS = "postgresql+psycopg://USUARIO:CLAVE@localhost:5432/biblioteca_v8"
Sesion = sessionmaker(bind=create_engine(URL_BASE_DE_DATOS))

class Base(DeclarativeBase):
  pass

def obtener_sesion():
  sesion = Sesion()
  try:
    yield sesion
  finally:
    sesion.close()
