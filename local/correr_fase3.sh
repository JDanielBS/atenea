#!/bin/bash
# Fase 3: mide velocidad y corre rag + clasificacion para cada cuantización de un modelo base ya registrado en Ollama.
# Uso (desde Atenea/):  bash local/correr_fase3.sh llama32-3b q4_k_m q5_k_m q8_0 bf16
PY=${PY:-/c/Users/Daniel/anaconda3/envs/atenea/python.exe}
slug=$1; shift
mkdir -p resultados/local/logs
fallos=0
paso() { log=$1; shift; "$@" > "resultados/local/logs/$log" 2>&1 || { echo "FALLO $log (ver el log)"; fallos=1; }; }
for q in "$@"; do
  m="$slug:$q"; echo "=== $m $(date +%T)"
  paso "vel_${slug}_$q.log" $PY -m local.medir_velocidad --modelo "$m" --n 5
  ATENEA_CORPUS=ampliado paso "eval_${slug}_${q}_ampliado.log" $PY -m local.evaluar --modelo "$m" --bateria todas --n 3
  ATENEA_CORPUS=original paso "eval_${slug}_${q}_original.log" $PY -m local.evaluar --modelo "$m" --bateria rag --n 3
  ollama stop "$m" >/dev/null 2>&1
done
echo "=== fin $slug $(date +%T)"
exit $fallos
