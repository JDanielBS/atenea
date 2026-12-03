# Propuestas: herramientas y funcionalidades para llevar ATENEA a un contexto más real

Ninguna de estas propuestas está construida. Los datos que usarían (radicados, citas, estudiantes) serían simulados, como el resto del prototipo. Cada una indica el problema real que resuelve, el esfuerzo estimado, el riesgo y el vínculo con lo que ya se midió en las misiones.

## Cómo elegir

El reto dice que no hace falta usar todo y que cuenta explicar el porqué de cada decisión. Para el Demo Day (150 s, 65 de demostración) conviene **construir poco y mostrarlo bien**. Las propuestas marcadas con ★ son las que mejor encajan con la rúbrica: la integración (20 pts), la demostración (25 pts) y la seguridad (20 pts).

## A. Herramientas nuevas del agente

| # | Herramienta | Qué hace | Por qué importa en un contexto real | Esfuerzo | Riesgo |
|---|---|---|---|---|---|
| A1 ★ | `calcular_fecha_limite(inicio, dias_habiles)` | Suma días hábiles con el calendario de festivos de Colombia y los días de suspensión de clases (D70). Devuelve la fecha exacta | Hoy ATENEA dice «quince días hábiles» pero el estudiante necesita la fecha. Contar días hábiles es donde los modelos se equivocan; una función determinista no | Bajo (una tarde) | Bajo |
| A2 ★ | `simular_homologacion(nota, coincidencia, creditos_total, n_asignaturas)` | Aplica las reglas de D13 a D15: nota mínima 3,5, coincidencia mínima 80 %, tope del 50 % de créditos y costo de 45.000 por asignatura. Devuelve un veredicto con la regla que falla | Convierte un documento en una decisión orientada, sin que el modelo interprete. Ejercicio de «pasar de la respuesta a la acción» | Bajo | Bajo. No aprueba nada: solo orienta, y lo dice |
| A3 ★ | `consultar_estado_tramite(radicado)` y `radicar_solicitud(tipo, datos)` | Lee y crea solicitudes en una base SQLite simulada. `radicar_solicitud` es sensible y usa la aprobación humana que ya existe | Es lo primero que pide un estudiante real. En la Misión 05 quedó como «uso no previsto» porque implica datos personales; con autenticación pasa a ser seguro | Medio | Medio: datos personales (ver B1) |
| A4 | `crear_ticket_mesa_ayuda(asunto, descripcion)` | Abre un ticket con el momento del error y los pasos ya intentados, según D04 | Ahorra el ir y venir de «¿puede mandar una captura?» | Bajo | Bajo |
| A5 | `agendar_cita(oficina, fecha)` | Genera un archivo .ics y reserva un espacio en una agenda simulada | Útil para trámites que exigen una persona (reintegro, ajustes razonables) | Bajo | Bajo |
| A6 ★ | `escalar_a_humano(motivo, resumen)` | Crea un caso para una persona con el resumen de la conversación y las fuentes consultadas | Implementa los criterios de escalamiento que ya definiste en la Misión 05 (estado de trámite, datos personales, abstención, bloqueo, reclamo) | Medio | Bajo |
| A7 | `calcular_matricula(creditos, extemporanea, cuotas)` | Reemplaza la calculadora genérica por una función con los valores de D23 y D55 | Menos riesgo que dejar que el modelo arme la expresión aritmética | Bajo | Bajo |

## B. Funcionalidades del aplicativo

| # | Funcionalidad | Descripción | Por qué importa | Esfuerzo |
|---|---|---|---|---|
| B1 ★ | Autenticación simulada y datos del estudiante | Código estudiantil y PIN de prueba. ATENEA sabe el programa y el período del estudiante, y solo ve sus propios radicados | Es el control que la Misión 05 marcó como pendiente («autenticar al titular antes de entregar cualquier dato») | Medio |
| B2 ★ | Enmascaramiento de datos personales de entrada | Detecta cédulas, correos y teléfonos antes de enviar el texto a Gemini y los reemplaza por marcas (`[DOCUMENTO]`) | Reduce lo que sale a un tercero. Es el riesgo R1 de tu registro de riesgos | Bajo |
| B3 ★ | Registro de auditoría | Guarda pregunta, respuesta, fragmentos, similitud, defensas activadas, versiones del modelo y del prompt, y si se escaló. Los datos personales se ocultan antes de guardar | Lo que escribiste en la Misión 05 sobre auditar una respuesta | Bajo |
| B4 | Pulgar arriba o abajo y comentario | Cada respuesta se puede calificar. Los «no» alimentan un conjunto de revisión | Cierra el ciclo de evaluación: los fallos reales se convierten en casos de prueba | Bajo |
| B5 | Panel de administración | Preguntas más frecuentes, las que terminaron en abstención (documentos que faltan) y las escaladas | La abstención se vuelve información útil: «los estudiantes preguntan por X y no hay documento» | Medio |
| B6 | Memoria persistente | Cambiar `InMemorySaver` por `SqliteSaver` (ya está anotado en el código) | El estudiante retoma la conversación al volver | Bajo |
| B7 | «Explícamelo más fácil» | Botón que reescribe la respuesta en lectura fácil con el modelo local ajustado (Misión 04) | Accesibilidad real y una razón de ser para el ajuste fino: corre en local, sin enviar datos a un tercero | Medio (depende del modelo) |
| B8 | Enrutador híbrido | Las consultas con datos sensibles van al modelo local; el resto, a Gemini | Aprovecha el trabajo con modelos locales y responde al problema de privacidad | Alto |
| B9 | Canal por mensajería | Un webhook para WhatsApp o Telegram con el mismo agente | Es donde están los estudiantes. Requiere cuentas y revisión de políticas | Alto |
| B10 | Recordatorios proactivos | Aviso por correo antes de la inscripción, del vencimiento de un plazo o del cierre de notas | Pasa de reactivo a útil | Medio |
| B11 | Fuentes que se abren | Al tocar una cita `[D02-S2]`, la interfaz muestra el fragmento y el estado del documento | Confianza y verificación. Ya se devuelven las fuentes | Bajo |
| B12 | Evaluación continua | Una orden que corre las baterías (`local/evaluar.py`) en cada cambio y avisa si empeoran | Evita que un cambio del prompt o del corpus rompa lo que ya funciona | Bajo |

## Propuesta para el Demo Day

Tres piezas, en este orden de prioridad:

1. **A1 y A2** (herramientas deterministas): «¿Hasta cuándo puedo pedir la homologación si el período inició el 2 de febrero?» responde con una fecha, y «Saqué 3,2 en una materia de 4 créditos, ¿puedo homologarla?» responde con la regla que falla. Dan demostraciones visuales, rápidas y verificables.
2. **B2 y B3** (seguridad real): muestra una cédula que se enmascara antes de salir y la traza de auditoría de una consulta. Cubre «seguridad y responsabilidad» con evidencia.
3. **A6** (escalamiento): en el Escenario 3, cuando la solicitud excede el alcance, ATENEA crea el caso para una persona con un resumen. Es la mejor forma de «reconocer los límites».

**Lo que no haría antes del Demo Day:** B8, B9 y B10. Son los más vistosos, pero cada uno exige infraestructura que no se puede demostrar bien en 65 segundos.

## Riesgos que hay que declarar

- **Datos simulados.** La base de radicados, las citas y los estudiantes son de prueba. La ficha técnica debe decirlo.
- **Acciones sensibles.** `radicar_solicitud`, `agendar_cita` y `crear_ticket_mesa_ayuda` usarían el mismo flujo de aprobación humana que `redactar_correo`. ATENEA no ejecuta nada sin que la persona lo apruebe.
- **Más herramientas, más superficie de ataque.** Cada herramienta nueva necesita pruebas de inyección en la batería de la Misión 05 antes de entrar al demo.
