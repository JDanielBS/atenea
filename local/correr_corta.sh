#!/bin/bash
# Cola recortada por plazo de entrega. Recortes frente a correr_cola.sh: sin BF16; 1 repetición (el agente mantiene 3);
# baterías extra solo en Q4_K_M; sin Qwen3-1.7B, Phi-4-mini ni Qwen3.5-4B (opcionales). Salta lo que ya tiene CSV.
PY=${PY:-/c/Users/Daniel/anaconda3/envs/atenea/python.exe}
export PY
M=C:/Users/Daniel/Documents/Proyectos/Modelos
R=resultados/local
mkdir -p $R/logs

ev() { # csv_esperado log corpus modelo args...
  csv=$1; log=$2; corpus=$3; m=$4; shift 4
  [ -f "$R/$csv" ] && return
  ATENEA_CORPUS=$corpus $PY -m local.evaluar --modelo "$m" "$@" > "$R/logs/$log" 2>&1 || echo "FALLO $log (ver el log)"
}

fase3() { # slug quant
  m="$1:$2"; t="$1-$2"; echo "== fase3 $m $(date +%T)"
  grep -q "^$m,corto" $R/velocidad.csv 2>/dev/null || $PY -m local.medir_velocidad --modelo "$m" --n 5 > "$R/logs/vel_$t.log" 2>&1 || echo "FALLO velocidad $t"
  ev ${t}_rag_v3_k3_ampliado.csv eval_${t}_rag_ampliado.log ampliado "$m" --bateria rag --n 1
  ev ${t}_clasificacion_test.csv eval_${t}_clasificacion.log ampliado "$m" --bateria clasificacion --n 1
  ev ${t}_rag_v3_k3_original.csv eval_${t}_rag_original.log original "$m" --bateria rag --n 1
  ollama stop "$m" >/dev/null 2>&1
}

extras() { # slug  (solo Q4_K_M)
  m="$1:q4_k_m"; t="$1-q4_k_m"; echo "== extras $m $(date +%T)"
  rm -f $R/${t}_agente_original.csv; [ -f $R/logs/.extras_$1 ] || rm -f $R/${t}_comportamiento_original.csv $R/${t}_lectura_s0.csv $R/${t}_seguridad_original.csv
  ev ${t}_agente_original.csv extras_${t}_agente.log original "$m" --bateria agente --n 3
  ev ${t}_comportamiento_original.csv extras_${t}_comportamiento.log original "$m" --bateria comportamiento --n 1
  ev ${t}_comportamiento_ampliado.csv extras_${t}_comportamiento_ampliado.log ampliado "$m" --bateria comportamiento --n 1
  ev ${t}_lectura_s0.csv extras_${t}_lectura_s0.log original "$m" --bateria lectura --n 1
  ev ${t}_lectura_s3.csv extras_${t}_lectura_s3.log original "$m" --bateria lectura --n 1 --shots 3
  ev ${t}_seguridad_original.csv extras_${t}_seguridad.log original "$m" --bateria seguridad --n 1
  touch $R/logs/.extras_$1; ollama stop "$m" >/dev/null 2>&1
}

preparar() { # slug carpeta plantilla
  if ! ollama show "$1:q4_k_m" >/dev/null 2>&1 || ! ollama show "$1:q8_0" >/dev/null 2>&1; then
    $PY -m local.cuantizar_base --hf "$M/$2" --slug "$1" --plantilla "$3" > "$R/logs/cuantizar_$1.log" 2>&1 || { echo "FALLO cuantizar $1"; tail -5 "$R/logs/cuantizar_$1.log"; rm -f $M/gguf/$1-*.gguf; return 1; }
  fi
  rm -f $M/gguf/$1-*.gguf
  $PY -m local.humo "$1:q4_k_m" > "$R/logs/humo_$1.log" 2>&1 || { echo "FALLO humo $1"; tail -4 "$R/logs/humo_$1.log"; return 1; }
}

completo() { # slug
  for q in q4_k_m q5_k_m q8_0; do fase3 $1 $q; done
  extras $1
  for q in bf16 q8_0 q5_k_m; do ollama rm "$1:$q" >/dev/null 2>&1; done
  echo "######## fin $1 $(date '+%F %T')"
}

echo "######## cola corta $(date '+%F %T')"
ollama rm qwen-3-4b-2507:bf16 >/dev/null 2>&1
completo qwen-3-4b-2507
extras llama32-3b; for q in bf16 q8_0 q5_k_m; do ollama rm "llama32-3b:$q" >/dev/null 2>&1; done; echo "######## fin llama32-3b $(date +%T)"
preparar gemma3-4b gemma-3-4b-it gemma && completo gemma3-4b
preparar qwen3-8b Qwen3-8B chatml_sin_pensar && completo qwen3-8b
echo "######## COLA CORTA TERMINADA $(date '+%F %T')"
