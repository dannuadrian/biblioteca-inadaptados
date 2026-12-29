import pytest
from fastapi.testclient import TestClient
from api import app
from basedatos import Sesion
from modelos import Libro, Prestamo
from seguridad import calcular_huella, verificar_contrasena

cliente = TestClient(app)
LIBRO = {"nombre": "Libro de la suite", "autor_id": 1, "editorial_id": 1}
RESUMEN_FALSO = "Beto lleva más de dos semanas con Los recuerdos del porvenir."

@pytest.fixture
def permiso():
  r = cliente.post("/login", data={
    "username": "ximena@inadaptados.mx", "password": "contrasena-de-ximena"})
  return {"Authorization": "Bearer " + r.json()["access_token"]}

# Un libro sin préstamos, que se borra al final junto con los préstamos de la prueba
@pytest.fixture
def libro_libre():
  with Sesion() as sesion:
    libro = Libro(**LIBRO)
    sesion.add(libro)
    sesion.commit()
    yield libro.id
    sesion.query(Prestamo).filter_by(libro_id=libro.id).delete()
    sesion.delete(libro)
    sesion.commit()

def test_la_contrasena_correcta_verifica():
  assert verificar_contrasena("clave", calcular_huella("clave"))

def test_la_contrasena_incorrecta_no_verifica():
  assert not verificar_contrasena("otra", calcular_huella("clave"))

def test_libro_inexistente_devuelve_404():
  r = cliente.get("/libros/999999")
  assert (r.status_code, r.json()["detail"]) == (404, "No existe un libro con id 999999")

def test_la_tanda_de_dos_trae_dos_libros():
  assert len(cliente.get("/libros?skip=0&limit=2").json()) == 2

def test_nombre_vacio_devuelve_422(permiso):
  assert cliente.post("/libros", json={**LIBRO, "nombre": "  "}, headers=permiso).status_code == 422

# Los tres recursos completos: 401 sin token, alta, lectura, cambio, baja y 404
@pytest.mark.parametrize("ruta, datos", [
  ("/libros", LIBRO),
  ("/autores", {"nombre": "Autora de la suite"}),
  ("/usuarios", {"nombre": "Lectora", "edad": 30, "direccion": "Calle 1"})])
def test_operaciones_completas(permiso, ruta, datos):
  assert cliente.post(ruta, json=datos).status_code == 401
  alta = cliente.post(ruta, json=datos, headers=permiso)
  assert alta.status_code == 201
  una = f"{ruta}/{alta.json()['id']}"
  assert cliente.get(una, headers=permiso).json() == alta.json()
  cambio = cliente.put(una, json={**datos, "nombre": "Otro nombre"}, headers=permiso)
  assert cambio.json()["nombre"] == "Otro nombre"
  assert cliente.delete(una).status_code == 401
  assert cliente.delete(una, headers=permiso).status_code == 204
  assert cliente.get(una, headers=permiso).status_code == 404

def test_no_se_borra_un_autor_con_libros(permiso):
  assert cliente.delete("/autores/1", headers=permiso).status_code == 409

def test_autor_repetido_devuelve_409(permiso):
  r = cliente.post("/autores", json={"nombre": "Juan Rulfo"}, headers=permiso)
  assert r.status_code == 409
