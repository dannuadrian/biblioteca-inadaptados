# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

"Biblioteca Inadaptados": a library-management coursework project. It is a SQLAlchemy 2.x ORM over PostgreSQL, exposed through a FastAPI app, with the schema managed by Alembic. Identifiers, comments, error messages and API text are in **Spanish**; keep new code in Spanish (`contraseña`, `sesion`, `buscar_libro`, …). This folder is its own git repo (branch `master`). Code lives in `backend/`; `docs/` is for documentation (`docs/contrato-api.md` is the API contract for the front: every endpoint, a real JSON example and each exact error `detail`; update it whenever a route, schema or error message changes) and `README.md` is the user-facing setup guide. Tests live in `backend/tests/` (pytest + FastAPI `TestClient`). There is no linter.

## Commands

The usual entry point is `python iniciar.py` from the repo root: it creates `backend/.env` from `.env.example` on first run (with a random `CLAVE_SECRETA`, then stops so the user edits it), creates the dev DB if missing, runs `alembic upgrade head`, seeds if empty, and serves the API on http://127.0.0.1:8000 (Ctrl+C stops it). `python iniciar.py --desde-cero` drops and recreates the dev DB after asking for `si`.

Otherwise run everything from `backend/`. The API code is the package `backend/app/`, and every import is absolute from `backend/` (`from app.basedatos import …`); `semilla.py`, `tests/` and `alembic/env.py` import it the same way. The virtualenv is the shared one at `Clases/.venv`, one level above the repo root (Windows / PowerShell):

```powershell
cd backend
..\..\.venv\Scripts\Activate.ps1
uvicorn app.api:app --reload                      # API; interactive docs at http://127.0.0.1:8000/docs
alembic revision --autogenerate -m "descripcion"  # after changing modelos.py
alembic upgrade head
python semilla.py                                 # seeds books + Ximena (skips if books exist), prints a summary
python -m pytest                                  # all tests
python -m pytest tests/test_api.py::test_nombre   # a single test
pip freeze > requirements.txt                     # after installing a package: requirements.txt pins exact venv versions
```

`alembic.ini` sets `prepend_sys_path = %(here)s`, so `alembic -c backend/alembic.ini …` also works from the repo root.

This needs PostgreSQL with a user allowed to create databases. **All configuration goes through `app/config.py`**: `Configuracion(BaseSettings)` (pydantic-settings) reads `backend/.env`, and the module-level `configuracion` instance is what code imports. Never read `os.environ` or hardcode a URL, key, email or password anywhere, including `semilla.py`, `alembic/env.py` and tests. Fields are snake_case (`url_base_de_datos`, `url_base_de_pruebas`, `clave_secreta`, `minutos_vigencia`, `correo_bibliotecaria`, `contrasena_bibliotecaria`) and match the uppercase `.env` names case-insensitively; a real environment variable overrides `.env`. A missing variable raises `ValidationError` at import of `app.config`. When adding a variable, add it to `Configuracion`, to `backend/.env.example` and to the README table. The form login needs `python-multipart`.

Migration chain: `735206a231af` (root, base tables) → `f97315d5155f` (head, adds `bibliotecarios`).

**Tests use their own database.** At import, `tests/conftest.py` sets `configuracion.url_base_de_datos = configuracion.url_base_de_pruebas` *before* anything imports `app.basedatos` (whose `motor` is built at import), so the API, the seed and `alembic/env.py` all hit the test DB. It aborts if both URLs point to the same database. Once per session it creates the test DB if missing, runs `alembic upgrade head`, `TRUNCATE … RESTART IDENTITY` on every table, then seeds with `semilla.sembrar`, so ids are deterministic and tests can run while the API is up. Tests share one session-scoped DB, so they must not depend on running order beyond what the seed guarantees (3 books, Ximena). `backend/pytest.ini` sets `pythonpath = .` so tests can import `app` and `semilla`; run pytest from `backend/`.

## Architecture

The modules below are in `backend/app/` unless a path says otherwise.

- `basedatos.py` holds the engine `motor` (built from `configuracion.url_base_de_datos`), `crear_base_si_no_existe(url)` and `motor_de_administracion(url)` (connects to the server's `postgres` DB to create or drop databases; used by `iniciar.py` and `conftest.py`), the `Sesion` factory, `Base(DeclarativeBase)`, and `obtener_sesion()`, a generator that FastAPI routes receive through `Depends(obtener_sesion)`.
- `modelos.py` has the ORM models `Autor`, `Editorial`, `Libro`, `Usuario`, `Prestamo` and `Bibliotecario`. `Libro` belongs to one `Autor` and one `Editorial` (the `back_populates` relationships are ordered by id). `Prestamo` links `Usuario` and `Libro`. The many-to-many lists `Usuario.libros` and `Libro.usuarios` go through it with `viewonly=True`, so a loan is created by adding a `Prestamo`, never by appending to those lists.
- `catalogo.py` contains `Catalogo(sesion)`, the domain service for `Libro` (add, list, find, count). It raises `LibroNoEncontradoError` from `excepciones.py` and knows nothing about HTTP.
- `esquemas.py` has the Pydantic v2 models. `LibroLeer` (`from_attributes=True`) is the response shape. `LibroCrear` validates input (non-blank name, ids ≥ 1), and `LibroActualizar` reuses it as is. `Token` is the login response.
- `api.py` is the HTTP layer. The front (`app/web/`: `index.html`, `app.js`, `estilos.css`, no build) is served at `/` by a `StaticFiles` mount declared after every API route, so the API paths keep answering JSON; the health check is `GET /salud`. `GET /autores` and `GET /editoriales` are open, unpaginated lists ordered by id. Writes (POST, PUT, DELETE `/libros`) require a JWT through `Depends(bibliotecario_actual)`; reads stay open. `GET /libros` pages with `skip` (≥ 0) and `limit` (1–100, default 10), ordered by id, applying `autor_id` before the cut. Its helpers turn domain errors into `HTTPException`: `buscar_libro` maps `LibroNoEncontradoError` to 404, and `revisar_referencias` returns 400 when the author or publisher does not exist. Deleting a book that has loans returns 409. Writes call `sesion.commit()` in the endpoint, or in `Catalogo` for inserts. `GET /libros` queries directly instead of using `Catalogo.listar_libros`, which returns dicts via `Libro.mostrar()`.
- `seguridad.py` handles authentication: bcrypt hashing, JWT creation and decoding (`python-jose`, HS256, expiry from `MINUTOS_VIGENCIA`), and the `bibliotecario_actual` dependency built on `OAuth2PasswordBearer(tokenUrl="login")`. `POST /login` (form fields `username`/`password`) checks the `Bibliotecario.correo` and `contraseña_hash` columns.
- In `backend/alembic/`, `env.py` takes the URL from `configuracion` (escaping `%` for the `.ini` parser), `Base` from `app.basedatos`, and imports `app.modelos` so that the tables are registered in `Base.metadata`. That overrides the placeholder `sqlalchemy.url` in `alembic.ini`. Any new model must live in, or be imported by, `modelos.py`, or autogenerate will not see it.
- `backend/semilla.py` exposes `sembrar(sesion)`, idempotent: it does nothing if any book exists. Keep seeding there so tests and the console share it.

## Known in-progress bugs

- `Bibliotecario.correo` is not unique, so login takes the first match. Fixing it needs a new migration.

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
