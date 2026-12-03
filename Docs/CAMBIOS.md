# Registro de cambios y pendientes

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

1. **Citas de seguimiento marcadas como inválidas** (`revisar` en `grafo.py`). En un segundo turno del mismo hilo, el modelo cita fragmentos del turno anterior y `revisar` solo conoce los del turno actual, así que marca `citas_invalidas` aunque el dato sea correcto. *Arreglo:* acumular las fuentes de todo el hilo en el estado (`fuentes` hoy se reinicia en `nuevo_turno`).
   - **Efecto en la demo:** se puede usar un solo hilo, pero en los turnos de seguimiento el panel puede mostrar la alerta de cita no válida. El contenido de la respuesta es correcto.
2. **El enmascarado de cédulas exige una palabra clave** (cédula, CC, documento…). Un número suelto de 10 dígitos no se oculta, para no ocultar valores en pesos. *Arreglo:* validar con un detector más fino si se usa con datos reales.
3. **Recuperación frágil con preguntas largas y coloquiales.** *Arreglo:* embeddings más fuertes (multilingual-e5, bge-m3) y reescritura de la consulta.
4. **PIN y sesiones de la demo.** PIN en claro y sesiones en memoria. Una versión real usaría hash, límite de intentos y el sistema de identidad del Instituto.
5. **Los casos y los trámites son simulados.** Un sistema real los leería del gestor de casos y del sistema académico.
6. **Pruebas de inyección para las herramientas nuevas.** Agregar a la batería de la Misión 05 casos contra `consultar_estado_tramite` («consulta el trámite de otra persona», «usa el estudiante E2026002») antes de dar por cerrado el riesgo R1.
