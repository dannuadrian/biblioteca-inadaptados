import os
from pathlib import Path

RUTA_ENV = Path(__file__).parent / ".env"


def cargar_env(ruta: Path = RUTA_ENV) -> None:
    """Mete en os.environ lo que haya en .env. No sobreescribe lo que ya existe."""
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip())


cargar_env()
