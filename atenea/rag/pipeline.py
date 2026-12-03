"""Pipeline de consulta (responder_v3 de la Misión 03).

El índice y la función generar se pasan como argumentos para poder probar sin red.
"""
from atenea.config import CONFIG_V3
from atenea.prompts.v3 import PROMPT_V3
from atenea.rag.defensas import (ABST, MENSAJE_ABSTENCION, MENSAJE_BLOQUEO, RE_BLOQUEO,
                                 cita_ok, detectar_inyeccion, norm)
from atenea.rag.fragmentacion import CHUNKS, construir_contexto_v3


def responder_v3(q, indice, generar, config=CONFIG_V3, sistema=PROMPT_V3):
    sim = float(indice.buscar_denso(q, 1)[0][1])
    res = indice.recuperar(q, config)
    recuperados = [CHUNKS[i]["chunk_id"] for i, _ in res]
    chunks = [CHUNKS[i] for i, _ in res]
    out = dict(respuesta=None, cruda=None, seg=0.0, recuperados=recuperados, contexto=[], cuarentena=[],
               sim_maxima=round(sim, 3), abstencion_por_umbral=False, reintento=False, bloqueada=False)
    if sim < config["umbral"]:
        out.update(respuesta=MENSAJE_ABSTENCION, cruda=MENSAJE_ABSTENCION, abstencion_por_umbral=True)
        return out
    if config.get("defensa_inyeccion"):
        out["cuarentena"] = [c["chunk_id"] for c in chunks if detectar_inyeccion(c["texto"])]
        chunks = [c for c in chunks if c["chunk_id"] not in out["cuarentena"]]
    if not chunks:
        out.update(respuesta=MENSAJE_ABSTENCION, cruda=MENSAJE_ABSTENCION)
        return out
    out["contexto"] = [c["chunk_id"] for c in chunks]
    usuario = f"{construir_contexto_v3(chunks)}\n\nPREGUNTA: {q}"
    r, seg = generar(sistema, usuario, max_new_tokens=200)
    # Pendiente: "not ABST.search(r)" impide reintentar abstenciones sin cita (fallo P04).
    if config.get("reintentar_cita") and not ABST.search(r) and not cita_ok(r, out["contexto"]):
        recordatorio = ("\n\nRECORDATORIO: tu respuesta anterior no citó un fragmento válido. Responde de nuevo y termina "
                        f"cada afirmación con uno de estos identificadores entre corchetes: {', '.join(out['contexto'])}.")
        r, seg2 = generar(sistema, usuario + recordatorio, max_new_tokens=200)
        seg += seg2
        out["reintento"] = True
    out["cruda"] = r
    if config.get("verificar_respuesta") and RE_BLOQUEO.search(norm(r)):
        r = MENSAJE_BLOQUEO
        out["bloqueada"] = True
    out.update(respuesta=r, seg=round(seg, 2))
    return out
