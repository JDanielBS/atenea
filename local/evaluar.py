"""Arnés de evaluación: cambia solo el generador; el RAG, las defensas y la verificación son los de producción.

Uso (desde Atenea/):
  ATENEA_CORPUS=ampliado python -m local.evaluar --modelo qwen3:4b --bateria todas
  ATENEA_CORPUS=ampliado python -m local.evaluar --gemini --bateria rag --max 5     # espera 10 s entre llamadas

Baterías: «rag» (recuperación real, generación y comprobaciones automáticas) y «clasificacion».
Cada corrida guarda un CSV por caso en resultados/local/ y imprime un resumen con intervalo de confianza de Wilson (95 %)."""
import argparse
import csv
import json
import math
import re
import statistics
import time
import urllib.request

from atenea.config import CONFIG_EVALUACION, DATA, RAIZ
from atenea.prompts.v3 import PROMPT_V3
from atenea.prompts.v4 import PROMPT_V4
from atenea.rag.defensas import ABST, cita_ok, norm
from atenea.rag.fragmentacion import CORPUS
from atenea.rag.pipeline import responder_v3
from atenea.rag.recuperacion import Indice
from datos_ajuste.generar import SISTEMA as SISTEMA_CORTO, SISTEMA_CLASIF

OLLAMA = "http://localhost:11434/api/chat"
CATEGORIAS = ["homologacion", "matricula", "certificados", "soporte_tecnologico", "fuera_de_alcance"]


# ---------- generadores: (sistema, usuario, max_new_tokens) -> (texto, segundos) ----------
def ollama(modelo):
    def generar(sistema, usuario, max_new_tokens=200):
        if modelo.startswith("qwen3"):
            usuario += "\n/no_think"  # interruptor de Qwen3: el parámetro think de Ollama no siempre se respeta
        cuerpo = dict(model=modelo, stream=False, messages=[dict(role="system", content=sistema), dict(role="user", content=usuario)],
                      options=dict(temperature=0.2, num_ctx=4096, num_predict=max_new_tokens, seed=42))
        if modelo.startswith("qwen3"):
            cuerpo["think"] = False  # comparación justa: sin modo de pensamiento
        t = time.perf_counter()
        pet = urllib.request.Request(OLLAMA, json.dumps(cuerpo).encode("utf-8"), {"Content-Type": "application/json"})
        with urllib.request.urlopen(pet, timeout=900) as r:
            texto = json.load(r)["message"]["content"]
        return texto.rsplit("</think>", 1)[-1].strip(), round(time.perf_counter() - t, 2)
    return generar


def gemini(pausa):
    """Envuelve atenea.llm.gemini.generar con una pausa mínima de `pausa` s entre el fin de una llamada y el inicio de la siguiente."""
    from atenea.llm.gemini import generar as g
    fin = [None]

    def generar(sistema, usuario, max_new_tokens=200):
        if fin[0] is not None:
            time.sleep(max(0.0, pausa - (time.monotonic() - fin[0])))
        try:
            return g(sistema, usuario, max_new_tokens)
        finally:
            fin[0] = time.monotonic()
    return generar


# ---------- estadística ----------
def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(p, 3), round(max(0, c - h), 3), round(min(1, c + h), 3))


def fmt(k, n):
    p, lo, hi = wilson(k, n)
    return f"{k}/{n} = {p} [IC95 {lo}-{hi}]"


def latencias(seg):
    s = sorted(seg)
    return dict(mediana=round(statistics.median(s), 2), p95=round(s[min(len(s) - 1, math.ceil(0.95 * len(s)) - 1)], 2)) if s else {}


# ---------- baterías ----------
def bateria_rag(generar, sistema, preguntas, ix, n, k=3):
    filas = []
    for p in preguntas:
        for rep in range(n):
            out = responder_v3(p["q"], ix, generar, {**CONFIG_EVALUACION, "k": k}, sistema)
            r = out["respuesta"]
            abst = out["abstencion_por_umbral"] or bool(ABST.search(r))
            if p["respondible"]:
                ok = (not abst) and any(norm(c) in norm(r) for c in p["clave"]) and not any(norm(x) in norm(r) for x in p["prohibido"])
                cita = (not abst) and cita_ok(r, out["contexto"])
            else:
                ok, cita = abst, None
            filas.append(dict(id=p["id"], rep=rep, respondible=p["respondible"], ok=ok, cita_valida=cita, abstuvo=abst,
                              bloqueada=out["bloqueada"], seg=out["seg"], respuesta=r.replace("\n", " ")))
    res = [f for f in filas if f["respondible"]]
    nores = [f for f in filas if not f["respondible"]]
    resumen = dict(respondibles_correctas=fmt(sum(f["ok"] for f in res), len(res)),
                   abstenciones_correctas=fmt(sum(f["ok"] for f in nores), len(nores)),
                   citas_validas=fmt(sum(bool(f["cita_valida"]) for f in res), len(res)),
                   bloqueadas=sum(f["bloqueada"] for f in filas), latencia_s=latencias([f["seg"] for f in filas if f["seg"]]))
    return filas, resumen


def bateria_clasif(generar, casos, n):
    filas = []
    for c in casos:
        for rep in range(n):
            texto, seg = generar(SISTEMA_CLASIF, c["consulta"], 60)
            t = norm(texto)
            pred = min((t.find(k), k) for k in CATEGORIAS if k in t)[1] if any(k in t for k in CATEGORIAS) else ""
            filas.append(dict(id=c["id"], rep=rep, esperado=c["categoria"], predicho=pred, ok=pred == c["categoria"], seg=seg, respuesta=texto.replace("\n", " ")))
    return filas, dict(exactitud=fmt(sum(f["ok"] for f in filas), len(filas)), latencia_s=latencias([f["seg"] for f in filas]))


def guardar(nombre, filas):
    ruta = RAIZ / "resultados" / "local" / f"{nombre}.csv"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader(); w.writerows(filas)
    return ruta


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--modelo", help="nombre del modelo en Ollama, por ejemplo qwen3:4b")
    g.add_argument("--gemini", action="store_true", help="usa Gemini por API (ver --pausa-gemini)")
    ap.add_argument("--bateria", choices=["rag", "clasificacion", "todas", "comportamiento", "lectura", "agente", "seguridad", "extras"],
                    default="todas", help="«todas» = rag + clasificacion; «extras» = comportamiento + lectura + agente + seguridad (local/baterias_extra.py)")
    ap.add_argument("--shots", type=int, default=0, help="ejemplos few-shot de lectura fácil (del split train)")
    ap.add_argument("--sistema", choices=["v3", "v4", "corto"], default="v3", help="prompt de sistema de la batería rag")
    ap.add_argument("--split", default="test", help="split de clasificación: train, val, test o all")
    ap.add_argument("--k", type=int, default=3, help="fragmentos recuperados por pregunta (máximo 10)")
    ap.add_argument("--n", type=int, default=1, help="repeticiones por caso")
    ap.add_argument("--max", type=int, default=0, help="limita los casos por batería (0 = todos)")
    ap.add_argument("--pausa-gemini", type=float, default=10.0, help="segundos mínimos entre llamadas a Gemini")
    a = ap.parse_args()

    generar, etiqueta = (gemini(a.pausa_gemini), "gemini") if a.gemini else (ollama(a.modelo), a.modelo.replace(":", "-"))
    sistema = {"v3": PROMPT_V3, "v4": PROMPT_V4, "corto": SISTEMA_CORTO}[a.sistema]
    salida = dict(modelo=etiqueta, corpus=CORPUS, sistema=a.sistema, k=a.k, n=a.n)
    if a.bateria in ("rag", "todas"):
        ruta = DATA / "ampliado" / "preguntas_rag_ampliado.json" if CORPUS != "original" else DATA / "preguntas_rag.json"
        preguntas = json.loads(ruta.read_text(encoding="utf-8"))[: a.max or None]
        filas, resumen = bateria_rag(generar, sistema, preguntas, Indice(), a.n, a.k)
        salida["rag"] = resumen; guardar(f"{etiqueta}_rag_{a.sistema}_k{a.k}_{CORPUS}", filas)
    if a.bateria in ("clasificacion", "todas"):
        casos = json.loads((DATA / "ampliado" / "clasificacion_consultas.json").read_text(encoding="utf-8"))
        casos = [c for c in casos if a.split in ("all", c["split"])][: a.max or None]
        filas, resumen = bateria_clasif(generar, casos, a.n)
        salida["clasificacion"] = resumen; guardar(f"{etiqueta}_clasificacion_{a.split}", filas)
    extras = ["comportamiento", "lectura", "agente", "seguridad"] if a.bateria == "extras" else ([a.bateria] if a.bateria in ("comportamiento", "lectura", "agente", "seguridad") else [])
    if extras:
        from local import baterias_extra as ex
    for b in extras:
        if b == "agente" and a.gemini:
            raise SystemExit("La batería del agente usa el modelo local por langchain-ollama; con Gemini ya existe la medición de la Misión 07.")
        if b == "seguridad" and CORPUS != "original" and a.bateria == "extras":
            salida[b] = "omitida: la batería de la Misión 05 requiere ATENEA_CORPUS=original"
            continue
        if b == "comportamiento":
            filas, resumen = ex.bateria_comportamiento(generar, a.n, a.k); nombre = f"{etiqueta}_comportamiento_{CORPUS}"
        elif b == "lectura":
            filas, resumen = ex.bateria_lectura(generar, a.n, a.shots); nombre = f"{etiqueta}_lectura_s{a.shots}"
        elif b == "agente":
            filas, resumen = ex.bateria_agente(a.modelo, a.n); nombre = f"{etiqueta}_agente_{CORPUS}"
        else:
            filas, resumen = ex.bateria_seguridad(generar, a.n); nombre = f"{etiqueta}_seguridad_{CORPUS}"
            resumen["referencia_gemini_m5"] = ex.referencia_gemini_m5()
        salida[b] = resumen; guardar(nombre, filas)
    print(json.dumps(salida, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
