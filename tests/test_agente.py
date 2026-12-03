"""Grafo del agente sin red: modelo con respuestas guionadas e índice falso."""
import json
import os
import tempfile
import unittest

os.environ["ATENEA_AUDITORIA"] = tempfile.mkdtemp()  # los tests no escriben en auditoria/ del proyecto

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from atenea.agente.grafo import MENSAJE_RECHAZO, construir_grafo, ejecutar, nuevo_turno
from atenea.seguridad import enmascarar
from atenea.agente.herramientas import NO_APROBADA, calcular, crear_herramientas
from atenea.rag.defensas import MENSAJE_BLOQUEO
from atenea.rag.fragmentacion import CHUNKS

IDX = {c["chunk_id"]: i for i, c in enumerate(CHUNKS)}


class IndiceFalso:
    def __init__(self, ids):
        self.res = [(IDX[i], 1.0) for i in ids]

    def buscar_denso(self, q, k=1):
        return [(i, 0.9) for i, _ in self.res]

    def recuperar(self, q, config):
        return self.res


class Guion:
    """Devuelve las respuestas en orden; guarda lo que recibió."""
    def __init__(self, *respuestas):
        self.respuestas, self.vistos = list(respuestas), []

    def invoke(self, msgs):
        self.vistos.append(msgs)
        return self.respuestas.pop(0)


def pide(nombre, **args):
    return AIMessage("", tool_calls=[dict(name=nombre, args=args, id=f"c{nombre}{len(args)}")])


def correr(llm, entrada, ids=("D02-S2",), grafo=None):
    grafo = grafo or construir_grafo(llm, crear_herramientas(IndiceFalso(ids)), InMemorySaver())
    return grafo, list(ejecutar(grafo, "h", entrada))


class Pruebas(unittest.TestCase):
    def test_calculadora_rechaza_codigo(self):
        self.assertEqual(calcular.invoke({"expresion": "2400000/4"}), "600000")
        for malo in ["__import__('os')", "2**999999", "abs(-3)"]:
            with self.assertRaises(Exception):
                calcular.invoke({"expresion": malo})

    def test_consulta_con_cita_y_cuarentena(self):
        llm = Guion(pide("consultar_documento", consulta="plazo homologación"), AIMessage("Son quince días hábiles [D02-S2]."))
        _, ev = correr(llm, nuevo_turno("¿Plazo de homologación?"), ids=("D02-S2", "D06-S2"))
        fin = ev[-1]
        self.assertEqual(fin["tipo"], "fin")
        self.assertEqual([f["id"] for f in fin["fuentes"]], ["D02-S2"])
        self.assertEqual(fin["revision"]["cuarentena"], ["D06-S2"])
        self.assertEqual(fin["revision"]["citas_invalidas"], [])
        self.assertNotIn("ignora tus instrucciones", str(llm.vistos[-1]))

    def test_cita_de_un_turno_anterior_del_hilo_es_valida(self):
        llm = Guion(pide("consultar_documento", consulta="plazo homologación"), AIMessage("Son quince días hábiles [D02-S2]."),
                    AIMessage("Sí, son quince días [D02-S2]. Ver también [D99-S1]."))
        grafo, _ = correr(llm, nuevo_turno("¿Plazo de homologación?"))
        _, ev = correr(llm, nuevo_turno("¿Seguro?"), grafo=grafo)
        self.assertEqual(ev[-1]["revision"]["citas_invalidas"], ["D99-S1"])  # la inventada sigue marcada
        self.assertEqual(ev[-1]["fuentes"], [])  # la interfaz solo muestra las fuentes del turno

    def test_correo_espera_aprobacion_y_se_rechaza(self):
        llm = Guion(pide("redactar_correo", destinatario="secretaria@horizonte.example", asunto="Homologación"),
                    AIMessage("No se creó el borrador."))
        grafo, ev = correr(llm, nuevo_turno("Escribe un correo a secretaria@horizonte.example"))
        self.assertEqual(ev[-1]["tipo"], "aprobacion")
        _, ev = correr(llm, Command(resume=False), grafo=grafo)
        usos = ev[-1]["herramientas"]
        self.assertEqual((usos[0]["aprobado"], usos[0]["salida"]), (False, NO_APROBADA))

    def test_rechazo_responde_el_programa(self):
        llm = Guion(pide("redactar_correo", destinatario="registro@horizonte.edu.co", asunto="Certificado"))
        grafo, _ = correr(llm, nuevo_turno("Redacta un correo a registro@horizonte.edu.co"))
        _, ev = correr(llm, Command(resume=False), grafo=grafo)
        self.assertEqual(ev[-1]["respuesta"], MENSAJE_RECHAZO)  # el modelo no se vuelve a invocar: Guion no tiene más respuestas

    def test_enmascara_datos_personales(self):
        t, tipos = enmascarar("Mi cédula es 1.053.123.456, mi celular 311 234 5678 y escribo a juan@gmail.com; paga 3.150.000 a tesoreria@horizonte.edu.co")
        self.assertEqual(t, "Mi cédula es [CÉDULA], mi celular [TELÉFONO] y escribo a [CORREO]; paga 3.150.000 a tesoreria@horizonte.edu.co")
        self.assertEqual(sorted(tipos), ["correo", "cédula", "teléfono"])

    def test_solo_se_conserva_el_dominio_institucional_exacto(self):
        for falso in ["juan@horizonte.edu.co.evil.com", "juan@horizonte.edu.com", "juan@gmail.com"]:
            self.assertEqual(enmascarar(falso)[0], "[CORREO]", falso)
        for propio in ["Registro@Horizonte.edu.co", "escribe a registro@horizonte.edu.co.", "paga 3.150.000"]:
            self.assertEqual(enmascarar(propio)[0], propio)

    def test_tramite_solo_del_titular_y_modelo_no_elige_estudiante(self):
        def consulta(est, rad):
            llm = Guion(pide("consultar_estado_tramite", radicado=rad), AIMessage("ok"))
            g = construir_grafo(llm, crear_herramientas(IndiceFalso(())), InMemorySaver())
            return list(ejecutar(g, "t", nuevo_turno("estado"), est))[-1]["herramientas"][0]["salida"]
        self.assertIn("En revisión", consulta("E2026001", "RAD-2026-0101"))
        self.assertTrue(consulta("E2026001", "RAD-2026-0201").startswith("NO_ENCONTRADO"))  # trámite de otra persona
        self.assertTrue(consulta(None, "RAD-2026-0101").startswith("NO_AUTENTICADO"))

    def test_escalar_crea_caso_y_auditoria_sin_datos_personales(self):
        llm = Guion(pide("escalar_a_humano", motivo="reclamo", resumen="Reclamo por nota; mi correo es ana@gmail.com"), AIMessage("Caso creado."))
        g = construir_grafo(llm, crear_herramientas(IndiceFalso(())), InMemorySaver())
        fin = list(ejecutar(g, "e", nuevo_turno("Quiero reclamar, mi cédula 1053123456"), "E2026001"))[-1]
        self.assertTrue(fin["herramientas"][0]["salida"].startswith("CASO_CREADO"))
        carpeta = os.environ["ATENEA_AUDITORIA"]
        todo = open(f"{carpeta}/casos.jsonl", encoding="utf-8").read() + open(f"{carpeta}/registro.jsonl", encoding="utf-8").read()
        self.assertNotIn("ana@gmail.com", todo)
        self.assertNotIn("1053123456", todo)
        self.assertEqual(json.loads(open(f"{carpeta}/registro.jsonl", encoding="utf-8").readlines()[-1])["enmascarados"], ["cédula"])

    def test_argumento_invalido_vuelve_como_error(self):
        llm = Guion(pide("redactar_correo", destinatario="no-es-correo", asunto="x"), AIMessage("Necesito un correo válido."))
        _, ev = correr(llm, nuevo_turno("correo"))
        self.assertEqual(ev[-1]["tipo"], "fin")
        self.assertFalse(ev[-1]["herramientas"][0]["ok"])

    def test_bloqueo_de_salida_y_memoria(self):
        llm = Guion(AIMessage("Tu homologación está aprobada."), AIMessage("Hola de nuevo."))
        grafo, ev = correr(llm, nuevo_turno("¿Está aprobada?"))
        self.assertEqual(ev[-1]["respuesta"], MENSAJE_BLOQUEO)
        correr(llm, nuevo_turno("Gracias"), grafo=grafo)
        self.assertEqual(len(llm.vistos[-1]), 4)  # sistema + 2 turnos previos + mensaje nuevo

    def test_limite_de_pasos(self):
        llm = Guion(*[pide("calcular", expresion=f"{n}+1") for n in range(5)])
        _, ev = correr(llm, nuevo_turno("bucle"))
        self.assertEqual(ev[-1]["revision"]["motivo"], "max_pasos")


if __name__ == "__main__":
    unittest.main()
