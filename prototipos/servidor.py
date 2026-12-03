"""Servidor del prototipo: sirve esta carpeta y expone el agente y la voz.

POST /chat     {"texto", "hilo"}      -> eventos NDJSON del grafo (pasos, aprobación o fin)
POST /aprobar  {"hilo", "aprobado"}   -> reanuda el grafo pausado, mismos eventos
POST /login    {"codigo", "pin"}      -> {"ok", "nombre", "token"} (autenticación simulada)
POST /tts      {"texto"}              -> audio de Gemini

Uso, desde Atenea/ y con el entorno de conda:
    conda activate atenea
    python prototipos/servidor.py
"""
import json
import os
import secrets
import sys
from functools import lru_cache, partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from atenea import config  # noqa: E402,F401  carga .env
from atenea.agente import simulado  # noqa: E402
from atenea.agente.grafo import crear_agente, ejecutar, nuevo_turno  # noqa: E402

MODELO_TTS = "gemini-3.8-flash-lite-tts"
VOZ = "Kore"
_cliente = None
AGENTE = None
SESIONES = {}  # token -> código del estudiante; en memoria, se pierde al reiniciar


@lru_cache(maxsize=64)  # ponytail: caché en memoria por texto; basta para un prototipo local
def sintetizar(texto):
    global _cliente
    from google import genai
    from google.genai import types

    if _cliente is None:
        _cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    r = _cliente.models.generate_content(
        model=MODELO_TTS,
        contents=texto,  # solo el texto: una instrucción de estilo aquí se lee en voz alta
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=VOZ))),
        ),
    )
    parte = r.candidates[0].content.parts[0].inline_data
    return parte.mime_type, parte.data


class Manejador(SimpleHTTPRequestHandler):
    def leer(self):
        largo = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(min(largo, 4000)))

    def do_POST(self):
        from langgraph.types import Command

        try:
            datos = self.leer()
            if self.path == "/tts":
                return self.tts(str(datos["texto"]).strip()[:1000])
            if self.path == "/login":
                return self.login(str(datos["codigo"])[:20], str(datos["pin"])[:20])
            hilo = str(datos["hilo"])[:64]
            est = SESIONES.get(str(datos.get("token", "")))  # sin token válido: anónimo, y las herramientas de cuenta responden NO_AUTENTICADO
            if self.path == "/chat":
                texto = str(datos["texto"]).strip()[:1000]
                if not texto:
                    return self.send_error(400, "texto vacío")
                return self.eventos(ejecutar(AGENTE, hilo, nuevo_turno(texto), est))
            if self.path == "/aprobar":
                return self.eventos(ejecutar(AGENTE, hilo, Command(resume=datos["aprobado"] is True), est))
        except (KeyError, ValueError, TypeError):
            return self.send_error(400, "petición inválida")
        self.send_error(404)

    def login(self, codigo, pin):
        nombre = simulado.autenticar(codigo, pin)
        cuerpo = dict(ok=False)
        if nombre:
            token = secrets.token_urlsafe(16)
            SESIONES[token] = codigo.strip().upper()
            cuerpo = dict(ok=True, nombre=nombre, token=token)
        datos = json.dumps(cuerpo).encode()
        self.send_response(200 if nombre else 401)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def eventos(self, eventos):
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            for ev in eventos:
                self.wfile.write((json.dumps(ev, ensure_ascii=False) + "\n").encode())
                self.wfile.flush()
        except Exception as e:  # p. ej. límite de la API: la interfaz muestra un aviso
            print("Error del agente:", repr(e)[:300])
            self.wfile.write((json.dumps(dict(tipo="error", detalle=type(e).__name__)) + "\n").encode())

    def tts(self, texto):
        if not texto:
            return self.send_error(400, "texto vacío")
        try:
            tipo, audio = sintetizar(texto)
        except Exception as e:  # el navegador cae a la voz local
            return self.send_error(502, type(e).__name__)
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(audio)))
        self.end_headers()
        self.wfile.write(audio)


if __name__ == "__main__":
    print("Cargando índice y modelo de embeddings…")
    AGENTE = crear_agente()
    carpeta = Path(__file__).resolve().parent
    print("Listo: http://127.0.0.1:8765/orbe.html")
    ThreadingHTTPServer(("127.0.0.1", 8765), partial(Manejador, directory=str(carpeta))).serve_forever()
