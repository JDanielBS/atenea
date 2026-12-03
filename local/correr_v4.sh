#!/bin/bash
# Prompt V4 (commit 2abb8e9): RAG ampliado y original, y agente con el grafo nuevo. Modelo base y ajustado en paralelo, n=1.
PY=${PY:-/c/Users/Daniel/anaconda3/envs/atenea/python.exe}
export PYTHONIOENCODING=utf-8
L=resultados/local/logs
evaluar() {
  local m=$1 n=${1/:/-}
  corre() { local c=$1 b=$2; shift 2
    ATENEA_CORPUS=$c $PY -m local.evaluar --modelo $m --n 1 "$@" > $L/v4_${n}_$b.log 2>&1 || echo "FALLO $m $b"; echo "$n $b $(date +%T)"; }
  corre ampliado rag --bateria rag --sistema v4
  corre original rag_original --bateria rag --sistema v4
  corre ampliado agente --bateria agente
  [ -f resultados/local/${n}_agente_ampliado.csv ] && mv resultados/local/${n}_agente_ampliado.csv resultados/local/${n}_agente_ampliado_v4.csv
  ollama stop $m >/dev/null 2>&1
}
echo "######## V4 $(date '+%F %T')"
evaluar qwen-3-4b-2507-base:q4_k_m & A=$!
evaluar qwen-3-4b-2507-lora:q4_k_m & B=$!
wait $A $B
echo "######## V4 TERMINADA $(date '+%F %T')"
