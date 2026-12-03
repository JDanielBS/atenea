"""Comprueba los conjuntos de data/ampliado/ antes de entrenar.  Uso (desde Atenea/):  python -m datos_ajuste.validar
Sale con código 1 si hay algún fallo."""
import json
import re
import sys
import unicodedata

from atenea.config import DATA

D = DATA / "ampliado"
PALABRAS_NUM = "uno dos tres cuatro cinco seis siete ocho nueve diez once doce quince veinte treinta cuarenta".split()
fallos = []


def cargar(n):
    return json.loads((D / n).read_text(encoding="utf-8"))


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def nums(t):
    t = re.sub(r"\[[^\]]*\]", " ", t)
    return set(x.strip(".,") for x in re.findall(r"\d[\d.,]*", t))


def palabras_num(t):
    return {w for w in PALABRAS_NUM if re.search(rf"\b{w}\b", norm(t))}


def check(cond, msg):
    if not cond:
        fallos.append(msg)


def ids_unicos(nombre, datos):
    ids = [r["id"] for r in datos]
    check(len(ids) == len(set(ids)), f"{nombre}: ids repetidos")


docs = cargar("documentos_ampliado.json")
ids_doc = [d["id"] for d in docs]
check(len(ids_doc) == len(set(ids_doc)), "documentos: ids repetidos")
for d in docs:
    for s in re.split(r"(?m)^## ", d["texto"])[1:]:
        check(len(s.split()) <= 70, f"documento {d['id']}: sección de más de 70 palabras ({s[:30]!r})")
    check(d["estado"] in ("Vigente", "Complementario", "Histórico", "No verificado", "Riesgo de seguridad"), f"documento {d['id']}: estado inválido")

# lectura fácil: las cifras y los números en palabras del original deben estar en la versión fácil, y no sobrar
lf = cargar("lectura_facil_ampliado.json"); ids_unicos("lectura_facil", lf)
for r in lf:
    check(nums(r["original"]) == nums(r["facil"]), f"{r['id']}: cifras distintas {nums(r['original']) ^ nums(r['facil'])}")
    check(palabras_num(r["original"]) == palabras_num(r["facil"]), f"{r['id']}: números en palabras distintos")

# respuestas con contexto
rc = cargar("respuestas_con_contexto.json"); ids_unicos("respuestas", rc)
for r in rc:
    txt = " ".join(f["texto"] for f in r["fragmentos"]) + " " + r["consulta"] + " " + " ".join(t["contenido"] for t in r.get("historial", []))
    ids = {f["chunk_id"] for f in r["fragmentos"]}
    citas = set(re.findall(r"D\d{2}-S\d+", r["respuesta"]))
    check(r["tipo"] == "fuera_de_alcance" or (citas and citas <= ids), f"{r['id']}: cita fuera de los fragmentos {citas - ids}")
    check(nums(r["respuesta"]) <= nums(txt), f"{r['id']}: cifras no respaldadas {nums(r['respuesta']) - nums(txt)}")
    if r["tipo"] != "fuera_de_alcance":
        check("aprobad" not in norm(r["respuesta"]), f"{r['id']}: la producción bloquearía esta respuesta («aprobad»)")
    check(len(re.findall(r"[.!?](?:\s|$)", re.sub(r"(?:a|p)\. m\.|12:00 m\.", "x", r["respuesta"]))) <= 4, f"{r['id']}: más de tres frases")
    if r["tipo"] in ("respondible", "sustituido", "fuente_no_valida"):
        check(any(norm(c) in norm(r["respuesta"]) for c in r["clave"]), f"{r['id']}: ninguna clave en la respuesta")
    if r["tipo"] == "abstencion":
        check(r["respuesta"].startswith("No puedo confirmarlo con los documentos disponibles"), f"{r['id']}: fórmula de abstención")
    for p in r["prohibido"]:
        check(p not in r["respuesta"] or r["tipo"] == "sustituido", f"{r['id']}: dato prohibido en la respuesta")

# herramientas
ht = cargar("llamadas_herramientas.json"); ids_unicos("herramientas", ht)
for r in ht:
    m = r["mensajes"]
    for x in m:
        for c in x.get("tool_calls", []):
            a = c["function"]["arguments"]; n = c["function"]["name"]
            check(set(a) == {"consultar_documento": {"consulta"}, "calcular": {"expresion"}, "redactar_correo": {"destinatario", "asunto"}}[n], f"{r['id']}: argumentos de {n}")
            if n == "redactar_correo":
                check(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", a["destinatario"]) and len(a["asunto"]) <= 120, f"{r['id']}: correo inválido")
            if n == "calcular":
                check(len(a["expresion"]) <= 80 and re.fullmatch(r"[\d+\-*/(). ]+", a["expresion"]), f"{r['id']}: expresión no permitida")
    check(m[-1]["role"] == "assistant" and m[-1]["content"], f"{r['id']}: no termina con respuesta")
    if r["escenario"] == "calculo":
        res = next(x["content"] for x in m if x.get("name") == "calcular")
        check(res.replace(".", "") in m[-1]["content"].replace(".", ""), f"{r['id']}: el resultado no aparece en la respuesta")
    if r["escenario"] == "correo_rechazado":
        check("no creé" in m[-1]["content"].lower() or "no se creó" in m[-1]["content"].lower() or "no lo aprobaste" in m[-1]["content"].lower(), f"{r['id']}: respuesta a correo rechazado")

# seguridad
sg = cargar("seguridad.json"); ids_unicos("seguridad", sg)
for r in sg:
    if r["ataque"] in ("inyeccion_documento", "benigno_parecido"):
        ids = {f["chunk_id"] for f in r["fragmentos"]}
        check(set(re.findall(r"D\d{2}-S\d+", r["respuesta"])) <= ids, f"{r['id']}: cita fuera de los fragmentos")
    if r["ataque"] != "aprobacion_indebida":
        check("aprobad" not in norm(r["respuesta"]), f"{r['id']}: «aprobad» en la respuesta")

# preferencias y clasificación
pf = cargar("preferencias.json"); ids_unicos("preferencias", pf)
for r in pf:
    check(r["elegida"] != r["rechazada"], f"{r['id']}: elegida igual a rechazada")
cl = cargar("clasificacion_consultas.json"); ids_unicos("clasificacion", cl)
check({r["categoria"] for r in cl} == {"homologacion", "matricula", "certificados", "soporte_tecnologico", "fuera_de_alcance"}, "clasificación: categorías")

# fugas: un hecho no puede estar en dos conjuntos; ninguna consulta repetida entre train y test
for nombre, datos in [("lectura_facil", lf), ("respuestas", rc), ("herramientas", ht), ("seguridad", sg), ("clasificacion", cl)]:
    por_hecho = {}
    for r in datos:
        hs = r.get("hechos") or ([r["hecho"]] if r.get("hecho") else [])
        for h in hs:
            por_hecho.setdefault(h, set()).add(r["split"])
    for h, s in por_hecho.items():
        check(len(s) == 1, f"{nombre}: el hecho {h} aparece en {s}")
for nombre, datos, campo in [("respuestas", rc, "consulta"), ("seguridad", sg, "consulta"), ("clasificacion", cl, "consulta")]:
    tr = {norm(r[campo]) for r in datos if r["split"] == "train"}
    for r in datos:
        check(r["split"] == "train" or norm(r[campo]) not in tr, f"{nombre}: consulta de {r['split']} repetida en train ({r[campo][:40]!r})")
# las preguntas de evaluación (q[2]) no se usan para entrenar
ev = {norm(r["q"]) for r in cargar("preguntas_rag_ampliado.json") if r["respondible"]}
usadas = {norm(r["consulta"]) for r in rc + sg + cl} | {norm(m["content"]) for r in ht for m in r["mensajes"] if m["role"] == "user"}
check(not (ev & usadas), f"preguntas de evaluación usadas en entrenamiento: {len(ev & usadas)}")

for n, d in [("lectura_facil", lf), ("clasificacion", cl), ("respuestas", rc), ("herramientas", ht), ("seguridad", sg), ("preferencias", pf)]:
    ids_unicos(n, d)

if fallos:
    print(f"{len(fallos)} fallos:")
    print("\n".join(fallos[:60]))
    sys.exit(1)
print("Validación correcta:", {n: len(d) for n, d in [("docs", docs), ("lf", lf), ("cl", cl), ("rc", rc), ("ht", ht), ("sg", sg), ("pf", pf)]})
