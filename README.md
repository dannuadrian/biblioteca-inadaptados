# Biblioteca Inadaptados

API de una biblioteca para el curso de POO de Instituto Inadaptados. Lleva el catálogo de libros, con sus autores y editoriales. Cualquiera puede consultarlo, pero solo una bibliotecaria con sesión iniciada puede agregar, cambiar o borrar libros. Está hecha con FastAPI, SQLAlchemy 2, Alembic y PostgreSQL, y se prueba con pytest.

## Requisitos

- **Python 3.14**
- **PostgreSQL** encendido, con un usuario que pueda crear bases de datos (por ejemplo, `postgres`)

No necesitas crear ninguna base a mano: `iniciar.py` y las pruebas las crean.

## Instalación

Desde la carpeta `biblioteca/`:

1. **Crea y activa un entorno virtual.**

   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   source .venv/bin/activate     # macOS y Linux
   ```

2. **Instala las dependencias.**

   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Crea tu `.env`.** La primera vez que corres `python iniciar.py`, copia `backend/.env.example` a `backend/.env`, le pone una `CLAVE_SECRETA` aleatoria y se detiene.

4. **Revisa `backend/.env`.** Pon el usuario y la contraseña de tu PostgreSQL en `URL_BASE_DE_DATOS` y `URL_BASE_DE_PRUEBAS`, y elige la contraseña de la bibliotecaria.

## Cómo correrlo

```bash
python iniciar.py
```

Este comando crea la base si no existe, le aplica las migraciones, siembra libros de ejemplo y a la bibliotecaria si la base está vacía, y levanta la API:

- Salud de la API: http://127.0.0.1:8000/salud · el front está en http://127.0.0.1:8000/
- Documentación interactiva: http://127.0.0.1:8000/docs

Se apaga con **Ctrl+C**.

Para empezar con una base limpia, usa `python iniciar.py --desde-cero`. Borra la base de desarrollo y la vuelve a crear, y antes te pide que escribas `si` para confirmar.

### Rutas

| Método y ruta | Necesita token | Qué hace |
|---|---|---|
| `GET /salud` | no | Responde si la API está en línea |
| `GET /autores` | no | Lista los autores (`id`, `nombre`), por id |
| `GET /editoriales` | no | Lista las editoriales (`id`, `nombre`), por id |
| `POST /login` | no | Recibe `username` (el correo) y `password` como formulario y devuelve `access_token` |
| `GET /libros` | no | Lista libros por id, en tandas: `skip` (desde 0) y `limit` (de 1 a 100, 10 por omisión). Filtro opcional `autor_id` |
| `GET /libros/{id}` | no | Un libro, o 404 si no existe |
| `POST /libros` | sí | Crea un libro (201) |
| `PUT /libros/{id}` | sí | Reemplaza un libro |
| `DELETE /libros/{id}` | sí | Borra un libro (204), o 409 si tiene préstamos |

El contrato completo, con ejemplos y cada mensaje de error, está en [docs/contrato-api.md](docs/contrato-api.md).

El token se manda en el encabezado `Authorization: Bearer <token>`. En `/docs`, el botón **Authorize** lo pide con el correo y la contraseña de la bibliotecaria.

## Cómo probarlo

```bash
cd backend
python -m pytest
```

Las pruebas no necesitan que hayas corrido `iniciar.py` antes, ni tocan tu base de desarrollo. Usan la base de `URL_BASE_DE_PRUEBAS`: si no existe la crean, le aplican las migraciones, la vacían y la siembran antes de cada corrida. Puedes correrlas mientras la API está encendida.

## Variables del `.env`

El archivo vive en `backend/.env` y nunca se sube a git. `backend/.env.example` tiene valores de ejemplo.

| Variable | Para qué sirve | Ejemplo |
|---|---|---|
| `URL_BASE_DE_DATOS` | Base de desarrollo, la que usa la API | `postgresql+psycopg://postgres:tu-contraseña@localhost:5432/biblioteca` |
| `URL_BASE_DE_PRUEBAS` | Base que usa pytest. Tiene que ser distinta a la de desarrollo, porque las pruebas la vacían | `postgresql+psycopg://postgres:tu-contraseña@localhost:5432/biblioteca_pruebas` |
| `CLAVE_SECRETA` | Firma de los tokens JWT. Tiene que ser aleatoria; `iniciar.py` genera una | `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `MINUTOS_VIGENCIA` | Minutos que dura un token | `30` |
| `CORREO_BIBLIOTECARIA` | Correo de la bibliotecaria que se siembra; es el usuario del login | `ximena@inadaptados.mx` |
| `CONTRASENA_BIBLIOTECARIA` | Su contraseña. Se guarda hasheada con bcrypt | (la que elijas) |
