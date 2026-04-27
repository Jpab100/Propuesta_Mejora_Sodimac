"""
models/registro_sap.py
----------------------
Estructura de datos en memoria para un registro SAP.
"""

from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class RegistroSAP:
    ot: str
    orden: str
    valor_cotizado: float
    carga_id: int = 1
    id: int = 0
    creado_en: datetime = field(default_factory=datetime.now)

    def __repr__(self) -> str:
        return (
            f"<RegistroSAP ot='{self.ot}' orden='{self.orden}' "
            f"valor={self.valor_cotizado}>"
        )
