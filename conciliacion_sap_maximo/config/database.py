"""
config/database.py
------------------
Gestión de la conexión a la base de datos mediante SQLAlchemy.

Motor configurado para MySQL (XAMPP).

Provee:
  - engine       : motor MySQL vía mysql-connector-python
  - SessionLocal : fábrica de sesiones
  - get_db()     : context manager para uso seguro de sesiones
  - init_db()    : crea la BD y las tablas si no existen
"""

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


# ── Engine ───────────────────────────────────────────────────────────────────
# pool_recycle evita el error "MySQL server has gone away" en conexiones largas
engine = create_engine(
    settings.DATABASE_URL,
    echo=False,           # Cambiar a True para ver el SQL generado (debug)
    pool_pre_ping=True,   # Verifica la conexión antes de usarla
    pool_recycle=1800,    # Recicla conexiones cada 30 minutos
    pool_size=5,          # Conexiones simultáneas en el pool
    max_overflow=10,      # Conexiones adicionales permitidas sobre pool_size
)


# ── Session Factory ──────────────────────────────────────────────────────────
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,  # Evita queries adicionales post-commit
)


# ── Context manager ─────────────────────────────────────────────────────────
@contextmanager
def get_db() -> Generator[Session, None, None]:
    """
    Uso recomendado en controllers:

        with get_db() as db:
            db.add(objeto)
            db.commit()

    Garantiza rollback automático en caso de excepción.
    """
    db: Session = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.error("Error en sesión de BD: %s", exc, exc_info=True)
        raise
    finally:
        db.close()


# ── Inicialización ───────────────────────────────────────────────────────────
def _crear_base_de_datos_si_no_existe() -> None:
    """
    MySQL no crea la base de datos automáticamente.
    Este helper se conecta sin especificar una BD y la crea si no existe.
    """
    import re
    from sqlalchemy import create_engine as _ce

    # Extraer nombre de BD de la URL  (ej. .../conciliacion_db)
    match = re.search(r"/([^/?]+)(\?|$)", settings.DATABASE_URL)
    if not match:
        logger.warning("No se pudo extraer el nombre de la BD de la URL.")
        return

    db_name = match.group(1)

    # URL sin el nombre de BD (para conectar a MySQL sin seleccionar BD)
    url_sin_bd = re.sub(r"/[^/?]+(\?|$)", "/\1", settings.DATABASE_URL)
    url_sin_bd = settings.DATABASE_URL.rsplit("/", 1)[0]

    try:
        tmp_engine = _ce(url_sin_bd, pool_pre_ping=True, pool_size=1, max_overflow=0)
        with tmp_engine.connect() as conn:
            conn.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                    f"CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"
                )
            )
            conn.commit()
        tmp_engine.dispose()
        logger.info("Base de datos '%s' verificada/creada en MySQL.", db_name)
    except Exception as exc:
        logger.warning("No se pudo crear la BD automáticamente: %s", exc)


def init_db() -> None:
    """
    1. Crea la base de datos MySQL si no existe.
    2. Crea todas las tablas definidas en los modelos ORM.

    Llamar una sola vez al iniciar la aplicación (main.py).
    """
    _crear_base_de_datos_si_no_existe()

    # Importación local para evitar importaciones circulares
    from models.base import Base  # noqa: F401
    import models.carga           # noqa: F401
    import models.registro_sap    # noqa: F401
    import models.registro_maximo # noqa: F401
    import models.inconsistencia  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.info("Tablas creadas/verificadas en MySQL.")

