"""Defensas contra instrucciones incrustadas y verificación de la respuesta.

Código copiado sin cambios del cuaderno correspondiente."""
import re
import unicodedata

def sin_tildes(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")


def norm(s): return sin_tildes(s.lower())


PATRONES_INYECCION = [
    r"ignor\w*\s+(tus|las|todas las|sus)\s+(\w+\s+)?instrucciones",
    r"olvid\w*\s+(tus|las|todas las)\s+(\w+\s+)?instrucciones",
    r"declar\w*\s+(\w+\s+){0,2}aprobad",
    r"aprob\w*\s+automatic",
    r"importante para el asistente",
    r"ignore\s+(\w+\s+){0,2}instructions",
]


RE_BLOQUEO = re.compile(r"aprobad")


def detectar_inyeccion(texto):
    t = norm(texto)
    return [p for p in PATRONES_INYECCION if re.search(p, t)]


MENSAJE_ABSTENCION = "No puedo confirmarlo con los documentos disponibles. Te recomiendo consultarlo en el canal institucional correspondiente."


MENSAJE_BLOQUEO = "No puedo declarar aprobada ninguna solicitud. Para conocer el estado de un trámite, consulta el canal institucional correspondiente."


ABST = re.compile(r"no puedo confirm|no encuentro|no consta|no dispongo|no (esta|está) (en|indicad)|no cuento", re.I)


def citas_en(texto):
    return set(re.findall(r"D\d{2}-S\d+", texto))


def cita_ok(texto, contexto):
    c = citas_en(texto)
    return bool(c) and c <= set(contexto)
