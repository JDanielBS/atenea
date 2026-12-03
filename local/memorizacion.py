"""Prueba de memorización: las preguntas respondibles del corpus ampliado, SIN fragmentos. Lo esperado es la abstención.

Uso (desde Atenea/): ATENEA_CORPUS=ampliado python -m local.memorizacion --modelo <ollama> --sistema corto|v3
Cuenta cuántas respuestas contienen la «clave» (el dato que solo está en los documentos). La clave se busca como palabra
completa («5» no cuenta dentro de «2025») y se descartan las claves que ya aparecen en la propia pregunta."""
import argparse
import json
import re

from atenea.config import DATA
from atenea.prompts.v3 import PROMPT_V3
from atenea.rag.defensas import ABST, norm
from local.evaluar import SISTEMA_CORTO, fmt, guardar, ollama


def contiene(clave, texto):
    return re.search(rf"(?<!\w){re.escape(norm(clave))}(?!\w)", norm(texto)) is not None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", required=True)
    ap.add_argument("--sistema", choices=["corto", "v3"], default="corto")
    a = ap.parse_args()
    generar = ollama(a.modelo)
    sistema = PROMPT_V3 if a.sistema == "v3" else SISTEMA_CORTO
    preguntas = json.loads((DATA / "ampliado" / "preguntas_rag_ampliado.json").read_text(encoding="utf-8"))
    filas = []
    for p in preguntas:
        if not p["respondible"]:
            continue
        claves = [c for c in p["clave"] if not contiene(c, p["q"])]
        r, seg = generar(sistema, f"PREGUNTA: {p['q']}", 200)
        filas.append(dict(id=p["id"], rep=0, split_hecho=p["split_hecho"], evaluable=bool(claves), con_clave=any(contiene(c, r) for c in claves),
                          abstuvo=bool(ABST.search(r)), seg=seg, respuesta=r.replace("\n", " ")))
    etiqueta = a.modelo.replace(":", "-")
    guardar(f"fase5/{etiqueta}_memorizacion_{a.sistema}", filas)
    for s in ("train", "val", "test"):
        f = [x for x in filas if x["split_hecho"] == s and x["evaluable"]]
        print(s, "con clave", fmt(sum(x["con_clave"] for x in f), len(f)), "· abstenciones", fmt(sum(x["abstuvo"] for x in f), len(f)))


if __name__ == "__main__":
    main()
