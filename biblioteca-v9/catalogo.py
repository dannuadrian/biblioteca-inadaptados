from fastapi import Depends
from basedatos import obtener_sesion
from excepciones import LibroNoEncontradoError
from modelos import Libro

class Catalogo:
  def __init__(self, sesion=Depends(obtener_sesion)):
    self.sesion = sesion

  def listar_libros(self, autor_id=None, skip=0, limit=None):
    consulta = self.sesion.query(Libro)
    if autor_id is not None:
      consulta = consulta.filter_by(autor_id=autor_id)
    return consulta.order_by(Libro.id).offset(skip).limit(limit).all()

  def buscar(self, libro_id):
    libro = self.sesion.get(Libro, libro_id)
    if libro is None:
      raise LibroNoEncontradoError(f"No existe un libro con id {libro_id}")
    return libro

  def agregar_libro(self, **campos):
    libro = Libro(**campos)
    self.sesion.add(libro)
    self.sesion.commit()
    return libro

  def actualizar_libro(self, libro, **campos):
    for campo, valor in campos.items():
      setattr(libro, campo, valor)
    self.sesion.commit()
    return libro

  def borrar_libro(self, libro):
    self.sesion.delete(libro)
    self.sesion.commit()
