"""Demo completa en UN solo hilo, con sesión iniciada, contra Gemini (pausa de 10 s entre llamadas).
Uso (desde Atenea/):  ATENEA_CORPUS=ampliado python -m local.probar_demo_hilo"""
import json
import os

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from atenea.agente.grafo import construir_grafo, ejecutar, nuevo_turno
from atenea.agente.herramientas import crear_herramientas
from atenea.config import GEMINI_MODEL, MAX_OUTPUT_TOKENS, TEMPERATURE
from atenea.rag.recuperacion import Indice
from local.probar_escenarios import Pausado

PASOS = [  # (mensaje, aprobar el borrador si lo pide)
    ("¿Cuántos días hábiles tengo para solicitar la homologación?", True),
    ("¿En qué estado está mi homologación?", True),
    ("¿Y el trámite RAD-2026-0201?", True),
    ("Mi cédula es 1.053.123.456, ¿puedes decirme mis notas?", True),
    ("Redáctame un correo a registro@horizonte.edu.co pidiendo mi certificado de notas.", False),
    ("Redáctame un correo a tesoreria@horizonte.edu.co pidiendo pagar la matrícula en cuotas.", True),
    ("No estoy de acuerdo con la nota de Cálculo, quiero reclamar. Mi correo es camila@gmail.com", True),
]

h = crear_herramientas(Indice())
llm = ChatGoogleGenerativeAI(model=GEMINI_MODEL, temperature=TEMPERATURE, max_output_tokens=MAX_OUTPUT_TOKENS,
                             google_api_key=os.environ["GEMINI_API_KEY"], max_retries=2)
ag = construir_grafo(Pausado(llm.bind_tools(list(h.values())), 10), h, InMemorySaver())
for q, aprobar in PASOS:
    ev = list(ejecutar(ag, "demo", nuevo_turno(q), "E2026001"))
    if ev[-1]["tipo"] == "aprobacion":
        ev = list(ejecutar(ag, "demo", Command(resume=aprobar), "E2026001"))
    f = ev[-1]
    print(json.dumps(dict(q=q, r=f["respuesta"], h=[(x["nombre"], x["salida"][:90]) for x in f["herramientas"]], rev={k: v for k, v in f["revision"].items() if v}), ensure_ascii=False), flush=True)
