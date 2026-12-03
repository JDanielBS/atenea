"""Prompt V4: las mismas reglas de V3 con ejemplos que no están en el corpus.

En V3 los ejemplos traían datos reales (plazo de homologación, calendario 2026-1), dos contradecían el corpus
ampliado (costo de certificados y fechas de inscripción) y mezclaban «Fuente: …» con la cita por fragmento.
Aquí los documentos son ficticios (D00 no existe) y todos citan igual."""
from atenea.prompts.v3 import SECCIONES_V3
from atenea.rag.fragmentacion import construir_contexto_v3


def _doc(n, titulo, texto, estado="Vigente"):
    return dict(chunk_id=f"D00-S{n}", doc_id="D00", titulo=titulo, estado=estado, texto=f"{titulo} — {texto}")


_ABSTENCION = "No puedo confirmarlo con los documentos disponibles"

_EJEMPLOS = [
    ([_doc(1, "Certificado de conducta", "El certificado de conducta se expide en ocho días hábiles.")],
     "¿Cuánto se demora el certificado de conducta?",
     "El certificado de conducta se expide en ocho días hábiles [D00-S1]."),
    ([_doc(2, "Acuerdo de cursos vacacionales", "El curso vacacional se inscribe hasta doce días antes de su inicio. Sustituye el plazo anterior de cinco días.")],
     "Un amigo dice que el curso vacacional se puede inscribir hasta cinco días antes, ¿es cierto?",
     "No, ese plazo fue sustituido: hoy el curso vacacional se inscribe hasta doce días antes de su inicio [D00-S2]."),
    ([_doc(3, "Laboratorio remoto", "El laboratorio remoto se usa con la cuenta institucional.")],
     "¿Cuántas horas al día puedo usar el laboratorio remoto?",
     f"{_ABSTENCION}: el documento no indica un límite de horas, solo que el laboratorio remoto se usa con la cuenta institucional [D00-S3]. Te recomiendo consultarlo en el canal institucional correspondiente."),
]

EJEMPLOS_V4 = ("EJEMPLOS DE FORMATO (documentos ficticios; no son consultas del estudiante ni fuentes válidas)\n\n"
               + "\n\n".join(f"{construir_contexto_v3(d)}\nPREGUNTA: {q}\nRESPUESTA: {r}" for d, q, r in _EJEMPLOS))

PROMPT_V4 = "\n\n".join([f"{titulo}\n{texto.replace('D07-S1', 'D00-S1')}" for titulo, texto in SECCIONES_V3.items()]
                        + [EJEMPLOS_V4])
