"""Obtiene el texto de un archivo PDF, TXT o MD."""

import io

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from app.servidor import EntradaInvalida

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGINAS = 500


def leer_paginas(nombre: str, contenido: bytes) -> list[str]:
    """Texto de cada página. Los archivos TXT y MD cuentan como una sola."""
    if len(contenido) > MAX_BYTES:
        raise EntradaInvalida("El archivo supera los 10 MB.", 413)
    extension = nombre.lower().rsplit(".", 1)[-1]
    if extension == "pdf":
        paginas = _leer_pdf(contenido)
    elif extension in ("txt", "md"):
        paginas = [_leer_texto(contenido)]
    else:
        raise EntradaInvalida("Formato no admitido. Sube un archivo PDF, TXT o MD.")
    if not any(p.strip() for p in paginas):
        raise EntradaInvalida(
            "No se encontró texto. Si es un PDF escaneado, primero conviértelo con OCR."
        )
    return paginas


def _leer_pdf(contenido: bytes) -> list[str]:
    try:
        lector = PdfReader(io.BytesIO(contenido))
        if lector.is_encrypted and not lector.decrypt(""):
            raise EntradaInvalida("El PDF está protegido con contraseña.")
        if len(lector.pages) > MAX_PAGINAS:
            raise EntradaInvalida(f"El PDF supera las {MAX_PAGINAS} páginas.")
        return [pagina.extract_text() or "" for pagina in lector.pages]
    except (PyPdfError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise EntradaInvalida("No se pudo leer el PDF. Puede estar dañado.") from error


def _leer_texto(contenido: bytes) -> str:
    try:
        return contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        return contenido.decode("cp1252", errors="replace")
