import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
import configuracion  # importarlo carga el .env en os.environ

URL_BASE_DE_DATOS = os.environ.get("URL_BASE_DE_DATOS")
if not URL_BASE_DE_DATOS:
  raise RuntimeError("Falta URL_BASE_DE_DATOS. Créala en tu archivo .env.")
Sesion = sessionmaker(bind=create_engine(URL_BASE_DE_DATOS))

class Base(DeclarativeBase):
  pass

def obtener_sesion():
  sesion = Sesion()
  try:
    yield sesion
  finally:
    sesion.close()
