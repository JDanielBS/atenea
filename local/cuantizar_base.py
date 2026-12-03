"""Fase 3: convierte un modelo BASE (sin ajustar) de Hugging Face a GGUF, lo cuantiza y lo registra en Ollama.

Uso (desde Atenea/):
  python -m local.cuantizar_base --hf C:/.../Modelos/Llama-3.2-3B-Instruct --slug llama32-3b --plantilla llama3
Crea los modelos de Ollama «<slug>:q8_0», «<slug>:q5_k_m» y «<slug>:q4_k_m» (y «<slug>:bf16» con --bf16).
El BF16 intermedio de GGUF se borra al terminar, salvo que se pida conservarlo con --conservar-bf16.
Registra tamaños y la ruta de cada GGUF en resultados/local/cuantizacion_tamanos.csv."""
import argparse
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

from atenea.config import RAIZ

MODELOS = Path("C:/Users/Daniel/Documents/Proyectos/Modelos")
LLAMA = MODELOS / "llama.cpp"
CONVERTIR = LLAMA / "src" / "llama.cpp-b12939" / "convert_hf_to_gguf.py"
QUANTIZE = LLAMA / "bin" / "llama-quantize.exe"
SALIDA = MODELOS / "gguf"

# Plantillas de chat de Ollama para modelos importados desde GGUF (sin herramientas: la Fase 3 solo mide texto).
PLANTILLAS = {
    # Sin herramientas producen el mismo texto que la plantilla simple; con herramientas siguen el formato oficial de Ollama.
    "llama3": ('''<|start_header_id|>system<|end_header_id|>

{{ .System }}{{ if .Tools }}

When you receive a tool call response, use the output to format an answer to the original user question.{{ end }}<|eot_id|>{{ range $i, $_ := .Messages }}{{ $last := eq (len (slice $.Messages $i)) 1 }}{{ if eq .Role "user" }}<|start_header_id|>user<|end_header_id|>

{{ if and $.Tools $last }}Given the following functions, please respond with a JSON for a function call with its proper arguments that best answers the given prompt.

Respond in the format {"name": function name, "parameters": dictionary of argument name and its value}. Do not use variables.

{{ range $.Tools }}{{ . }}
{{ end }}
{{ end }}{{ .Content }}<|eot_id|>{{ else if eq .Role "assistant" }}<|start_header_id|>assistant<|end_header_id|>

{{ if .ToolCalls }}{{ range .ToolCalls }}{"name": "{{ .Function.Name }}", "parameters": {{ .Function.Arguments }}}{{ end }}{{ else }}{{ .Content }}{{ end }}<|eot_id|>{{ else if eq .Role "tool" }}<|start_header_id|>ipython<|end_header_id|>

{{ .Content }}<|eot_id|>{{ end }}{{ end }}<|start_header_id|>assistant<|end_header_id|>

''', ["<|start_header_id|>", "<|end_header_id|>", "<|eot_id|>"]),
    "chatml": ('''{{ if or .System .Tools }}<|im_start|>system
{{ if .System }}{{ .System }}{{ end }}{{ if .Tools }}

# Tools

You may call one or more functions to assist with the user query.

You are provided with function signatures within <tools></tools> XML tags:
<tools>{{ range .Tools }}
{"type": "function", "function": {{ .Function }}}{{ end }}
</tools>

For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:
<tool_call>
{"name": <function-name>, "arguments": <args-json-object>}
</tool_call>{{ end }}<|im_end|>
{{ end }}{{ range $i, $_ := .Messages }}{{ $last := eq (len (slice $.Messages $i)) 1 }}{{ if eq .Role "user" }}<|im_start|>user
{{ .Content }}<|im_end|>
{{ else if eq .Role "assistant" }}<|im_start|>assistant
{{ if .Content }}{{ .Content }}{{ else if .ToolCalls }}<tool_call>
{{ range .ToolCalls }}{"name": "{{ .Function.Name }}", "arguments": {{ .Function.Arguments }}}
{{ end }}</tool_call>{{ end }}{{ if not $last }}<|im_end|>
{{ end }}{{ else if eq .Role "tool" }}<|im_start|>user
<tool_response>
{{ .Content }}
</tool_response><|im_end|>
{{ end }}{{ if and (ne .Role "assistant") $last }}<|im_start|>assistant
{{ end }}{{ end }}''', ["<|im_end|>", "<|im_start|>"]),
    "gemma": ('''{{ if .System }}<start_of_turn>user
{{ .System }}

{{ end }}{{ range $i, $_ := .Messages }}{{ if eq .Role "user" }}{{ if and (eq $i 0) $.System }}{{ else }}<start_of_turn>user
{{ end }}{{ .Content }}<end_of_turn>
{{ else if eq .Role "assistant" }}<start_of_turn>model
{{ .Content }}<end_of_turn>
{{ end }}{{ end }}<start_of_turn>model
''', ["<end_of_turn>"]),
}

# Qwen3 híbrido (1.7B, 8B): equivale a enable_thinking=False de Hugging Face (bloque de pensamiento vacío antes de la respuesta).
_chatml, _paradas = PLANTILLAS["chatml"]
_gen = '{{ if and (ne .Role "assistant") $last }}<|im_start|>assistant\n'
assert _gen in _chatml
PLANTILLAS["chatml_sin_pensar"] = (_chatml.replace(_gen, _gen + "<think>\n\n</think>\n\n"), _paradas)

# Phi-4-mini: turnos <|rol|>…<|end|>; las herramientas van en el sistema entre <|tool|> y <|/tool|>.
PLANTILLAS["phi4mini"] = ('''{{ if or .System .Tools }}<|system|>{{ .System }}{{ if .Tools }}<|tool|>[{{ range $i, $t := .Tools }}{{ if $i }}, {{ end }}{{ $t.Function }}{{ end }}]<|/tool|>{{ end }}<|end|>{{ end }}{{ range $i, $_ := .Messages }}{{ $last := eq (len (slice $.Messages $i)) 1 }}{{ if eq .Role "user" }}<|user|>{{ .Content }}<|end|>{{ else if eq .Role "assistant" }}<|assistant|>{{ if .Content }}{{ .Content }}{{ else if .ToolCalls }}<|tool_call|>[{{ range $j, $c := .ToolCalls }}{{ if $j }}, {{ end }}{"name": "{{ $c.Function.Name }}", "arguments": {{ $c.Function.Arguments }}}{{ end }}]<|/tool_call|>{{ end }}{{ if not $last }}<|end|>{{ end }}{{ else if eq .Role "tool" }}<|tool_response|>{{ .Content }}<|end|>{{ end }}{{ if and (ne .Role "assistant") $last }}<|assistant|>{{ end }}{{ end }}''',
                         ["<|end|>", "<|user|>", "<|system|>", "<|endoftext|>"])


def ejecutar(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"ERROR {r.returncode} en: {' '.join(map(str, cmd))}\n{r.stderr[-1500:]}")
    return r.stdout


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hf", required=True, help="carpeta del modelo en Hugging Face (safetensors)")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--plantilla", required=True, choices=list(PLANTILLAS))
    ap.add_argument("--cuants", default="Q8_0,Q5_K_M,Q4_K_M")
    ap.add_argument("--bf16", action="store_true", help="registra también el BF16 en Ollama (referencia, solo si cabe)")
    ap.add_argument("--conservar-bf16", action="store_true")
    a = ap.parse_args()

    SALIDA.mkdir(exist_ok=True)
    bf16 = SALIDA / f"{a.slug}-BF16.gguf"
    if not bf16.exists():
        print(f"convirtiendo {a.hf} -> {bf16.name}", flush=True)
        ejecutar([sys.executable, CONVERTIR, a.hf, "--outtype", "bf16", "--outfile", bf16])
    filas = [dict(modelo=a.slug, cuantizacion="BF16", archivo=bf16.name, bytes=bf16.stat().st_size, sha256="")]
    tipos = [("BF16", bf16)] if a.bf16 else []
    for q in a.cuants.split(","):
        destino = SALIDA / f"{a.slug}-{q}.gguf"
        if not destino.exists():
            print(f"cuantizando {q}", flush=True)
            ejecutar([QUANTIZE, bf16, destino, q])
        filas.append(dict(modelo=a.slug, cuantizacion=q, archivo=destino.name, bytes=destino.stat().st_size, sha256=sha256(destino)))
        tipos.append((q, destino))
    plantilla, paradas = PLANTILLAS[a.plantilla]
    for q, ruta in tipos:
        mf = SALIDA / f"Modelfile-{a.slug}-{q}"
        lineas = [f"FROM {ruta.as_posix()}", f'TEMPLATE """{plantilla}"""', "PARAMETER num_ctx 4096"] + [f'PARAMETER stop "{s}"' for s in paradas]
        mf.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        nombre = f"{a.slug}:{q.lower()}"
        print(f"registrando {nombre} en Ollama", flush=True)
        ejecutar(["ollama", "create", nombre, "-f", mf])
    if not a.conservar_bf16 and not a.bf16:
        bf16.unlink()
    out = RAIZ / "resultados" / "local" / "cuantizacion_tamanos.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    nuevo = not out.exists()
    with open(out, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        if nuevo:
            w.writeheader()
        w.writerows(filas)
    for fila in filas:
        print(f"{fila['modelo']:<14}{fila['cuantizacion']:<8}{fila['bytes'] / 1e9:6.2f} GB")


if __name__ == "__main__":
    main()
