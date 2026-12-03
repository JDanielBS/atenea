"""Mide un modelo de Ollama: tiempo de carga, tokens por segundo, latencia (mediana y p95), VRAM y contexto del prompt.

Uso (desde Atenea/):  python -m local.medir_velocidad --modelo llama32-3b:q4_k_m [--n 5]
Cada corrida usa el mismo mensaje con 3 fragmentos y mide dos prompts de sistema: V3 (completo) y corto.
Agrega filas a resultados/local/velocidad.csv. VRAM = memoria de la GPU en uso menos la de antes de cargar el modelo."""
import argparse
import csv
import json
import math
import statistics
import subprocess
import time
import urllib.request

from atenea.config import RAIZ
from atenea.prompts.v3 import PROMPT_V3
from datos_ajuste.generar import SISTEMA as SISTEMA_CORTO

BASE = "http://localhost:11434"
USUARIO = ("Fragmentos:\n"
           "[D02-S2] Circular académica 2026-04 — Disposición. Las solicitudes de homologación deben presentarse dentro de los quince días hábiles "
           "posteriores al inicio del período académico. Esta circular sustituye expresamente el plazo de diez días hábiles del Reglamento académico 2023.\n"
           "[D13-S2] Procedimiento de homologación 2026 — Documentos requeridos. Con la solicitud se adjuntan el certificado de notas original y los "
           "contenidos programáticos de cada asignatura que se quiere homologar.\n"
           "[D15-S3] Requisitos de nota y créditos — Límite de créditos. Se puede homologar como máximo el 50 % de los créditos del programa.\n\n"
           "Pregunta: ¿cuántos días tengo para pedir la homologación?")


def post(ruta, cuerpo):
    pet = urllib.request.Request(BASE + ruta, json.dumps(cuerpo).encode("utf-8"), {"Content-Type": "application/json"})
    with urllib.request.urlopen(pet, timeout=900) as r:
        return json.load(r)


def vram_mib():
    s = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout
    return int(s.strip().splitlines()[0])


def p95(v):
    v = sorted(v)
    return v[min(len(v) - 1, math.ceil(0.95 * len(v)) - 1)]


def chat(modelo, sistema, max_tokens=200):
    t = time.perf_counter()
    r = post("/api/chat", dict(model=modelo, stream=False, keep_alive="10m",
                               messages=[dict(role="system", content=sistema), dict(role="user", content=USUARIO)],
                               options=dict(temperature=0.2, num_ctx=4096, num_predict=max_tokens, seed=42)))
    r["seg"] = time.perf_counter() - t
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", required=True)
    ap.add_argument("--n", type=int, default=5)
    a = ap.parse_args()

    post("/api/generate", dict(model=a.modelo, keep_alive=0))  # descarga para medir la carga en frío
    time.sleep(3)
    antes = vram_mib()
    frio = chat(a.modelo, SISTEMA_CORTO, 8)
    ps = next((m for m in json.load(urllib.request.urlopen(BASE + "/api/ps"))["models"] if m["name"].startswith(a.modelo.split(":")[0])), {})
    vram = vram_mib() - antes
    filas = []
    for nombre, sis in (("v3", PROMPT_V3), ("corto", SISTEMA_CORTO)):
        chat(a.modelo, sis, 8)  # calentamiento
        rs = [chat(a.modelo, sis) for _ in range(a.n)]
        segs = [r["seg"] for r in rs]
        tps = [r["eval_count"] / (r["eval_duration"] / 1e9) for r in rs if r.get("eval_duration")]
        filas.append(dict(modelo=a.modelo, sistema=nombre, n=a.n, carga_fria_s=round(frio["load_duration"] / 1e9, 2),
                          tokens_prompt=rs[0]["prompt_eval_count"], tokens_salida_mediana=int(statistics.median(r["eval_count"] for r in rs)),
                          tok_por_s=round(statistics.median(tps), 1), latencia_mediana_s=round(statistics.median(segs), 2),
                          latencia_p95_s=round(p95(segs), 2), vram_mib=vram, ollama_size_mib=round(ps.get("size", 0) / 2**20),
                          ollama_size_vram_mib=round(ps.get("size_vram", 0) / 2**20)))
    ruta = RAIZ / "resultados" / "local" / "velocidad.csv"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    nuevo = not ruta.exists()
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        if nuevo:
            w.writeheader()
        w.writerows(filas)
    for fila in filas:
        print(json.dumps(fila, ensure_ascii=False))
    post("/api/generate", dict(model=a.modelo, keep_alive=0))


if __name__ == "__main__":
    main()
