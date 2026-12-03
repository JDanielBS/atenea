"""Llamada al modelo seleccionado (Misión 01). Lee GEMINI_API_KEY del entorno."""
import os
import time

from atenea.config import GEMINI_MODEL, MAX_OUTPUT_TOKENS, TEMPERATURE

_client = None


def generar(sistema, usuario, max_new_tokens=MAX_OUTPUT_TOKENS, reintentos=4):
    """Devuelve (texto, segundos). Reintenta ante errores temporales de la API."""
    global _client
    from google import genai
    from google.genai import types

    if _client is None:
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    inicio = time.perf_counter()
    for intento in range(reintentos):
        try:
            resp = _client.models.generate_content(
                model=GEMINI_MODEL,
                contents=usuario,
                config=types.GenerateContentConfig(
                    system_instruction=sistema,
                    temperature=TEMPERATURE,
                    max_output_tokens=max(max_new_tokens, MAX_OUTPUT_TOKENS),
                ),
            )
            return (resp.text or "").strip(), round(time.perf_counter() - inicio, 2)
        except Exception:
            if intento == reintentos - 1:
                raise
            time.sleep(10 * (intento + 1))
