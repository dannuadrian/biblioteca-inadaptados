import os
from datetime import datetime, timedelta, timezone
import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
import configuracion  # importarlo carga el .env en os.environ
from basedatos import obtener_sesion
from modelos import Bibliotecario

CLAVE_SECRETA = os.environ.get("CLAVE_SECRETA")
if not CLAVE_SECRETA:
  raise RuntimeError("Falta CLAVE_SECRETA. Créala en tu archivo .env.")
ALGORITMO = "HS256"
MINUTOS_VIGENCIA = 30

def calcular_huella(contrasena):
  return bcrypt.hashpw(contrasena.encode()[:72], bcrypt.gensalt()).decode()

def verificar_contrasena(contrasena, huella):
  return bcrypt.checkpw(contrasena.encode()[:72], huella.encode())

def crear_token(correo):
  vence = datetime.now(timezone.utc) + timedelta(minutes=MINUTOS_VIGENCIA)
  return jwt.encode({"sub": correo, "exp": vence}, CLAVE_SECRETA, algorithm=ALGORITMO)

# Devuelve al dueño del token. 401 si falta, está alterado, venció o la cuenta ya no existe
def bibliotecario_actual(
  token=Depends(OAuth2PasswordBearer(tokenUrl="login")), sesion=Depends(obtener_sesion)
):
  try:
    correo = jwt.decode(token, CLAVE_SECRETA, ALGORITMO).get("sub")
  except JWTError:
    correo = None
  quien = sesion.query(Bibliotecario).filter_by(correo=correo).first()
  if quien is None:
    raise HTTPException(401, "El token no es válido o ya venció")
  return quien
