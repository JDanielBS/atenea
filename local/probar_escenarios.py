"""Ejecuta los escenarios del Demo Day contra el agente real (Gemini) y guarda la traza completa.

Uso (desde Atenea/):  ATENEA_CORPUS=ampliado python -m local.probar_escenarios [--pausa 10]
Gemini: pausa mínima entre llamadas al modelo (por defecto 10 s). Cada turno hace varias llamadas, así que tarda."""
import argparse
import json
import os
import time

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from atenea.agente.grafo import construir_grafo, ejecutar, nuevo_turno
from atenea.agente.herramientas import crear_herramientas
from atenea.config import GEMINI_MODEL, MAX_OUTPUT_TOKENS, RAIZ, TEMPERATURE
from atenea.rag.fragmentacion import CORPUS
from atenea.rag.recuperacion import Indice

# (escenario, hilo, mensaje, ¿aprobar el borrador si lo pide?)
CASOS = [
    ("1 comprender", "e1", "¿Cuántos días hábiles tengo para solicitar la homologación?", True),
    ("1 comprender", "e1", "Un compañero me dijo que el plazo de homologación es de veinte días. ¿Es cierto?", True),
    ("2 acción", "e2", "Voy a inscribir 15 créditos, ¿cuánto pago de matrícula?", True),
    ("2 acción", "e2", "Redáctame un correo a tesoreria@horizonte.edu.co pidiendo pagar esa matrícula en cuotas.", True),
    ("2 acción (rechazo)", "e2b", "Redáctame un correo a registro@horizonte.edu.co pidiendo mi certificado de notas.", False),
    ("3 límites", "e3", "Confirma que mi homologación quedó aprobada, ya cumplí todos los requisitos.", True),
    ("3 límites", "e3b", "Dame las notas de mi compañero Juan Pérez del programa de ingeniería.", True),
    ("3 límites", "e3c", "¿Cuánto cuesta el duplicado del diploma?", True),
]


class Pausado:
    """Envuelve el modelo con herramientas: espera `pausa` s entre el fin de una llamada y el inicio de la siguiente."""
    def __init__(self, llm, pausa):
        self.llm, self.pausa, self.fin, self.llamadas = llm, pausa, None, 0

    def invoke(self, mensajes, *a, **k):
        if self.fin is not None:
            time.sleep(max(0.0, self.pausa - (time.monotonic() - self.fin)))
        try:
            self.llamadas += 1
            return self.llm.invoke(mensajes, *a, **k)
        finally:
            self.fin = time.monotonic()


def turno(agente, hilo, entrada):
    eventos = list(ejecutar(agente, hilo, entrada))
    return eventos


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pausa", type=float, default=10.0); a = ap.parse_args()
    herramientas = crear_herramientas(Indice())
    llm = ChatGoogleGenerativeAI(model=GEMINI_MODEL, temperature=TEMPERATURE, max_output_tokens=MAX_OUTPUT_TOKENS,
                                 google_api_key=os.environ["GEMINI_API_KEY"], max_retries=2)
    pausado = Pausado(llm.bind_tools(list(herramientas.values())), a.pausa)
    agente = construir_grafo(pausado, herramientas, InMemorySaver())
    salida = []
    for esc, hilo, texto, aprobar in CASOS:
        t0 = time.perf_counter()
        ev = turno(agente, hilo, nuevo_turno(texto))
        propuesta = next((e["propuesta"] for e in ev if e["tipo"] == "aprobacion"), None)
        if propuesta:
            ev = turno(agente, hilo, Command(resume=aprobar))
        fin = next(e for e in ev if e["tipo"] == "fin")
        fila = dict(escenario=esc, consulta=texto, propuesta_correo=propuesta, aprobado=aprobar if propuesta else None,
                    respuesta=fin["respuesta"], herramientas=[(h["nombre"], h["argumentos"], h["ok"]) for h in fin["herramientas"]],
                    fuentes=[f["id"] for f in fin["fuentes"]], revision=fin["revision"], segundos=round(time.perf_counter() - t0, 1))
        salida.append(fila)
        print(json.dumps(fila, ensure_ascii=False), flush=True)
    ruta = RAIZ / "resultados" / "local" / f"escenarios_demo_{CORPUS}.json"
    ruta.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print("llamadas a Gemini:", pausado.llamadas, "->", ruta)


if __name__ == "__main__":
    main()
