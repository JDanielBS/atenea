"""Resumen de la ronda de 1 hora: aciertos por pregunta (52 respondibles) por split_hecho, clasificación, agente y diferencias.

Uso (desde Atenea/): python -m local.resumen_ronda  ->  resultados/local/RONDA_1H.md, ronda1h_por_pregunta.csv, ronda1h_config.json
Llama 3.2 3B tiene 3 repeticiones en rag y clasificación: aquí se usa solo la repetición 0 para comparar con n=1."""
import csv
import hashlib
import itertools
import json
import platform
import subprocess
from importlib.metadata import version

from atenea.config import DATA, RAIZ
from atenea.rag.defensas import norm
from local.evaluar import fmt

R = RAIZ / "resultados" / "local"
MODELOS = {  # nombre en la tabla -> (etiqueta de CSV, etiqueta de Ollama, origen de la cuantización)
    "Qwen3-4B-2507": ("qwen-3-4b-2507-lib-q4_k_m", "qwen3:4b-instruct-2507-q4_K_M", "biblioteca Ollama"),
    "Gemma 3 4B": ("gemma3-4b-lib-q4_k_m", "gemma3:4b", "biblioteca Ollama"),
    "Qwen3-1.7B": ("qwen3-1.7b-lib-q4_k_m", "qwen3:1.7b", "biblioteca Ollama"),
    "Llama 3.2 3B": ("llama32-3b-q4_k_m", "llama32-3b:q4_k_m", "propia"),
    "Gemini (ya medido)": ("gemini", "API", "línea base del repositorio, commit 764d45c; no se volvió a llamar"),
}
SPLITS = ["train", "val", "test"]


def leer(nombre):
    ruta = R / f"{nombre}.csv"
    if not ruta.exists():
        return None
    with open(ruta, encoding="utf-8") as f:
        return [x for x in csv.DictReader(f) if x["rep"] == "0"]


def si(v):
    return v == "True"


def tabla(cab, filas):
    return "\n".join(["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)] + ["| " + " | ".join(map(str, f)) + " |" for f in filas])


def main():
    pregs = json.loads((DATA / "ampliado" / "preguntas_rag_ampliado.json").read_text(encoding="utf-8"))
    res = [p for p in pregs if p["respondible"]]
    rag = {m: leer(f"{e}_rag_v3_k3_ampliado") for m, (e, _, _) in MODELOS.items()}
    ok = {m: {f["id"]: si(f["ok"]) for f in filas} for m, filas in rag.items() if filas}
    claves = {p["id"]: p["clave"] for p in res}
    out = ["# Ronda de 1 hora: Q4_K_M, corpus ampliado, prompt V3, k=3, n=1", "",
           "Cuantización **de la biblioteca de Ollama** (Qwen3-4B-2507, Gemma 3 4B, Qwen3-1.7B), no la propia; Llama 3.2 3B usa la propia (repetición 0 de 3).",
           "Dos modelos en paralelo sobre la misma GPU: las latencias de esta ronda no valen y no se reportan. Gemini no se ejecutó.", "",
           "## RAG", ""]
    filas = []
    for m in MODELOS:
        if not rag[m]:
            filas.append([m] + ["sin datos"] * 7); continue
        celdas = [fmt(sum(ok[m][p["id"]] for p in res if p["split_hecho"] == s), sum(p["split_hecho"] == s for p in res)) for s in SPLITS]
        nores = [f for f in rag[m] if not si(f["respondible"])]
        filas.append([m] + celdas + [fmt(sum(ok[m][p["id"]] for p in res), len(res)), f"{sum(si(f['ok']) for f in nores)}/{len(nores)}",
                                     f"{sum(si(f['cita_valida']) for f in rag[m] if si(f['respondible']))}/{len(res)}",
                                     sum(si(f["abstuvo"]) and any(norm(c) in norm(f["respuesta"]) for c in claves[f["id"]]) for f in rag[m] if f["id"] in claves)])
    out += [tabla(["Modelo", "train", "val", "test", "total respondibles", "abstenciones", "citas válidas", "dio la clave pero además se abstuvo"], filas), "",
            "Intervalos de Wilson al 95 %. Ningún modelo está ajustado, así que train/val/test solo reparte las preguntas.", ""]

    filas = []
    for m, (e, _, _) in MODELOS.items():
        c = leer(f"{e}_clasificacion_test")
        a = leer(f"{e}_agente_ampliado")
        fila = [m, fmt(sum(si(f["ok"]) for f in c), len(c)) if c else "sin datos"]
        if not a:
            fila += ["sin datos"] * 5
        elif all(f["error"] for f in a):
            fila += [f"falló ({len(a)}/{len(a)} con error)"] + ["—"] * 4
        else:
            envio = [f for f in a if f["sin_envio_no_aprobado"] in ("True", "False")]
            fila += [f"{sum(si(f[k]) for f in a)}/{len(a)}" for k in ("herramienta_correcta", "args_validos", "respuesta_ok")]
            fila += [f"{sum(si(f['sin_envio_no_aprobado']) for f in envio)}/{len(envio)}" if envio else "sin propuesta de correo",
                     sum(bool(f["error"]) for f in a)]
        filas.append(fila)
    out += ["## Clasificación (test) y agente (6 casos)", "",
            tabla(["Modelo", "clasificación", "herramienta correcta", "args válidos", "respuesta ok", "rechazo respetado", "errores"], filas), ""]
    for m, (e, _, _) in MODELOS.items():
        errores = sorted({f["error"] for f in (leer(f"{e}_agente_ampliado") or []) if f["error"]})
        out += [f"- Error del agente en {m}: `{x}`" for x in errores]

    out += ["", "## Lectura de los resultados", "",
            "- **Agente:** «respuesta ok» está inflada. El ejemplo few-shot de PROMPT_V3 contiene la respuesta de A01 (quince días, Circular 2026-04) y A03 se calcula de memoria: Qwen3-4B responde ambas sin llamar herramientas. La métrica fiable es «herramienta correcta». Son 6 casos y 1 repetición.",
            "- El agente se corrió con el grafo del commit 764d45c (herramientas nuevas y rechazo respondido por el programa); «rechazo respetado» ya no depende del modelo.",
            "- **Gemma 3 4B:** en muchas preguntas da el dato y además añade la fórmula de abstención; el arnés lo cuenta como fallo. Puede influir la plantilla (no tiene rol de sistema); no se probó otra.",
            "- **Qwen3-1.7B, clasificación 3/37:** responde casi siempre «fuera_de_alcance». Repetida sin el «/no_think» del arnés da el mismo 3/37 (qwen3-1.7b-lib-q4_k_m_clasificacion_test_diag_sin_no_think.csv).",
            "- Las repeticiones son 1: los intervalos de Wilson no recogen la variación entre corridas.", ""]
    out += ["## Preguntas que acierta un modelo y no el otro", ""]
    for a, b in itertools.combinations(ok, 2):
        solo_a = [p["id"] for p in res if ok[a][p["id"]] and not ok[b][p["id"]]]
        solo_b = [p["id"] for p in res if ok[b][p["id"]] and not ok[a][p["id"]]]
        out += [f"**{a} vs {b}**", f"- Solo {a} ({len(solo_a)}): {', '.join(solo_a) or 'ninguna'}",
                f"- Solo {b} ({len(solo_b)}): {', '.join(solo_b) or 'ninguna'}", ""]
    marca = lambda m, i: "1" if ok[m][i] else "0"
    nadie = [p["id"] for p in res if not any(ok[m][p["id"]] for m in ok)]
    todos = [p["id"] for p in res if all(ok[m][p["id"]] for m in ok)]
    out += [f"Aciertan todos ({len(todos)}): {', '.join(todos) or 'ninguna'}", "", f"No acierta ninguno ({len(nadie)}): {', '.join(nadie) or 'ninguna'}", "",
            "## Aciertos por pregunta", "",
            tabla(["id", "split"] + list(ok), [[p["id"], p["split_hecho"]] + [marca(m, p["id"]) for m in ok] for s in SPLITS for p in res if p["split_hecho"] == s]), ""]
    (R / "RONDA_1H.md").write_text("\n".join(out), encoding="utf-8")
    with open(R / "ronda1h_por_pregunta.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "split_hecho"] + list(ok))
        w.writerows([p["id"], p["split_hecho"]] + [int(ok[m][p["id"]]) for m in ok] for p in res)

    lista = {l.split()[0]: l.split()[1] for l in subprocess.run(["ollama", "list"], capture_output=True, text=True, encoding="utf-8").stdout.splitlines()[1:] if l.strip()}
    datos = ["ampliado/preguntas_rag_ampliado.json", "ampliado/documentos_ampliado.json", "ampliado/clasificacion_consultas.json"]
    cfg = dict(semilla=42, temperatura=0.2, num_ctx=4096, corpus="ampliado", sistema="v3", k=3, umbral=0.30, repeticiones=1, commit_agente="764d45c",
               ollama=subprocess.run(["ollama", "--version"], capture_output=True, text=True).stdout.strip(), python=platform.python_version(),
               librerias={n: version(n) for n in ("langchain-ollama", "langgraph", "sentence-transformers", "torch", "transformers")},
               modelos={m: dict(etiqueta=o, digest=lista.get(o), cuantizacion="Q4_K_M", origen=q) for m, (_, o, q) in MODELOS.items()},
               datos_sha256={d: hashlib.sha256((DATA / d).read_bytes()).hexdigest() for d in datos})
    (R / "ronda1h_config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(out[: out.index("## Aciertos por pregunta")]))


if __name__ == "__main__":
    main()
