from datetime import date, timedelta
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from api import app
from basedatos import Sesion
from cliente_ia import ErrorDelProveedorIA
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

# ----- aperitivo de IA, con la llamada sustituida -----
def test_el_resumen_cuenta_todos_los_vencidos(permiso, libro_libre):
  with Sesion() as sesion:
    for _ in range(5):
      sesion.add(Prestamo(usuario_id=1, libro_id=libro_libre,
        fecha_entrega=date.today() - timedelta(days=1)))
    sesion.commit()
    vencidos = sesion.query(Prestamo).filter(
      Prestamo.fecha_devolucion.is_(None), Prestamo.fecha_entrega < date.today()).count()
  with patch("api.resumir", return_value=RESUMEN_FALSO) as llamada_falsa:
    r = cliente.post("/prestamos/resumen", headers=permiso)
  assert (r.status_code, r.json()) == (200, {"cuantos": vencidos, "resumen": RESUMEN_FALSO})
  llamada_falsa.assert_called_once()
  assert len(llamada_falsa.call_args.args[0].splitlines()) == vencidos

def test_el_resumen_sin_token_devuelve_401():
  with patch("api.resumir", return_value=RESUMEN_FALSO) as llamada_falsa:
    assert cliente.post("/prestamos/resumen").status_code == 401
  llamada_falsa.assert_not_called()

def test_si_el_proveedor_no_contesta_devuelve_504(permiso):
  falla = ErrorDelProveedorIA("El proveedor de IA tardó más de 10.0 s en contestar.", 504)
  with patch("api.resumir", side_effect=falla):
    r = cliente.post("/prestamos/resumen", headers=permiso)
  assert r.status_code == 504
  assert r.json()["detail"].startswith("El proveedor de IA tardó")

# ----- mi extensión -----
def test_un_libro_prestado_no_se_presta_hasta_que_vuelve(permiso, libro_libre):
  datos = {"usuario_id": 1, "libro_id": libro_libre}
  assert cliente.post("/prestamos", json=datos).status_code == 401
  prestamo = cliente.post("/prestamos", json=datos, headers=permiso)
  assert prestamo.status_code == 201
  repetido = cliente.post("/prestamos", json=datos, headers=permiso)
  assert repetido.status_code == 409
  assert repetido.json()["detail"] == "«Libro de la suite» ya está prestado"
  devolucion = f"/prestamos/{prestamo.json()['id']}/devolucion"
  assert cliente.post(devolucion, headers=permiso).status_code == 200
  assert cliente.post(devolucion, headers=permiso).status_code == 409
  assert cliente.post("/prestamos", json=datos, headers=permiso).status_code == 201
