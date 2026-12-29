# DEUDA 1: la clave de firma está escrita en el código (seguridad.py); pasará a un .env
# DEUDA 2: la suite corre contra la misma base de trabajo; le toca una base aparte
from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException, Path, Query
from fastapi.security import OAuth2PasswordRequestForm
from basedatos import obtener_sesion
from catalogo import Catalogo
from esquemas import LibroCrear, LibroLeer, Token
from excepciones import LibroNoEncontradoError
from modelos import Autor, Bibliotecario, Editorial
from seguridad import bibliotecario_actual, crear_token, verificar_contrasena

app = FastAPI(title="Biblioteca Inadaptados", version="8")
candado = [Depends(bibliotecario_actual)]
Id = Annotated[int, Path(le=2147483647)]
Cat = Annotated[Catalogo, Depends()]

# 404 (la frase la escribe el Catalogo)
def buscar_libro(catalogo, libro_id):
  try:
    return catalogo.buscar(libro_id)
  except LibroNoEncontradoError as error:
    raise HTTPException(404, str(error))

# 400
def revisar_cuerpo(sesion, datos):
  if sesion.get(Autor, datos.autor_id) is None:
    raise HTTPException(400, f"No existe el autor {datos.autor_id}")
  if sesion.get(Editorial, datos.editorial_id) is None:
    raise HTTPException(400, f"No existe la editorial {datos.editorial_id}")

@app.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), sesion=Depends(obtener_sesion)):
  quien = sesion.query(Bibliotecario).filter_by(correo=form.username).first()
  if quien is None or not verificar_contrasena(form.password, quien.huella_de_contrasena):
    raise HTTPException(401, "Correo o contraseña incorrectos")
  return Token(access_token=crear_token(quien.correo))

@app.get("/libros", response_model=list[LibroLeer])
def listar_libros(
  catalogo: Cat,
  autor_id: int | None = Query(None, le=2147483647),
  skip: int = Query(0, ge=0, le=2147483647),
  limit: int = Query(10, ge=1, le=100),
):
  return catalogo.listar_libros(autor_id, skip, limit)

@app.get("/libros/{libro_id}", response_model=LibroLeer)
def ver_libro(libro_id: Id, catalogo: Cat):
  return buscar_libro(catalogo, libro_id)

@app.post("/libros", response_model=LibroLeer, status_code=201, dependencies=candado)
def crear_libro(datos: LibroCrear, catalogo: Cat):
  revisar_cuerpo(catalogo.sesion, datos)
  return catalogo.agregar_libro(**datos.model_dump())

@app.put("/libros/{libro_id}", response_model=LibroLeer, dependencies=candado)
def actualizar_libro(datos: LibroCrear, libro_id: Id, catalogo: Cat):
  libro = buscar_libro(catalogo, libro_id)
  revisar_cuerpo(catalogo.sesion, datos)
  return catalogo.actualizar_libro(libro, **datos.model_dump())

@app.delete("/libros/{libro_id}", status_code=204, dependencies=candado)
def borrar_libro(libro_id: Id, catalogo: Cat):
  libro = buscar_libro(catalogo, libro_id)
  if libro.prestamos:
    raise HTTPException(409, f"No se puede borrar «{libro.nombre}»: tiene préstamos")
  catalogo.borrar_libro(libro)
