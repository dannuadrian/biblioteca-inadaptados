from app.config import configuracion
from app.seguridad import hashear, verificar_contraseña

CORREO_DE_XIMENA = configuracion.correo_bibliotecaria


def un_libro_valido(cliente):
    primero = cliente.get("/libros", params={"limit": 1}).json()[0]
    return {
        "nombre": "Libro de prueba",
        "autor_id": primero["autor_id"],
        "editorial_id": primero["editorial_id"],
    }


def test_la_contraseña_correcta_verifica_y_la_incorrecta_no():
    hash_guardado = hashear("una-contraseña-de-prueba")

    assert verificar_contraseña("una-contraseña-de-prueba", hash_guardado)
    assert not verificar_contraseña("otra-contraseña", hash_guardado)


def test_login_con_correo_y_contraseña_correctos_responde_200_con_token(cliente):
    respuesta = cliente.post(
        "/login",
        data={"username": CORREO_DE_XIMENA, "password": configuracion.contrasena_bibliotecaria},
    )

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["access_token"]
    assert cuerpo["token_type"] == "bearer"


def test_login_con_contraseña_incorrecta_responde_401(cliente):
    respuesta = cliente.post(
        "/login",
        data={"username": CORREO_DE_XIMENA, "password": "contraseña-equivocada"},
    )

    assert respuesta.status_code == 401


def test_crear_libro_con_token_responde_201_y_devuelve_el_libro(cliente, encabezado_con_token):
    datos = un_libro_valido(cliente)

    respuesta = cliente.post("/libros", json=datos, headers=encabezado_con_token)

    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == datos["nombre"]


def test_crear_libro_sin_token_responde_401(cliente):
    respuesta = cliente.post("/libros", json=un_libro_valido(cliente))

    assert respuesta.status_code == 401


def test_pedir_el_libro_999999_que_no_existe_responde_404(cliente):
    respuesta = cliente.get("/libros/999999")

    assert respuesta.status_code == 404


def test_crear_libro_con_nombre_vacio_y_con_token_responde_422(cliente, encabezado_con_token):
    datos = un_libro_valido(cliente) | {"nombre": ""}

    respuesta = cliente.post("/libros", json=datos, headers=encabezado_con_token)

    assert respuesta.status_code == 422


def test_listar_libros_con_skip_0_y_limit_2_trae_exactamente_2_libros(cliente):
    respuesta = cliente.get("/libros", params={"skip": 0, "limit": 2})

    assert respuesta.status_code == 200
    assert len(respuesta.json()) == 2


def test_listar_libros_con_skip_50_trae_lista_vacia_con_200(cliente):
    respuesta = cliente.get("/libros", params={"skip": 50})

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_listar_autores_sin_token_responde_200_con_los_autores_sembrados_ordenados_por_id(cliente):
    respuesta = cliente.get("/autores")

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {"id": 1, "nombre": "Juan Rulfo"},
        {"id": 2, "nombre": "Elena Garro"},
    ]


def test_listar_editoriales_sin_token_responde_200_con_las_editoriales_sembradas_ordenadas_por_id(cliente):
    respuesta = cliente.get("/editoriales")

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {"id": 1, "nombre": "Fondo de Cultura Económica"},
        {"id": 2, "nombre": "Joaquín Mortiz"},
    ]


def test_la_ruta_de_salud_responde_200_y_la_raiz_sirve_el_front(cliente):
    assert cliente.get("/salud").status_code == 200
    raiz = cliente.get("/")
    assert raiz.status_code == 200
    assert raiz.headers["content-type"].startswith("text/html")
