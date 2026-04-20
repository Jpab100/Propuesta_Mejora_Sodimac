"""
utils/validators.py
-------------------
Validaciones de datos crudos sobre DataFrames de pandas.

Responsabilidades:
  - Verificar que las columnas requeridas existan en el Excel
  - Detectar filas con valores nulos en campos críticos
  - Validar tipos de datos (valor_cotizado debe ser numérico)

Las funciones lanzan ValueError con mensajes descriptivos
para que el Controller pueda mostrarlos al usuario.
"""

from typing import List
import pandas as pd

from utils.logger import get_logger

logger = get_logger(__name__)

# Columnas que DEBEN existir en el DataFrame normalizado
COLUMNAS_REQUERIDAS: List[str] = ["ot", "orden", "valor_cotizado"]


def validar_columnas(df: pd.DataFrame, origen: str) -> None:
    """
    Verifica que el DataFrame contenga las columnas requeridas.

    Args:
        df:     DataFrame normalizado (columnas ya en minúsculas/snake_case).
        origen: "SAP" o "Máximo" — para mensajes de error contextuales.

    Raises:
        ValueError: Si falta alguna columna requerida.
    """
    faltantes = [c for c in COLUMNAS_REQUERIDAS if c not in df.columns]
    if faltantes:
        msg = (
            f"El archivo de {origen} no contiene las columnas requeridas: "
            f"{faltantes}. Columnas encontradas: {list(df.columns)}"
        )
        logger.error(msg)
        raise ValueError(msg)
    logger.debug("Columnas validadas correctamente para %s.", origen)


def validar_nulos(df: pd.DataFrame, origen: str) -> pd.DataFrame:
    """
    Detecta y elimina filas con valores nulos en columnas críticas.
    Registra un warning por cada fila eliminada.

    Args:
        df:     DataFrame con columnas normalizadas.
        origen: "SAP" o "Máximo".

    Returns:
        DataFrame sin filas nulas en columnas críticas.
    """
    mask_nulos = df[COLUMNAS_REQUERIDAS].isnull().any(axis=1)
    total_nulos = mask_nulos.sum()

    if total_nulos > 0:
        logger.warning(
            "%s: %d fila(s) con valores nulos en columnas críticas — serán ignoradas.",
            origen, total_nulos,
        )

    return df[~mask_nulos].copy()


def validar_tipo_valor(df: pd.DataFrame, origen: str) -> pd.DataFrame:
    """
    Convierte 'valor_cotizado' a numérico.
    Filas con valores no convertibles se eliminan con warning.

    Args:
        df:     DataFrame con columna 'valor_cotizado'.
        origen: "SAP" o "Máximo".

    Returns:
        DataFrame con 'valor_cotizado' como float64, filas inválidas removidas.
    """
    df = df.copy()
    original_count = len(df)

    df["valor_cotizado"] = pd.to_numeric(df["valor_cotizado"], errors="coerce")

    invalidos = df["valor_cotizado"].isnull().sum()
    if invalidos > 0:
        logger.warning(
            "%s: %d fila(s) con 'valor_cotizado' no numérico — serán ignoradas.",
            origen, invalidos,
        )
        df = df.dropna(subset=["valor_cotizado"])

    logger.debug(
        "%s: %d filas válidas de %d originales.", origen, len(df), original_count
    )
    return df


def validar_dataframe(df: pd.DataFrame, origen: str) -> pd.DataFrame:
    """
    Pipeline completo de validación. Llama en orden:
      1. validar_columnas
      2. validar_nulos
      3. validar_tipo_valor

    Args:
        df:     DataFrame a validar.
        origen: "SAP" o "Máximo".

    Returns:
        DataFrame limpio y validado.

    Raises:
        ValueError: Si faltan columnas requeridas.
    """
    validar_columnas(df, origen)
    df = validar_nulos(df, origen)
    df = validar_tipo_valor(df, origen)
    return df
