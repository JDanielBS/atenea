"""Entrenamiento del adaptador LoRA de lectura fácil (Misión 04).

Uso: python -m lora.entrenar

Código copiado sin cambios del cuaderno correspondiente."""
import json
import math
import random
import time

import numpy as np
import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, get_linear_schedule_with_warmup

from atenea.config import DATA, MODELOS

SEED = 42
LLM_ID = "Qwen/Qwen2.5-0.5B-Instruct"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
MODO = "LoRA"  # "QLoRA" requiere GPU y bitsandbytes
EJEMPLOS = json.loads((DATA / "lectura_facil.json").read_text(encoding="utf-8"))

def fijar_semilla(s=SEED):
    random.seed(s); np.random.seed(s); torch.manual_seed(s)
    if torch.cuda.is_available(): torch.cuda.manual_seed_all(s)


SISTEMA = ("Eres ATENEA, asistente del Instituto Universitario Horizonte. Reescribe el texto en lectura fácil para estudiantes: "
           "usa trato de tú, frases cortas con una sola idea, palabras comunes y explica los términos técnicos en una frase. "
           "Conserva todas las cifras, fechas, horarios y nombres de documentos. No agregues información nueva.")


def mensajes(texto, shots=()):
    m = [{"role": "system", "content": SISTEMA}]
    for e in shots:
        m += [{"role": "user", "content": f"Texto:\n{e['original']}"}, {"role": "assistant", "content": e["facil"]}]
    m.append({"role": "user", "content": f"Texto:\n{texto}"})
    return m


def cargar_base(modo="LoRA"):
    tok = AutoTokenizer.from_pretrained(LLM_ID)
    if tok.pad_token is None: tok.pad_token = tok.eos_token
    if modo == "QLoRA":
        from transformers import BitsAndBytesConfig
        q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                               bnb_4bit_compute_dtype=torch.float16)
        m = AutoModelForCausalLM.from_pretrained(LLM_ID, quantization_config=q, device_map={"": 0})
    else:
        m = AutoModelForCausalLM.from_pretrained(LLM_ID).to(torch.float32).to(DEVICE)
    return m, tok


CFG = dict(nombre="lora_r8_atencion", modo=MODO, r=8, alpha=16, dropout=0.05,
           target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
           lr=2e-4, epocas=3, lote=4, acum=1, calentamiento=0.1, max_len=256, decaimiento_pesos=0.0, semilla=SEED)


def crear_adaptador(cfg):
    fijar_semilla(cfg["semilla"])
    m, t = cargar_base(cfg["modo"])
    if cfg["modo"] == "QLoRA":
        from peft import prepare_model_for_kbit_training
        m = prepare_model_for_kbit_training(m)
    lc = LoraConfig(r=cfg["r"], lora_alpha=cfg["alpha"], lora_dropout=cfg["dropout"], target_modules=cfg["target_modules"],
                    bias="none", task_type="CAUSAL_LM")
    pm = get_peft_model(m, lc)
    ent = sum(p.numel() for p in pm.parameters() if p.requires_grad)
    tot = sum(p.numel() for p in pm.parameters())
    print(f"Parámetros entrenables: {ent:,} de {tot:,} ({100*ent/tot:.3f} %)")
    return pm, t, ent, tot


def tokenizar_ejemplo(e, tok, max_len):
    prompt = tok.apply_chat_template(mensajes(e["original"]), tokenize=False, add_generation_prompt=True)
    completo = prompt + e["facil"] + tok.eos_token
    p_ids = tok(prompt, add_special_tokens=False)["input_ids"]
    f_ids = tok(completo, add_special_tokens=False)["input_ids"][:max_len]
    labels = ([-100] * len(p_ids) + f_ids[len(p_ids):])[:max_len]
    return dict(input_ids=f_ids, labels=labels)


def lotes(datos, tam, tok, barajar, g=None):
    idx = list(range(len(datos)))
    if barajar: random.shuffle(idx)
    for i in range(0, len(idx), tam):
        b = [datos[j] for j in idx[i:i+tam]]; L = max(len(x["input_ids"]) for x in b)
        ids = torch.tensor([x["input_ids"] + [tok.pad_token_id] * (L - len(x["input_ids"])) for x in b])
        lab = torch.tensor([x["labels"] + [-100] * (L - len(x["labels"])) for x in b])
        att = torch.tensor([[1] * len(x["input_ids"]) + [0] * (L - len(x["input_ids"])) for x in b])
        yield ids, att, lab


def perdida_val(modelo, datos, tok, lote):
    modelo.eval(); tot = 0.0; n = 0
    with torch.no_grad():
        for ids, att, lab in lotes(datos, lote, tok, False):
            ids, att, lab = ids.to(modelo.device), att.to(modelo.device), lab.to(modelo.device)
            out = modelo(input_ids=ids, attention_mask=att, labels=lab)
            k = int((lab[:, 1:] != -100).sum()); tot += out.loss.item() * k; n += k
    return tot / max(1, n)


def entrenar(modelo, tok, cfg, tr, va):
    fijar_semilla(cfg["semilla"])
    params = [p for p in modelo.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=cfg["lr"], weight_decay=cfg["decaimiento_pesos"])
    pasos_epoca = math.ceil(len(tr) / (cfg["lote"] * cfg["acum"])); total = pasos_epoca * cfg["epocas"]
    sch = get_linear_schedule_with_warmup(opt, int(cfg["calentamiento"] * total), total)
    usar_amp = modelo.device.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=usar_amp)
    hist = dict(paso=[], perdida_train=[], epoca_fin=[], perdida_val=[], perdida_val_inicial=perdida_val(modelo, va, tok, cfg["lote"]))
    paso = 0; t0 = time.time()
    for ep in range(cfg["epocas"]):
        modelo.train(); acc = 0
        for i, (ids, att, lab) in enumerate(lotes(tr, cfg["lote"], tok, True)):
            ids, att, lab = ids.to(modelo.device), att.to(modelo.device), lab.to(modelo.device)
            with torch.autocast(device_type=modelo.device.type, dtype=torch.float16, enabled=usar_amp):
                loss = modelo(input_ids=ids, attention_mask=att, labels=lab).loss / cfg["acum"]
            scaler.scale(loss).backward(); acc += 1
            if acc % cfg["acum"] == 0 or (i + 1) * cfg["lote"] >= len(tr):
                scaler.unscale_(opt); torch.nn.utils.clip_grad_norm_(params, 1.0)
                scaler.step(opt); scaler.update(); sch.step(); opt.zero_grad(set_to_none=True)
                paso += 1; hist["paso"].append(paso); hist["perdida_train"].append(loss.item() * cfg["acum"])
        hist["epoca_fin"].append(paso); hist["perdida_val"].append(perdida_val(modelo, va, tok, cfg["lote"]))
        print(f"Época {ep+1}/{cfg['epocas']} · pérdida train (último paso) {hist['perdida_train'][-1]:.3f} · validación {hist['perdida_val'][-1]:.3f} · {time.time()-t0:.0f} s")
    hist["segundos"] = round(time.time() - t0)
    return hist


def main():
    modelo, tok, _, _ = crear_adaptador(CFG)
    tr, va = ([tokenizar_ejemplo(e, tok, CFG["max_len"]) for e in EJEMPLOS if e["split"] == s]
              for s in ("train", "val"))
    entrenar(modelo, tok, CFG, tr, va)
    ruta = MODELOS / ("adaptador_" + CFG["nombre"])
    modelo.save_pretrained(ruta)
    tok.save_pretrained(ruta)
    print("Adaptador guardado en", ruta)


if __name__ == "__main__":
    main()
