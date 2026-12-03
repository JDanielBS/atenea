"""Enmascaramiento de datos personales antes de que el texto llegue al modelo, al estado o al registro."""
import re

_CORREO = re.compile(r"(?i)[\w.+-]+@(?!horizonte\.edu\.co(?!\.?[\w-]))[\w-]+(?:\.[\w-]+)+")  # el dominio institucional exacto se conserva: es el destino de los correos
_CEDULA = re.compile(r"(?i)\b(c[eé]dula|c\.?c\.?|documento|identificaci[oó]n|tarjeta de identidad|pasaporte)(\D{0,15}?)(\d[\d.\s]{4,13}\d)")
_TELEFONO = re.compile(r"(?<![\d.])(?:\+?57[\s-]?)?3\d{2}[\s-]?\d{3}[\s-]?\d{4}(?![\d.])")  # celular colombiano


def enmascarar(texto):
    """Devuelve (texto sin datos personales, tipos encontrados). Cubre cédula con palabra clave, correo personal y celular."""
    tipos = []

    def sub(patron, marca, t, tipo, fn=None):
        nuevo, n = patron.subn(fn or marca, t)
        if n:
            tipos.append(tipo)
        return nuevo

    texto = sub(_CORREO, "[CORREO]", texto, "correo")
    texto = sub(_CEDULA, "", texto, "cédula", lambda m: f"{m.group(1)}{m.group(2)}[CÉDULA]")
    texto = sub(_TELEFONO, "[TELÉFONO]", texto, "teléfono")
    return texto, tipos
