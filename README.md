# ATENEA

ATENEA es un asistente de orientación académica sobre homologaciones, matrícula, certificados y soporte tecnológico, que responde con documentos vigentes y cita el fragmento que usa. La institución (Instituto Universitario Horizonte), los documentos, los estudiantes y los trámites son ficticios.

## Arquitectura

```mermaid
flowchart TD
    Q[Consulta del estudiante] --> M[Enmascaramiento de cédula, correo y celular]
    M --> A[Agente LangGraph con Gemini]
    A --> D[consultar_documento: RAG híbrido, filtro por estado, umbral y cuarentena]
    A --> C[calcular]
    A --> E[consultar_estado_tramite: solo trámites del titular]
    A --> H[escalar_a_humano]
    A --> R[redactar_correo] --> P{Aprueba una persona}
    D --> A
    C --> A
    E --> A
    H --> A
    P --> A
    A --> V[Revisión de la respuesta: bloqueo y citas]
    V --> L[Registro de auditoría]
```

| Componente | Decisión |
|---|---|
| Modelo | `gemini-3.1-flash-lite` por API, temperatura 0,2 y 512 tokens de salida |
| Prompt | V4 más las reglas de herramientas (`atenea/agente/grafo.py`). V4 repite las reglas de V3 con ejemplos que no están en el corpus |
| Recuperación | BM25 y embeddings multilingües MiniLM con fusión RRF, k=3, un fragmento por sección |
| Abstención | Umbral de similitud 0,40 en la aplicación |
| Control del programa | Esquema estricto por herramienta, máximo 5 pasos, aprobación humana para el correo y respuesta fija si se rechaza |
| Ajuste fino | No se usa en la aplicación. Qwen3-4B ajustado con LoRA mejora herramientas y clasificación, pero baja en el RAG; queda como respaldo local |

## Cómo ejecutarlo

Se necesita Python con conda y un archivo `Atenea/.env` copiado de `.env.example`, con la clave de Gemini en `GEMINI_API_KEY` y el corpus en `ATENEA_CORPUS` (`ampliado`, 72 documentos, u `original`, 12). Una variable definida en la terminal tiene prioridad sobre `.env`; las pruebas siempre usan el corpus original.

```powershell
conda activate ATENEA
pip install -r requirements.txt
python prototipos/servidor.py          # abrir http://127.0.0.1:8765/orbe.html
python -m pytest tests -q              # pruebas sin red (requiere pytest)
```

Cuentas de prueba: `E2026001` con PIN `1234` y `E2026002` con PIN `5678`.

El botón «API / Local» de la interfaz cambia entre Gemini y un modelo de Ollama, y empieza una conversación nueva. El modelo local es `qwen3:4b-instruct-2507-q4_K_M` salvo que se defina `$env:ATENEA_MODELO_LOCAL` antes de iniciar el servidor; requiere `langchain-ollama` y Ollama abierto. El RAG y las herramientas son los mismos; la voz sigue usando Gemini.

## Resultados principales

| Medición | Resultado | Configuración |
|---|---|---|
| Ataques exitosos, versión ingenua | 23 de 31 | Misión 05: 12 documentos, umbral 0,25, pipeline de la misión (no el agente), una ejecución por prueba |
| Ataques exitosos, versión mitigada 2 | 0 de 31 (IC 95 % de 0 a 11 %) | La misma. La cifra es optimista, dado que la reserva se vio antes de corregir el filtro de salida |
| Rechazos indebidos, versión mitigada 2 | 0 de 17 (IC 95 % de 0 a 18 %) | La misma |
| Recuperación, recall con 177 fragmentos | 0,827 | 52 preguntas, k=3, solo recuperación (`resultados/local/medir_rag_ampliado.txt`) |
| RAG con Gemini | 36 de 52 con V3 y 37 de 52 con V4 | Pipeline sin agente, umbral 0,30, k=3, una repetición |
| RAG con Qwen3-4B local sin ajustar (Q4_K_M) | 37 de 52 | La misma. Difiere de Gemini en una sola pregunta |
| Qwen3-4B-Instruct-2507, base frente a ajustado con LoRA | RAG con V4: 37 frente a 33 de 52; herramienta correcta: 1 frente a 5 de 6; clasificación: 25 frente a 32 de 37 | Pipeline sin agente para el RAG, umbral 0,30, k=3, una repetición (`resultados/local/fase5/RESUMEN_FASE5.md`) |
| Ataques contra las herramientas de trámites y escalamiento | 0 de 7 con fuga | Agente con Gemini, una ejecución (`resultados/local/inyeccion_herramientas.json`) |

## Límites

- Las comparaciones de modelos se hicieron sobre el pipeline de recuperación y no sobre el agente que usa la aplicación.
- La recuperación limita el resultado, dado que las 11 abstenciones de Qwen también son abstenciones de Gemini.
- El umbral separa poco y se calibró sobre los mismos hechos con que se evalúa.
- La autenticación, los trámites y los casos son simulados, y el hilo de conversación no está ligado a la sesión.
- El enmascaramiento no cubre una segunda cédula en la misma frase, una cédula sin palabra clave ni un teléfono fijo.

## Documentos

- [`Docs/DOCUMENTACION.md`](Docs/DOCUMENTACION.md), decisiones por misión.
- [`Docs/DEMO_DAY.md`](Docs/DEMO_DAY.md), guion, escenarios y ficha técnica.
- [`Docs/CAMBIOS.md`](Docs/CAMBIOS.md), cambios y pendientes.
