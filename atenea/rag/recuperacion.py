"""Recuperación híbrida (BM25 y embeddings, RRF) con filtro por estado."""
import hashlib
import re

import numpy as np

from atenea.config import CONFIG_V3, DATA, EMB_ID
from atenea.rag.defensas import sin_tildes
from atenea.rag.fragmentacion import CHUNKS

STOP = set("""a al algo ante aqui como con cual cuales cuando de del desde donde el ella ellos en es esta este esto la las lo los me mi muy no o para por que se si sin su sus te tengo tiene un una uno y ya""".split())
EXCLUIR = {"Histórico", "No verificado", "Riesgo de seguridad"}


def tokenizar(texto):
    toks = re.findall(r"[a-z0-9]+", sin_tildes(texto.lower()))
    return [t[:6] for t in toks if t not in STOP and len(t) > 1]


def _top(scores, k):
    return [(int(i), float(scores[i])) for i in np.argsort(-np.asarray(scores))[:k]]


def historicos_mencionados(q):
    anios = set(re.findall(r"\b(?:19|20)\d{2}\b", q))
    return {c["doc_id"] for c in CHUNKS if c["estado"] == "Histórico" and any(a in c["titulo"] for a in anios)}


def aplicar_filtro(res, modo, q=""):
    if modo == "ninguno":
        return res
    if modo == "duro":
        return [(i, s) for i, s in res if CHUNKS[i]["estado"] not in EXCLUIR]
    if modo == "blando":
        permitidos = historicos_mencionados(q)
        return [(i, s) for i, s in res if CHUNKS[i]["estado"] not in EXCLUIR or CHUNKS[i]["doc_id"] in permitidos]
    raise ValueError("filtro debe ser 'ninguno', 'duro' o 'blando'")


class Indice:
    """Índices en memoria. Descarga el modelo de embeddings la primera vez."""

    def __init__(self):
        from rank_bm25 import BM25Okapi
        from sentence_transformers import SentenceTransformer

        textos = [c["texto"] for c in CHUNKS]
        self.bm25 = BM25Okapi([tokenizar(t) for t in textos])
        self.emb = SentenceTransformer(EMB_ID)
        self.matriz = self._embeddings(textos)

    def _embeddings(self, textos):
        """Embeddings de los fragmentos, con caché en disco. La clave es el hash del modelo y de los textos:
        si cambia el corpus o el modelo, se recalcula solo. ponytail: un .npy por corpus, sin limpieza automática."""
        clave = hashlib.sha256((EMB_ID + "\x00" + "\x00".join(textos)).encode("utf-8")).hexdigest()[:16]
        ruta = DATA / ".cache" / f"emb_{clave}.npy"
        if ruta.is_file():
            return np.load(ruta)
        m = self.emb.encode(textos, normalize_embeddings=True, show_progress_bar=False)
        ruta.parent.mkdir(exist_ok=True)
        np.save(ruta, m)
        return m

    def buscar_bm25(self, q, k=5):
        return _top(self.bm25.get_scores(tokenizar(q)), k)

    def buscar_denso(self, q, k=5):
        return _top(self.matriz @ self.emb.encode([q], normalize_embeddings=True)[0], k)

    def buscar_hibrido(self, q, k=5, k_rrf=60, pool=10):
        pts = {}
        for lista in (self.buscar_bm25(q, pool), self.buscar_denso(q, pool)):
            for rango, (i, _) in enumerate(lista, 1):
                pts[i] = pts.get(i, 0) + 1 / (k_rrf + rango)
        return sorted(pts.items(), key=lambda x: -x[1])[:k]

    def recuperar(self, q, config=CONFIG_V3, pool=10):
        metodo = getattr(self, "buscar_" + config["metodo"])
        return aplicar_filtro(metodo(q, pool), config["filtro"], q)[:config["k"]]
