import os
from pathlib import Path

from dotenv import load_dotenv

# En local se lee src/.env; en Docker las variables vienen de docker-compose.yml.
# No pisa variables que ya existan (así las pruebas pueden usar otra base).
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def _requerida(nombre: str) -> str:
    valor = os.getenv(nombre)
    if not valor:
        raise RuntimeError(f"Falta la variable de entorno {nombre} (ver src/.env.example)")
    return valor


def _con_driver(url: str) -> str:
    """Acepta el enlace "postgresql://..." y le pone el driver psycopg."""
    for prefijo in ("postgres://", "postgresql://"):
        if url.startswith(prefijo):
            return "postgresql+psycopg://" + url.removeprefix(prefijo)
    return url


DATABASE_URL: str = _con_driver(_requerida("DATABASE_URL"))

APP_NAME: str = os.getenv("APP_NAME", "pronostico-ventas")
CORS_ORIGINS: list[str] = [
    o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5170").split(",") if o.strip()
]

ENTRENAMIENTO_RONDAS: int = int(os.getenv("ENTRENAMIENTO_RONDAS", "400"))
BACKTEST_ORIGENES: int = int(os.getenv("BACKTEST_ORIGENES", "8"))
ENTRENAMIENTO_AL_ARRANCAR: bool = os.getenv("ENTRENAMIENTO_AL_ARRANCAR", "true").lower() != "false"

# Base del campo "type" de los errores RFC 9457.
ERRORES_URL_BASE: str = os.getenv("ERRORES_URL_BASE", "urn:pronostico-ventas:error")
