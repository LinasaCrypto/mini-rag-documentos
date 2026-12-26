"""Divide un documento en fragmentos cortos que recuerdan su página."""

from dataclasses import dataclass

TAMANO = 1000  # caracteres por fragmento
SOLAPE = 150  # texto repetido entre fragmentos, para no cortar una idea


@dataclass
class Fragmento:
    pagina: int
    texto: str
    documento: str = ""


def dividir(paginas: list[str]) -> list[Fragmento]:
    fragmentos = []
    for numero, pagina in enumerate(paginas, start=1):
        texto = " ".join(pagina.split())
        inicio = 0
        while inicio < len(texto):
            fin = inicio + TAMANO
            if fin < len(texto):
                # Corta en un espacio para no partir una palabra.
                espacio = texto.rfind(" ", inicio + TAMANO // 2, fin)
                fin = espacio if espacio != -1 else fin
            fragmentos.append(Fragmento(numero, texto[inicio:fin].strip()))
            if fin >= len(texto):
                break
            inicio = fin - SOLAPE
    return fragmentos
