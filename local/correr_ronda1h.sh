#!/bin/bash
# Ronda de 1 hora: Q4_K_M de la biblioteca de Ollama (no la cuantización propia), corpus ampliado, prompt V3, k=3, n=1.
# Dos modelos en paralelo (comparten GPU): las latencias de esta ronda no son válidas.
PY=${PY:-/c/Users/Daniel/anaconda3/envs/atenea/python.exe}
export ATENEA_CORPUS=ampliado PYTHONIOENCODING=utf-8
L=resultados/local/logs
correr() { # modelo
  for b in rag clasificacion agente; do
    echo "== $1 $b $(date +%T)"
    $PY -m local.evaluar --modelo "$1" --bateria $b --n 1 > "$L/ronda1h_${1/:/-}_$b.log" 2>&1 || echo "FALLO $1 $b (ver log)"
  done
  ollama stop "$1" >/dev/null 2>&1
}
echo "######## ronda 1h $(date '+%F %T')"
correr qwen-3-4b-2507-lib:q4_k_m & A=$!
{ correr gemma3-4b-lib:q4_k_m; correr qwen3-1.7b-lib:q4_k_m; } & B=$!
wait $A $B
# Llama ya tiene rag y clasificación; solo le falta el agente con el corpus ampliado (cuantización propia)
echo "== llama32-3b:q4_k_m agente $(date +%T)"
$PY -m local.evaluar --modelo llama32-3b:q4_k_m --bateria agente --n 1 > $L/ronda1h_llama32-3b-q4_k_m_agente.log 2>&1 || echo "FALLO llama agente"
echo "######## RONDA TERMINADA $(date '+%F %T')"
