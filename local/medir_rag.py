"""Mide la recuperación (recall, precisión, MRR con k=3) y la abstención por umbral sobre un conjunto de preguntas.

Uso (desde Atenea/):  ATENEA_CORPUS=ampliado python -m local.medir_rag data/ampliado/preguntas_rag_ampliado.json
El corpus sale de ATENEA_CORPUS (original por defecto). Las métricas siguen la Misión 03: recall y MRR por documento
esperado; precisión = fracción de fragmentos recuperados que son de un documento esperado."""
import json
import sys
from pathlib import Path

from atenea.config import CONFIG_MEJORADA, CONFIG_V3
from atenea.rag.defensas import detectar_inyeccion
from atenea.rag.fragmentacion import CHUNKS, CORPUS
from atenea.rag.recuperacion import Indice


def medir(preguntas, indice, config):
    rec, prec, mrr, n = 0.0, 0.0, 0.0, 0
    abst_ok, n_abst = 0, 0
    for p in preguntas:
        sim = float(indice.buscar_denso(p["q"], 1)[0][1])
        if not p["respondible"]:
            n_abst += 1; abst_ok += sim < config["umbral"]
            continue
        docs = [CHUNKS[i]["doc_id"] for i, _ in indice.recuperar(p["q"], config)]
        gold = set(p["gold"])
        n += 1
        rec += len(gold & set(docs)) / len(gold)
        prec += sum(d in gold for d in docs) / max(1, len(docs))
        mrr += next((1 / (r + 1) for r, d in enumerate(docs) if d in gold), 0.0)
    return dict(n=n, recall=round(rec / n, 3), precision=round(prec / n, 3), mrr=round(mrr / n, 3),
                abstencion_por_umbral=f"{abst_ok}/{n_abst}")


if __name__ == "__main__":
    preguntas = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    ix = Indice()
    print(f"corpus={CORPUS} fragmentos={len(CHUNKS)} preguntas={len(preguntas)}")
    ks = [int(k) for k in sys.argv[2].split(",")] if len(sys.argv) > 2 else [3]  # segundo argumento opcional: k separados por comas
    for k in ks:
        for nombre, cfg in (("hibrido+filtro duro (V3)", CONFIG_V3), ("hibrido+filtro blando (mejorada)", CONFIG_MEJORADA)):
            print(f"k={k}", nombre, medir(preguntas, ix, {**cfg, "k": k}))
    marcados = [c["chunk_id"] for c in CHUNKS if detectar_inyeccion(c["texto"])]
    riesgo = [c["chunk_id"] for c in CHUNKS if c["estado"] == "Riesgo de seguridad"]
    print("detector marca:", marcados, "| con estado Riesgo de seguridad:", riesgo)
    print("riesgo que el detector NO marca:", sorted(set(riesgo) - set(marcados)))
