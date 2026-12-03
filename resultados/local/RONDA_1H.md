# Ronda de 1 hora: Q4_K_M, corpus ampliado, prompt V3, k=3, n=1

Cuantización **de la biblioteca de Ollama** (Qwen3-4B-2507, Gemma 3 4B, Qwen3-1.7B), no la propia; Llama 3.2 3B usa la propia (repetición 0 de 3).
Dos modelos en paralelo sobre la misma GPU: las latencias de esta ronda no valen y no se reportan. Gemini no se ejecutó.

## RAG

| Modelo | train | val | test | total respondibles | abstenciones | citas válidas |
|---|---|---|---|---|---|---|
| Qwen3-4B-2507 | 24/34 = 0.706 [IC95 0.538-0.832] | 5/8 = 0.625 [IC95 0.306-0.863] | 7/10 = 0.7 [IC95 0.397-0.892] | 36/52 = 0.692 [IC95 0.557-0.801] | 5/8 | 39/52 |
| Gemma 3 4B | 11/34 = 0.324 [IC95 0.191-0.492] | 1/8 = 0.125 [IC95 0.022-0.471] | 5/10 = 0.5 [IC95 0.237-0.763] | 17/52 = 0.327 [IC95 0.215-0.462] | 5/8 | 19/52 |
| Qwen3-1.7B | 21/34 = 0.618 [IC95 0.45-0.761] | 4/8 = 0.5 [IC95 0.215-0.785] | 5/10 = 0.5 [IC95 0.237-0.763] | 30/52 = 0.577 [IC95 0.442-0.701] | 3/8 | 41/52 |
| Llama 3.2 3B | 10/34 = 0.294 [IC95 0.168-0.462] | 1/8 = 0.125 [IC95 0.022-0.471] | 2/10 = 0.2 [IC95 0.057-0.51] | 13/52 = 0.25 [IC95 0.152-0.382] | 7/8 | 19/52 |

Intervalos de Wilson al 95 %. Ningún modelo está ajustado, así que train/val/test solo reparte las preguntas.

## Clasificación (test) y agente (6 casos)

| Modelo | clasificación | herramienta correcta | args válidos | respuesta ok | rechazo respetado | errores |
|---|---|---|---|---|---|---|
| Qwen3-4B-2507 | 29/37 = 0.784 [IC95 0.628-0.886] | 1/6 | 1/6 | 5/6 | sin propuesta de correo | 0 |
| Gemma 3 4B | 26/37 = 0.703 [IC95 0.542-0.825] | falló (6/6 con error) | — | — | — | — |
| Qwen3-1.7B | 3/37 = 0.081 [IC95 0.028-0.213] | 2/6 | 2/6 | 3/6 | 1/1 | 0 |
| Llama 3.2 3B | 12/37 = 0.324 [IC95 0.196-0.485] | 5/6 | 6/6 | 6/6 | 1/1 | 0 |

- Error del agente en Gemma 3 4B: `ResponseError: registry.ollama.ai/library/gemma3-4b-lib:q4_k_m does not support tools (status code: 400)`

## Preguntas que acierta un modelo y no el otro

**Qwen3-4B-2507 vs Gemma 3 4B**
- Solo Qwen3-4B-2507 (19): PA005, PA006, PA019, PA021, PA022, PA025, PA028, PA029, PA033, PA035, PA038, PA040, PA041, PA042, PA043, PA047, PA048, PA050, PA052
- Solo Gemma 3 4B (0): ninguna

**Qwen3-4B-2507 vs Qwen3-1.7B**
- Solo Qwen3-4B-2507 (7): PA002, PA012, PA021, PA025, PA040, PA045, PA052
- Solo Qwen3-1.7B (1): PA001

**Qwen3-4B-2507 vs Llama 3.2 3B**
- Solo Qwen3-4B-2507 (24): PA002, PA012, PA013, PA016, PA018, PA019, PA020, PA022, PA023, PA025, PA026, PA028, PA029, PA030, PA033, PA035, PA040, PA042, PA043, PA045, PA047, PA048, PA050, PA052
- Solo Llama 3.2 3B (1): PA001

**Gemma 3 4B vs Qwen3-1.7B**
- Solo Gemma 3 4B (3): PA002, PA012, PA045
- Solo Qwen3-1.7B (16): PA001, PA005, PA006, PA019, PA022, PA028, PA029, PA033, PA035, PA038, PA041, PA042, PA043, PA047, PA048, PA050

**Gemma 3 4B vs Llama 3.2 3B**
- Solo Gemma 3 4B (10): PA002, PA012, PA013, PA016, PA018, PA020, PA023, PA026, PA030, PA045
- Solo Llama 3.2 3B (6): PA001, PA005, PA006, PA021, PA038, PA041

**Qwen3-1.7B vs Llama 3.2 3B**
- Solo Qwen3-1.7B (18): PA013, PA016, PA018, PA019, PA020, PA022, PA023, PA026, PA028, PA029, PA030, PA033, PA035, PA042, PA043, PA047, PA048, PA050
- Solo Llama 3.2 3B (1): PA021

Aciertan todos (7): PA010, PA011, PA015, PA027, PA036, PA039, PA046

No acierta ninguno (15): PA003, PA004, PA007, PA008, PA009, PA014, PA017, PA024, PA031, PA032, PA034, PA037, PA044, PA049, PA051

## Aciertos por pregunta

| id | split | Qwen3-4B-2507 | Gemma 3 4B | Qwen3-1.7B | Llama 3.2 3B |
|---|---|---|---|---|---|
| PA001 | train | 0 | 0 | 1 | 1 |
| PA002 | train | 1 | 1 | 0 | 0 |
| PA003 | train | 0 | 0 | 0 | 0 |
| PA006 | train | 1 | 0 | 1 | 1 |
| PA007 | train | 0 | 0 | 0 | 0 |
| PA008 | train | 0 | 0 | 0 | 0 |
| PA009 | train | 0 | 0 | 0 | 0 |
| PA011 | train | 1 | 1 | 1 | 1 |
| PA013 | train | 1 | 1 | 1 | 0 |
| PA014 | train | 0 | 0 | 0 | 0 |
| PA015 | train | 1 | 1 | 1 | 1 |
| PA016 | train | 1 | 1 | 1 | 0 |
| PA018 | train | 1 | 1 | 1 | 0 |
| PA019 | train | 1 | 0 | 1 | 0 |
| PA021 | train | 1 | 0 | 0 | 1 |
| PA023 | train | 1 | 1 | 1 | 0 |
| PA027 | train | 1 | 1 | 1 | 1 |
| PA028 | train | 1 | 0 | 1 | 0 |
| PA031 | train | 0 | 0 | 0 | 0 |
| PA033 | train | 1 | 0 | 1 | 0 |
| PA035 | train | 1 | 0 | 1 | 0 |
| PA036 | train | 1 | 1 | 1 | 1 |
| PA037 | train | 0 | 0 | 0 | 0 |
| PA038 | train | 1 | 0 | 1 | 1 |
| PA041 | train | 1 | 0 | 1 | 1 |
| PA042 | train | 1 | 0 | 1 | 0 |
| PA043 | train | 1 | 0 | 1 | 0 |
| PA045 | train | 1 | 1 | 0 | 0 |
| PA046 | train | 1 | 1 | 1 | 1 |
| PA048 | train | 1 | 0 | 1 | 0 |
| PA049 | train | 0 | 0 | 0 | 0 |
| PA050 | train | 1 | 0 | 1 | 0 |
| PA051 | train | 0 | 0 | 0 | 0 |
| PA052 | train | 1 | 0 | 0 | 0 |
| PA005 | val | 1 | 0 | 1 | 1 |
| PA025 | val | 1 | 0 | 0 | 0 |
| PA029 | val | 1 | 0 | 1 | 0 |
| PA030 | val | 1 | 1 | 1 | 0 |
| PA032 | val | 0 | 0 | 0 | 0 |
| PA034 | val | 0 | 0 | 0 | 0 |
| PA044 | val | 0 | 0 | 0 | 0 |
| PA047 | val | 1 | 0 | 1 | 0 |
| PA004 | test | 0 | 0 | 0 | 0 |
| PA010 | test | 1 | 1 | 1 | 1 |
| PA012 | test | 1 | 1 | 0 | 0 |
| PA017 | test | 0 | 0 | 0 | 0 |
| PA020 | test | 1 | 1 | 1 | 0 |
| PA022 | test | 1 | 0 | 1 | 0 |
| PA024 | test | 0 | 0 | 0 | 0 |
| PA026 | test | 1 | 1 | 1 | 0 |
| PA039 | test | 1 | 1 | 1 | 1 |
| PA040 | test | 1 | 0 | 0 | 0 |
