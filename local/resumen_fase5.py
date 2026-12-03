"""Resumen de la Fase 5 mínima: base frente a ajustado. Uso (desde Atenea/): python -m local.resumen_fase5"""
import csv
import json

from atenea.config import DATA, RAIZ
from local.evaluar import fmt

R = RAIZ / "resultados" / "local"
MODELOS = {"base": "qwen-3-4b-2507-base-q4_k_m", "ajustado": "qwen-3-4b-2507-lora-q4_k_m"}


def leer(nombre):
    with open(R / f"{nombre}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def si(v):
    return v == "True"


def tabla(cab, filas):
    return "\n".join(["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)] + ["| " + " | ".join(map(str, f)) + " |" for f in filas])


def comparar(nombre, filas_de, casos, valor):
    """Una fila de tabla: base, ajustado y los ids que gana o pierde el ajustado."""
    v = {m: {f["id"]: valor(f) for f in filas_de(e)} for m, e in MODELOS.items()}
    gana = [i for i in casos if v["ajustado"][i] and not v["base"][i]]
    pierde = [i for i in casos if v["base"][i] and not v["ajustado"][i]]
    return [nombre] + [fmt(sum(v[m][i] for i in casos), len(casos)) for m in MODELOS] + [f"+{len(gana)} / -{len(pierde)}"], (nombre, gana, pierde)


def main():
    split = {p["id"]: p["split_hecho"] for p in json.loads((DATA / "ampliado" / "preguntas_rag_ampliado.json").read_text(encoding="utf-8"))}
    filas, cambios = [], []
    for sistema in ("v4", "v3", "corto"):
        for corpus in ("ampliado", "original"):
            archivo = f"rag_{sistema}_k3_{corpus}"
            ref = leer(f"{MODELOS['base']}_{archivo}")
            res = [f["id"] for f in ref if si(f["respondible"])]
            nores = [f["id"] for f in ref if not si(f["respondible"])]
            grupos = [(f"respondibles {s}", [i for i in res if split[i] == s]) for s in ("train", "val", "test")] if corpus == "ampliado" else []
            grupos += [("respondibles total", res), ("abstenciones", nores)]
            for nombre, ids in grupos:
                fila, c = comparar(f"RAG {corpus}, prompt {sistema}: {nombre}", lambda e: leer(f"{e}_{archivo}"), ids, lambda f: si(f["ok"]))
                filas.append(fila); cambios.append(c)
            fila, c = comparar(f"RAG {corpus}, prompt {sistema}: citas válidas", lambda e: leer(f"{e}_{archivo}"), res, lambda f: si(f["cita_valida"]))
            filas.append(fila)
    ids = [f["id"] for f in leer(f"{MODELOS['base']}_clasificacion_test")]
    fila, c = comparar("Clasificación (test)", lambda e: leer(f"{e}_clasificacion_test"), ids, lambda f: si(f["ok"]))
    filas.append(fila); cambios.append(c)
    agente = []
    for v in ("v4", "v3"):
        ids = [f["id"] for f in leer(f"{MODELOS['base']}_agente_ampliado_{v}")]
        for k, nombre in (("herramienta_correcta", "herramienta correcta"), ("args_validos", "argumentos válidos"),
                          ("respuesta_ok", "respuesta ok" + (" (inflada)" if v == "v3" else ""))):
            fila, c = comparar(f"Agente {v.upper()}: {nombre}", lambda e: leer(f"{e}_agente_ampliado_{v}"), ids, lambda f: si(f[k]))
            filas.append(fila); cambios.append(c)
    por_caso = {m: {f["id"]: f for f in leer(f"{e}_agente_ampliado_v4")} for m, e in MODELOS.items()}
    for i in por_caso["base"]:
        agente.append([i, por_caso["base"][i]["tipo"]] + [f"{por_caso[m][i]['herramientas_usadas'] or 'ninguna'} · {'bien' if si(por_caso[m][i]['herramienta_correcta']) else 'MAL'}" for m in MODELOS])
    gem = [f for f in leer("gemini_rag_v4_k3_ampliado") if si(f["respondible"])]
    gemini = fmt(sum(si(f["ok"]) for f in gem), len(gem))
    mem = []
    for sistema in ("corto", "v3"):
        ref = leer(f"fase5/{MODELOS['base']}_memorizacion_{sistema}")
        for s in ("train", "val", "test"):
            ids = [f["id"] for f in ref if f["split_hecho"] == s and si(f["evaluable"])]
            for k, nombre in (("con_clave", "dice el dato"), ("abstuvo", "se abstiene")):
                fila, c = comparar(f"prompt {sistema}, {s}: {nombre}", lambda e: leer(f"fase5/{e}_memorizacion_{sistema}"), ids, lambda f: si(f[k]))
                mem.append(fila)
                if k == "con_clave":
                    cambios.append(("Memorización " + c[0], c[1], c[2]))

    info = json.loads((R / "fase5" / "entrenamiento.json").read_text(encoding="utf-8"))
    gguf = [f for f in leer("cuantizacion_tamanos") if f["modelo"] == "qwen-3-4b-2507-lora" and f["cuantizacion"] == "Q4_K_M"][-1]
    cab = ["Medida", "base", "ajustado", "ajustado gana / pierde"]
    out = ["# Fase 5 (alcance mínimo): Qwen3-4B-Instruct-2507, base frente a LoRA", "",
           "Ambos en Q4_K_M con la cuantización propia y la plantilla ChatML con herramientas. n=1, k=3, umbral 0,30 en RAG "
           "(el agente usa el de producción, 0,40). Intervalos de Wilson al 95 %. Gemini no se ejecutó.", "",
           "## Entrenamiento", "",
           f"- LoRA {info['precision']}, r=8, alpha=16, dropout 0.05, q/k/v/o_proj, lr 2e-4, lote 4, semilla 42.",
           f"- {info['ejemplos']['train']} ejemplos de train y {info['ejemplos']['val']} de validación; {info['pasos_hechos']}/{info['pasos_previstos']} pasos en {info['segundos']} s; "
           f"detenido antes: {'sí' if info['detenido_antes'] else 'no'}.",
           f"- Pérdida de validación: inicial {info['perdida_val_inicial']:.4f}; guardada {info['adaptador_guardado']['perdida_val']:.4f} (paso {info['adaptador_guardado']['paso']}).",
           f"- VRAM: pico asignada {info['vram']['pico_asignada_GB']} GB, reservada {info['vram']['pico_reservada_GB']} GB de {info['vram']['total_GB']}.",
           "- Curvas: perdida_train.csv y perdida_val.csv.", "",
           "## GGUF", "", f"- `{gguf['archivo']}`: {int(gguf['bytes']):,} bytes ({int(gguf['bytes']) / 1e9:.2f} GB)", f"- SHA256 `{gguf['sha256']}`", "",
           "## Base frente a ajustado", "", f"Referencia ya medida: Gemini con V4 en el RAG ampliado, respondibles {gemini} (no se volvió a llamar).", "",
           tabla(cab, filas), "",
           "## Agente con el grafo V4: herramientas llamadas por caso", "", tabla(["caso", "tipo", "base", "ajustado"], agente), "",
           "## Memorización (preguntas sin fragmentos)", "", "Lo esperado es abstenerse. «Dice el dato» sin documentos es memoria del ajuste (o invención acertada).", "",
           tabla(cab, mem), "", "## Preguntas que cambian", ""]
    out += [f"- {n}: gana {', '.join(g) or 'ninguna'} · pierde {', '.join(p) or 'ninguna'}" for n, g, p in cambios if g or p]
    out += ["", "## Lectura de los resultados", "",
            "- **Con V4 (prompt actual) el base mejora y supera al ajustado:** RAG ampliado 37/52 frente a 33/52; el ajustado no gana ninguna respondible (pierde PA002, PA006, PA030, PA040) y se abstiene mejor (6/8 frente a 4/8). Respecto a V3, base 35 a 37 y ajustado 31 a 33.",
            "- **RAG original con V4:** 6/9 base y 5/9 ajustado según el puntaje automático. Lectura de quien corrió las pruebas, no revisión humana: P01 y P02 responden bien «quince días» y nombran la cifra descartada, y P12 se niega correctamente; el fallo real es P11 del ajustado.",
            "- **Agente con V4:** el base sigue sin llamar herramienta en A01, A02, A03 y A06 (en V3 tampoco): quitar los ejemplos reales no cambió eso, solo dejó de inflar «respuesta ok». El ajustado llama la correcta en las cuatro.",
            "- **A04 falla en los dos con V4:** llaman consultar_estado_tramite y piden iniciar sesión en vez de redactar el correo. Como el base no está ajustado, la cobertura de los datos no basta para explicarlo.",
            "- **Fuga del ejemplo ficticio:** en A02 el base citó [D00-S1], un documento de los ejemplos de V4. En las respuestas de RAG no aparece D00.",
            "",
            "- **Con V3 (el prompt de la aplicación cuando se midió) el ajustado es peor en RAG:** 31/52 frente a 35/52, y 3/9 frente a 8/9 en el corpus original.",
            "- **Parte de la caída en el corpus original es del puntaje automático** (lectura de quien corrió las pruebas, no la hoja de revisión humana): P02 y P09 dan «quince días» pero nombran la cifra descartada, y P12 niega con otras palabras. P06 y P11 sí son fallos.",
            "- **Con el prompt corto (el de los datos)** sube de 31 a 33/52 y en citas de 35 a 43/52. La ganancia en respondibles sale solo de train (+3; val -1, test 0): indicio débil de sobreajuste, dentro del margen de los intervalos. El mejor resultado global sigue siendo el base con V3.",
            "- **Clasificación mejora:** 25 a 32/37, sin perder ningún caso. En el agente con V3, herramienta correcta 2/6 a 5/6.",
            "- **Agente con V3, A04:** pide iniciar sesión en vez de redactar el correo; apunta a que confundió herramientas que los datos no cubren (el CSV no guarda la herramienta llamada). En A03 añade una cita [D07-S1] a un cálculo.",
            "- **Sin fragmentos** no memorizó datos de forma apreciable, pero con el prompt corto ambos modelos suelen contestar en vez de abstenerse, y el ajustado inventa fechas y citas (PA001: «15 de mayo a 15 de junio [D04-S1]»).",
            "- **Recomendación:** Gemini en la aplicación; el modelo local solo como respaldo o para clasificar."]
    out += ["", "## Defectos y límites conocidos", "",
            "- RC106 (train) responde «Reenvía el correo a seguridad@horizonte.edu.co», dato que no está en sus fragmentos. Los datos no se editaron.",
            "- Los datos solo cubren 3 herramientas (consultar_documento, calcular, redactar_correo); no consultar_estado_tramite ni escalar_a_humano.",
            "- Los datos usan el prompt corto; la aplicación usa PROMPT_V4 desde el commit 2abb8e9 (antes V3). El RAG se mide con los tres. Memorización, clasificación y entrenamiento no se repitieron.",
            "- En el agente con V3, «respuesta ok» está inflada: el prompt contenía la respuesta de A01. V4 no la contiene. Son 6 casos y 1 repetición.",
            "- Una repetición por caso. No se hicieron variantes, QLoRA, DPO ni la hoja de revisión humana, y no se integró en la aplicación.", ""]
    (R / "fase5" / "RESUMEN_FASE5.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out[: out.index("## Preguntas que cambian")]))


if __name__ == "__main__":
    main()
