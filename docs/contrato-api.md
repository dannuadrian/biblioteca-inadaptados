# Contrato de la API · Biblioteca Inadaptados

Base: `http://127.0.0.1:8000` · Todo es JSON, salvo el login (formulario) · Los ejemplos son respuestas reales de la API con la semilla.

El front (`backend/app/web/`) se sirve en `/` desde el mismo origen, así que llama a estas rutas en forma relativa (`/libros`) y no necesita CORS.

| Método | Ruta | Token | Recibe | Éxito |
|---|---|---|---|---|
| POST | `/login` | no | formulario `application/x-www-form-urlencoded`: `username` (correo), `password` | 200 `Token` |
| GET | `/salud` | no | — | 200 `{"mensaje": "Biblioteca Inadaptados, en línea"}` |
| GET | `/autores` | no | — | 200 lista de `{id, nombre}`, por id |
| GET | `/editoriales` | no | — | 200 lista de `{id, nombre}`, por id |
| GET | `/libros` | no | query: `skip` ≥ 0 (0), `limit` 1–100 (10), `autor_id` opcional | 200 lista de `Libro`, por id; filtra por autor antes de recortar |
| GET | `/libros/{libro_id}` | no | `libro_id` entero | 200 `Libro` |
| POST | `/libros` | **sí** | JSON `LibroEntrada` | 201 `Libro` |
| PUT | `/libros/{libro_id}` | **sí** | JSON `LibroEntrada` (los tres campos) | 200 `Libro` |
| DELETE | `/libros/{libro_id}` | **sí** | — | 204 sin cuerpo |

**Token:** encabezado `Authorization: Bearer <access_token>`. Dura `MINUTOS_VIGENCIA` minutos (30 por omisión) y no se renueva: cuando vence, vuelve a hacer login.

## Formas

```json
Token         {"access_token": "eyJhbGciOiJIUzI1NiIs…", "token_type": "bearer"}
Libro         {"id": 1, "nombre": "Pedro Páramo", "autor_id": 1, "editorial_id": 1}
LibroEntrada  {"nombre": "Balún Canán", "autor_id": 2, "editorial_id": 2}
```

`LibroEntrada`: `nombre` de 1 a 200 caracteres y no solo espacios; `autor_id` y `editorial_id` enteros ≥ 1 que existan. Un `Libro` trae ids: usa `GET /autores` y `GET /editoriales` para mostrar los nombres.

```json
GET /autores      [{"id": 1, "nombre": "Juan Rulfo"}, {"id": 2, "nombre": "Elena Garro"}]
GET /editoriales  [{"id": 1, "nombre": "Fondo de Cultura Económica"}, {"id": 2, "nombre": "Joaquín Mortiz"}]
GET /libros?limit=2
  [{"id": 1, "nombre": "Pedro Páramo", "autor_id": 1, "editorial_id": 1},
   {"id": 2, "nombre": "El llano en llamas", "autor_id": 1, "editorial_id": 1}]
```

## Errores

Todos los errores traen `{"detail": …}`. En 400, 401, 404 y 409 `detail` es un texto; en 422 es una lista.

| Código | Cuándo | `detail` exacto |
|---|---|---|
| 400 | POST/PUT con `autor_id` que no existe | `"No existe un autor con ese id: 99"` |
| 400 | POST/PUT con `editorial_id` que no existe | `"No existe un editorial con ese id: 99"` |
| 401 | `/login` con correo o contraseña incorrectos | `"Correo o contraseña incorrectos"` |
| 401 | POST/PUT/DELETE sin encabezado `Authorization` (trae `WWW-Authenticate: Bearer`) | `"Not authenticated"` |
| 401 | POST/PUT/DELETE con token falso o vencido | `"Token inválido o vencido"` |
| 404 | GET/PUT/DELETE de un libro que no existe | `"No existe un libro con id 999999"` |
| 409 | DELETE de un libro con préstamos | `"El libro 1 tiene 1 préstamos"` |
| 422 | Cuerpo, query o ruta inválidos | lista de errores, ver abajo |

Un 422 trae un elemento por cada campo que falla. `loc` dice dónde está (`body`, `query` o `path`) y qué campo es, y `msg` dice qué pasó (en inglés, salvo el de espacios):

```json
{"detail": [{"type": "string_too_short", "loc": ["body", "nombre"], "msg": "String should have at least 1 character", "input": "", "ctx": {"min_length": 1}}]}
```

| Caso | `type` | `msg` |
|---|---|---|
| `nombre` vacío | `string_too_short` | `String should have at least 1 character` |
| `nombre` solo espacios | `value_error` | `Value error, El nombre no puede ser solo espacios` |
| `nombre` de más de 200 | `string_too_long` | `String should have at most 200 characters` |
| `autor_id`/`editorial_id` < 1, `limit` < 1, `skip` < 0 | `greater_than_equal` | `Input should be greater than or equal to 1` (o `0`) |
| `limit` > 100 | `less_than_equal` | `Input should be less than or equal to 100` |
| campo que falta (también `username`/`password` del login) | `missing` | `Field required` |
| texto donde va un entero (`/libros/abc`, `skip=abc`) | `int_parsing` | `Input should be a valid integer, unable to parse string as an integer` |

**Orden de las revisiones:** sin token, el 401 gana a un cuerpo inválido. En PUT, el 404 del libro gana al 400. El autor se revisa antes que la editorial.
