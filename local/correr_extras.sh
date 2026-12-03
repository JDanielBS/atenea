#!/bin/bash
# Fase 4: baterías adicionales (comportamiento, lectura fácil, agente, seguridad) para cada cuantización ya registrada en Ollama.
# Uso (desde Atenea/):  bash local/correr_extras.sh llama32-3b q4_k_m q5_k_m q8_0 bf16
PY=${PY:-/c/Users/Daniel/anaconda3/envs/atenea/python.exe}
slug=$1; shift
mkdir -p resultados/local/logs
fallos=0
paso() { log=$1; shift; "$@" > "resultados/local/logs/$log" 2>&1 || { echo "FALLO $log (ver el log)"; fallos=1; }; }
for q in "$@"; do
  m="$slug:$q"; echo "=== extras $m $(date +%T)"
  ATENEA_CORPUS=original paso "extras_${slug}_${q}_original.log" $PY -m local.evaluar --modelo "$m" --bateria extras --n 3
  ATENEA_CORPUS=ampliado paso "comportamiento_${slug}_${q}_ampliado.log" $PY -m local.evaluar --modelo "$m" --bateria comportamiento --n 3
  ollama stop "$m" >/dev/null 2>&1
done
echo "=== fin extras $slug $(date +%T)"
exit $fallos
