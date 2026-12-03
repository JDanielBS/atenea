"""Fase 5 (alcance mínimo): LoRA sobre los pesos originales de Hugging Face, con la configuración base de la Misión 04.

Uso (desde Atenea/):
  python -m local.ajustar prueba            # 10 pasos + el lote más largo: VRAM y tiempo
  python -m local.ajustar entrenar          # adaptador en Modelos/adaptadores/<nombre>
  python -m local.ajustar fusionar          # base + adaptador -> Modelos/<nombre>-fusionado (BF16)
Opción --ocho-bits: carga la base en 8 bits si BF16 no cabe.

La pérdida solo cuenta en los turnos del asistente (incluidos los tool_calls y su <|im_end|>). La validación se evalúa
tres veces por época y el entrenamiento se detiene si sube dos evaluaciones seguidas; se guarda el adaptador de menor pérdida."""
import argparse
import csv
import hashlib
import json
import math
import random
import shutil
import sys
import time
from importlib.metadata import version

import torch
import torch.nn.functional as F
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, AutoTokenizer, get_linear_schedule_with_warmup

from atenea.config import DATA, RAIZ
from local.cuantizar_base import MODELOS
from lora.entrenar import fijar_semilla

BASE = MODELOS / "Qwen3-4B-Instruct-2507"
NOMBRE = "qwen-3-4b-2507-lora"
ADAPTADOR = MODELOS / "adaptadores" / NOMBRE
FUSIONADO = MODELOS / f"{NOMBRE}-fusionado"
SALIDA = RAIZ / "resultados" / "local" / "fase5"
CFG = dict(r=8, alpha=16, dropout=0.05, target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], lr=2e-4, epocas=3,
           lote=4, acum=1, calentamiento=0.1, decaimiento_pesos=0.0, max_len=1280, evaluaciones_por_epoca=3, semilla=42)


def leer(split):
    ruta = DATA / "ampliado" / "chat" / f"{split}.jsonl"
    return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()], ruta


def tokenizar(e, tok):
    def ids(mensajes, gen=False):
        texto = tok.apply_chat_template(mensajes, tools=e.get("tools"), tokenize=False, add_generation_prompt=gen)
        return tok(texto, add_special_tokens=False)["input_ids"]

    completo = ids(e["messages"])
    etiquetas = [-100] * len(completo)
    for i, m in enumerate(e["messages"]):
        if m["role"] == "assistant":
            antes, hasta = ids(e["messages"][:i], True), ids(e["messages"][: i + 1])
            assert completo[: len(hasta)] == hasta and hasta[: len(antes)] == antes, f"la plantilla no respeta prefijos ({e['tarea']})"
            etiquetas[len(antes): len(hasta)] = completo[len(antes): len(hasta)]
    assert len(completo) <= CFG["max_len"], f"ejemplo de {len(completo)} tokens: supera max_len, no se trunca en silencio"
    return dict(input_ids=completo, labels=etiquetas, tarea=e["tarea"])


def lotes(datos, tam, tok, barajar):
    idx = list(range(len(datos)))
    if barajar:
        random.shuffle(idx)
    for i in range(0, len(idx), tam):
        b = [datos[j] for j in idx[i:i + tam]]
        L = max(len(x["input_ids"]) for x in b)
        ent = torch.tensor([x["input_ids"] + [tok.pad_token_id] * (L - len(x["input_ids"])) for x in b])
        lab = torch.tensor([x["labels"] + [-100] * (L - len(x["labels"])) for x in b])
        att = torch.tensor([[1] * len(x["input_ids"]) + [0] * (L - len(x["input_ids"])) for x in b])
        yield ent.cuda(), att.cuda(), lab.cuda()


def perdida(modelo, ent, att, lab):
    """Entropía cruzada media sobre las posiciones etiquetadas. Los logits solo se calculan ahí, para ahorrar VRAM."""
    causal = modelo.get_base_model()
    h = causal.model(input_ids=ent, attention_mask=att, use_cache=False).last_hidden_state
    mascara = lab[:, 1:] != -100
    logits = causal.lm_head(h[:, :-1][mascara])
    return F.cross_entropy(logits.float(), lab[:, 1:][mascara]), int(mascara.sum())


def perdida_val(modelo, datos, tok):
    modelo.eval()
    total = n = 0.0
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        for ent, att, lab in lotes(datos, CFG["lote"], tok, False):
            p, k = perdida(modelo, ent, att, lab)
            total += p.item() * k
            n += k
    modelo.train()
    return total / n


def cargar(ocho_bits):
    fijar_semilla(CFG["semilla"])
    tok = AutoTokenizer.from_pretrained(BASE)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    extra = {}  # use_kernels=False: que transformers no descargue ni ejecute kernels de la comunidad del Hub
    if ocho_bits:
        from transformers import BitsAndBytesConfig
        extra["quantization_config"] = BitsAndBytesConfig(load_in_8bit=True)
    m = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16, device_map={"": 0}, use_kernels=False, **extra)
    m.config.use_cache = False
    if ocho_bits:
        m = prepare_model_for_kbit_training(m, use_gradient_checkpointing=True, gradient_checkpointing_kwargs={"use_reentrant": False})
    else:
        m.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        m.enable_input_require_grads()
    pm = get_peft_model(m, LoraConfig(r=CFG["r"], lora_alpha=CFG["alpha"], lora_dropout=CFG["dropout"],
                                      target_modules=CFG["target_modules"], bias="none", task_type="CAUSAL_LM"))
    pm.print_trainable_parameters()
    pm.train()
    return pm, tok


def paso(modelo, params, opt, lote):
    with torch.autocast("cuda", dtype=torch.bfloat16):
        p, _ = perdida(modelo, *lote)
    p.backward()
    torch.nn.utils.clip_grad_norm_(params, 1.0)
    opt.step()
    opt.zero_grad(set_to_none=True)
    return p.item()


def vram():
    libre, total = torch.cuda.mem_get_info()
    return dict(pico_asignada_GB=round(torch.cuda.max_memory_allocated() / 2**30, 2),
                pico_reservada_GB=round(torch.cuda.max_memory_reserved() / 2**30, 2),
                usada_en_tarjeta_GB=round((total - libre) / 2**30, 2), total_GB=round(total / 2**30, 2))


def preparar(ocho_bits):
    modelo, tok = cargar(ocho_bits)
    crudos = {s: leer(s) for s in ("train", "val")}
    tr, va = ([tokenizar(e, tok) for e in crudos[s][0]] for s in ("train", "val"))
    params = [p for p in modelo.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=CFG["lr"], weight_decay=CFG["decaimiento_pesos"])
    hashes = {s: hashlib.sha256(r.read_bytes()).hexdigest() for s, (_, r) in crudos.items()}
    return modelo, tok, tr, va, params, opt, hashes


def prueba(ocho_bits):
    modelo, tok, tr, va, params, opt, _ = preparar(ocho_bits)
    torch.cuda.reset_peak_memory_stats()
    it = lotes(tr, CFG["lote"], tok, True)
    tiempos = []
    for _ in range(10):
        t = time.perf_counter()
        paso(modelo, params, opt, next(it))
        torch.cuda.synchronize()
        tiempos.append(time.perf_counter() - t)
    largos = sorted(tr, key=lambda x: -len(x["input_ids"]))[: CFG["lote"]]
    t = time.perf_counter()
    paso(modelo, params, opt, next(lotes(largos, CFG["lote"], tok, False)))
    peor = time.perf_counter() - t
    pasos = math.ceil(len(tr) / CFG["lote"]) * CFG["epocas"]
    medio = sum(tiempos[1:]) / len(tiempos[1:])
    res = dict(precision="8 bits" if ocho_bits else "BF16", s_por_paso=round(medio, 2), s_lote_mas_largo=round(peor, 2),
               pasos_totales=pasos, estimado_min_sin_validacion=round(pasos * medio / 60, 1), **vram())
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / "prueba_10_pasos.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


def entrenar(ocho_bits):
    modelo, tok, tr, va, params, opt, hashes = preparar(ocho_bits)
    por_epoca = math.ceil(len(tr) / CFG["lote"])
    total = por_epoca * CFG["epocas"]
    cortes = {round(por_epoca * (i + 1) / CFG["evaluaciones_por_epoca"]) for i in range(CFG["evaluaciones_por_epoca"])}
    sch = get_linear_schedule_with_warmup(opt, int(CFG["calentamiento"] * total), total)
    torch.cuda.reset_peak_memory_stats()
    SALIDA.mkdir(parents=True, exist_ok=True)
    v0 = perdida_val(modelo, va, tok)
    hist_train, hist_val = [], [dict(paso=0, epoca=0.0, perdida_val=v0, mejor=False)]
    mejor, anterior, subidas, n, detenido, t0 = float("inf"), v0, 0, 0, False, time.time()
    print(f"validación inicial {v0:.4f}", flush=True)
    for ep in range(CFG["epocas"]):
        for i, lote in enumerate(lotes(tr, CFG["lote"], tok, True)):
            p = paso(modelo, params, opt, lote)
            sch.step()
            n += 1
            hist_train.append(dict(paso=n, perdida_train=p))
            if (i + 1) in cortes:
                v = perdida_val(modelo, va, tok)
                es_mejor = v < mejor
                if es_mejor:
                    mejor = v
                    modelo.save_pretrained(ADAPTADOR)
                subidas = subidas + 1 if v > anterior else 0
                anterior = v
                hist_val.append(dict(paso=n, epoca=round(n / por_epoca, 2), perdida_val=v, mejor=es_mejor))
                print(f"paso {n}/{total} · train {p:.4f} · validación {v:.4f}{' *' if es_mejor else ''} · {time.time() - t0:.0f} s", flush=True)
                if subidas >= 2:
                    detenido = True
                    break
        if detenido:
            print("detenido: la pérdida de validación subió dos evaluaciones seguidas", flush=True)
            break
    for nombre, filas in (("perdida_train", hist_train), ("perdida_val", hist_val)):
        with open(SALIDA / f"{nombre}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(filas[0]))
            w.writeheader()
            w.writerows(filas)
    mp = min((h for h in hist_val[1:]), key=lambda h: h["perdida_val"])
    info = dict(base=str(BASE), precision="8 bits" if ocho_bits else "BF16", config=CFG, ejemplos=dict(train=len(tr), val=len(va)),
                pasos_hechos=n, pasos_previstos=total, detenido_antes=detenido, perdida_val_inicial=v0, adaptador_guardado=mp,
                segundos=round(time.time() - t0), vram=vram(), datos_sha256=hashes,
                librerias={x: version(x) for x in ("torch", "transformers", "peft", "bitsandbytes")}, python=sys.version.split()[0])
    (SALIDA / "entrenamiento.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=1))


def fusionar():
    base = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16, device_map={"": 0}, use_kernels=False)
    m = PeftModel.from_pretrained(base, ADAPTADOR).merge_and_unload()
    m.to("cpu").save_pretrained(FUSIONADO, max_shard_size="4GB")
    # Solo cambian los pesos: configuración y tokenizador originales, que es lo que espera el conversor de llama.cpp.
    for f in ("config.json", "generation_config.json", "tokenizer.json", "tokenizer_config.json", "vocab.json", "merges.txt"):
        shutil.copy2(BASE / f, FUSIONADO / f)
    print("fusionado en", FUSIONADO)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["prueba", "entrenar", "fusionar"])
    ap.add_argument("--ocho-bits", action="store_true")
    a = ap.parse_args()
    fusionar() if a.accion == "fusionar" else globals()[a.accion](a.ocho_bits)
