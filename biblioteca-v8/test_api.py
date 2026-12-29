import pytest
from fastapi.testclient import TestClient
from api import app
from seguridad import calcular_huella, verificar_contrasena

cliente = TestClient(app)
LIBRO = {"nombre": "Libro de la suite", "autor_id": 1, "editorial_id": 1}

def test_la_contrasena_correcta_verifica():
  assert verificar_contrasena("clave", calcular_huella("clave"))

def test_otra_contrasena_no_verifica():
  assert not verificar_contrasena("otra", calcular_huella("clave"))

@pytest.fixture
def permiso():
  r = cliente.post("/login", data={
    "username": "ximena@inadaptados.mx", "password": "contrasena-de-ximena"})
  assert r.status_code == 200
  return {"Authorization": "Bearer " + r.json()["access_token"]}

def test_alta_con_token_da_201_y_nombre(permiso):
  r = cliente.post("/libros", json=LIBRO, headers=permiso)
  assert r.status_code == 201
  cliente.delete(f"/libros/{r.json()['id']}", headers=permiso)
  assert r.json()["nombre"] == LIBRO["nombre"]

def test_libro_inexistente_da_404_y_frase():
  r = cliente.get("/libros/999999")
  assert r.status_code == 404
  assert r.json()["detail"] == "No existe un libro con id 999999"

def test_alta_sin_token_da_401():
  assert cliente.post("/libros", json=LIBRO).status_code == 401

def test_la_tanda_de_dos_trae_dos_libros():
  r = cliente.get("/libros?skip=0&limit=2")
  assert r.status_code == 200
  assert len(r.json()) == 2
