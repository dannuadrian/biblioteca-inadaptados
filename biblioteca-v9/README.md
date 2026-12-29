# Biblioteca Inadaptados v8

API REST de una biblioteca, con FastAPI y PostgreSQL. Cualquiera consulta el catálogo; solo un bibliotecario con token puede dar de alta, cambiar o borrar.

## Cómo correrla

Crea una base vacía llamada `biblioteca_v8`, pon tu usuario y tu contraseña de PostgreSQL en `basedatos.py` y, en la carpeta del proyecto:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
python main.py
uvicorn api:app --reload
```

La página de pruebas queda en http://127.0.0.1:8000/docs. Las pruebas se corren con `pytest`.

## Deudas declaradas

- La clave con la que se firma el token está escrita en `seguridad.py`. Se paga en el sprint siguiente, sacándola a un archivo aparte.
- La suite corre contra la misma base con la que se trabaja. Se paga en el Cuatrimestre 3, con una base solo para pruebas.
