from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url

from app.config import configuracion

CARPETA_BACKEND = Path(__file__).resolve().parent.parent

# Antes de importar app.basedatos: todo el proceso de pruebas (la API, la semilla y
# alembic/env.py) usa la base de pruebas, nunca la de desarrollo.
url_pruebas = make_url(configuracion.url_base_de_pruebas)
url_desarrollo = make_url(configuracion.url_base_de_datos)
if (url_pruebas.host, url_pruebas.port, url_pruebas.database) == (
    url_desarrollo.host,
    url_desarrollo.port,
    url_desarrollo.database,
):
    pytest.exit("URL_BASE_DE_PRUEBAS apunta a la base de desarrollo; las pruebas la vaciarían.", returncode=2)
configuracion.url_base_de_datos = configuracion.url_base_de_pruebas


def vaciar_tablas(motor, Base):
    tablas = ", ".join(f'"{tabla.name}"' for tabla in Base.metadata.sorted_tables)
    with motor.begin() as conexion:
        conexion.execute(text(f"TRUNCATE {tablas} RESTART IDENTITY CASCADE"))


@pytest.fixture(scope="session", autouse=True)
def base_de_pruebas():
    """Crea la base de pruebas si falta, la migra, la vacía y la siembra, una vez por corrida."""
    from alembic import command
    from alembic.config import Config

    from app.basedatos import Base, Sesion, crear_base_si_no_existe, motor
    import app.modelos  # registra las tablas en Base.metadata
    from semilla import sembrar

    crear_base_si_no_existe(configuracion.url_base_de_pruebas)
    command.upgrade(Config(str(CARPETA_BACKEND / "alembic.ini")), "head")
    vaciar_tablas(motor, Base)
    with Sesion() as sesion:
        sembrar(sesion)
    yield
    motor.dispose()


@pytest.fixture(scope="session")
def cliente():
    from fastapi.testclient import TestClient
    from app.api import app

    return TestClient(app)


@pytest.fixture(scope="session")
def token(cliente):
    respuesta = cliente.post(
        "/login",
        data={
            "username": configuracion.correo_bibliotecaria,
            "password": configuracion.contrasena_bibliotecaria,
        },
    )
    return respuesta.json()["access_token"]


@pytest.fixture
def encabezado_con_token(token):
    return {"Authorization": f"Bearer {token}"}
