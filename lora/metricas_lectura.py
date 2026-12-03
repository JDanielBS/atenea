"""Métricas heurísticas de lectura fácil (Misión 04).

Código copiado sin cambios del cuaderno correspondiente."""
import re

VOC = "aeiouáéíóúü"


FUERTES = "aeoáéó"


def silabas(p):
    n = 0
    for g in re.findall(r"[aeiouáéíóúü]+", p.lower()):
        n += 1
        for a, b in zip(g, g[1:]):
            if (a in FUERTES and b in FUERTES) or a in "íú" or b in "íú":
                n += 1
    return max(1, n)


def frases(t):
    return [f for f in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚ¿¡])", t.strip()) if f.strip()]


def palabras(t):
    return re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:-[A-Za-z0-9]+)?|\d+", t)


NUM = {"dos":2,"tres":3,"cinco":5,"siete":7,"ocho":8,"octava":8,"diez":10,"quince":15,"veinte":20,"treinta":30,"setenta":70,"ochenta":80}


def numeros(t):
    s = set(int(x) for x in re.findall(r"\d+", t))
    for w in re.findall(r"[a-záéíóúñ]+", t.lower()):
        if w in NUM: s.add(NUM[w])
    return s


JERGA = ["deberá","deberán","podrá","podrán","de conformidad","previa","efectuará","efectuarse","remitid","dispuesto","en atención","por fuera","acredite","término","incurra","se reserva","suministrad","consiguiente","mediante","a través de","so pena","aspirantes","titular"]


def metricas_texto(t, original=None):
    fs = frases(t); ps = [p for p in palabras(t) if not p.isdigit()] or [""]
    allp = palabras(t) or [""]
    npal, nfr = len(allp), max(1, len(fs))
    sil = sum(silabas(p) for p in ps); ppf = npal / nfr
    ifsz = 206.835 - 62.3 * (sil / max(1, len(ps))) - ppf
    jerga = sum(t.lower().count(j) for j in JERGA)
    largas = sum(len(palabras(f)) > 15 for f in fs) / nfr
    out = dict(palabras=npal, frases=nfr, palabras_por_frase=round(ppf, 1), pct_frases_largas=round(100 * largas),
               szigriszt=round(ifsz, 1), jerga=jerga)
    if original is not None:
        no, ns = numeros(original), numeros(t)
        out["conserva_datos"] = no <= ns
        out["agrega_datos"] = len(ns - no) > 0
        out["ratio_longitud"] = round(npal / max(1, len(palabras(original))), 2)
        rs = set(w.lower()[:5] for w in palabras(original) if len(w) >= 5 and not w.isdigit())
        rt = set(w.lower()[:5] for w in palabras(t) if len(w) >= 5 and not w.isdigit())
        out["solape_contenido"] = round(len(rs & rt) / max(1, len(rs)), 2)
        out["mantiene_contenido"] = bool(out["solape_contenido"] >= 0.15 and 0.4 <= out["ratio_longitud"] <= 1.6)
        out["cumple"] = bool(ppf <= 15 and jerga == 0 and out["conserva_datos"] and not out["agrega_datos"] and out["mantiene_contenido"])
    return out
