"""Convierte los errores de la API de IA en mensajes claros para el usuario."""

import logging

import anthropic

registro = logging.getLogger("uvicorn.error")


class ErrorIA(Exception):
    """Fallo al consultar la IA, con un mensaje que se puede mostrar."""


def traducir_error(error: anthropic.APIError) -> ErrorIA:
    registro.error("Fallo de la API de IA: %s", error)
    if isinstance(error, anthropic.AuthenticationError):
        return ErrorIA("La clave de la API no es válida. Revisa el archivo .env.")
    if isinstance(error, anthropic.PermissionDeniedError):
        return ErrorIA("La clave no tiene permiso para usar este modelo.")
    if isinstance(error, anthropic.NotFoundError):
        return ErrorIA("El modelo configurado no existe. Revisa MODELO en .env.")
    if isinstance(error, anthropic.RateLimitError):
        return ErrorIA("La IA recibió demasiadas consultas. Intenta en un momento.")
    if isinstance(error, anthropic.BadRequestError):
        return ErrorIA("La IA rechazó la consulta. Revisa el saldo de tu cuenta y el modelo.")
    if isinstance(error, anthropic.APIConnectionError):
        return ErrorIA("No se pudo conectar con la IA. Revisa tu conexión a internet.")
    return ErrorIA("La IA no está disponible en este momento. Intenta más tarde.")
