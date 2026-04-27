"""
config/settings.py
------------------
Centraliza toda la configuración del sistema.
Lee variables desde el archivo .env usando python-dotenv.
Toda la aplicación importa desde aquí — nunca hardcodeamos valores.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Directorio raíz del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent

# Cargar variables del .env (si existe)
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Parámetros de configuración global del sistema."""

    # ── Aplicación ─────────────────────────────────────────
    APP_NAME: str = os.getenv("APP_NAME", "Conciliación SAP vs Máximo")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")

    # ── Base de datos ───────────────────────────────────────
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'data' / 'conciliacion.db'}"
    )

    # ── Comparación de valores ──────────────────────────────
    # Diferencia mínima para considerar un valor como diferente.
    # 0.0 = comparación exacta (sin tolerancia)
    VALOR_TOLERANCIA: float = float(os.getenv("VALOR_TOLERANCIA", "0.0"))

    # ── Columnas esperadas en Excel ─────────────────────────
    # Encabezados reales en el archivo Excel (siempre en este orden):
    #   N° OT | ORDEN | VALOR COTIZADO
    #
    # Las claves son los nombres YA normalizados por _normalizar_nombre()
    # (lowercase, sin tildes, espacios → '_').
    # El símbolo ° no es un diacrítico, por lo que se conserva.
    COLUMNAS_SAP: dict = {
        "n°_ot": "ot",
        "orden": "orden",
        "valor_cotizado": "valor_cotizado",
    }
    # Encabezados reales en Máximo: ot maximo | orden | costo max
    COLUMNAS_MAXIMO: dict = {
        "ot_maximo": "ot",
        "orden": "orden",
        "costo_max": "valor_cotizado",
    }

    # ── Logging ─────────────────────────────────────────────
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_DIR: Path = BASE_DIR / os.getenv("LOG_DIR", "logs")

    # ── Directorios necesarios ──────────────────────────────
    DATA_DIR: Path = BASE_DIR / "data"

    def __init__(self):
        # Crear directorios si no existen al inicializar
        self.LOG_DIR.mkdir(parents=True, exist_ok=True)
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)


# Instancia global — importar desde cualquier módulo:
#   from config.settings import settings
settings = Settings()
