from pydantic import BaseModel, Field, field_validator

class LibroCrear(BaseModel):
  nombre: str = Field(min_length=1, max_length=200)
  autor_id: int = Field(ge=1, le=2147483647)
  editorial_id: int = Field(ge=1, le=2147483647)

  @field_validator("nombre")
  @classmethod
  def no_solo_espacios(cls, valor):
    if not valor.strip():
      raise ValueError("El nombre del libro no puede ser solo espacios")
    return valor

class LibroLeer(BaseModel):
  id: int
  nombre: str
  autor_id: int
  editorial_id: int

class Token(BaseModel):
  access_token: str
  token_type: str = "bearer"
