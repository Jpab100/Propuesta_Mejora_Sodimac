"""
main.py
--------
Punto de entrada del sistema de conciliación SAP vs Máximo.

Responsabilidades:
  1. Inicializar la base de datos (crear tablas si no existen)
  2. Crear y lanzar la ventana principal de Tkinter

Uso:
    python main.py
"""

import sys
from pathlib import Path

# ── Garantizar que el directorio raíz esté en el path ───────────────────────
# Necesario cuando se ejecuta desde fuera del directorio del proyecto.
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# ── Importaciones del proyecto ───────────────────────────────────────────────
from config.database import init_db
from utils.logger import get_logger

logger = get_logger(__name__)


def main():
    """Función principal de la aplicación."""
    logger.info("=" * 60)
    logger.info("Iniciando Sistema de Conciliación SAP vs Máximo")
    logger.info("=" * 60)

    # 1. Inicializar base de datos
    try:
        init_db()
    except Exception as exc:
        logger.critical("No se pudo inicializar la base de datos: %s", exc, exc_info=True)
        print(f"\n❌ Error crítico: No se pudo conectar a la base de datos.\n{exc}")
        sys.exit(1)

    # 2. Lanzar interfaz gráfica
    try:
        from views.main_window import MainWindow
        app = MainWindow()
        logger.info("Interfaz gráfica iniciada.")
        app.mainloop()
    except Exception as exc:
        logger.critical("Error fatal en la aplicación: %s", exc, exc_info=True)
        print(f"\n❌ Error fatal: {exc}")
        sys.exit(1)

    logger.info("Aplicación cerrada correctamente.")


if __name__ == "__main__":
    main()
