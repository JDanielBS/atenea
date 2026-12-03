"""Prueba de humo de un modelo recién registrado en Ollama: falla si responde vacío, con marcas de plantilla o sin la respuesta obvia.
Uso: python -m local.humo <modelo>"""
import sys

from local.evaluar import ollama

texto, seg = ollama(sys.argv[1])("Responde en una frase.", "¿Cuál es la capital de Colombia?", 80)
print(repr(texto), seg)
if "bogot" not in texto.lower() or "<|" in texto or "<start_of_turn>" in texto or "<think>" in texto:
    sys.exit("prueba de humo fallida: revisar la plantilla de chat")
