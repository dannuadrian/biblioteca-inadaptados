from datetime import date
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column as col, relationship
from basedatos import Base

class Autor(Base):
  __tablename__ = "autores"
  id: Mapped[int] = col(primary_key=True)
  nombre: Mapped[str] = col(String(100), unique=True)
  libros: Mapped[list["Libro"]] = relationship(back_populates="autor")

class Editorial(Base):
  __tablename__ = "editoriales"
  id: Mapped[int] = col(primary_key=True)
  nombre: Mapped[str] = col(String(100), unique=True)
  libros: Mapped[list["Libro"]] = relationship(back_populates="editorial")

class Libro(Base):
  __tablename__ = "libros"
  id: Mapped[int] = col(primary_key=True)
  nombre: Mapped[str] = col(String(200))
  autor_id: Mapped[int] = col(ForeignKey("autores.id"))
  editorial_id: Mapped[int] = col(ForeignKey("editoriales.id"))
  autor: Mapped[Autor] = relationship(back_populates="libros")
  editorial: Mapped[Editorial] = relationship(back_populates="libros")
  prestamos: Mapped[list["Prestamo"]] = relationship(back_populates="libro")

class Usuario(Base):
  __tablename__ = "usuarios"
  id: Mapped[int] = col(primary_key=True)
  nombre: Mapped[str] = col(String(100))
  edad: Mapped[int]
  direccion: Mapped[str] = col(String(200))
  prestamos: Mapped[list["Prestamo"]] = relationship(back_populates="usuario")

class Prestamo(Base):
  __tablename__ = "prestamos"
  id: Mapped[int] = col(primary_key=True)
  usuario_id: Mapped[int] = col(ForeignKey("usuarios.id"))
  libro_id: Mapped[int] = col(ForeignKey("libros.id"))
  fecha_inicio: Mapped[date] = col(default=date.today)
  fecha_entrega: Mapped[date]
  fecha_devolucion: Mapped[date | None]
  usuario: Mapped[Usuario] = relationship(back_populates="prestamos")
  libro: Mapped[Libro] = relationship(back_populates="prestamos")

  def mostrar(self):
    return (
      f"{self.libro.nombre} - lo tiene {self.usuario.nombre}, "
      f"debía volver el {self.fecha_entrega}"
    )

class Bibliotecario(Base):
  __tablename__ = "bibliotecarios"
  id: Mapped[int] = col(primary_key=True)
  nombre: Mapped[str] = col(String(100))
  turno: Mapped[str] = col(String(20))
  correo: Mapped[str] = col(String(120), unique=True)
  huella_de_contrasena: Mapped[str] = col(String(80))
