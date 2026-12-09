"""Prepara y levanta la API de la Biblioteca Inadaptados.

    python iniciar.py               crea la base si falta, migra, siembra si está vacía y levanta la API
    python iniciar.py --desde-cero  igual, pero antes borra la base de desarrollo (pide confirmación)

Funciona en Windows, macOS y Linux. Se apaga con Ctrl+C.
"""

import argparse
import secrets
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CARPETA_BACKEND = RAIZ / "backend"
ARCHIVO_ENV = CARPETA_BACKEND / ".env"
EJEMPLO_ENV = CARPETA_BACKEND / ".env.example"
ANFITRION = "127.0.0.1"
PUERTO = 8000

sys.path.insert(0, str(CARPETA_BACKEND))


def preparar_env() -> bool:
    """Si no hay .env, lo copia de .env.example con una CLAVE_SECRETA aleatoria. Devuelve True si lo creó."""
    if ARCHIVO_ENV.exists():
        return False

    lineas = []
    for linea in EJEMPLO_ENV.read_text(encoding="utf-8").splitlines():
        if linea.startswith("CLAVE_SECRETA="):
            linea = f"CLAVE_SECRETA={secrets.token_urlsafe(48)}"
        lineas.append(linea)
    ARCHIVO_ENV.write_text("\n".join(lineas) + "\n", encoding="utf-8")

    print(f"Creé {ARCHIVO_ENV.relative_to(RAIZ)} a partir de .env.example, con una CLAVE_SECRETA aleatoria.")
    print("Revísalo antes de seguir: pon el usuario y la contraseña de tu PostgreSQL en las dos URL")
    print("y elige la contraseña de la bibliotecaria. Luego vuelve a correr: python iniciar.py")
    return True


def confirmar_borrado(nombre_base: str) -> bool:
    respuesta = input(f'Esto BORRA la base "{nombre_base}" con todos sus datos. Escribe "si" para continuar: ')
    return respuesta.strip().lower() in {"si", "sí"}


def borrar_base(url: str) -> None:
    from sqlalchemy import text
    from sqlalchemy.engine import make_url

    from app.basedatos import motor_de_administracion

    nombre = make_url(url).database
    motor_admin = motor_de_administracion(url)
    with motor_admin.connect() as conexion:
        conexion.execute(text(f'DROP DATABASE IF EXISTS "{nombre}" WITH (FORCE)'))
    motor_admin.dispose()
    print(f"Base de datos borrada: {nombre}")


def preparar_base(desde_cero: bool) -> bool:
    from alembic import command
    from alembic.config import Config
    from sqlalchemy.engine import make_url

    from app.basedatos import Sesion, crear_base_si_no_existe, motor
    from app.config import configuracion
    from semilla import sembrar

    url = configuracion.url_base_de_datos
    if desde_cero:
        if not confirmar_borrado(make_url(url).database):
            print("No borré nada.")
            return False
        motor.dispose()
        borrar_base(url)

    crear_base_si_no_existe(url)
    command.upgrade(Config(str(CARPETA_BACKEND / "alembic.ini")), "head")
    with Sesion() as sesion:
        sembrar(sesion)
    return True


def levantar_api() -> None:
    import uvicorn

    direccion = f"http://{ANFITRION}:{PUERTO}"
    print()
    print(f"API:            {direccion}")
    print(f"Salud:          {direccion}/salud")
    print(f"Documentación:  {direccion}/docs")
    print(f"ReDoc:          {direccion}/redoc")
    print("Ctrl+C para apagarla.")
    print()
    try:
        uvicorn.run("app.api:app", host=ANFITRION, port=PUERTO, app_dir=str(CARPETA_BACKEND))
    except KeyboardInterrupt:
        pass  # uvicorn ya se apagó en orden; al terminar vuelve a lanzar el Ctrl+C que recibió
    print("API apagada.")


def main() -> int:
    analizador = argparse.ArgumentParser(description="Prepara y levanta la API de la biblioteca.")
    analizador.add_argument(
        "--desde-cero",
        action="store_true",
        help="borra y vuelve a crear la base de desarrollo antes de migrar y sembrar (pide confirmación)",
    )
    argumentos = analizador.parse_args()

    if preparar_env():
        return 0

    try:
        import pydantic_settings, sqlalchemy, uvicorn  # noqa: F401
    except ImportError as error:
        print(f"Falta una dependencia ({error.name}). Instálalas con: pip install -r backend/requirements.txt")
        return 1

    from pydantic import ValidationError
    from sqlalchemy.exc import OperationalError

    try:
        if not preparar_base(argumentos.desde_cero):
            return 1
    except ValidationError as error:
        faltantes = ", ".join(str(e["loc"][0]).upper() for e in error.errors())
        print(f"Al .env le faltan variables o tienen valores inválidos: {faltantes}. Compáralo con .env.example.")
        return 1
    except OperationalError as error:
        print("No pude conectarme a PostgreSQL. ¿Está encendido y son correctos el usuario, la contraseña")
        print("y el puerto en URL_BASE_DE_DATOS?")
        print(f"Detalle: {error.orig}")
        return 1

    levantar_api()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nCancelado.")
        sys.exit(130)
