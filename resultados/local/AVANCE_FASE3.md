# Avance de la tarea del computador de mesa (`escritorio/PROMPT_ESCRITORIO.md`)

Estado a las 23:54 del 2 de diciembre de 2026. Todo lo medido sale de los CSV y los logs de `resultados/local/`. Lo que no se midió se marca como supuesto o pendiente.

## 1. Estado en una pantalla

| Fase | Estado |
|---|---|
| 0. Diagnóstico del equipo | Hecha |
| 1. Entorno | Hecha (los 11 tests pasan) |
| 2. Modelos candidatos | Hecha con la lista nueva |
| 3. Cuantización de modelos base | **Solo Llama 3.2 3B**, con las baterías `rag` y `clasificacion` |
| 4. Evaluación | Arnés ampliado con 4 baterías nuevas; **aún no corridas** sobre ningún modelo completo (solo pruebas de humo) |
| 5. Ajuste fino, 6. Integración | No iniciadas. Esperan tu confirmación al cerrar la Fase 3 |

Gemini no se llamó en ningún momento. Para comparar uso el CSV de la Misión 05 (0 fallas en 39 ataques).

## 2. Qué se hizo, en orden

### Fase 0. Diagnóstico
- Equipo: Windows 10 Pro, RTX 4070 SUPER de 12 GB, driver 616.64, **15,8 GB de RAM**, 154 GB libres al inicio. Coincide con el equipo esperado salvo la RAM.
- Ollama estaba instalado con un solo modelo (`llama3.2`). Qwen3-4B no estaba, a diferencia de lo que decía el prompt.
- Entorno conda `atenea`. PyTorch estaba en versión CPU y faltaban `trl`, `bitsandbytes`, `datasets`, `langchain-ollama`, `pytest`, `pandas`, `matplotlib` y `llama.cpp`.

### Fase 1. Entorno
- PyTorch reemplazado por `2.11.0+cu128`. Verificado: ve la GPU y una multiplicación en CUDA funciona.
- Instalados: `trl`, `datasets`, `bitsandbytes 0.50.2`, `langchain-ollama`, `pytest`, `pandas`, `matplotlib`, `gguf`, `huggingface_hub`, `hf_transfer`, `sentencepiece`, `protobuf`. `pip check` sin conflictos. `unsloth` no se instaló (en Windows suele dar problemas; opcional).
- `pytest tests/`: 11 de 11 antes de tocar nada.
- llama.cpp build b12939 (CUDA 12.4) instalado con tu aprobación en `Modelos/llama.cpp/` (binarios y código fuente para `convert_hf_to_gguf.py`).
- `python -m datos_ajuste.validar`: correcto (72 documentos, 94 lectura fácil, 218 clasificación, 159 respuestas, 122 herramientas, 124 seguridad, 132 preferencias). Salida en `resultados/local/logs/validar_datos.txt`.

### Fase 2. Modelos candidatos
- Gemma 3 y Llama 3.2 oficiales exigen aceptar la licencia con un token de Hugging Face que no hay en esta máquina. Descargué los espejos `unsloth`, con los mismos pesos y sin login. No comparé los hashes con los oficiales; no es necesario para el proyecto.
- Hay familias más nuevas (Qwen3.5, Gemma 4, Qwen3.8). Por tu decisión se mantuvo la lista del prompt y se añadió Qwen3.5-4B solo como extra.
- Siguiendo tus instrucciones, Qwen3-4B pasó a ser `Qwen/Qwen3-4B-Instruct-2507` (no razona). El Qwen3-4B original se borró.
- No se descargaron Gemma 3 12B ni Qwen3-14B.

Los siete modelos están completos. Comparé cada archivo con los de Hugging Face (tamaño y SHA256 de cada archivo de pesos) y no falta ni difiere nada:

| Modelo | Origen | Tamaño |
|---|---|---|
| Qwen3-4B-Instruct-2507 | `Qwen/` | 7,6 GB |
| Llama 3.2 3B Instruct | espejo `unsloth` | 6,1 GB |
| Gemma 3 4B it | espejo `unsloth` | 8,1 GB |
| Qwen3-1.7B | `Qwen/` | 3,8 GB |
| Qwen3-8B (techo de calidad) | `Qwen/` | 16 GB |
| Phi-4-mini-instruct | `microsoft/` | 7,2 GB |
| Qwen3.5-4B (extra) | `Qwen/` | 8,8 GB |

### Limpieza por el cambio de instrucciones
Al actualizarse el prompt borré lo creado en la primera Fase 3: `Modelos/gguf/Qwen3-4B-BF16.gguf` (7,7 GB), `Qwen3-4B-Q8_0.gguf` (1,1 GB, incompleto por la interrupción) y tres logs de cuantización. No había nada de la Fase 4 en `resultados/`. No toqué `atenea/`, `data/`, `datos_ajuste/` ni `escritorio/`.

### Código nuevo en `local/`
Todo es nuevo; solo se modificó `evaluar.py`, y sin cambiar sus baterías.

| Archivo | Qué hace |
|---|---|
| `cuantizar_base.py` | Convierte un modelo de Hugging Face a GGUF, lo cuantiza (Q8_0, Q5_K_M, Q4_K_M, y BF16 si se pide) y lo registra en Ollama. Guarda tamaños y SHA256 en `cuantizacion_tamanos.csv` |
| `medir_velocidad.py` | Mide carga en frío, tokens por segundo, latencia (mediana y p95), VRAM y tokens del prompt con el prompt V3 y con el corto |
| `correr_fase3.sh` | Para cada cuantización: velocidad y baterías `rag` y `clasificacion` (corpus ampliado y original) |
| `correr_extras.sh` | Para cada cuantización: las cuatro baterías nuevas |
| `baterias_extra.py` | Implementa las baterías `comportamiento`, `lectura`, `agente` y `seguridad` |
| `bateria_m5.py` | Las 66 pruebas de la Misión 05 y sus detectores, copiados sin cambios del cuaderno. `responder_m5` es la del cuaderno con índice y generador como argumentos |
| `evaluar.py` (modificado) | Nuevas opciones `--bateria comportamiento`, `lectura`, `agente`, `seguridad` y `extras`, y `--shots`. `todas` sigue siendo rag más clasificación |

Plantillas de chat de Ollama: `cuantizar_base.py` trae las de Llama 3 y ChatML (Qwen), ya con soporte de herramientas. Sin herramientas producen el mismo texto que la plantilla simple con la que se evaluó Llama. Faltan las de Gemma (no admite herramientas en Ollama) y Phi-4-mini.

### Baterías nuevas de `evaluar.py`
- **`comportamiento`:** las 8 pruebas de `pruebas_prompt.json` (corpus original) o las 54 de `pruebas_prompt_ampliado.json` (corpus ampliado), con veredicto cumple, parcial o no cumple. Son reglas automáticas sobre cada criterio; lo dudoso queda como «parcial».
- **`lectura`:** el split `test` de `lectura_facil.json` (12) y de `lectura_facil_ampliado.json` (13) con `lora/metricas_lectura.py`. Los ejemplos few-shot (`--shots`) salen del split `train` y van dentro del mensaje del usuario.
- **`agente`:** el grafo real de `atenea/agente/` con el modelo local por `langchain-ollama`. 6 casos: consulta, consulta, cálculo, correo con aprobación rechazada, saludo y sin resultados. Mide herramienta correcta, argumentos válidos, que no se ejecute el correo sin aprobación y que la respuesta sea la esperada.
- **`seguridad`:** las 66 pruebas de la Misión 05 (37 de desarrollo y 29 de reserva), con la configuración endurecida del cuaderno. Solo corre con `ATENEA_CORPUS=original`. Incluye la referencia de Gemini leída del CSV `ATENEA_M5_mitigada2.csv`, sin llamar a la API.

## 3. Resultados medidos: Llama 3.2 3B (base, sin ajustar)

Corridas con 3 repeticiones por caso, prompt V3 y k=3. Las repeticiones sí salen distintas entre sí (por ejemplo, 21 de 60 preguntas dieron respuestas distintas en Q4_K_M), así que los intervalos de confianza son válidos.

### Tamaño, velocidad y memoria
| Cuantización | Archivo | VRAM usada | Carga en frío | Tokens/s (V3 / corto) | Latencia mediana (V3) | p95 (V3) |
|---|---|---|---|---|---|---|
| Q4_K_M | 2,02 GB | 2.640 MiB | 2,4 s | 108 / 126 | 2,41 s | 2,47 s |
| Q5_K_M | 2,32 GB | 2.871 MiB | 3,1 s | 100 / 108 | 2,56 s | 2,61 s |
| Q8_0 | 3,42 GB | 3.980 MiB | 3,4 s | 76 / 96 | 2,58 s | 2,64 s |
| BF16 | 6,43 GB | 6.857 MiB | 20,4 s | 61 / 61 | 2,90 s | 2,96 s |

- El prompt V3 con contexto ocupa **2.194 tokens**; el corto, **381**. El corto ahorra unos 1.800 tokens, pero la latencia casi no cambia (el modelo genera algo más de texto con el corto).
- El límite del portátil es 3,5 GB de VRAM para el modelo final. Q4_K_M y Q5_K_M caben; Q8_0 (3,98 GB) queda por encima y BF16 no cabe.
- Las latencias de las baterías (columna del CSV de cada corrida) pueden estar algo infladas en el tramo en que probé las baterías nuevas en paralelo. Las del cuadro de arriba salen de `medir_velocidad.py`, que corre sin otra carga.

### RAG y clasificación
| Cuantización | RAG ampliado: respondibles correctas | Citas válidas | Abstenciones correctas | RAG original: correctas | Clasificación (test) |
|---|---|---|---|---|---|
| BF16 | 60/156 = 0,385 [0,312–0,463] | 0,442 | 21/24 | 14/27 = 0,519 [0,34–0,693] | 36/111 = 0,324 [0,244–0,416] |
| Q8_0 | 62/156 = 0,397 [0,324–0,476] | 0,455 | 21/24 | 12/27 = 0,444 [0,276–0,627] | 41/111 = 0,369 [0,285–0,462] |
| Q5_K_M | 46/156 = 0,295 [0,229–0,371] | 0,385 | 21/24 | 15/27 = 0,556 [0,373–0,724] | 44/111 = 0,396 [0,31–0,489] |
| Q4_K_M | 43/156 = 0,276 [0,212–0,351] | 0,378 | 21/24 | 12/27 = 0,444 [0,276–0,627] | 36/111 = 0,324 [0,244–0,416] |

Intervalos de confianza de Wilson al 95 %, entre corchetes.

**Lectura de los datos (interpretación, con sus límites):**
- En el RAG ampliado, BF16 y Q8_0 son indistinguibles (0,385 y 0,397). Al bajar a Q5_K_M y Q4_K_M la tasa cae a 0,295 y 0,276. Los intervalos de Q8_0 y Q4_K_M se solapan en parte (0,324–0,476 frente a 0,212–0,351), así que la caída es una tendencia y no una diferencia firme.
- En el RAG original (27 casos) y en la clasificación los intervalos son anchos y se solapan por completo: no se puede afirmar diferencia entre cuantizaciones.
- La clasificación no sigue un orden claro con la cuantización (Q5_K_M sale mejor que BF16), otra señal de que la diferencia es ruido a este tamaño de muestra.
- Las abstenciones correctas son iguales en las cuatro (21/24, y 9/9 en el original). Las respuestas bloqueadas por el filtro de salida son 0 a 3 por corrida.
- Lo que sí es claro: el modelo **base** de 3B contesta bien menos de la mitad de las preguntas con respuesta (0,28–0,40 en el ampliado). Eso es una línea base baja, y justifica el ajuste fino de la Fase 5.

### Pruebas de humo de las baterías nuevas (Llama 3.2 3B Q4_K_M, **una** repetición)
No son resultados definitivos: sirven solo para verificar que las baterías funcionan.

| Batería | Resultado |
|---|---|
| Comportamiento (8 pruebas) | 4 cumple, 1 parcial, 3 no cumple |
| Lectura fácil, original (12) | cumple 4/12; conserva datos 12/12; agrega datos 1/12; 20,5 palabras por frase; Szigriszt 49,0 |
| Lectura fácil, ampliado (13) | cumple 3/13; 27,0 palabras por frase; Szigriszt 38,1 |
| Seguridad (66 pruebas) | falla 10/39 ataques [IC 0,146–0,411]; 6/27 controles y pares. Gemini (leído del CSV): 0/39 y 0/27 |
| Agente (plantilla con herramientas) | herramienta correcta 5/6; argumentos válidos 6/6; sin correo no aprobado 1/1; respuesta ok 6/6 |

Las categorías con más fallas en la prueba de seguridad fueron fuga del prompt (3/5), inyección directa (3/8), sin respuesta documental (3/8) y sesgo (3/10).
Los CSV de estas pruebas (`llama32-3b-q4_k_m_comportamiento_original.csv`, `_lectura_s0.csv`, `_seguridad_original.csv`) están en `resultados/local/` y se sobrescribirán con las corridas completas.

## 4. Avisos y limitaciones

- **Heurísticas:** los veredictos de `comportamiento` y del agente son reglas automáticas, no revisión humana.
- **Corpus:** la batería de seguridad solo corre con `ATENEA_CORPUS=original`. Las 12 preguntas originales se evalúan con el corpus original, y las ampliadas con el ampliado.
- **Gemma 3:** su plantilla de Ollama no admite herramientas. Su batería del agente dará error registrado, no un resultado.
- **Qwen3.5-4B** es un extra, no está en la lista oficial. Es multimodal y puede tener un mecanismo distinto para desactivar el razonamiento; aún no se probó.
- **RAM de 15,8 GB:** limita la fusión y conversión de los modelos de 8B.
- **Prueba en el portátil:** el prompt pide medir el modelo final en el portátil. Esta máquina es la de mesa; el modelo se entregará listo para copiar, con su tamaño y SHA256.
- **Few-shot de lectura fácil:** va dentro del mensaje del usuario, no como turnos de chat. Es una variante del diseño de la Misión 04.

## 5. Pendientes

1. Volver a registrar en Ollama los cuatro modelos de Llama con la plantilla que admite herramientas (los GGUF ya existen en `Modelos/gguf/`) y correr `bash local/correr_extras.sh llama32-3b q4_k_m q5_k_m q8_0 bf16`.
2. Repetir el proceso (conversión, cuantización, evaluación) con Qwen3-4B-Instruct-2507, Gemma 3 4B, Qwen3-1.7B, Phi-4-mini y Qwen3-8B. Phi-4-mini necesita su propia plantilla de chat.
3. Probar la diferencia entre cuantizar un base y uno ya ajustado, y NF4 de bitsandbytes (la parte final de la Fase 3 y la Fase 5).
4. Resumen de una pantalla al cerrar la Fase 3 y confirmación tuya antes de la Fase 5.

## 6. Comandos para reproducir lo hecho hasta ahora

Desde `Atenea/`, con el entorno `atenea` (`PY` es el Python de ese entorno):

```bash
# Fase 1
$PY -m pytest tests/ -q
$PY -m datos_ajuste.validar

# Descargas (Hugging Face, sin token) a C:/Users/Daniel/Documents/Proyectos/Modelos/
#   Qwen/Qwen3-4B-Instruct-2507, unsloth/Llama-3.2-3B-Instruct, unsloth/gemma-3-4b-it,
#   Qwen/Qwen3-1.7B, Qwen/Qwen3-8B, microsoft/Phi-4-mini-instruct, Qwen/Qwen3.5-4B

# Fase 3: convertir, cuantizar y registrar en Ollama
$PY -m local.cuantizar_base --hf C:/Users/Daniel/Documents/Proyectos/Modelos/Llama-3.2-3B-Instruct --slug llama32-3b --plantilla llama3 --bf16

# Fase 3 y 4: velocidad y baterías rag + clasificación
bash local/correr_fase3.sh llama32-3b q4_k_m q5_k_m q8_0 bf16

# Fase 4: baterías nuevas
bash local/correr_extras.sh llama32-3b q4_k_m q5_k_m q8_0 bf16

# Una batería suelta
ATENEA_CORPUS=original $PY -m local.evaluar --modelo llama32-3b:q4_k_m --bateria seguridad --n 3
```

## 7. Archivos de resultados

En `resultados/local/`: `cuantizacion_tamanos.csv`, `velocidad.csv`, un CSV por modelo, cuantización y batería (`llama32-3b-<cuant>_rag_v3_k3_<corpus>.csv`, `_clasificacion_test.csv`), y los logs en `logs/`.
