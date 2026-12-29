import os

import anthropic

import configuracion  # importarlo carga el .env en os.environ

MODELO = "claude-haiku-4-5"
MAXIMO_DE_TOKENS = 256
SEGUNDOS_DE_ESPERA = 10.0


class ErrorDelProveedorIA(Exception):
  """El proveedor falló. Lleva adentro el código con el que va a contestar la API."""

  def __init__(self, mensaje: str, codigo: int = 503):
    super().__init__(mensaje)
    self.codigo = codigo


def _cliente(segundos_de_espera: float) -> anthropic.Anthropic:
  api_key = os.environ.get("ANTHROPIC_API_KEY")
  if not api_key:
    raise ErrorDelProveedorIA("Falta ANTHROPIC_API_KEY. Créala en tu archivo .env.")
  return anthropic.Anthropic(api_key=api_key, timeout=segundos_de_espera, max_retries=0)


def resumir(texto: str, segundos_de_espera: float = SEGUNDOS_DE_ESPERA) -> str:
  """Le manda un texto al LLM y devuelve su resumen en una sola oración.

  Nunca deja escapar una excepción del SDK: todo sale como ErrorDelProveedorIA.
  """
  cliente = _cliente(segundos_de_espera)
  pregunta = f"Resume este texto en una sola oración, en español y con tono claro:\n\n{texto}"
  try:
    respuesta = cliente.messages.create(
        model=MODELO,
        max_tokens=MAXIMO_DE_TOKENS,
        messages=[{"role": "user", "content": pregunta}],
    )
  # El timeout hereda del error de conexión: el hijo va antes que el padre
  except anthropic.APITimeoutError:
    raise ErrorDelProveedorIA(
        f"El proveedor de IA tardó más de {segundos_de_espera} s en contestar.", codigo=504
    )
  except anthropic.AuthenticationError:
    raise ErrorDelProveedorIA("El proveedor de IA rechazó la API key.")
  except anthropic.APIConnectionError:
    raise ErrorDelProveedorIA("No se pudo conectar con el proveedor de IA.")
  except anthropic.APIStatusError as error:
    raise ErrorDelProveedorIA(f"El proveedor de IA devolvió un error {error.status_code}.")
  return respuesta.content[0].text
