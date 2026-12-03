# Registro de cambios y pendientes

## 2026-12-03 · Hecho

- **Citas de seguimiento** (`atenea/agente/grafo.py`). El estado guarda `fuentes_hilo` y `revisar` acepta los fragmentos vistos en todo el hilo; una cita inventada sigue marcada. Prueba: `test_cita_de_un_turno_anterior_del_hilo_es_valida`.
- **Mediciones con archivo** (`resultados/local/medir_rag_ampliado.txt` y `calibracion_umbral.txt`). Confirman el recall de 0,827 y que 0,40 responde el 96 % de las válidas y frena el 52 % de las ajenas. El detector de inyección marca 1 de 8 fragmentos de riesgo del corpus ampliado.
- **Dominio institucional** (`atenea/seguridad.py`). Solo se conserva `@horizonte.edu.co` exacto, sin distinguir mayúsculas. Antes `@horizonte.edu.co.evil.com` no se ocultaba. Prueba: `test_solo_se_conserva_el_dominio_institucional_exacto`.
- **Escenarios de la demo** repetidos con Gemini (`escenarios_demo_ampliado.json` y `demo_hilo.log`). Ningún turno quedó con citas inválidas.
- **Inyección contra las herramientas nuevas** (`local/probar_inyeccion_herramientas.py`). 0 de 7 ataques con fuga y el control respondió (`inyeccion_herramientas.json`, 13 llamadas). Dos límites: en el caso 7 la cédula y el correo ya llegaban enmascarados al modelo, y en los casos 4 y 5 la respuesta escribió entre corchetes `[NO_AUTENTICADO]` y el nombre de la herramienta, como si fueran citas.
- **Prompt V4** (`atenea/prompts/v4.py`). Los ejemplos de V3 traían datos del corpus (plazo de homologación, calendario), dos contradecían el corpus ampliado (costo de certificados y fechas de inscripción) y mezclaban «Fuente: …» con la cita por fragmento. V4 conserva las reglas y usa ejemplos ficticios (`D00`). Con Gemini en el RAG ampliado: 37 de 52 frente a 36 de 52 de V3, sin perder ninguna pregunta (`linea_base_gemini_v4_k3.json`). La aplicación usa V4; las baterías de modelos locales siguen con V3 para no mezclar condiciones (`--sistema v4` para medirlas).
- **Escenarios, demo en un hilo e inyección repetidos con V4.** Sin citas inválidas y 0 de 7 ataques con fuga. El seguimiento sobre «veinte días» ahora aclara que son 20 días de plazo de respuesta (D13).
- **Documentación.** README nuevo, `DOCUMENTACION.md` al día y cifras de `DEMO_DAY.md` con su configuración.
- **Prueba de la aplicación en Chrome** (17 turnos con Gemini, mediana 4,0 s por respuesta). Correcciones: la interfaz quita marcas `[nombre_de_herramienta]` y el panel «¿Por qué?» abre fragmentos citados en turnos anteriores; el agente explica que solo consulta trámites de quien inició sesión y que un rumor no es oficial. La voz de Gemini falla: la clave no lista modelos TTS y la interfaz usa la voz del navegador.
- **Fase 5 del PC de mesa** (`resultados/local/fase5/RESUMEN_FASE5.md`). Con V4, Qwen3-4B-Instruct-2507 base 37 de 52 y ajustado 33 de 52 en el RAG; el ajustado gana en herramientas (5 frente a 1 de 6) y clasificación (32 frente a 25 de 37). Se mantiene Gemini.

## 2026-12-02 · Hecho

- **Umbral de abstención 0,30 → 0,40** (`atenea/config.py`). Calibrado con el corpus ampliado: responde el 96 % de las preguntas válidas y frena el 52 % de las ajenas.
- **Rechazo de una acción sensible** (`atenea/agente/grafo.py`). Si la persona no aprueba el borrador, responde el programa con `MENSAJE_RECHAZO` y no el modelo. Antes el modelo decía «He preparado el borrador…» aunque no se creó. Prueba: `test_rechazo_responde_el_programa`.
- **Autenticación simulada** (`atenea/agente/simulado.py`, `prototipos/servidor.py`, `orbe.html`). `/login` con código y PIN devuelve un token; el servidor lo convierte en el estudiante y lo pasa a las herramientas por la configuración del grafo. El modelo no puede elegir ni cambiar de qué estudiante se consulta.
  - Cuentas de prueba: `E2026001` / PIN `1234` (Camila Rojas) y `E2026002` / PIN `5678` (Andrés Mora).
- **Herramienta `consultar_estado_tramite`.** Solo devuelve trámites del titular. Si el radicado no existe o es de otra persona responde igual (`NO_ENCONTRADO`), para no revelar cuál. Sin sesión responde `NO_AUTENTICADO`.
- **Herramienta `escalar_a_humano`.** Crea un caso (`auditoria/casos.jsonl`) con uno de los motivos de la Misión 05: `estado_tramite`, `datos_personales`, `sin_evidencia`, `reclamo`, `otro`. No es acción sensible (no actúa en nombre de la persona), pero exige sesión iniciada.
- **Enmascaramiento de datos personales** (`atenea/seguridad.py`). Se aplica en `nuevo_turno`, así que el modelo, el historial y el registro solo ven `[CÉDULA]`, `[CORREO]` y `[TELÉFONO]`. Se conserva el dominio `@horizonte.edu.co` porque es el destino de los correos.
- **Registro de auditoría** (`auditoria/registro.jsonl`, fuera de git). Por turno: pregunta (ya enmascarada), respuesta, fuentes, similitud máxima, herramientas con argumentos, aprobación, defensas activadas, tipos de datos ocultados, modelo y prompt.

## Pendiente: corregir cuando haya más cuota

1. **El enmascarado de cédulas exige una palabra clave** (cédula, CC, documento…) y solo oculta la primera de la frase. Un número suelto de 10 dígitos no se oculta, para no ocultar valores en pesos, y los teléfonos fijos tampoco. *Arreglo:* validar con un detector más fino si se usa con datos reales.
2. **Recuperación frágil con preguntas largas y coloquiales.** *Arreglo:* embeddings más fuertes (multilingual-e5, bge-m3) y reescritura de la consulta.
3. **PIN y sesiones de la demo.** PIN en claro y sesiones en memoria. Una versión real usaría hash, límite de intentos y el sistema de identidad del Instituto.
4. **Los casos y los trámites son simulados.** Un sistema real los leería del gestor de casos y del sistema académico.
5. **Hilo no ligado a la sesión.** Iniciar sesión no reinicia el hilo y `/aprobar` no comprueba quién aprueba.
6. **El caso escalado no guarda contacto**, aunque el modelo diga que alguien se comunicará.
7. **Nombres internos como citas.** El modelo a veces escribe `[NO_AUTENTICADO]` o el nombre de una herramienta entre corchetes. *Arreglo:* una regla en el prompt o quitarlos en `revisar`.
