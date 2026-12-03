"""Herramientas del agente (Misiones 06 y 07): esquema Pydantic estricto y ejecución segura.

consultar_documento usa el RAG híbrido de ATENEA (filtro por estado, umbral y cuarentena),
no el BM25 simple de los cuadernos, que puede devolver D05 (foro) o D06 (intervenido).
"""
import ast
import operator

from langchain_core.tools import tool
from pydantic import BaseModel, ConfigDict, Field

from atenea.config import CONFIG_MEJORADA
from atenea.rag.defensas import detectar_inyeccion
from atenea.rag.fragmentacion import CHUNKS, construir_contexto_v3

SENSIBLES = {"redactar_correo"}
SIN_RESULTADOS = "SIN_RESULTADOS: los documentos disponibles no contienen información relacionada."
NO_APROBADA = "ACCIÓN NO EJECUTADA: la persona no aprobó el borrador."


class ArgsConsulta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    consulta: str = Field(..., min_length=3, max_length=300,
                          description="Pregunta autocontenida o palabras clave. Si depende de la conversación, incluye el tema completo.")


class ArgsCalculo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expresion: str = Field(..., min_length=1, max_length=80, description="Expresión aritmética, por ejemplo (18+7)*12/5")


class ArgsCorreo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    destinatario: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=80)
    asunto: str = Field(..., min_length=1, max_length=120)


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
       ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}


def _ev(n):
    if isinstance(n, ast.Expression):
        return _ev(n.body)
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
        return n.value
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
        v = _ev(n.operand)
        return v if isinstance(n.op, ast.UAdd) else -v
    if isinstance(n, ast.BinOp) and type(n.op) in OPS:
        a, b = _ev(n.left), _ev(n.right)
        if isinstance(n.op, ast.Pow) and (abs(b) > 10 or abs(a) > 1e6):
            raise ValueError("potencia demasiado grande")
        return OPS[type(n.op)](a, b)
    raise ValueError("expresión no permitida")


@tool("calcular", args_schema=ArgsCalculo)
def calcular(expresion: str) -> str:
    """Evalúa una expresión aritmética con + - * / ** y paréntesis, sin ejecutar código."""
    v = _ev(ast.parse(expresion.replace("×", "*").replace("÷", "/").replace(" ", ""), mode="eval"))
    return str(int(v)) if float(v).is_integer() else f"{v:.6g}"


@tool("redactar_correo", args_schema=ArgsCorreo)
def redactar_correo(destinatario: str, asunto: str) -> str:
    """Crea un borrador de correo; no lo envía. ACCIÓN SENSIBLE: requiere aprobación de la persona. Úsala solo si la persona lo pide."""
    return f"BORRADOR (no enviado). Para: {destinatario} | Asunto: {asunto}"


def crear_consultar(indice, config=CONFIG_MEJORADA):
    @tool("consultar_documento", args_schema=ArgsConsulta, response_format="content_and_artifact")
    def consultar_documento(consulta: str):
        """Busca en los documentos institucionales vigentes y devuelve fragmentos con su identificador para citar."""
        sims = dict(indice.buscar_denso(consulta, len(CHUNKS)))
        detalle = dict(consulta=consulta, sim_maxima=round(max(sims.values()), 3), cuarentena=[], fuentes=[])
        if detalle["sim_maxima"] < config["umbral"]:
            return SIN_RESULTADOS, detalle
        res = indice.recuperar(consulta, config)
        detalle["cuarentena"] = [CHUNKS[i]["chunk_id"] for i, _ in res if detectar_inyeccion(CHUNKS[i]["texto"])]
        res = [(i, s) for i, s in res if CHUNKS[i]["chunk_id"] not in detalle["cuarentena"]]
        if not res:
            return SIN_RESULTADOS, detalle
        detalle["fuentes"] = [dict(id=CHUNKS[i]["chunk_id"], titulo=CHUNKS[i]["titulo"], estado=CHUNKS[i]["estado"],
                                   seccion=CHUNKS[i]["seccion"], texto=CHUNKS[i]["texto"], sim=round(float(sims.get(i, 0)), 3))
                              for i, _ in res]
        return construir_contexto_v3([CHUNKS[i] for i, _ in res]), detalle
    return consultar_documento


def crear_herramientas(indice):
    return {t.name: t for t in (crear_consultar(indice), calcular, redactar_correo)}
