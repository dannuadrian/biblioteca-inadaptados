from datetime import date, timedelta
from basedatos import Sesion
from modelos import Autor, Bibliotecario, Editorial, Libro, Prestamo, Usuario
from seguridad import calcular_huella

entrega = date.today() + timedelta(days=14)
with Sesion() as sesion:
  for fila in (
    Autor(nombre="Juan Rulfo"), Autor(nombre="Elena Garro"),
    Editorial(nombre="Fondo de Cultura Económica"), Editorial(nombre="Joaquín Mortiz"),
    Libro(nombre="Pedro Páramo", autor_id=1, editorial_id=1),
    Libro(nombre="El llano en llamas", autor_id=1, editorial_id=1),
    Libro(nombre="Los recuerdos del porvenir", autor_id=2, editorial_id=2),
    Usuario(nombre="Karla Pedroza", edad=22, direccion="Calle Nieto 305"),
    Usuario(nombre="Beto Rangel", edad=19, direccion="Av. Madero 120"),
    Prestamo(usuario_id=1, libro_id=1, fecha_entrega=entrega),
    Prestamo(usuario_id=1, libro_id=3, fecha_entrega=entrega),
    Prestamo(usuario_id=2, libro_id=1, fecha_entrega=entrega),
    Bibliotecario(nombre="Ximena Ruvalcaba", turno="matutino", correo="ximena@inadaptados.mx",
      huella_de_contrasena=calcular_huella("contrasena-de-ximena")),
    Bibliotecario(nombre="Emiliano Rangel", turno="vespertino", correo="emiliano@inadaptados.mx",
      huella_de_contrasena=calcular_huella("contrasena-de-emiliano")),
  ):
    sesion.add(fila)
    sesion.commit()

  hace_un_mes = date.today() - timedelta(days=30)
  sesion.add(Prestamo(usuario_id=2, libro_id=3, fecha_inicio=hace_un_mes,
    fecha_entrega=hace_un_mes + timedelta(days=14)))
  sesion.commit()
  print("Bibliotecarios con acceso:", sesion.query(Bibliotecario).count())
