"""Partes del servidor que no dependen de lo que hace la aplicación."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.errores_ia import ErrorIA

ESTATICOS = Path(__file__).parent / "static"


class EntradaInvalida(Exception):
    """Lo que envió el usuario no sirve. El mensaje se le muestra tal cual."""

    def __init__(self, mensaje: str, codigo: int = 422) -> None:
        super().__init__(mensaje)
        self.codigo = codigo


def crear_app(titulo: str, descripcion: str) -> FastAPI:
    app = FastAPI(title=titulo, description=descripcion, version="1.0.0")
    app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")

    @app.get("/", include_in_schema=False)
    def inicio() -> FileResponse:
        return FileResponse(ESTATICOS / "index.html")

    @app.get("/api/estado")
    def estado() -> dict:
        return {"demo": config.MODO_DEMO}

    @app.exception_handler(EntradaInvalida)
    def entrada_invalida(_: Request, error: EntradaInvalida) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=error.codigo)

    @app.exception_handler(ErrorIA)
    def fallo_ia(_: Request, error: ErrorIA) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=502)

    return app
