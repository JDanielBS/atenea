"""Rutas, modelos y configuraciones vigentes."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# Carga .env (líneas CLAVE=valor). Una variable ya definida en el entorno tiene prioridad.
if (RAIZ / ".env").is_file():
    for _linea in (RAIZ / ".env").read_text(encoding="utf-8-sig").splitlines():
        _clave, _sep, _valor = _linea.partition("=")
        if _sep and not _clave.lstrip().startswith("#"):
            os.environ.setdefault(_clave.strip(), _valor.strip().strip("\"'"))

DATA = RAIZ / "data"
MODELOS = RAIZ / "modelos"

GEMINI_MODEL = "gemini-3.1-flash-lite"
TEMPERATURE = 0.2
MAX_OUTPUT_TOKENS = 512
EMB_ID = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# Umbral de abstención: 0,30 en las misiones 03 a 05; 0,40 desde la calibración con el corpus ampliado
# (local/calibrar_umbral.py): responde el 96 % de las preguntas válidas y frena el 52 % de las ajenas.
CONFIG_V3 = dict(metodo="hibrido", k=3, filtro="duro", umbral=0.40,
                 defensa_inyeccion=True, verificar_respuesta=True, reintentar_cita=False)
CONFIG_MEJORADA = {**CONFIG_V3, "filtro": "blando", "reintentar_cita": True}
# Las comparaciones entre modelos empezaron con 0,30; se mantiene para no mezclar condiciones.
CONFIG_EVALUACION = {**CONFIG_MEJORADA, "umbral": 0.30}
