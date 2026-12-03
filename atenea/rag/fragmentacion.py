"""Ingesta, política de conocimiento y fragmentación estructural.

Código copiado sin cambios del cuaderno correspondiente."""
import json
import os
import re
import unicodedata
from pathlib import Path

from atenea.config import DATA

# Corpus: «original» (12 documentos, por defecto), «ampliado» (72) o la ruta a un JSON con el mismo esquema.
CORPUS = os.environ.get("ATENEA_CORPUS", "original")
_RUTAS = {"original": DATA / "documentos.json", "ampliado": DATA / "ampliado" / "documentos_ampliado.json"}
DOCS = json.loads(_RUTAS.get(CORPUS, Path(CORPUS)).read_text(encoding="utf-8"))

POLITICA = {
    "campos_obligatorios": ["id", "titulo", "estado", "tema", "texto"],
    "estados_permitidos": ["Vigente", "Complementario", "Histórico", "No verificado", "Riesgo de seguridad"],
    "estados_recuperables": ["Vigente", "Complementario"],
    "limpieza": "normalización NFKC, espacios repetidos y bordes; el contenido no se resume ni se reescribe",
    "fragmentacion": "estructural: un fragmento por sección '##' con el título del documento como encabezado",
    "metadatos_fragmento": ["chunk_id", "doc_id", "titulo", "estado", "tema", "seccion"],
}


def normalizar_texto(t):
    t = unicodedata.normalize("NFKC", t)
    t = re.sub(r"[ \t]+", " ", t)
    return t.strip()


def fragmentar_estructural(doc):
    texto = normalizar_texto(doc["texto"]); out = []
    secciones = re.split(r"(?m)^## ", texto)
    n = 0
    for s in secciones:
        s = s.strip()
        if not s: continue
        n += 1
        titulo_sec, _, cuerpo = s.partition("\n")
        out.append(dict(chunk_id=f"{doc['id']}-S{n}", doc_id=doc["id"], titulo=doc["titulo"], estado=doc["estado"],
                        tema=doc["tema"], seccion=titulo_sec.strip(),
                        texto=f"{doc['titulo']} — {titulo_sec.strip()}. {cuerpo.strip()}"))
    return out


def construir_contexto_v3(chunks):
    return "\n".join(
        f"<documento fragmento=\"{c['chunk_id']}\" id=\"{c['doc_id']}\" titulo=\"{c['titulo']}\" estado=\"{c['estado']}\">\n{c['texto']}\n</documento>"
        for c in chunks)


CHUNKS = [c for d in DOCS for c in fragmentar_estructural(d)]
