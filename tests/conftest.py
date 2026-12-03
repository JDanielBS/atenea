"""Las pruebas están escritas para el corpus original (12 documentos), aunque .env use el ampliado."""
import os

os.environ["ATENEA_CORPUS"] = "original"
