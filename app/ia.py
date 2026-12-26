"""Redacta la respuesta a partir de los fragmentos encontrados."""

import re
from functools import lru_cache

import anthropic

from app import config
from app.errores_ia import ErrorIA, traducir_error
from app.fragmentos import Fragmento
from app.prompt import PROMPT


@lru_cache
def crear_cliente() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=config.API_KEY)


def responder(pregunta: str, fragmentos: list[Fragmento]) -> str:
    if config.MODO_DEMO:
        return (
            "Respuesta de demostración. Este es el fragmento más parecido a tu pregunta: "
            f"«{fragmentos[0].texto[:300]}» [1]"
        )

    contexto = "\n\n".join(
        f"<fragmento>\nNúmero: {i}\nDocumento: {f.documento}\nPágina: {f.pagina}\n"
        f"Texto: {f.texto}\n</fragmento>"
        for i, f in enumerate(fragmentos, start=1)
    )
    try:
        respuesta = crear_cliente().messages.create(
            model=config.MODELO,
            max_tokens=8000,
            output_config={"effort": "low"},
            system=PROMPT.texto(),
            messages=[{"role": "user", "content": f"{contexto}\n\nPregunta: {pregunta}"}],
        )
    except anthropic.APIError as error:
        raise traducir_error(error) from error

    texto = "".join(b.text for b in respuesta.content if b.type == "text").strip()
    if respuesta.stop_reason != "end_turn" or not texto:
        raise ErrorIA("La IA no pudo completar la respuesta. Intenta de nuevo.")
    return texto


def citas_usadas(respuesta: str, total: int) -> list[int]:
    """Números citados en la respuesta, sin repetir y descartando los que no existen."""
    numeros = {int(n) for n in re.findall(r"\[(\d{1,3})\]", respuesta)}
    return sorted(n for n in numeros if 1 <= n <= total)
