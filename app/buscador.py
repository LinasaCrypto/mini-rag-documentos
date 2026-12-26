"""Búsqueda de fragmentos con BM25, el algoritmo clásico de los buscadores.

Un fragmento sube de posición si contiene palabras de la pregunta, y más si
esas palabras son poco comunes en el documento.
"""

import math
import re
import unicodedata
from collections import Counter

K1 = 1.5  # cuánto suma repetir una palabra
B = 0.75  # cuánto se penaliza a los fragmentos largos

VACIAS = set(
    "a al algo ante como con cual cuales cuando de del desde donde e el ella en entre era es "
    "esa ese eso esta este esto fue ha hay la las le les lo los mas me mi muy no nos o para "
    "pero por porque que quien se ser si sin sobre son su sus te tiene tu un una uno unos y "
    "ya the of and to in is are for what how".split()
)


def palabras(texto: str) -> list[str]:
    """Pasa a minúsculas, quita tildes y descarta palabras sin significado."""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c)
    )
    return [_raiz(p) for p in re.findall(r"[a-z0-9]+", sin_tildes) if p not in VACIAS]


def _raiz(palabra: str) -> str:
    """Iguala plurales sencillos: «pagos» con «pago», «meses» con «mes»."""
    if len(palabra) > 4 and palabra.endswith("es"):
        return palabra[:-2]
    if len(palabra) > 3 and palabra[-1] in "se":
        return palabra[:-1]
    return palabra


def buscar(pregunta: str, textos: list[str], cantidad: int = 5) -> list[int]:
    """Devuelve las posiciones de los textos más relevantes, del mejor al peor."""
    documentos = [Counter(palabras(t)) for t in textos]
    largos = [sum(d.values()) for d in documentos]
    promedio = sum(largos) / len(largos) if largos and sum(largos) else 1
    puntajes = [0.0] * len(textos)

    for termino in set(palabras(pregunta)):
        apariciones = sum(1 for d in documentos if termino in d)
        if not apariciones:
            continue
        rareza = math.log(1 + (len(textos) - apariciones + 0.5) / (apariciones + 0.5))
        for i, documento in enumerate(documentos):
            veces = documento[termino]
            ajuste = K1 * (1 - B + B * largos[i] / promedio)
            puntajes[i] += rareza * veces * (K1 + 1) / (veces + ajuste)

    orden = sorted(range(len(textos)), key=lambda i: puntajes[i], reverse=True)
    return [i for i in orden[:cantidad] if puntajes[i] > 0]
