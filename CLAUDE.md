# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

"Biblioteca Inadaptados": a library-management coursework project. It is a SQLAlchemy 2.x ORM over PostgreSQL, exposed through a FastAPI app, with the schema managed by Alembic. Identifiers, comments, error messages and API text are in **Spanish**; keep new code in Spanish (`contraseña`, `sesion`, `buscar_libro`, …). This folder is its own git repo (branch `master`). pytest is installed in `../.venv`, but there are no tests yet. There is no linter.

## Commands

Run everything from this folder, because the modules import each other directly (`from basedatos import …`), not as a package. The virtualenv is the shared one at `../.venv` (Windows / PowerShell):

```powershell
..\.venv\Scripts\Activate.ps1
uvicorn api:app --reload                          # API; interactive docs at http://127.0.0.1:8000/docs
alembic revision --autogenerate -m "descripcion"  # after changing modelos.py
alembic upgrade head
python main.py                                    # console demo that seeds data through Catalogo
python -m pytest                                  # all tests
python -m pytest test_archivo.py::test_nombre     # a single test
```

This needs PostgreSQL on `localhost:5432`. `basedatos.crear_base_si_no_existe()` can create the `biblioteca` database if it is missing. Configuration comes from `.env` in this folder, loaded with `python-dotenv` by `basedatos.py` and `seguridad.py`; `.env.example` lists the variables (`URL_BASE_DE_DATOS`, `CLAVE_SECRETA`, `CONTRASENA_BIBLIOTECARIA`). A missing variable fails at import with `KeyError`. Because `api.py` imports `seguridad`, importing the app (including from tests) needs both `URL_BASE_DE_DATOS` and `CLAVE_SECRETA`. `CONTRASENA_BIBLIOTECARIA` is not read by any code yet.

`main.py` is not re-runnable on a populated database: `Autor.nombre` and `Editorial.nombre` are unique, so a second run raises `IntegrityError`.

Migration chain: `9f9079a4a478` → `735206a231af` → `f97315d5155f` (head, adds `bibliotecarios`).

## Architecture

- `basedatos.py` holds all database configuration: `URL_BASE_DE_DATOS`, the engine `motor`, the `Sesion` factory, `Base(DeclarativeBase)`, and `obtener_sesion()`, a generator that FastAPI routes receive through `Depends(obtener_sesion)`.
- `modelos.py` has the ORM models `Autor`, `Editorial`, `Libro`, `Usuario`, `Prestamo` and `Bibliotecario`. `Libro` belongs to one `Autor` and one `Editorial` (the `back_populates` relationships are ordered by id). `Prestamo` links `Usuario` and `Libro`. The many-to-many lists `Usuario.libros` and `Libro.usuarios` go through it with `viewonly=True`, so a loan is created by adding a `Prestamo`, never by appending to those lists.
- `catalogo.py` contains `Catalogo(sesion)`, the domain service for `Libro` (add, list, find, count). It raises `LibroNoEncontradoError` from `excepciones.py` and knows nothing about HTTP.
- `esquemas.py` has the Pydantic v2 models. `LibroLeer` (`from_attributes=True`) is the response shape. `LibroCrear` validates input (non-blank name, ids ≥ 1), and `LibroActualizar` reuses it as is. `Token` is the login response.
- `api.py` is the HTTP layer. Its helpers turn domain errors into `HTTPException`: `buscar_libro` maps `LibroNoEncontradoError` to 404, and `revisar_referencias` returns 400 when the author or publisher does not exist. Deleting a book that has loans returns 409. Writes call `sesion.commit()` in the endpoint, or in `Catalogo` for inserts. `GET /libros` queries directly instead of using `Catalogo.listar_libros`.
- `seguridad.py` handles authentication: bcrypt hashing, JWT creation and decoding (`python-jose`, HS256, 30-minute expiry), and the `bibliotecario_actual` dependency built on `OAuth2PasswordBearer(tokenUrl="login")`. `POST /login` checks the `Bibliotecario.correo` and `contraseña_hash` columns. No route requires `bibliotecario_actual` yet. An older API-key check is still in `api.py`, commented out.
- In `alembic/`, `env.py` imports `URL_BASE_DE_DATOS` and `Base` from `basedatos`, and imports `modelos` so that the tables are registered in `Base.metadata`. That overrides the placeholder `sqlalchemy.url` in `alembic.ini`. Any new model must live in, or be imported by, `modelos.py`, or autogenerate will not see it.
- `crear_tablas.py` is the earlier drop-and-recreate script, now commented out. Alembic replaced it, so do not reintroduce `create_all`.
- `huella.py` is a scratch demo of bcrypt.

## Known in-progress bugs

Fix these when touching these files:

- In `seguridad.crear_token`, the parameter is named `correr` but the body uses `correo` (so `POST /login` raises `NameError` after a correct password). The payload key is `"ext"` and should be `"exp"`.
- `seguridad.hashear` calls `.decode()` on `gensalt()` instead of on the result of `hashpw()`, so it does not return a `str`.
- `seguridad.bibliotecario_actual` uses `.first` without `()`.
- `Catalogo.listar_libros` has `return` inside the `for` loop, so it returns after the first book.
- `LibroCrear.nombre` allows `max_length=2000`, but the column is `String(200)`; long names pass validation and then fail in PostgreSQL.
- `__pycache__/` files were committed before `.gitignore` covered them; they are still tracked (`git rm -r --cached` them).

## Reglas del proyecto

- Proyecto escolar del curso de POO de Instituto Inadaptados: la API de una biblioteca con FastAPI, SQLAlchemy 2, Alembic, PostgreSQL y pytest. Python 3.14 en Windows.
- Todo el código, los nombres y los mensajes van en español y en snake_case. Excepción: los nombres que obliga un estándar (`access_token`, `token_type`, `username`, `password`).
- El esquema de la base solo cambia con migraciones de Alembic. Nunca `Base.metadata.create_all`.
- Ningún secreto en el código: la URL de la base, la clave del JWT y la contraseña de la bibliotecaria viven en `.env`, y `.env` nunca se sube a git.
- No hay Node ni npm en este proyecto. El front es HTML, CSS y JavaScript sin build, servido por FastAPI.
- Antes de dar algo por terminado, corre `pytest` y enséñame el resultado. Si una prueba falla, no la borres ni la debilites: arregla el código o pregúntame.
- Al terminar cada tarea, dime qué archivos tocaste y por qué, en máximo cinco viñetas.

## Credentials

Secrets live only in `.env`, which `.gitignore` excludes. Never read them back into code, docs or commits. When adding a new secret, add the variable to `.env.example` with a placeholder.
