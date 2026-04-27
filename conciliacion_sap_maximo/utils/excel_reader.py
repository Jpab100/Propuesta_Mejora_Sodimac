"""
utils/excel_reader.py
---------------------
Lectura y normalización de archivos Excel con pandas.

Responsabilidades:
  - Leer el archivo Excel (.xlsx / .xls)
  - Normalizar nombres de columnas (lowercase, strip, sin tildes)
  - Mapear columnas del Excel al esquema interno del sistema
  - Retornar un DataFrame limpio y validado

No persiste nada en la BD — eso es responsabilidad del Controller.
"""

from pathlib import Path
from typing import Optional
import unicodedata

import pandas as pd

from config.settings import settings
from utils.logger import get_logger
from utils.validators import validar_dataframe

logger = get_logger(__name__)


def _normalizar_nombre(nombre: str) -> str:
    """
    Normaliza un nombre de columna:
      - Convierte a minúsculas
      - Elimina espacios extremos
      - Quita tildes/acentos
      - Reemplaza espacios intermedios por '_'

    Ejemplos:
      "Valor Cotizado"  → "valor_cotizado"
      "OT"              → "ot"
      "N° OT"           → "n°_ot"   (° no es diacrítico, se conserva)
      "Número Órden"    → "numero_orden"
    """
    # Eliminar tildes/diacríticos
    nfkd = unicodedata.normalize("NFKD", nombre)
    sin_tildes = "".join(c for c in nfkd if not unicodedata.combining(c))
    return sin_tildes.strip().lower().replace(" ", "_")


def _mapear_columnas(df: pd.DataFrame, mapa: dict) -> pd.DataFrame:
    """
    Renombra columnas del DataFrame según un mapa {nombre_excel: nombre_interno}.
    El mapa también está normalizado (lowercase/snake_case).

    Args:
        df:   DataFrame con columnas ya normalizadas.
        mapa: dict del tipo {"valor_cotizado": "valor_cotizado"} (desde settings).

    Returns:
        DataFrame con columnas renombradas al esquema interno.
    """
    # Normalizar las claves del mapa también
    mapa_normalizado = {_normalizar_nombre(k): v for k, v in mapa.items()}

    # Solo renombrar columnas que existan en el DF
    renombrar = {
        col_excel: col_interno
        for col_excel, col_interno in mapa_normalizado.items()
        if col_excel in df.columns
    }

    return df.rename(columns=renombrar)


def leer_excel_sap(ruta: str | Path, hoja: Optional[str | int] = 0) -> pd.DataFrame:
    """
    Lee y normaliza el archivo Excel de SAP.

    Args:
        ruta: Ruta absoluta o relativa al archivo .xlsx / .xls
        hoja: Nombre o índice de la hoja a leer (default: primera hoja)

    Returns:
        DataFrame limpio con columnas: ot, orden, valor_cotizado

    Raises:
        FileNotFoundError: Si el archivo no existe.
        ValueError: Si las columnas requeridas no se encuentran.
    """
    return _leer_y_normalizar(ruta, hoja, settings.COLUMNAS_SAP, "SAP")


def leer_excel_maximo(ruta: str | Path, hoja: Optional[str | int] = 0) -> pd.DataFrame:
    """
    Lee y normaliza el archivo Excel de Máximo.

    Args:
        ruta: Ruta absoluta o relativa al archivo .xlsx / .xls
        hoja: Nombre o índice de la hoja a leer (default: primera hoja)

    Returns:
        DataFrame limpio con columnas: ot, orden, valor_cotizado

    Raises:
        FileNotFoundError: Si el archivo no existe.
        ValueError: Si las columnas requeridas no se encuentran.
    """
    return _leer_y_normalizar(ruta, hoja, settings.COLUMNAS_MAXIMO, "Máximo")


def _leer_y_normalizar(
    ruta: str | Path,
    hoja: str | int,
    mapa_columnas: dict,
    origen: str,
) -> pd.DataFrame:
    """
    Lógica interna compartida por leer_excel_sap y leer_excel_maximo.
    """
    ruta = Path(ruta)
    if not ruta.exists():
        raise FileNotFoundError(f"Archivo de {origen} no encontrado: {ruta}")

    logger.info("Leyendo archivo %s: %s (hoja=%s)", origen, ruta.name, hoja)

    try:
        df = pd.read_excel(ruta, sheet_name=hoja, dtype=str)
    except Exception as exc:
        logger.error("Error al leer archivo de %s: %s", origen, exc)
        raise

    # 1. Normalizar nombres de columnas
    df.columns = [_normalizar_nombre(str(c)) for c in df.columns]

    # 2. Mapear al esquema interno
    df = _mapear_columnas(df, mapa_columnas)

    # 3. Eliminar columnas que no usaremos
    columnas_internas = list(mapa_columnas.values())
    df = df[[c for c in columnas_internas if c in df.columns]]

    # 4. Normalizar valores de las columnas clave (strip + uppercase en OT/Orden)
    if "ot" in df.columns:
        df["ot"] = df["ot"].astype(str).str.strip().str.upper()
    if "orden" in df.columns:
        df["orden"] = df["orden"].astype(str).str.strip().str.upper()

    # 5. Pipeline de validación
    df = validar_dataframe(df, origen)

    logger.info(
        "Archivo de %s cargado exitosamente: %d registros.", origen, len(df)
    )
    return df
