"""
utils/logger.py
---------------
Logger centralizado con rotación de archivos.

Características:
  - Formato consistente con timestamp, módulo y nivel
  - Salida simultánea a consola y archivo rotativo
  - Un único logger raíz configurable desde settings
"""

import logging
import logging.handlers
import sys
from pathlib import Path

from config.settings import settings


def _configurar_logger_raiz() -> None:
    """Configura el logger raíz una sola vez al importar el módulo."""
    nivel = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    raiz = logging.getLogger()
    if raiz.handlers:
        return  # Ya configurado, no duplicar handlers

    raiz.setLevel(nivel)

    # Handler de consola
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(fmt)
    raiz.addHandler(console_handler)

    # Handler de archivo con rotación (máx 5 MB × 3 archivos)
    log_path: Path = settings.LOG_DIR / "conciliacion.log"
    file_handler = logging.handlers.RotatingFileHandler(
        filename=log_path,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(fmt)
    raiz.addHandler(file_handler)


_configurar_logger_raiz()


def get_logger(name: str) -> logging.Logger:
    """
    Retorna un logger nombrado por módulo.

    Uso:
        from utils.logger import get_logger
        logger = get_logger(__name__)
        logger.info("Mensaje...")
    """
    return logging.getLogger(name)
