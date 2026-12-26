"""Las pruebas nunca llaman a la IA real ni gastan saldo."""

import json
import os

os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["LIMITE_POR_MINUTO"] = "1000"

import anthropic
import httpx2
import pytest

from app import config, ia


@pytest.fixture
def ia_simulada(monkeypatch):
    """Usa el SDK real contra un servidor falso. Devuelve las peticiones recibidas."""

    def preparar(respuesta="", estado=200, motivo="end_turn"):
        texto = respuesta if isinstance(respuesta, str) else json.dumps(respuesta)
        recibidas = []

        def servidor(peticion):
            recibidas.append(json.loads(peticion.content))
            return httpx2.Response(estado, json={
                "id": "msg_1", "type": "message", "role": "assistant", "model": "m",
                "content": [{"type": "text", "text": texto}], "stop_reason": motivo,
                "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1},
            })

        falso = anthropic.Anthropic(
            api_key="prueba",
            max_retries=0,
            http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(servidor)),
        )
        monkeypatch.setattr(config, "MODO_DEMO", False)
        monkeypatch.setattr(ia, "crear_cliente", lambda: falso)
        return recibidas

    return preparar
