"""Guarda los documentos y sus fragmentos en SQLite."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.fragmentos import Fragmento

RUTA = Path("datos/documentos.db")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS documentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    paginas INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS fragmentos (
    id INTEGER PRIMARY KEY,
    documento_id INTEGER NOT NULL REFERENCES documentos(id) ON DELETE CASCADE,
    pagina INTEGER NOT NULL,
    texto TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_fragmentos ON fragmentos(documento_id);
"""


@contextmanager
def conectar() -> Iterator[sqlite3.Connection]:
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    conexion = sqlite3.connect(RUTA)
    conexion.row_factory = sqlite3.Row
    try:
        conexion.execute("PRAGMA foreign_keys = ON")
        conexion.executescript(ESQUEMA)
        with conexion:  # confirma los cambios, o los deshace si algo falla
            yield conexion
    finally:
        conexion.close()


def guardar(nombre: str, paginas: int, fragmentos: list[Fragmento]) -> dict:
    with conectar() as bd:
        cursor = bd.execute(
            "INSERT INTO documentos (nombre, paginas) VALUES (?, ?)", (nombre, paginas)
        )
        bd.executemany(
            "INSERT INTO fragmentos (documento_id, pagina, texto) VALUES (?, ?, ?)",
            [(cursor.lastrowid, f.pagina, f.texto) for f in fragmentos],
        )
        return {"id": cursor.lastrowid, "nombre": nombre, "paginas": paginas}


def listar() -> list[dict]:
    with conectar() as bd:
        return [dict(f) for f in bd.execute("SELECT * FROM documentos ORDER BY id DESC")]


def leer_fragmentos(documento_id: int | None = None) -> list[Fragmento]:
    """Fragmentos de un documento o, sin identificador, de todos."""
    with conectar() as bd:
        filas = bd.execute(
            """SELECT d.nombre, f.pagina, f.texto
               FROM fragmentos f JOIN documentos d ON d.id = f.documento_id
               WHERE :id IS NULL OR d.id = :id ORDER BY f.id""",
            {"id": documento_id},
        )
        return [Fragmento(f["pagina"], f["texto"], f["nombre"]) for f in filas]


def borrar(documento_id: int) -> bool:
    with conectar() as bd:
        return bd.execute("DELETE FROM documentos WHERE id = ?", (documento_id,)).rowcount > 0
