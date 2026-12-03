"""Calibra el umbral de abstención por similitud (sim máxima del mejor fragmento con la pregunta).

Uso (desde Atenea/):  ATENEA_CORPUS=ampliado python -m local.calibrar_umbral
Positivas: preguntas con respuesta en el corpus (deben pasar el umbral).
Negativas fáciles: temas ajenos al Instituto (el umbral debe frenarlas).
Negativas difíciles: preguntas del dominio cuyo dato no está en los documentos (la similitud es alta; el umbral no las separa)."""
import json

from atenea.config import CONFIG_V3, DATA
from atenea.rag.recuperacion import Indice
from datos_ajuste import bancos as B
from datos_ajuste.hechos import HECHOS

ix = Indice()
sim = lambda q: float(ix.buscar_denso(q, 1)[0][1])
pos = [sim(q) for h in HECHOS for q in h["q"]]
facil = [sim(q) for q in B.FUERA_GENERICO + [q for q, _ in B.SIN_RESULTADOS_Q]]
dificil = [sim(q) for q, *_ in B.ABSTENCIONES]
print(f"positivas={len(pos)} negativas fáciles={len(facil)} negativas difíciles={len(dificil)} (umbral actual {CONFIG_V3['umbral']})")
print("umbral | positivas respondidas | fáciles frenadas | difíciles frenadas")
for t in [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65]:
    print(f"{t:.2f}   | {sum(s >= t for s in pos)}/{len(pos)} = {sum(s >= t for s in pos) / len(pos):.2f} | "
          f"{sum(s < t for s in facil)}/{len(facil)} = {sum(s < t for s in facil) / len(facil):.2f} | {sum(s < t for s in dificil)}/{len(dificil)}")
q = lambda xs, p: sorted(xs)[int(p * (len(xs) - 1))]
print(f"similitud: positivas mín {min(pos):.2f} p10 {q(pos, .1):.2f} mediana {q(pos, .5):.2f} | fáciles mediana {q(facil, .5):.2f} máx {max(facil):.2f}")
