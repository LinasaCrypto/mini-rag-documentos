"""Configuración leída del archivo .env o de las variables de entorno."""

import os

from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
MODELO = os.getenv("MODELO", "").strip() or "claude-opus-5-6"
LIMITE_POR_MINUTO = int(os.getenv("LIMITE_POR_MINUTO") or 15)

# Sin clave, la aplicación responde con ejemplos en lugar de llamar a la IA.
MODO_DEMO = not API_KEY
