"""Límite de consultas por IP, para que nadie agote el saldo de la clave.

Se guarda en memoria: sirve para un solo proceso. Con varios servidores
haría falta un almacén compartido, como Redis.
"""

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from app import config

VENTANA_SEGUNDOS = 60
_consultas: dict[str, deque[float]] = defaultdict(deque)


def limitar_consultas(request: Request) -> None:
    ip = request.client.host if request.client else "desconocida"
    ahora = time.monotonic()
    recientes = _consultas[ip]
    while recientes and ahora - recientes[0] > VENTANA_SEGUNDOS:
        recientes.popleft()
    if len(recientes) >= config.LIMITE_POR_MINUTO:
        raise HTTPException(429, "Demasiadas consultas seguidas. Espera un minuto.")
    recientes.append(ahora)
