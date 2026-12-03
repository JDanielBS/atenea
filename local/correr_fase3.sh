#!/bin/bash
# Fase 3/4: mide velocidad y corre las baterías de evaluar.py para cada cuantización de un modelo base ya registrado en Ollama.
# Uso (desde Atenea/):  bash local/correr_fase3.sh llama32-3b bf16 q8_0 q5_k_m q4_k_m
PY=${PY:-/c/Users/Daniel/anaconda3/envs/atenea/python.exe}
slug=$1; shift
mkdir -p resultados/local/logs
for q in "$@"; do
  m="$slug:$q"; echo "=== $m $(date +%T)"
  $PY -m local.medir_velocidad --modelo "$m" --n 5 > "resultados/local/logs/vel_${slug}_$q.log" 2>&1
  ATENEA_CORPUS=ampliado $PY -m local.evaluar --modelo "$m" --bateria todas --n 3 > "resultados/local/logs/eval_${slug}_${q}_ampliado.log" 2>&1
  ATENEA_CORPUS=original $PY -m local.evaluar --modelo "$m" --bateria rag --n 3 > "resultados/local/logs/eval_${slug}_${q}_original.log" 2>&1
  ollama stop "$m" >/dev/null 2>&1
done
echo "=== fin $slug $(date +%T)"
