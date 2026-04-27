"""
controllers/carga_controller.py
--------------------------------
Orquesta la importación de archivos Excel a la memoria.

Responsabilidades:
  1. Recibir las rutas de los archivos SAP y Máximo
  2. Leer y validar con ExcelReader
  3. Crear los RegistroSAP y RegistroMaximo en memoria
  4. Notificar al llamador con resultado y totales
"""

from pathlib import Path
from typing import Callable, Optional

import pandas as pd

from models.carga import Carga
from models.registro_sap import RegistroSAP
from models.registro_maximo import RegistroMaximo
from utils.excel_reader import leer_excel_sap, leer_excel_maximo
from utils.logger import get_logger

logger = get_logger(__name__)


class ResultadoCarga:
    """DTO (Data Transfer Object) con el resultado de una carga."""

    def __init__(
        self,
        carga_id: int,
        total_sap: int,
        total_maximo: int,
        exitoso: bool,
        mensaje: str,
        registros_sap: list[RegistroSAP] = None,
        registros_maximo: list[RegistroMaximo] = None,
    ):
        self.carga_id = carga_id
        self.total_sap = total_sap
        self.total_maximo = total_maximo
        self.exitoso = exitoso
        self.mensaje = mensaje
        self.registros_sap = registros_sap or []
        self.registros_maximo = registros_maximo or []

    def __repr__(self) -> str:
        return (
            f"<ResultadoCarga id={self.carga_id} "
            f"sap={self.total_sap} maximo={self.total_maximo} "
            f"ok={self.exitoso}>"
        )


def cargar_archivos(
    ruta_sap: str | Path,
    ruta_maximo: str | Path,
    hoja_sap: str | int = 0,
    hoja_maximo: str | int = 0,
    callback_progreso: Optional[Callable[[str], None]] = None,
) -> ResultadoCarga:
    """
    Pipeline completo de importación de archivos Excel.

    Args:
        ruta_sap:           Ruta al archivo Excel de SAP.
        ruta_maximo:        Ruta al archivo Excel de Máximo.
        hoja_sap:           Nombre o índice de hoja del Excel SAP.
        hoja_maximo:        Nombre o índice de hoja del Excel Máximo.
        callback_progreso:  Función opcional para notificar progreso a la UI.
                            Recibe un string con el mensaje de estado.

    Returns:
        ResultadoCarga con id de carga, totales, estado y listas de registros.

    Raises:
        FileNotFoundError: Si alguno de los archivos no existe.
        ValueError:        Si los datos no pasan la validación.
    """

    def _notificar(msg: str) -> None:
        logger.info(msg)
        if callback_progreso:
            callback_progreso(msg)

    ruta_sap = Path(ruta_sap)
    ruta_maximo = Path(ruta_maximo)

    _notificar("Leyendo archivo SAP...")
    df_sap = leer_excel_sap(ruta_sap, hoja_sap)

    _notificar("Leyendo archivo Máximo...")
    df_maximo = leer_excel_maximo(ruta_maximo, hoja_maximo)

    _notificar("Convirtiendo registros a memoria...")

    # Generar un ID único basado en el timestamp para la sesión en memoria
    import time
    carga_id = int(time.time())

    # Creación de objetos en memoria
    registros_sap = _df_a_registros_sap(df_sap, carga_id)
    registros_maximo = _df_a_registros_maximo(df_maximo, carga_id)

    _notificar(
        f"Carga completada — SAP: {len(df_sap)} registros, "
        f"Máximo: {len(df_maximo)} registros."
    )

    return ResultadoCarga(
        carga_id=carga_id,
        total_sap=len(df_sap),
        total_maximo=len(df_maximo),
        exitoso=True,
        mensaje="Archivos importados correctamente.",
        registros_sap=registros_sap,
        registros_maximo=registros_maximo,
    )


# ── Helpers privados ─────────────────────────────────────────────────────────

def _df_a_registros_sap(df: pd.DataFrame, carga_id: int) -> list[RegistroSAP]:
    return [
        RegistroSAP(
            carga_id=carga_id,
            ot=row["ot"],
            orden=row["orden"],
            valor_cotizado=float(row["valor_cotizado"]),
        )
        for _, row in df.iterrows()
    ]


def _df_a_registros_maximo(df: pd.DataFrame, carga_id: int) -> list[RegistroMaximo]:
    return [
        RegistroMaximo(
            carga_id=carga_id,
            ot=row["ot"],
            orden=row["orden"],
            valor_cotizado=float(row["valor_cotizado"]),
        )
        for _, row in df.iterrows()
    ]
