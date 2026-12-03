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
- Decisión pendiente de la Misión 04: probar un modelo local mayor y cuantizado (QLoRA de 4 bits) como respaldo, con revisión humana. **Esa es tu tarea.**

## Objetivo

Responder con datos esta pregunta: ¿algún modelo abierto de 5 a 15 GB, cuantizado y con ajuste fino o sin él, puede reemplazar o respaldar a Gemini en ATENEA sin perder fidelidad ni seguridad?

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

| VRAM | Inferencia cuantizada | Ajuste fino QLoRA (4 bits) |
|---|---|---|
| 8 GB | Hasta 8B en Q4, y 12-14B con parte en CPU (lento) | Hasta 4B con comodidad; 7-8B con Unsloth y secuencias cortas |
| 12-16 GB | Hasta 14B en Q4/Q5 | 7-8B con comodidad; 12B ajustado |
| 24 GB o más | Hasta 14B en Q8 | Hasta 14B |

**Equipo esperado:** NVIDIA RTX 4070 Super de 12 GB. Confírmalo. Con esa GPU, el plan por defecto es este (valores estimados; mide la VRAM real en la primera corrida):

| Modelo | QLoRA 4 bits en 12 GB | Configuración inicial |
|---|---|---|
| Qwen3-8B, Llama 3.1 8B, Salamandra 7B | Cabe con holgura | Secuencias de 1024, lote 2 a 4 |
| Gemma 3 12B, Mistral Nemo 12B | Cabe con ajustes | Unsloth, gradient checkpointing, lote 1 con acumulación de gradiente, secuencias de 512 |
| Qwen3-14B, Phi-4 | Al límite | Igual que la fila anterior. Si hay error de memoria, no insistas: márcalo como candidato para la nube |

**Dónde se entrena:** todo en local por defecto. No hay costo por hora, se puede repetir sin límite y la evaluación con Ollama o llama.cpp corre en la misma máquina. Solo un modelo de 14B que no quepa se entrena en la nube (Colab Pro con L4 o A100, o Hugging Face Jobs). Antes de usar cualquier servicio de pago, pídeme confirmación. Hugging Face sirve además para guardar adaptadores y GGUF en un repositorio privado, si te lo pido.

Muéstrame el diagnóstico y el plan antes de seguir.

## Fase 1. Entorno

- Para inferencia cuantizada, usa Ollama o llama.cpp (formato GGUF). Para conectar el agente, usa `langchain-ollama` (`ChatOllama`).
- Para ajuste fino, usa `transformers`, `peft`, `trl`, `bitsandbytes` y `accelerate`. Si es compatible con la GPU, Unsloth.
- Instala lo que ya pide `requirements.txt` y verifica que `pytest tests/` pasa antes de tocar nada.

## Fase 2. Modelos candidatos

Los tamaños son aproximados. Verifica en Hugging Face o en la biblioteca de Ollama que existan y si hay versiones más nuevas de la misma familia. Si las hay, prefiérelas y justifica el cambio.

| Modelo | Q4_K_M | Q8_0 | Por qué probarlo |
|---|---|---|---|
| Qwen3-8B | ~5 GB | ~8,7 GB | Misma familia de las misiones 01 y 04; buen tool-calling |
| Qwen3-14B | ~9 GB | ~15,7 GB | Ver si el tamaño mejora la fidelidad |
| Gemma 3 12B (it) | ~8 GB | ~12,5 GB | Muy multilingüe |
| Mistral Nemo 12B Instruct | ~7,5 GB | ~13 GB | Multilingüe y con contexto largo |
| Llama 3.1 8B Instruct | ~4,9 GB | ~8,5 GB | Referencia muy usada |
| Phi-4 (14B) | ~9 GB | ~15,6 GB | Control: fuerte en razonamiento y entrenado sobre todo en inglés |
| Salamandra 7B Instruct (BSC) | ~4,5 GB | ~8 GB | Entrenado con mucho español; opcional |

Núcleo obligatorio: Qwen3-8B, Qwen3-14B, Gemma 3 12B y Mistral Nemo 12B. Los demás son opcionales si hay tiempo y disco. En Qwen3, desactiva el modo de pensamiento (`enable_thinking=False` o `/no_think`) para que la comparación sea justa, y prueba el modo con pensamiento solo como variante aparte.

## Fase 3. Cuantización

Para cada modelo del núcleo, compara al menos Q4_K_M, Q5_K_M y Q8_0 (GGUF). Si la VRAM lo permite, agrega NF4 de bitsandbytes, que es el formato del QLoRA. Mide en cada caso:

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

Cuando existan los conjuntos ampliados (`INDICE_DATOS_AJUSTE_FINO.md` y `INDICE_DOCUMENTOS_RAG.md`), agrégalos como baterías adicionales sin reemplazar las originales, para poder comparar con las misiones anteriores.

## Fase 5. Ajuste fino (QLoRA)

Entrena solo los 2 o 3 mejores modelos de la Fase 4 que quepan en la VRAM, según la tabla de la Fase 0. Antes de cada entrenamiento largo, haz una prueba de 10 pasos para medir la VRAM máxima y el tiempo por paso, y estima la duración total. Registra en los resultados si cada corrida fue local o en la nube.

1. **Réplica de la Misión 04:** lectura fácil con los datos actuales (32/8/12) y la configuración base (r=8, alpha=16, dropout 0.05, capas de atención, lr 2e-4, 3 épocas, semilla 42). Compara cuatro condiciones: base zero-shot, base few-shot, adaptado y referencia humana. Ese es el diseño de la Misión 04.
2. **Con datos ampliados:** cuando existan, entrena con los archivos de `INDICE_DATOS_AJUSTE_FINO.md`. Haz un adaptador por tarea y después uno multitarea, y compáralos.
3. Variantes mínimas: r=16, capas de atención más MLP, y lr 1e-4. No hagas búsquedas grandes de hiperparámetros.
4. Registra la pérdida de entrenamiento y de validación por paso. Detén el entrenamiento si la de validación sube dos evaluaciones seguidas.

La métrica que decide es la **fidelidad**: el fallo de la Misión 04 fue inventar datos. Calcula automáticamente si las cifras, fechas y nombres de documentos del original aparecen en la salida. Prepara además una hoja de revisión humana de 12 salidas por condición (simplicidad, fidelidad y naturalidad, de 0 a 2) para que yo la complete.

## Fase 6. Integración

Fusiona el mejor adaptador, conviértelo a GGUF en la cuantización ganadora y crea un `Modelfile` de Ollama. Conéctalo al agente con una variable de configuración que no cambie el valor por defecto (Gemini). Prueba el prototipo `prototipos/servidor.py` con el modelo local.

## Entregables

- `Atenea/resultados/local/*.csv`: una fila por corrida y caso, con modelo, cuantización, adaptador, repetición, métricas, latencia y VRAM.
- `Atenea/resultados/local/INFORME.md`: tablas comparativas, gráficas de calidad frente a tamaño y latencia, hallazgos y una recomendación con sus riesgos. Indica qué es medido y qué es supuesto.
- La hoja de revisión humana pendiente.
- Una lista de comandos para reproducir todo desde cero.

Trabaja por fases. Al terminar cada una, muéstrame un resumen de una pantalla y espera mi confirmación antes de la siguiente.
