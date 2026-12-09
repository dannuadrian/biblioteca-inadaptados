from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import configuracion

motor = create_engine(configuracion.url_base_de_datos)
Sesion = sessionmaker(bind=motor)


class Base(DeclarativeBase):
    pass


def motor_de_administracion(url: str):
    """Motor conectado a la base 'postgres' del mismo servidor, para crear o borrar bases."""
    return create_engine(make_url(url).set(database="postgres"), isolation_level="AUTOCOMMIT")


def crear_base_si_no_existe(url: str | None = None) -> bool:
    """Crea la base de la URL (por omisión, la de desarrollo) si falta. Devuelve True si la creó."""
    url = url or configuracion.url_base_de_datos
    nombre = make_url(url).database

    motor_admin = motor_de_administracion(url)
    with motor_admin.connect() as conexion:
        existe = conexion.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :nombre"),
            {"nombre": nombre},
        ).scalar()

        if not existe:
            conexion.execute(text(f'CREATE DATABASE "{nombre}"'))
            print(f"Base de datos creada: {nombre}")

    motor_admin.dispose()
    return not existe


def obtener_sesion():
    sesion= Sesion()
    try:
        yield sesion
    finally:
        sesion.close()
