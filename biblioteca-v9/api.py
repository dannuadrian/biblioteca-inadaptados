from datetime import date, timedelta
from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException, Path, Query
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from basedatos import obtener_sesion
from catalogo import Catalogo
from cliente_ia import ErrorDelProveedorIA, resumir
from esquemas import (AutorCrear, AutorLeer, LibroCrear, LibroLeer, PrestamoCrear, PrestamoLeer,
  ResumenLeer, Token, UsuarioCrear, UsuarioLeer)
from excepciones import LibroNoEncontradoError
from modelos import Autor, Bibliotecario, Editorial, Libro, Prestamo, Usuario
from seguridad import bibliotecario_actual, crear_token, verificar_contrasena

app = FastAPI(title="Biblioteca Inadaptados", version="9")
candado = [Depends(bibliotecario_actual)]
DIAS_DE_PRESTAMO = 14
Id = Annotated[int, Path(le=2147483647)]
Skip = Annotated[int, Query(ge=0, le=2147483647)]
Limit = Annotated[int, Query(ge=1, le=100)]
Cat = Annotated[Catalogo, Depends()]
Ses = Annotated[Session, Depends(obtener_sesion)]

def buscar(sesion, modelo, fila_id, frase, codigo=404, **opciones):
  fila = sesion.get(modelo, fila_id, **opciones)
  if fila is None:
    raise HTTPException(codigo, f"No existe {frase} {fila_id}")
  return fila

def guardar(sesion, fila, datos=None, frase="Ese nombre ya existe"):
  for campo, valor in (datos.model_dump() if datos else {}).items():
    setattr(fila, campo, valor)
  sesion.add(fila)
  try:
    sesion.commit()
  except IntegrityError:
    raise HTTPException(409, frase)
  return fila

def borrar(sesion, fila, dependientes, frase):
  if dependientes:
    raise HTTPException(409, f"No se puede borrar «{fila.nombre}»: tiene {frase}")
  sesion.delete(fila)
  sesion.commit()

@app.post("/login", response_model=Token)
def login(sesion: Ses, form: OAuth2PasswordRequestForm = Depends()):
  quien = sesion.query(Bibliotecario).filter_by(correo=form.username).first()
  if quien is None or not verificar_contrasena(form.password, quien.huella_de_contrasena):
    raise HTTPException(401, "Correo o contraseña incorrectos")
  return Token(access_token=crear_token(quien.correo))

# ----- /libros -----
def buscar_libro(catalogo, libro_id):
  try:
    return catalogo.buscar(libro_id)
  except LibroNoEncontradoError as error:
    raise HTTPException(404, str(error))

def revisar_cuerpo(sesion, datos):
  buscar(sesion, Autor, datos.autor_id, "el autor", 400)
  buscar(sesion, Editorial, datos.editorial_id, "la editorial", 400)

@app.get("/libros", response_model=list[LibroLeer])
def listar_libros(catalogo: Cat, autor_id: int | None = Query(None, le=2147483647),
  skip: Skip = 0, limit: Limit = 10):
  return catalogo.listar_libros(autor_id, skip, limit)

@app.get("/libros/{libro_id}", response_model=LibroLeer)
def ver_libro(libro_id: Id, catalogo: Cat):
  return buscar_libro(catalogo, libro_id)

@app.post("/libros", response_model=LibroLeer, status_code=201, dependencies=candado)
def crear_libro(datos: LibroCrear, catalogo: Cat, sesion: Ses):
  revisar_cuerpo(sesion, datos)
  return catalogo.agregar_libro(**datos.model_dump())

@app.put("/libros/{libro_id}", response_model=LibroLeer, dependencies=candado)
def actualizar_libro(libro_id: Id, datos: LibroCrear, catalogo: Cat, sesion: Ses):
  libro = buscar_libro(catalogo, libro_id)
  revisar_cuerpo(sesion, datos)
  return catalogo.actualizar_libro(libro, **datos.model_dump())

@app.delete("/libros/{libro_id}", status_code=204, dependencies=candado)
def borrar_libro(libro_id: Id, catalogo: Cat, sesion: Ses):
  libro = buscar_libro(catalogo, libro_id)
  borrar(sesion, libro, libro.prestamos, "préstamos")

# ----- /autores -----
@app.get("/autores", response_model=list[AutorLeer])
def listar_autores(sesion: Ses, skip: Skip = 0, limit: Limit = 10):
  return sesion.query(Autor).order_by(Autor.id).offset(skip).limit(limit).all()

@app.get("/autores/{autor_id}", response_model=AutorLeer)
def ver_autor(autor_id: Id, sesion: Ses):
  return buscar(sesion, Autor, autor_id, "el autor")

@app.post("/autores", response_model=AutorLeer, status_code=201, dependencies=candado)
def crear_autor(datos: AutorCrear, sesion: Ses):
  return guardar(sesion, Autor(), datos)

@app.put("/autores/{autor_id}", response_model=AutorLeer, dependencies=candado)
def actualizar_autor(autor_id: Id, datos: AutorCrear, sesion: Ses):
  return guardar(sesion, buscar(sesion, Autor, autor_id, "el autor"), datos)

@app.delete("/autores/{autor_id}", status_code=204, dependencies=candado)
def borrar_autor(autor_id: Id, sesion: Ses):
  autor = buscar(sesion, Autor, autor_id, "el autor")
  borrar(sesion, autor, autor.libros, "libros")

# ----- /usuarios (leerlos también pide token: traen datos personales) -----
@app.get("/usuarios", response_model=list[UsuarioLeer], dependencies=candado)
def listar_usuarios(sesion: Ses, skip: Skip = 0, limit: Limit = 10):
  return sesion.query(Usuario).order_by(Usuario.id).offset(skip).limit(limit).all()

@app.get("/usuarios/{usuario_id}", response_model=UsuarioLeer, dependencies=candado)
def ver_usuario(usuario_id: Id, sesion: Ses):
  return buscar(sesion, Usuario, usuario_id, "el usuario")

@app.post("/usuarios", response_model=UsuarioLeer, status_code=201, dependencies=candado)
def crear_usuario(datos: UsuarioCrear, sesion: Ses):
  return guardar(sesion, Usuario(), datos)

@app.put("/usuarios/{usuario_id}", response_model=UsuarioLeer, dependencies=candado)
def actualizar_usuario(usuario_id: Id, datos: UsuarioCrear, sesion: Ses):
  return guardar(sesion, buscar(sesion, Usuario, usuario_id, "el usuario"), datos)

@app.delete("/usuarios/{usuario_id}", status_code=204, dependencies=candado)
def borrar_usuario(usuario_id: Id, sesion: Ses):
  usuario = buscar(sesion, Usuario, usuario_id, "el usuario")
  borrar(sesion, usuario, usuario.prestamos, "préstamos")

# ----- aperitivo de IA -----
@app.post("/prestamos/resumen", response_model=ResumenLeer, dependencies=candado)
def resumen_de_vencidos(sesion: Ses):
  vencidos = (sesion.query(Prestamo)
    .filter(Prestamo.fecha_devolucion.is_(None), Prestamo.fecha_entrega < date.today())
    .order_by(Prestamo.id).all())
  if not vencidos:
    raise HTTPException(404, "No hay préstamos vencidos que resumir")
  texto = "\n".join(f"- {prestamo.mostrar()}" for prestamo in vencidos)
  try:
    return ResumenLeer(cuantos=len(vencidos), resumen=resumir(texto))
  except ErrorDelProveedorIA as error:
    raise HTTPException(error.codigo, str(error))

# ----- mi extensión: préstamos y devoluciones -----
@app.post("/prestamos", response_model=PrestamoLeer, status_code=201, dependencies=candado)
def registrar_prestamo(datos: PrestamoCrear, sesion: Ses):
  buscar(sesion, Usuario, datos.usuario_id, "el usuario", 400)
  # Aparta la fila del libro: dos peticiones a la vez no pueden prestarlo dos veces
  libro = buscar(sesion, Libro, datos.libro_id, "el libro", 400, with_for_update=True)
  if any(prestamo.fecha_devolucion is None for prestamo in libro.prestamos):
    raise HTTPException(409, f"«{libro.nombre}» ya está prestado")
  entrega = date.today() + timedelta(days=DIAS_DE_PRESTAMO)
  return guardar(sesion, Prestamo(fecha_entrega=entrega), datos)

@app.post("/prestamos/{prestamo_id}/devolucion", response_model=PrestamoLeer, dependencies=candado)
def registrar_devolucion(prestamo_id: Id, sesion: Ses):
  prestamo = buscar(sesion, Prestamo, prestamo_id, "el préstamo", with_for_update=True)
  if prestamo.fecha_devolucion is not None:
    raise HTTPException(409, f"Ese préstamo ya se devolvió el {prestamo.fecha_devolucion}")
  prestamo.fecha_devolucion = date.today()
  return guardar(sesion, prestamo)
