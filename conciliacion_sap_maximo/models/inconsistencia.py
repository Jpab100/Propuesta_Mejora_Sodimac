"""
models/inconsistencia.py
------------------------
Estructura de datos en memoria para Inconsistencia.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class TipoInconsistencia(str, Enum):
    """Enum de Python para usar en el Controller con type safety."""
    OT_FALTANTE_EN_MAXIMO    = "OT_FALTANTE_EN_MAXIMO"
    OT_FALTANTE_EN_SAP       = "OT_FALTANTE_EN_SAP"
    ORDEN_FALTANTE_EN_MAXIMO = "ORDEN_FALTANTE_EN_MAXIMO"
    ORDEN_FALTANTE_EN_SAP    = "ORDEN_FALTANTE_EN_SAP"
    VALOR_DIFERENTE          = "VALOR_DIFERENTE"


# Etiquetas amigables para la UI
ETIQUETA_TIPO: dict[str, str] = {
    TipoInconsistencia.OT_FALTANTE_EN_MAXIMO:    "OT faltante en Máximo",
    TipoInconsistencia.OT_FALTANTE_EN_SAP:       "OT faltante en SAP",
    TipoInconsistencia.ORDEN_FALTANTE_EN_MAXIMO: "Orden faltante en Máximo",
    TipoInconsistencia.ORDEN_FALTANTE_EN_SAP:    "Orden faltante en SAP",
    TipoInconsistencia.VALOR_DIFERENTE:          "Valor diferente",
}

@dataclass
class Inconsistencia:
    ot: str
    tipo_inconsistencia: str
    orden: Optional[str] = None
    valor_sap: Optional[float] = None
    valor_maximo: Optional[float] = None
    diferencia: Optional[float] = None
    descripcion: Optional[str] = None
    carga_id: int = 1
    id: int = 0
    detectada_en: datetime = field(default_factory=datetime.now)

    def __repr__(self) -> str:
        return (
            f"<Inconsistencia ot='{self.ot}' orden='{self.orden}' "
            f"tipo='{self.tipo_inconsistencia}'>"
        )
