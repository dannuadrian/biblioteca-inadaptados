# Biblioteca Inadaptados v9

API de una biblioteca con FastAPI y PostgreSQL. Lleva el catálogo, registra préstamos y resume con inteligencia artificial los que ya debían haber vuelto.

## Problema

Ximena atiende el mostrador de una biblioteca. Para saber quién no ha devuelto un libro revisa los préstamos uno por uno, con la fila esperando enfrente. Con esta API registra quién se lleva cada libro, el sistema le avisa si ya está prestado y, cuando lo pide, recibe en una oración qué libros están vencidos y quién los tiene.

## Stack

Python 3.13 o 3.14, FastAPI 0.168, SQLAlchemy 2.1, PostgreSQL 16, Alembic 1.20, pytest 9.1 y el SDK de Anthropic 2.25 (modelo `claude-haiku-4-5`).

Corre 100% local, con `uvicorn` y PostgreSQL en la misma computadora. Todavía no hay despliegue.

## Cómo correrlo

Necesitas Python, Git y PostgreSQL encendido. Los comandos son de Windows (PowerShell).

1. Clona e instala:

   ```
   git clone https://github.com/dannuadrian/biblioteca-inadaptados
   cd biblioteca-inadaptados/biblioteca-v9
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Crea en PostgreSQL una base vacía llamada `biblioteca_v9`.
3. Crea tu archivo de secretos con `copy .env.example .env` y escribe ahí tu API key, una clave larga para firmar los tokens y tu usuario y contraseña de PostgreSQL. `.gitignore` ya excluye `.env`: no lo subas ni pegues sus valores en el código. Para comprobarlo: `git check-ignore -v .env`.
4. Crea las tablas, siembra los datos y levanta la API:

   ```
   alembic upgrade head
   python main.py
   uvicorn api:app --reload
   ```

5. Abre http://127.0.0.1:8000/docs, presiona **Authorize** y entra con `ximena@inadaptados.mx` y `contrasena-de-ximena` (cuenta de ejemplo de la siembra).

Las pruebas se corren con `pytest`, sobre la base sembrada. No necesitan internet ni gastan créditos. Para volver a los datos iniciales: `alembic downgrade base`, `alembic upgrade head` y `python main.py` (borra lo que haya en esa base).

## Qué aprendí y qué haría diferente

**El aperitivo de IA.** Elegí resumir los vencidos porque es lo que el mostrador revisa a mano. La respuesta trae `cuantos`, contado por mi código y no por el modelo, para poder compararlo con la base. Sus límites: espera 10 segundos como máximo, el texto crece con cada vencido y los nombres de los lectores salen hacia el proveedor. Si el proveedor falla, contesta 503 o 504 y el resto de la API sigue funcionando.

**Mi extensión: préstamos y devoluciones.**

- Qué hace: `POST /prestamos` registra que alguien se lleva un libro y `POST /prestamos/{id}/devolucion`, que lo regresó. Antes solo se podía desde `main.py`.
- Qué decidí: un libro está prestado si tiene un préstamo sin fecha de devolución. Pedirlo otra vez contesta 409.
- Qué descarté: un campo `disponible` en el libro, porque serían dos datos que se pueden contradecir.
- Qué quedó fuera: multas, reservas, renovaciones, varios ejemplares del mismo libro y una lista de préstamos, así que para devolver hay que conocer el número del préstamo.

**Lo que aprendí.** Que una suite en verde no prueba que el dato sea correcto: con un solo vencido en la siembra, recortar la lista a tres no se notaba. Ahora una prueba crea cinco y compara contra la base.

**Qué haría diferente.** Las pruebas corren sobre la misma base con la que trabajo; les pondría una aparte.
