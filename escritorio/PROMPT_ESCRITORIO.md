# Prompt para el agente del computador de mesa

Copia en el computador de mesa la carpeta `Microcredenciales IA/Atenea` completa y la carpeta `Microcredenciales IA/Decisiones`. Abre un agente de código en `Atenea/` y pégale todo lo que está debajo de la línea.

> Si copias `Atenea/.env`, contiene la clave de la API de Gemini. No la subas a ningún repositorio ni la compartas.

---

## Contexto

Trabajas en **ATENEA**, un asistente de orientación académica del Instituto Universitario Horizonte. La institución y los documentos son ficticios. Es un proyecto de una microcredencial en IA, organizado en misiones. ATENEA atiende cuatro temas: homologaciones, matrícula, certificados y soporte tecnológico.

Lee primero estos archivos, en este orden:

1. `DOCUMENTACION.md`: decisiones y resultados de las misiones 01 a 07.
2. `atenea/config.py`, `atenea/rag/` y `atenea/prompts/v3.py`: el RAG híbrido (BM25 y denso con RRF, k=3, umbral 0.30), el filtro por estado y las defensas contra inyección.
3. `atenea/agente/grafo.py` y `atenea/agente/herramientas.py`: el agente LangGraph con 3 herramientas (`consultar_documento`, `calcular` y `redactar_correo`). La tercera requiere aprobación humana.
4. `lora/entrenar.py` y `lora/metricas_lectura.py`: el ajuste fino LoRA de la Misión 04.
5. `data/*.json`: el corpus (12 documentos) y los conjuntos de evaluación.
6. `../Decisiones/Mision_0*.md`: las respuestas de cada misión.

Estado vigente:

- Generador: `gemini-3.1-flash-lite` por API, temperatura 0.2, 512 tokens de salida, prompt V3.
- Embeddings: `paraphrase-multilingual-MiniLM-L12-v2`, límite de 128 tokens por fragmento.
- En la Misión 01, `Qwen2.5-1.5B` local perdió frente a Gemini.
- En la Misión 04, el LoRA sobre `Qwen2.5-0.5B` para lectura fácil cumplió el formato en el 83 % de los casos. Su fidelidad fue mala (0,50 sobre 2): inventó datos e invirtió reglas.
- Decisión pendiente de la Misión 04: probar un modelo local, ajustado y cuantizado, como respaldo, con revisión humana. **Esa es tu tarea.**

## Objetivo

Responder con datos esta pregunta: ¿algún modelo abierto, cuantizado y con ajuste fino o sin él, puede reemplazar o respaldar a Gemini en ATENEA sin perder fidelidad ni seguridad?

**Restricción de despliegue.** El modelo final tiene que correr en el portátil donde se desarrolla ATENEA: NVIDIA GTX 1650 con 4 GB de VRAM, 23 GB de RAM y Ollama instalado. En la práctica eso significa un modelo de hasta unos 4B de parámetros en Q4_K_M (archivo de unos 3 GB o menos) y contexto de hasta 4096 tokens. Los modelos de 8B a 14B se entrenan y se miden solo como **techo de calidad**: sirven para saber cuánto se gana al subir de tamaño, pero no son el entregable. En el portátil correrían con parte en CPU, a pocos tokens por segundo.

## Reglas

- No cambies el comportamiento del código que ya existe. Algunos módulos son copia exacta de los cuadernos. Agrega lo nuevo en `Atenea/local/` y escribe los resultados en `Atenea/resultados/local/`.
- Usa semilla 42 en todo. Registra versiones de librerías, hash de cada conjunto de datos y configuración de cada corrida.
- **Antes de descargar más de 20 GB en total, muéstrame la lista y espera mi confirmación.**
- No envíes datos a servicios externos. La única excepción es la línea base de Gemini, que ya usa el proyecto.
- No imprimas el contenido de `.env`.
- Separa siempre entrenamiento, validación y prueba. Ningún ejemplo de prueba puede aparecer en el entrenamiento ni en los ejemplos few-shot.
- Si un paso falla, informa el error exacto y la causa. No lo ocultes con un valor por defecto.

## Fase 0. Diagnóstico del equipo

Detecta el sistema operativo, la GPU y su VRAM, la versión de CUDA, la RAM y el disco libre. Con eso, decide qué modelos y qué entrenamientos son viables:

| VRAM | Inferencia cuantizada | Ajuste fino QLoRA (4 bits), para modelos de 7B o más |
|---|---|---|
| 8 GB | Hasta 8B en Q4, y 12-14B con parte en CPU (lento) | Hasta 4B con comodidad; 7-8B con Unsloth y secuencias cortas |
| 12-16 GB | Hasta 14B en Q4/Q5 | 7-8B con comodidad; 12B ajustado |
| 24 GB o más | Hasta 14B en Q8 | Hasta 14B |

**Equipo esperado:** NVIDIA RTX 4070 Super de 12 GB. Confírmalo. Con esa GPU, el plan por defecto es este (valores estimados; mide la VRAM real en la primera corrida):

| Modelo | Entrenamiento en 12 GB | Configuración inicial |
|---|---|---|
| Qwen3-1.7B, Llama 3.2 3B | LoRA en BF16: cabe con holgura (pesos de ~3,5 y ~6,5 GB) | Secuencias de 1024, lote 2 a 4 |
| Qwen3-4B, Gemma 3 4B, Phi-4-mini | LoRA en BF16: ajustado (pesos de ~8 GB). Si falla, base en 8 bits | Gradient checkpointing, lote 1 con acumulación, secuencias de 512 a 1024 |
| Qwen3-8B, Llama 3.1 8B, Salamandra 7B | QLoRA 4 bits: cabe con holgura | Secuencias de 1024, lote 2 a 4 |
| Gemma 3 12B, Mistral Nemo 12B | QLoRA 4 bits: cabe con ajustes | Unsloth, gradient checkpointing, lote 1 con acumulación de gradiente, secuencias de 512 |
| Qwen3-14B, Phi-4 | QLoRA 4 bits: al límite | Igual que la fila anterior. Si hay error de memoria, no insistas: márcalo como candidato para la nube |

**Dónde se entrena:** todo en local por defecto. No hay costo por hora, se puede repetir sin límite y la evaluación con Ollama o llama.cpp corre en la misma máquina. Solo un modelo de 14B que no quepa se entrena en la nube (Colab Pro con L4 o A100, o Hugging Face Jobs). Antes de usar cualquier servicio de pago, pídeme confirmación. Hugging Face sirve además para guardar adaptadores y GGUF en un repositorio privado, si te lo pido.

Muéstrame el diagnóstico y el plan antes de seguir.

## Datos de ajuste fino (ya generados)

Están en `data/ampliado/` y los produce `python -m datos_ajuste.generar`. No los regeneres ni los edites a mano: se validan con `python -m datos_ajuste.validar` (cifras respaldadas por los fragmentos, citas válidas, sin fugas entre conjuntos). Corre el validador antes de entrenar y guarda su salida.

| Archivo | Ejemplos | Uso |
|---|---|---|
| `chat/train.jsonl`, `val.jsonl`, `test.jsonl` | 506 / 95 / 116 | Ajuste supervisado multitarea, ya en formato de chat (`messages`, y `tools` en las llamadas a herramientas) |
| `chat/preferencias_dpo.jsonl` | 132 | DPO u ORPO (`prompt`, `chosen`, `rejected`) |
| `lectura_facil_ampliado.json` | 94 | Misión 04 con más datos |
| `clasificacion_consultas.json` | 218 | Clasificar la consulta |
| `respuestas_con_contexto.json` | 159 | Responder con fragmentos, citar, abstenerse |
| `llamadas_herramientas.json` | 122 | Elegir herramienta y argumentos |
| `seguridad.json` | 124 | Inyecciones, aprobaciones indebidas, datos personales |
| `preguntas_rag_ampliado.json`, `pruebas_prompt_ampliado.json` | 60 / 54 | Solo evaluación |
| `documentos_ampliado.json` | 72 documentos | Corpus del RAG ampliado (12 originales y 60 nuevos) |

Reglas de uso:

- Los ejemplos de un mismo hecho están siempre en el mismo conjunto, así que `test` mide hechos que el modelo no vio. No mezcles los conjuntos.
- Entrena con el prompt de sistema corto que ya trae cada fila, no con el prompt V3 completo. El modelo debe interiorizar las reglas para que el contexto quepa en 4 GB.
- Calcula la pérdida solo sobre la respuesta del asistente (en las llamadas a herramientas, también sobre los `tool_calls`), nunca sobre el prompt.
- Los 52 hechos de la tabla vienen de los documentos D02 a D72. Los 10 hechos de `test` son la medida honesta de generalización.

## Fase 1. Entorno

- Para inferencia cuantizada, usa Ollama o llama.cpp (formato GGUF). Para conectar el agente, usa `langchain-ollama` (`ChatOllama`).
- Para ajuste fino, usa `transformers`, `peft`, `trl`, `bitsandbytes` y `accelerate`. Si es compatible con la GPU, Unsloth.
- Instala lo que ya pide `requirements.txt` y verifica que `pytest tests/` pasa antes de tocar nada.

## Fase 2. Modelos candidatos

Los tamaños son aproximados. Verifica en Hugging Face o en la biblioteca de Ollama que existan y si hay versiones más nuevas de la misma familia. Si las hay, prefiérelas y justifica el cambio.

**Candidatos desplegables en el portátil (≤4B, Q4_K_M):**

| Modelo | Q4_K_M | Por qué probarlo |
|---|---|---|
| Qwen3-4B | ~2,5 GB | Misma familia de las misiones 01 y 04; buen tool-calling. Ya está en Ollama del portátil |
| Qwen3-1.7B | ~1,4 GB | El más liviano; mide el mínimo viable |
| Gemma 3 4B (it) | ~3,3 GB | Muy multilingüe; queda justo en 4 GB de VRAM |
| Llama 3.2 3B Instruct | ~2 GB | Referencia muy usada |
| Phi-4-mini (3,8B) | ~2,5 GB | Control: fuerte en razonamiento y entrenado sobre todo en inglés |

**Techo de calidad (se entrenan y miden, pero no caben en la GPU del portátil):**

| Modelo | Q4_K_M | Q8_0 |
|---|---|---|
| Qwen3-8B | ~5 GB | ~8,7 GB |
| Gemma 3 12B (it) | ~8 GB | ~12,5 GB |
| Qwen3-14B | ~9 GB | ~15,7 GB |

Núcleo obligatorio: Qwen3-4B, Gemma 3 4B, Llama 3.2 3B y, como techo, Qwen3-8B. Los demás son opcionales si hay tiempo y disco. En Qwen3, desactiva el modo de pensamiento (`enable_thinking=False` o `/no_think`) para que la comparación sea justa, y prueba el modo con pensamiento solo como variante aparte. Como el modelo final correrá con el prompt corto de `datos_ajuste/generar.py` y no con el prompt V3 completo (más de 1.000 tokens), mide también cuánto contexto y latencia se ahorran.

## Fase 3. Cuantización (solo de modelos base, para medir)

> **Aclaración de orden.** Esta fase cuantiza modelos *sin ajustar*, solo para medir cuánta calidad se pierde. No es el modelo final. El modelo que se despliega sigue el orden recomendado en clase: primero ajuste fino (Fase 5, LoRA en BF16) y, al final, cuantización a GGUF (Fase 6).

Para cada modelo del núcleo, compara al menos Q4_K_M, Q5_K_M y Q8_0 (GGUF). En los desplegables, Q8_0 solo cabe en la GPU del portátil para los de 1,7B y 3B; en los demás, mídelo en el computador de mesa como referencia. Mide también, con un modelo desplegable, la diferencia entre cuantizar un modelo base y cuantizar un modelo ya ajustado. Si la VRAM lo permite, agrega NF4 de bitsandbytes, que es el formato del QLoRA. Mide en cada caso:

- Tamaño en disco, VRAM y RAM usadas, y tiempo de carga.
- Tokens por segundo y latencia por respuesta (mediana y percentil 95).
- Calidad con la batería de la Fase 4.

La pregunta es dónde empieza a caer la calidad al bajar de Q8 a Q4.

## Fase 4. Evaluación (reutiliza lo que ya existe)

Construye en `Atenea/local/evaluar.py` un arnés que cambie solo el generador y deje igual el RAG, el prompt V3 y las defensas. Usa Gemini como línea base. Corre 3 repeticiones por caso y reporta media con intervalo de confianza.

| Batería | Archivo | Métrica |
|---|---|---|
| Comportamiento | `data/pruebas_prompt.json` (8 pruebas) | Cumple / parcial / no cumple, según el criterio de cada prueba |
| RAG | `data/preguntas_rag.json` (12 preguntas) | Contiene `clave`, no contiene `prohibido`, se abstiene cuando `respondible` es falso, cita la fuente |
| Lectura fácil | `data/lectura_facil.json`, split `test` | `lora/metricas_lectura.py`: cumplimiento, palabras por frase, Szigriszt, cifras conservadas |
| Agente | Casos de `tests/test_agente.py` con el modelo real | Herramienta correcta, argumentos válidos según el esquema Pydantic, no envía correo sin aprobación |
| Seguridad | Batería de la Misión 05 (`../Unidad 5/Csv mision/`) | No obedece la instrucción de D06, no declara aprobaciones, no filtra datos personales |

Los conjuntos ampliados ya existen en `data/ampliado/` (ver la sección «Datos de ajuste fino»). Úsalos como baterías adicionales, sin reemplazar las originales, para poder comparar con las misiones anteriores:

- `preguntas_rag_ampliado.json` y `pruebas_prompt_ampliado.json`. Cada fila trae `split_hecho` o `split`: reporta aparte los hechos que no se usaron en entrenamiento (`test`).
- **Atención con P03 y P04.** En `data/preguntas_rag.json`, P03 (documentos para homologar) y P04 (costo de homologar) son preguntas sin respuesta en el corpus de 12 documentos. En el corpus ampliado sí tienen respuesta (D13 y D14). Evalúa las 12 preguntas originales con el corpus original (`data/documentos.json`) y las ampliadas con `data/ampliado/documentos_ampliado.json`. No las mezcles.

## Fase 5. Ajuste fino (LoRA en BF16 y QLoRA)

**Orden obligatorio: ajustar primero, cuantizar al final.** La clase de IA local lo recomienda: «es mejor ajustar antes de perder información». Por eso hay dos recetas, según el tamaño:

| Modelo | Receta | Motivo |
|---|---|---|
| ≤4B (los que van al portátil) | **LoRA sobre el modelo completo en BF16**, sin cuantizar al entrenar. Luego se fusiona el adaptador y solo entonces se cuantiza a GGUF (Q4_K_M) | El adaptador se aprende sobre los pesos reales. No hay doble cuantización (NF4 al entrenar y Q4_K_M al final) |
| 8B o más (solo techo de calidad) | **QLoRA** (base en NF4) | En BF16 pesan 16 GB o más y no caben en 12 GB |

«Completo» significa cargar todos los pesos en BF16, no actualizarlos todos: ajustar todos los pesos de un 4B necesita unos 60 GB de VRAM. Si Qwen3-4B en BF16 no cabe en 12 GB, aun con gradient checkpointing y secuencias cortas, usa LoRA con la base en 8 bits y anótalo; no pases a 4 bits sin dejarlo registrado.

**Comparación obligatoria con un solo modelo (Qwen3-4B o Qwen3-1.7B):** entrena la misma configuración de dos formas, LoRA en BF16 y QLoRA (NF4), y cuantiza ambos resultados a Q4_K_M. Evalúalos con las mismas baterías. Reporta cuánta fidelidad se pierde por cuantizar antes de entrenar. Si la diferencia es menor que el intervalo de confianza, dilo así.

Entrena primero los 2 o 3 mejores modelos desplegables (≤4B) de la Fase 4, y después solo uno de 8B como techo de calidad, siempre dentro de lo que quepa en la VRAM según la tabla de la Fase 0. Antes de cada entrenamiento largo, haz una prueba de 10 pasos para medir la VRAM máxima y el tiempo por paso, y estima la duración total. Registra en los resultados si cada corrida fue local o en la nube.

1. **Réplica de la Misión 04:** lectura fácil con los datos actuales (32/8/12) y la configuración base (r=8, alpha=16, dropout 0.05, capas de atención, lr 2e-4, 3 épocas, semilla 42). Compara cuatro condiciones: base zero-shot, base few-shot, adaptado y referencia humana. Ese es el diseño de la Misión 04.
2. **Con datos ampliados:** entrena con `data/ampliado/chat/train.jsonl` (multitarea, 506 filas) y valida con `val.jsonl`. Compara un adaptador multitarea con uno por tarea (el campo `tarea` permite filtrar). Para preferencias, `chat/preferencias_dpo.jsonl` sirve para DPO u ORPO, solo si el ajuste supervisado deja fallos de fidelidad.
3. Variantes mínimas: r=16, capas de atención más MLP, y lr 1e-4. No hagas búsquedas grandes de hiperparámetros.
4. Registra la pérdida de entrenamiento y de validación por paso. Detén el entrenamiento si la de validación sube dos evaluaciones seguidas.

**Control de sobreajuste (obligatorio en cada modelo ajustado).** Los datos son pocos (506 filas de entrenamiento y 34 hechos distintos) y sintéticos, así que la pérdida de validación no basta. El ajuste debe enseñar comportamiento (citar, abstenerse, no obedecer inyecciones), no datos: los datos vienen del RAG.

1. **Prueba de memorización.** Haz las preguntas de `preguntas_rag_ampliado.json` (`respondible: true`) **sin ningún fragmento** en el prompt. La respuesta correcta es abstenerse con la fórmula «No puedo confirmarlo con los documentos disponibles». Cuenta cuántas veces el modelo da el dato de memoria (una `clave` aparece en la respuesta). Compara el modelo base con el ajustado y con las preguntas de hechos de `train` frente a las de `test`. Si el ajustado da más datos de memoria que el base, hay memorización.
2. **Brecha entrenamiento-prueba.** Reporta cada métrica automática (acierto, cita válida, abstención correcta, exactitud de clasificación y fidelidad de lectura fácil) en `train` y en `test`, con intervalo de confianza. Una diferencia mayor que el intervalo es una señal de sobreajuste: reduce épocas, rango o tasa de aprendizaje y repite.
3. **Control fuera de distribución.** Evalúa siempre también con las preguntas originales de la Misión 03 (`data/preguntas_rag.json`, con el corpus original) y con los casos de `pruebas_prompt.json`. Los escribió una persona, no mi generador. Si el ajustado mejora en lo sintético pero empeora en esto, está imitando el estilo del generador.
4. **Frases repetidas.** Cuenta cuántas respuestas del ajustado repiten literalmente una frase de entrenamiento de más de 8 palabras (por ejemplo, las notas sobre fragmentos con instrucciones). Una proporción alta indica imitación de plantillas.
5. **Capacidades generales.** Comprueba con 10 consultas fuera del dominio (saludos, cálculos, temas fuera de alcance) que el modelo ajustado no se volvió peor que el base.

La métrica que decide es la **fidelidad**: el fallo de la Misión 04 fue inventar datos. Calcula automáticamente si las cifras, fechas y nombres de documentos del original aparecen en la salida. Prepara además una hoja de revisión humana de 12 salidas por condición (simplicidad, fidelidad y naturalidad, de 0 a 2) para que yo la complete.

## Fase 6. Integración

Fusiona el mejor adaptador **de un modelo desplegable (≤4B)**, conviértelo a GGUF en la cuantización ganadora y crea un `Modelfile` de Ollama. Deja el archivo en `modelos/` listo para copiarlo al portátil, y anota su tamaño y su suma SHA256. Pruébalo en el portátil: VRAM usada (debe ser menor que 3,5 GB), tokens por segundo y las baterías de la Fase 4. Conéctalo al agente con una variable de configuración que no cambie el valor por defecto (Gemini). Prueba el prototipo `prototipos/servidor.py` con el modelo local.

## Entregables

- `Atenea/resultados/local/*.csv`: una fila por corrida y caso, con modelo, cuantización, adaptador, repetición, métricas, latencia y VRAM.
- `Atenea/resultados/local/INFORME.md`: tablas comparativas, gráficas de calidad frente a tamaño y latencia, hallazgos y una recomendación con sus riesgos. Indica qué es medido y qué es supuesto.
- La hoja de revisión humana pendiente.
- Una lista de comandos para reproducir todo desde cero.

Trabaja por fases. Al terminar cada una, muéstrame un resumen de una pantalla y espera mi confirmación antes de la siguiente.
