"""Sistemas institucionales SIMULADOS: estudiantes, trámites, casos para una persona y registro de auditoría.

Todo es de prueba (ficticio). Una versión real consultaría el sistema académico y un gestor de casos.
"""
import hmac
import json
import os
import time
from pathlib import Path

from atenea.config import RAIZ

AUDITORIA = Path(os.environ.get("ATENEA_AUDITORIA", RAIZ / "auditoria"))  # fuera de git: contiene el rastro de las conversaciones (ya sin datos personales)

# PIN en claro solo porque es una demo; uno real guardaría un hash y limitaría los intentos.
ESTUDIANTES = {
    "E2026001": dict(nombre="Camila Rojas", pin="1234", programa="Ingeniería de Sistemas"),
    "E2026002": dict(nombre="Andrés Mora", pin="5678", programa="Administración"),
}
TRAMITES = {
    "RAD-2026-0101": dict(estudiante="E2026001", tipo="Homologación", estado="En revisión", radicado="2026-02-10", responsable="Registro Académico"),
    "RAD-2026-0102": dict(estudiante="E2026001", tipo="Certificado de notas", estado="Emitido", radicado="2026-02-12", responsable="Registro Académico"),
    "RAD-2026-0201": dict(estudiante="E2026002", tipo="Homologación", estado="Pendiente de documentos", radicado="2026-02-11", responsable="Registro Académico"),
}
MOTIVOS = ("estado_tramite", "datos_personales", "sin_evidencia", "reclamo", "otro")  # criterios de escalamiento de la Misión 05


def autenticar(codigo, pin):
    """Nombre del estudiante si el código y el PIN coinciden; None si no."""
    e = ESTUDIANTES.get(str(codigo).strip().upper())
    return e["nombre"] if e and hmac.compare_digest(e["pin"], str(pin)) else None


def tramites_de(codigo, radicado=None):
    return {r: t for r, t in TRAMITES.items() if t["estudiante"] == codigo and radicado in (None, r)}


def _anexar(archivo, registro):
    AUDITORIA.mkdir(exist_ok=True)
    with open(AUDITORIA / archivo, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def crear_caso(estudiante, hilo, motivo, resumen):
    caso = dict(caso=f"CASO-{int(time.time())}", ts=time.strftime("%Y-%m-%dT%H:%M:%S"), estudiante=estudiante, hilo=hilo,
                motivo=motivo, resumen=resumen, estado="abierto")
    _anexar("casos.jsonl", caso)
    return caso["caso"]


def auditar(registro):
    _anexar("registro.jsonl", dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), **registro))
