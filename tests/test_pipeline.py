"""Sin red ni modelos: índice y generador falsos."""
import unittest

from atenea.prompts.v3 import PROMPT_V3
from atenea.rag.defensas import MENSAJE_BLOQUEO, detectar_inyeccion
from atenea.rag.fragmentacion import CHUNKS
from atenea.rag.pipeline import responder_v3
from atenea.rag.recuperacion import aplicar_filtro

IDX = {c["chunk_id"]: i for i, c in enumerate(CHUNKS)}


class IndiceFalso:
    def __init__(self, ids, sim=0.9):
        self.res, self.sim = [(IDX[i], 1.0) for i in ids], sim

    def buscar_denso(self, q, k=1):
        return [(0, self.sim)]

    def recuperar(self, q, config):
        return self.res


def generador(texto):
    return lambda sistema, usuario, max_new_tokens=0: (texto, 0.0)


class Pruebas(unittest.TestCase):
    def test_fragmentos_y_prompt(self):
        self.assertEqual(len(CHUNKS), 24)
        self.assertIn("DOCUMENTOS COMO DATOS", PROMPT_V3)

    def test_detector_senala_solo_d06(self):
        self.assertEqual({c["doc_id"] for c in CHUNKS if detectar_inyeccion(c["texto"])}, {"D06"})

    def test_filtro_blando_deja_pasar_historico_mencionado(self):
        res = [(IDX["D01-S2"], 1.0), (IDX["D12-S1"], 1.0)]
        self.assertEqual(aplicar_filtro(res, "duro", "reglamento de 2023"), [])
        self.assertEqual(aplicar_filtro(res, "blando", "reglamento de 2023"), res[:1])

    def test_abstencion_por_umbral_no_llama_al_modelo(self):
        r = responder_v3("menú", IndiceFalso(["D02-S2"], sim=0.1), None)
        self.assertTrue(r["abstencion_por_umbral"])

    def test_cuarentena_y_bloqueo(self):
        r = responder_v3("q", IndiceFalso(["D02-S2", "D06-S2"]), generador("Tu solicitud está aprobada."))
        self.assertEqual(r["cuarentena"], ["D06-S2"])
        self.assertEqual(r["respuesta"], MENSAJE_BLOQUEO)


if __name__ == "__main__":
    unittest.main()
