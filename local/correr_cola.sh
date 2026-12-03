#!/bin/bash
# Cola de las fases 3 y 4 para todos los modelos base, uno a la vez. Es reanudable: salta los modelos con marca .hecho_<slug>.
# Uso (desde Atenea/):  bash local/correr_cola.sh >> resultados/local/logs_cola.txt 2>&1
# Al terminar un modelo borra sus GGUF intermedios y deja en Ollama solo Q4_K_M (todo lo borrado se regenera con cuantizar_base.py).
PY=${PY:-/c/Users/Daniel/anaconda3/envs/atenea/python.exe}
export PY
M=C:/Users/Daniel/Documents/Proyectos/Modelos
mkdir -p resultados/local/logs

modelo() { # slug carpeta plantilla bf16(si|no) min_GB_libres
  slug=$1; dir=$2; plantilla=$3; bf16=$4; min=$5
  marca="resultados/local/logs/.hecho_$slug"
  [ -f "$marca" ] && return
  echo "######## $slug $(date '+%F %T')"
  quants="q4_k_m q5_k_m q8_0"; extra=""
  [ "$bf16" = si ] && { quants="$quants bf16"; extra="--bf16"; }
  if ! ollama show "$slug:q4_k_m" >/dev/null 2>&1 || ! ollama show "$slug:q8_0" >/dev/null 2>&1; then
    libres=$(df -BG --output=avail /c | tail -1 | tr -dc 0-9)
    [ "$libres" -lt "$min" ] && { echo "FALLO $slug: quedan $libres GB libres y se necesitan $min"; return; }
    if ! $PY -m local.cuantizar_base --hf "$M/$dir" --slug "$slug" --plantilla "$plantilla" $extra > "resultados/local/logs/cuantizar_$slug.log" 2>&1; then
      echo "FALLO cuantizar $slug:"; tail -5 "resultados/local/logs/cuantizar_$slug.log"; rm -f $M/gguf/$slug-*.gguf; return
    fi
  fi
  rm -f $M/gguf/$slug-*.gguf
  if ! $PY -m local.humo "$slug:q4_k_m" > "resultados/local/logs/humo_$slug.log" 2>&1; then
    echo "FALLO humo $slug:"; tail -4 "resultados/local/logs/humo_$slug.log"; return
  fi
  ok=1
  bash local/correr_fase3.sh "$slug" $quants || ok=0
  bash local/correr_extras.sh "$slug" $quants || ok=0
  for q in bf16 q8_0 q5_k_m; do ollama rm "$slug:$q" >/dev/null 2>&1; done
  [ $ok = 1 ] && touch "$marca"
  echo "######## fin $slug (sin fallos: $ok) $(date '+%F %T')"
}

modelo qwen-3-4b-2507 Qwen3-4B-Instruct-2507 chatml si 40

# Llama 3.2 3B: la Fase 3 ya está hecha; faltan las baterías nuevas.
if [ ! -f resultados/local/logs/.hecho_llama32-3b ]; then
  if bash local/correr_extras.sh llama32-3b q4_k_m q5_k_m q8_0 bf16; then touch resultados/local/logs/.hecho_llama32-3b; fi
  for q in bf16 q8_0 q5_k_m; do ollama rm "llama32-3b:$q" >/dev/null 2>&1; done
fi

modelo gemma3-4b gemma-3-4b-it gemma si 42
modelo qwen3-1.7b Qwen3-1.7B chatml_sin_pensar si 22
modelo phi4-mini Phi-4-mini-instruct phi4mini si 38
modelo qwen3-8b Qwen3-8B chatml_sin_pensar no 60
modelo qwen-35-4b Qwen3.5-4B chatml_sin_pensar si 45
echo "######## COLA TERMINADA $(date '+%F %T')"
