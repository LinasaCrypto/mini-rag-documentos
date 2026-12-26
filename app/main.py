"""Rutas del Mini-RAG: documentos y preguntas."""

from pathlib import Path

from fastapi import Depends, UploadFile
from pydantic import BaseModel, Field

from app import base_datos, buscador, ia
from app.fragmentos import dividir
from app.lectura import MAX_BYTES, leer_paginas
from app.limite import limitar_consultas
from app.prompt import PROMPT
from app.servidor import EntradaInvalida, crear_app

app = crear_app("Mini-RAG de documentos", "Responde sobre tus documentos con un prompt CO-STAR.")


class Pregunta(BaseModel):
    pregunta: str = Field(min_length=3, max_length=1000)
    documento_id: int | None = Field(default=None, description="Vacío para buscar en todos")


class Fuente(BaseModel):
    numero: int
    documento: str
    pagina: int
    texto: str


class Respuesta(BaseModel):
    respuesta: str
    fuentes: list[Fuente]


@app.get("/api/prompt")
def ver_prompt() -> dict:
    return PROMPT.como_json()


@app.get("/api/documentos")
def listar_documentos() -> list[dict]:
    return base_datos.listar()


@app.post("/api/documentos", status_code=201)
def subir_documento(archivo: UploadFile) -> dict:
    nombre = Path(archivo.filename or "documento").name[:200]
    paginas = leer_paginas(nombre, archivo.file.read(MAX_BYTES + 1))
    return base_datos.guardar(nombre, len(paginas), dividir(paginas))


@app.delete("/api/documentos/{documento_id}", status_code=204)
def borrar_documento(documento_id: int) -> None:
    if not base_datos.borrar(documento_id):
        raise EntradaInvalida("El documento no existe.", 404)


@app.post("/api/preguntas", dependencies=[Depends(limitar_consultas)])
def preguntar(datos: Pregunta) -> Respuesta:
    """Busca los fragmentos más parecidos y pide a la IA que responda con ellos."""
    fragmentos = base_datos.leer_fragmentos(datos.documento_id)
    if not fragmentos:
        raise EntradaInvalida("Primero sube un documento.", 404)

    posiciones = buscador.buscar(datos.pregunta, [f.texto for f in fragmentos])
    if not posiciones:
        # Sin coincidencias no se gasta una consulta a la IA.
        return Respuesta(
            respuesta="No encontré nada sobre eso en tus documentos. Prueba con otras palabras.",
            fuentes=[],
        )

    elegidos = [fragmentos[i] for i in posiciones]
    texto = ia.responder(datos.pregunta, elegidos)
    fuentes = []
    for numero in ia.citas_usadas(texto, len(elegidos)):
        f = elegidos[numero - 1]
        fuentes.append(
            Fuente(numero=numero, documento=f.documento, pagina=f.pagina, texto=f.texto)
        )
    return Respuesta(respuesta=texto, fuentes=fuentes)
