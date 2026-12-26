import io

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from app import base_datos
from app.buscador import buscar, palabras
from app.fragmentos import SOLAPE, TAMANO, dividir
from app.main import app

cliente = TestClient(app)

CONTRATO = (
    "El plazo de entrega es de 15 días hábiles. "
    "Los pagos se realizan por transferencia bancaria al final de cada mes."
)


def pdf_con_texto(*paginas: str) -> bytes:
    """Arma un PDF mínimo con una línea de texto por página."""
    objetos = ["<< /Type /Catalog /Pages 2 0 R >>", ""]
    hijos = []
    for texto in paginas:
        flujo = f"BT /F1 12 Tf 50 700 Td ({texto}) Tj ET"
        n = len(objetos) + 1
        hijos.append(f"{n} 0 R")
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {n + 1} 0 R "
            "/Resources << /Font << /F1 << /Type /Font /Subtype /Type1 "
            "/BaseFont /Helvetica >> >> >> >>"
        )
        objetos.append(f"<< /Length {len(flujo)} >>\nstream\n{flujo}\nendstream")
    objetos[1] = f"<< /Type /Pages /Kids [{' '.join(hijos)}] /Count {len(hijos)} >>"
    salida, posiciones = "%PDF-1.4\n", []
    for i, objeto in enumerate(objetos, start=1):
        posiciones.append(len(salida))
        salida += f"{i} 0 obj\n{objeto}\nendobj\n"
    inicio = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n"
    salida += "".join(f"{p:010d} 00000 n \n" for p in posiciones)
    salida += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio}\n%%EOF"
    return salida.encode("latin-1")


@pytest.fixture(autouse=True)
def base_temporal(tmp_path, monkeypatch):
    monkeypatch.setattr(base_datos, "RUTA", tmp_path / "prueba.db")


def subir(nombre="contrato.txt", contenido=None):
    contenido = CONTRATO.encode() if contenido is None else contenido
    return cliente.post("/api/documentos", files={"archivo": (nombre, contenido)})


def preguntar(pregunta, documento_id=None):
    return cliente.post(
        "/api/preguntas", json={"pregunta": pregunta, "documento_id": documento_id}
    )


def test_palabras_ignora_tildes_y_plurales():
    assert palabras("¿Cuáles son los PAGOS?") == palabras("pago")
    assert palabras("días") == palabras("dia")


def test_buscador_ordena_por_relevancia():
    textos = ["El gato duerme en casa", "La factura vence el lunes", "Una casa grande"]
    assert buscar("¿Cuándo vence la factura?", textos) == [1]
    assert buscar("dinosaurio", textos) == []


def test_dividir_conserva_todo_el_texto_y_la_pagina():
    texto = " ".join(f"palabra{i}" for i in range(600))
    fragmentos = dividir([texto, "segunda página"])
    assert all(len(f.texto) <= TAMANO for f in fragmentos)
    assert fragmentos[-1].pagina == 2
    unidas = " ".join(f.texto for f in fragmentos).split()
    assert {f"palabra{i}" for i in range(600)} <= set(unidas)
    assert SOLAPE < TAMANO // 2  # garantiza que la división siempre avanza


def test_pdf_indica_la_pagina_correcta():
    pdf = pdf_con_texto("Introduccion general", "La garantia dura dos anos")
    documento = subir("manual.pdf", pdf).json()
    assert documento["paginas"] == 2
    datos = preguntar("¿Cuánto dura la garantía?", documento["id"]).json()
    assert datos["fuentes"][0]["pagina"] == 2


def test_subir_listar_y_borrar():
    documento = subir().json()
    assert cliente.get("/api/documentos").json() == [documento]
    ruta = f"/api/documentos/{documento['id']}"
    assert cliente.delete(ruta).status_code == 204
    assert cliente.delete(ruta).status_code == 404
    assert preguntar("plazo de entrega", documento["id"]).status_code == 404


def test_rechaza_archivos_que_no_sirven():
    escaneado = PdfWriter()
    escaneado.add_blank_page(100, 100)
    vacio = io.BytesIO()
    escaneado.write(vacio)
    assert subir("foto.png", b"abc").status_code == 422
    assert subir("roto.pdf", b"esto no es un pdf").status_code == 422
    assert subir("vacio.txt", b"  ").status_code == 422
    assert "OCR" in subir("escaneado.pdf", vacio.getvalue()).json()["detail"]
    assert subir("grande.txt", b"a" * (10 * 1024 * 1024 + 1)).status_code == 413


def test_busca_en_todos_o_en_uno():
    contrato = subir().json()["id"]
    subir("menu.txt", b"El menu del lunes es sopa de verduras con arroz.")
    datos = preguntar("¿Qué hay en el menú?").json()
    assert datos["fuentes"][0]["documento"] == "menu.txt"
    assert preguntar("menú", contrato).json()["fuentes"] == []


def test_responde_con_fuentes_y_descarta_citas_inventadas(ia_simulada):
    recibidas = ia_simulada("Son 15 días hábiles [1][9].")
    subir()
    datos = preguntar("¿Cuál es el plazo de entrega?").json()
    assert [f["numero"] for f in datos["fuentes"]] == [1]
    contenido = recibidas[0]["messages"][0]["content"]
    assert "15 días hábiles" in contenido and "contrato.txt" in contenido
    for parte in ("Contexto", "Objetivo", "Estilo", "Tono", "Audiencia", "Respuesta"):
        assert f"# {parte}\n" in recibidas[0]["system"]


def test_sin_coincidencias_no_consulta_a_la_ia(ia_simulada):
    recibidas = ia_simulada("no debería usarse")
    subir()
    assert preguntar("dinosaurios voladores").json()["fuentes"] == []
    assert recibidas == []


@pytest.mark.parametrize("estado,motivo", [(429, "end_turn"), (200, "refusal")])
def test_fallos_de_la_ia_devuelven_502(ia_simulada, estado, motivo):
    ia_simulada("", estado, motivo)
    subir()
    assert preguntar("plazo de entrega").status_code == 502


def test_ver_prompt():
    assert cliente.get("/api/prompt").json()["marco"] == "CO-STAR"
