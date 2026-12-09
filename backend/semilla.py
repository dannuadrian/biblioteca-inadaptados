from app.basedatos import Sesion
from app.config import configuracion
from app.catalogo import Catalogo
from app.excepciones import LibroNoEncontradoError
from app.modelos import Autor, Bibliotecario, Editorial
from app.seguridad import hashear


def sembrar(sesion):
    """Siembra autores, editoriales, libros y a Ximena. Si ya hay libros, no hace nada."""
    catalogo = Catalogo(sesion)
    if catalogo.total_libros() > 0:
        print("Ya hay libros en el catálogo; no se vuelve a sembrar.")
        return False

    rulfo = Autor(nombre="Juan Rulfo")
    garro = Autor(nombre="Elena Garro")
    fce = Editorial(nombre="Fondo de Cultura Económica")
    mortiz = Editorial(nombre="Joaquín Mortiz")
    ximena = Bibliotecario(
        nombre="Ximena Ruvalcaba",
        turno="matutino",
        correo=configuracion.correo_bibliotecaria,
        contraseña_hash=hashear(configuracion.contrasena_bibliotecaria),
    )
    sesion.add_all([rulfo, garro, fce, mortiz, ximena])
    sesion.commit()

    catalogo.agregar_libro("Pedro Páramo", rulfo.id, fce.id)
    catalogo.agregar_libro("El llano en llamas", rulfo.id, fce.id)
    catalogo.agregar_libro("Los recuerdos del porvenir", garro.id, mortiz.id)
    print("Siembra terminada.")
    return True


def mostrar_resumen(sesion):
    catalogo = Catalogo(sesion)
    print("Libros en el catálogo:", catalogo.total_libros())
    for libro in catalogo.listar_libros():
        print("  -", libro["nombre"], "|", libro["autor"]["nombre"], "|", libro["editorial"]["nombre"])

    try:
        catalogo.buscar(9999)
    except LibroNoEncontradoError as error:
        print("Aviso:", error)


if __name__ == "__main__":
    with Sesion() as sesion:
        sembrar(sesion)
        mostrar_resumen(sesion)
