from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import JWTError, jwt

from app.basedatos import obtener_sesion
from app.config import configuracion
from app.modelos import Bibliotecario

CLAVE_SECRETA = configuracion.clave_secreta
ALGORITMO = "HS256"
MINUTOS_VIGENCIA = configuracion.minutos_vigencia

esquema_oauth2 = OAuth2PasswordBearer(tokenUrl="login")

def hashear(contraseña:str) -> str:
    return bcrypt.hashpw(contraseña.encode(), bcrypt.gensalt()).decode()

def verificar_contraseña(contraseña:str, hash_guardado:str)-> bool:
    return bcrypt.checkpw(contraseña.encode(), hash_guardado.encode())

def crear_token(correo:str) -> str:
    vence=datetime.now(timezone.utc) + timedelta(minutes=MINUTOS_VIGENCIA)
    return jwt.encode({"sub":correo,"exp":vence}, CLAVE_SECRETA, algorithm=ALGORITMO)

def bibliotecario_actual(
        token: str = Depends(esquema_oauth2),
        sesion: Session = Depends(obtener_sesion),
)-> Bibliotecario:
    try:
        contenido= jwt.decode(token,CLAVE_SECRETA,algorithms=[ALGORITMO])

    except JWTError:
        raise HTTPException(status_code=401,detail="Token inválido o vencido")

    bibliotecario = sesion.query(Bibliotecario).filter_by(correo=contenido["sub"]).first()

    if bibliotecario is None:
        raise HTTPException(status_code=401, detail="Token inválido o vencido")

    return bibliotecario