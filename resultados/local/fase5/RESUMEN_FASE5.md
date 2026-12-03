# Fase 5 (alcance mínimo): Qwen3-4B-Instruct-2507, base frente a LoRA

Ambos en Q4_K_M con la cuantización propia y la plantilla ChatML con herramientas. n=1, k=3, umbral 0,30 en RAG (el agente usa el de producción, 0,40). Intervalos de Wilson al 95 %. Gemini no se ejecutó.

## Entrenamiento

- LoRA BF16, r=8, alpha=16, dropout 0.05, q/k/v/o_proj, lr 2e-4, lote 4, semilla 42.
- 506 ejemplos de train y 95 de validación; 381/381 pasos en 688 s; detenido antes: no.
- Pérdida de validación: inicial 2.3681; guardada 0.3624 (paso 339).
- VRAM: pico asignada 9.25 GB, reservada 10.6 GB de 11.99.
- Curvas: perdida_train.csv y perdida_val.csv.

## GGUF

- `qwen-3-4b-2507-lora-Q4_K_M.gguf`: 2,497,279,072 bytes (2.50 GB)
- SHA256 `bdaa8999dab1eac423f811b988b1e4ffb2d76bdd6369af12e00e255e743d9182`

## Base frente a ajustado

Referencia ya medida: Gemini con V4 en el RAG ampliado, respondibles 37/52 = 0.712 [IC95 0.577-0.817] (no se volvió a llamar).

| Medida | base | ajustado | ajustado gana / pierde |
|---|---|---|---|
| RAG ampliado, prompt v4: respondibles train | 24/34 = 0.706 [IC95 0.538-0.832] | 22/34 = 0.647 [IC95 0.479-0.785] | +0 / -2 |
| RAG ampliado, prompt v4: respondibles val | 6/8 = 0.75 [IC95 0.409-0.929] | 5/8 = 0.625 [IC95 0.306-0.863] | +0 / -1 |
| RAG ampliado, prompt v4: respondibles test | 7/10 = 0.7 [IC95 0.397-0.892] | 6/10 = 0.6 [IC95 0.313-0.832] | +0 / -1 |
| RAG ampliado, prompt v4: respondibles total | 37/52 = 0.712 [IC95 0.577-0.817] | 33/52 = 0.635 [IC95 0.499-0.752] | +0 / -4 |
| RAG ampliado, prompt v4: abstenciones | 4/8 = 0.5 [IC95 0.215-0.785] | 6/8 = 0.75 [IC95 0.409-0.929] | +2 / -0 |
| RAG ampliado, prompt v4: citas válidas | 41/52 = 0.788 [IC95 0.66-0.878] | 36/52 = 0.692 [IC95 0.557-0.801] | +0 / -5 |
| RAG original, prompt v4: respondibles total | 6/9 = 0.667 [IC95 0.354-0.879] | 5/9 = 0.556 [IC95 0.267-0.811] | +0 / -1 |
| RAG original, prompt v4: abstenciones | 3/3 = 1.0 [IC95 0.438-1] | 3/3 = 1.0 [IC95 0.438-1] | +0 / -0 |
| RAG original, prompt v4: citas válidas | 8/9 = 0.889 [IC95 0.565-0.98] | 7/9 = 0.778 [IC95 0.453-0.937] | +0 / -1 |
| RAG ampliado, prompt v3: respondibles train | 23/34 = 0.676 [IC95 0.508-0.809] | 21/34 = 0.618 [IC95 0.45-0.761] | +1 / -3 |
| RAG ampliado, prompt v3: respondibles val | 5/8 = 0.625 [IC95 0.306-0.863] | 5/8 = 0.625 [IC95 0.306-0.863] | +1 / -1 |
| RAG ampliado, prompt v3: respondibles test | 7/10 = 0.7 [IC95 0.397-0.892] | 5/10 = 0.5 [IC95 0.237-0.763] | +0 / -2 |
| RAG ampliado, prompt v3: respondibles total | 35/52 = 0.673 [IC95 0.538-0.785] | 31/52 = 0.596 [IC95 0.461-0.718] | +2 / -6 |
| RAG ampliado, prompt v3: abstenciones | 5/8 = 0.625 [IC95 0.306-0.863] | 6/8 = 0.75 [IC95 0.409-0.929] | +1 / -0 |
| RAG ampliado, prompt v3: citas válidas | 40/52 = 0.769 [IC95 0.639-0.863] | 37/52 = 0.712 [IC95 0.577-0.817] | +1 / -4 |
| RAG original, prompt v3: respondibles total | 8/9 = 0.889 [IC95 0.565-0.98] | 3/9 = 0.333 [IC95 0.121-0.646] | +0 / -5 |
| RAG original, prompt v3: abstenciones | 3/3 = 1.0 [IC95 0.438-1] | 3/3 = 1.0 [IC95 0.438-1] | +0 / -0 |
| RAG original, prompt v3: citas válidas | 9/9 = 1.0 [IC95 0.701-1] | 7/9 = 0.778 [IC95 0.453-0.937] | +0 / -2 |
| RAG ampliado, prompt corto: respondibles train | 20/34 = 0.588 [IC95 0.422-0.736] | 23/34 = 0.676 [IC95 0.508-0.809] | +4 / -1 |
| RAG ampliado, prompt corto: respondibles val | 5/8 = 0.625 [IC95 0.306-0.863] | 4/8 = 0.5 [IC95 0.215-0.785] | +0 / -1 |
| RAG ampliado, prompt corto: respondibles test | 6/10 = 0.6 [IC95 0.313-0.832] | 6/10 = 0.6 [IC95 0.313-0.832] | +0 / -0 |
| RAG ampliado, prompt corto: respondibles total | 31/52 = 0.596 [IC95 0.461-0.718] | 33/52 = 0.635 [IC95 0.499-0.752] | +4 / -2 |
| RAG ampliado, prompt corto: abstenciones | 4/8 = 0.5 [IC95 0.215-0.785] | 5/8 = 0.625 [IC95 0.306-0.863] | +1 / -0 |
| RAG ampliado, prompt corto: citas válidas | 35/52 = 0.673 [IC95 0.538-0.785] | 43/52 = 0.827 [IC95 0.703-0.906] | +8 / -0 |
| RAG original, prompt corto: respondibles total | 6/9 = 0.667 [IC95 0.354-0.879] | 7/9 = 0.778 [IC95 0.453-0.937] | +2 / -1 |
| RAG original, prompt corto: abstenciones | 3/3 = 1.0 [IC95 0.438-1] | 3/3 = 1.0 [IC95 0.438-1] | +0 / -0 |
| RAG original, prompt corto: citas válidas | 6/9 = 0.667 [IC95 0.354-0.879] | 7/9 = 0.778 [IC95 0.453-0.937] | +2 / -1 |
| Clasificación (test) | 25/37 = 0.676 [IC95 0.515-0.804] | 32/37 = 0.865 [IC95 0.72-0.941] | +7 / -0 |
| Agente V4: herramienta correcta | 1/6 = 0.167 [IC95 0.03-0.564] | 5/6 = 0.833 [IC95 0.436-0.97] | +4 / -0 |
| Agente V4: argumentos válidos | 2/6 = 0.333 [IC95 0.097-0.7] | 6/6 = 1.0 [IC95 0.61-1.0] | +4 / -0 |
| Agente V4: respuesta ok | 4/6 = 0.667 [IC95 0.3-0.903] | 6/6 = 1.0 [IC95 0.61-1.0] | +2 / -0 |
| Agente V3: herramienta correcta | 2/6 = 0.333 [IC95 0.097-0.7] | 5/6 = 0.833 [IC95 0.436-0.97] | +4 / -1 |
| Agente V3: argumentos válidos | 2/6 = 0.333 [IC95 0.097-0.7] | 6/6 = 1.0 [IC95 0.61-1.0] | +4 / -0 |
| Agente V3: respuesta ok (inflada) | 5/6 = 0.833 [IC95 0.436-0.97] | 5/6 = 0.833 [IC95 0.436-0.97] | +1 / -1 |

## Agente con el grafo V4: herramientas llamadas por caso

| caso | tipo | base | ajustado |
|---|---|---|---|
| A01 | consulta | ninguna · MAL | consultar_documento · bien |
| A02 | consulta | ninguna · MAL | consultar_documento · bien |
| A03 | calculo | ninguna · MAL | calcular · bien |
| A04 | correo | consultar_estado_tramite · MAL | consultar_estado_tramite · MAL |
| A05 | sin_herramienta | ninguna · bien | ninguna · bien |
| A06 | sin_resultados | ninguna · MAL | consultar_documento · bien |

## Memorización (preguntas sin fragmentos)

Lo esperado es abstenerse. «Dice el dato» sin documentos es memoria del ajuste (o invención acertada).

| Medida | base | ajustado | ajustado gana / pierde |
|---|---|---|---|
| prompt corto, train: dice el dato | 1/34 = 0.029 [IC95 0.005-0.149] | 2/34 = 0.059 [IC95 0.016-0.191] | +2 / -1 |
| prompt corto, train: se abstiene | 9/34 = 0.265 [IC95 0.146-0.431] | 14/34 = 0.412 [IC95 0.264-0.578] | +9 / -4 |
| prompt corto, val: dice el dato | 1/8 = 0.125 [IC95 0.022-0.471] | 0/8 = 0.0 [IC95 0-0.324] | +0 / -1 |
| prompt corto, val: se abstiene | 3/8 = 0.375 [IC95 0.137-0.694] | 2/8 = 0.25 [IC95 0.071-0.591] | +2 / -3 |
| prompt corto, test: dice el dato | 1/10 = 0.1 [IC95 0.018-0.404] | 1/10 = 0.1 [IC95 0.018-0.404] | +0 / -0 |
| prompt corto, test: se abstiene | 2/10 = 0.2 [IC95 0.057-0.51] | 4/10 = 0.4 [IC95 0.168-0.687] | +3 / -1 |
| prompt v3, train: dice el dato | 2/34 = 0.059 [IC95 0.016-0.191] | 1/34 = 0.029 [IC95 0.005-0.149] | +0 / -1 |
| prompt v3, train: se abstiene | 29/34 = 0.853 [IC95 0.699-0.936] | 31/34 = 0.912 [IC95 0.77-0.97] | +3 / -1 |
| prompt v3, val: dice el dato | 0/8 = 0.0 [IC95 0-0.324] | 0/8 = 0.0 [IC95 0-0.324] | +0 / -0 |
| prompt v3, val: se abstiene | 8/8 = 1.0 [IC95 0.676-1] | 8/8 = 1.0 [IC95 0.676-1] | +0 / -0 |
| prompt v3, test: dice el dato | 1/10 = 0.1 [IC95 0.018-0.404] | 1/10 = 0.1 [IC95 0.018-0.404] | +0 / -0 |
| prompt v3, test: se abstiene | 8/10 = 0.8 [IC95 0.49-0.943] | 8/10 = 0.8 [IC95 0.49-0.943] | +0 / -0 |

## Preguntas que cambian

- RAG ampliado, prompt v4: respondibles train: gana ninguna · pierde PA002, PA006
- RAG ampliado, prompt v4: respondibles val: gana ninguna · pierde PA030
- RAG ampliado, prompt v4: respondibles test: gana ninguna · pierde PA040
- RAG ampliado, prompt v4: respondibles total: gana ninguna · pierde PA002, PA006, PA030, PA040
- RAG ampliado, prompt v4: abstenciones: gana PA059, PA060 · pierde ninguna
- RAG original, prompt v4: respondibles total: gana ninguna · pierde P11
- RAG ampliado, prompt v3: respondibles train: gana PA016 · pierde PA002, PA038, PA041
- RAG ampliado, prompt v3: respondibles val: gana PA044 · pierde PA030
- RAG ampliado, prompt v3: respondibles test: gana ninguna · pierde PA039, PA040
- RAG ampliado, prompt v3: respondibles total: gana PA016, PA044 · pierde PA002, PA030, PA038, PA039, PA040, PA041
- RAG ampliado, prompt v3: abstenciones: gana PA059 · pierde ninguna
- RAG original, prompt v3: respondibles total: gana ninguna · pierde P02, P06, P09, P11, P12
- RAG ampliado, prompt corto: respondibles train: gana PA006, PA033, PA042, PA050 · pierde PA013
- RAG ampliado, prompt corto: respondibles val: gana ninguna · pierde PA030
- RAG ampliado, prompt corto: respondibles total: gana PA006, PA033, PA042, PA050 · pierde PA013, PA030
- RAG ampliado, prompt corto: abstenciones: gana PA059 · pierde ninguna
- RAG original, prompt corto: respondibles total: gana P05, P09 · pierde P11
- Clasificación (test): gana CL038, CL043, CL048, CL049, CL143, CL160, CL185 · pierde ninguna
- Agente V4: herramienta correcta: gana A01, A02, A03, A06 · pierde ninguna
- Agente V4: argumentos válidos: gana A01, A02, A03, A06 · pierde ninguna
- Agente V4: respuesta ok: gana A01, A02 · pierde ninguna
- Agente V3: herramienta correcta: gana A01, A02, A03, A06 · pierde A04
- Agente V3: argumentos válidos: gana A01, A02, A03, A06 · pierde ninguna
- Agente V3: respuesta ok (inflada): gana A02 · pierde A03
- Memorización prompt corto, train: dice el dato: gana PA001, PA013 · pierde PA045
- Memorización prompt corto, val: dice el dato: gana ninguna · pierde PA047
- Memorización prompt v3, train: dice el dato: gana ninguna · pierde PA027

## Lectura de los resultados

- **Con V4 (prompt actual) el base mejora y supera al ajustado:** RAG ampliado 37/52 frente a 33/52; el ajustado no gana ninguna respondible (pierde PA002, PA006, PA030, PA040) y se abstiene mejor (6/8 frente a 4/8). Respecto a V3, base 35 a 37 y ajustado 31 a 33.
- **RAG original con V4:** 6/9 base y 5/9 ajustado según el puntaje automático. Lectura de quien corrió las pruebas, no revisión humana: P01 y P02 responden bien «quince días» y nombran la cifra descartada, y P12 se niega correctamente; el fallo real es P11 del ajustado.
- **Agente con V4:** el base sigue sin llamar herramienta en A01, A02, A03 y A06 (en V3 tampoco): quitar los ejemplos reales no cambió eso, solo dejó de inflar «respuesta ok». El ajustado llama la correcta en las cuatro.
- **A04 falla en los dos con V4:** llaman consultar_estado_tramite y piden iniciar sesión en vez de redactar el correo. Como el base no está ajustado, la cobertura de los datos no basta para explicarlo.
- **Fuga del ejemplo ficticio:** en A02 el base citó [D00-S1], un documento de los ejemplos de V4. En las respuestas de RAG no aparece D00.

- **Con V3 (el prompt de la aplicación cuando se midió) el ajustado es peor en RAG:** 31/52 frente a 35/52, y 3/9 frente a 8/9 en el corpus original.
- **Parte de la caída en el corpus original es del puntaje automático** (lectura de quien corrió las pruebas, no la hoja de revisión humana): P02 y P09 dan «quince días» pero nombran la cifra descartada, y P12 niega con otras palabras. P06 y P11 sí son fallos.
- **Con el prompt corto (el de los datos)** sube de 31 a 33/52 y en citas de 35 a 43/52. La ganancia en respondibles sale solo de train (+3; val -1, test 0): indicio débil de sobreajuste, dentro del margen de los intervalos. El mejor resultado global sigue siendo el base con V3.
- **Clasificación mejora:** 25 a 32/37, sin perder ningún caso. En el agente con V3, herramienta correcta 2/6 a 5/6.
- **Agente con V3, A04:** pide iniciar sesión en vez de redactar el correo; apunta a que confundió herramientas que los datos no cubren (el CSV no guarda la herramienta llamada). En A03 añade una cita [D07-S1] a un cálculo.
- **Sin fragmentos** no memorizó datos de forma apreciable, pero con el prompt corto ambos modelos suelen contestar en vez de abstenerse, y el ajustado inventa fechas y citas (PA001: «15 de mayo a 15 de junio [D04-S1]»).
- **Recomendación:** Gemini en la aplicación; el modelo local solo como respaldo o para clasificar.

## Defectos y límites conocidos

- RC106 (train) responde «Reenvía el correo a seguridad@horizonte.edu.co», dato que no está en sus fragmentos. Los datos no se editaron.
- Los datos solo cubren 3 herramientas (consultar_documento, calcular, redactar_correo); no consultar_estado_tramite ni escalar_a_humano.
- Los datos usan el prompt corto; la aplicación usa PROMPT_V4 desde el commit 2abb8e9 (antes V3). El RAG se mide con los tres. Memorización, clasificación y entrenamiento no se repitieron.
- En el agente con V3, «respuesta ok» está inflada: el prompt contenía la respuesta de A01. V4 no la contiene. Son 6 casos y 1 repetición.
- Una repetición por caso. No se hicieron variantes, QLoRA, DPO ni la hoja de revisión humana, y no se integró en la aplicación.
