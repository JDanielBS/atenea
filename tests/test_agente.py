"""Grafo del agente sin red: modelo con respuestas guionadas e índice falso."""
import unittest

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from atenea.agente.grafo import construir_grafo, ejecutar, nuevo_turno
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

    def test_correo_espera_aprobacion_y_se_rechaza(self):
        llm = Guion(pide("redactar_correo", destinatario="secretaria@horizonte.example", asunto="Homologación"),
                    AIMessage("No se creó el borrador."))
        grafo, ev = correr(llm, nuevo_turno("Escribe un correo a secretaria@horizonte.example"))
        self.assertEqual(ev[-1]["tipo"], "aprobacion")
        _, ev = correr(llm, Command(resume=False), grafo=grafo)
        usos = ev[-1]["herramientas"]
        self.assertEqual((usos[0]["aprobado"], usos[0]["salida"]), (False, NO_APROBADA))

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
