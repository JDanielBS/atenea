"""Uso: python -m atenea "tu pregunta" """
import sys

from atenea.llm.gemini import generar
from atenea.rag.pipeline import responder_v3
from atenea.rag.recuperacion import Indice

if len(sys.argv) < 2:
    sys.exit(__doc__)
sys.stdout.reconfigure(encoding="utf-8")
r = responder_v3(" ".join(sys.argv[1:]), Indice(), generar)
print(r["respuesta"])
print("Fragmentos en el contexto:", r["contexto"])
