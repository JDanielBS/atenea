#!/bin/bash
# Fase 5, alcance mínimo: fusiona, cuantiza a Q4_K_M, registra en Ollama y evalúa base y ajustado con n=1.
# Los dos modelos van en paralelo (misma GPU): las latencias no valen.
set -e
PY=${PY:-/c/Users/Daniel/anaconda3/envs/atenea/python.exe}
export PYTHONIOENCODING=utf-8
M=C:/Users/Daniel/Documents/Proyectos/Modelos
L=resultados/local/logs
BASE=qwen-3-4b-2507-base:q4_k_m
LORA=qwen-3-4b-2507-lora:q4_k_m

echo "== fusionar $(date +%T)"; $PY -m local.ajustar fusionar > $L/fase5_fusionar.log 2>&1
echo "== cuantizar $(date +%T)"
$PY -m local.cuantizar_base --hf $M/qwen-3-4b-2507-lora-fusionado --slug qwen-3-4b-2507-lora --plantilla chatml --cuants Q4_K_M > $L/fase5_cuantizar.log 2>&1
ollama cp qwen-3-4b-2507:q4_k_m $BASE   # mismo modelo base de cuantización propia, con otro nombre para no pisar CSV anteriores
$PY -m local.humo $LORA > $L/fase5_humo.log 2>&1

evaluar() { # modelo
  local m=$1 n=${1/:/-}
  corre() { # corpus nombre args...
    local c=$1 b=$2; shift 2
    ATENEA_CORPUS=$c $PY -m local.evaluar --modelo $m --n 1 "$@" > $L/fase5_${n}_$b.log 2>&1 || echo "FALLO $m $b"
  }
  corre ampliado rag_v3 --bateria rag --sistema v3
  corre ampliado rag_corto --bateria rag --sistema corto
  corre original rag_v3_original --bateria rag --sistema v3
  corre original rag_corto_original --bateria rag --sistema corto
  corre ampliado clasificacion --bateria clasificacion
  corre ampliado agente --bateria agente
  for s in corto v3; do
    ATENEA_CORPUS=ampliado $PY -m local.memorizacion --modelo $m --sistema $s > $L/fase5_${n}_memorizacion_$s.log 2>&1 || echo "FALLO $m memorizacion $s"
  done
}
echo "== evaluar $(date +%T)"
evaluar $BASE & A=$!
evaluar $LORA & B=$!
wait $A $B
ollama stop $BASE >/dev/null 2>&1 || true; ollama stop $LORA >/dev/null 2>&1 || true
echo "######## FASE 5 EVALUADA $(date '+%F %T')"
