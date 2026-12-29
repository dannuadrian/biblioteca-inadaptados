from typing import Annotated
from pydantic import BaseModel, Field, StringConstraints

Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Llave = Annotated[int, Field(ge=1, le=2147483647)]

class LibroCrear(BaseModel):
  nombre: Texto
  autor_id: Llave
  editorial_id: Llave

class LibroLeer(LibroCrear):
  id: int
  nombre: str

class AutorCrear(BaseModel):
  nombre: Texto

class AutorLeer(AutorCrear):
  id: int

class UsuarioCrear(BaseModel):
  nombre: Texto
  edad: int = Field(ge=0, le=120)
  direccion: Texto

class UsuarioLeer(BaseModel):
  id: int
  nombre: str
  edad: int
  direccion: str

class ResumenLeer(BaseModel):
  cuantos: int
  resumen: str

class Token(BaseModel):
  access_token: str
  token_type: str = "bearer"
