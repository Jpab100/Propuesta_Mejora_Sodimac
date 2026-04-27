"""
models/carga.py
---------------
Estructura de datos en memoria para representar una Carga.
"""

from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class Carga:
    nombre_archivo_sap: str
    nombre_archivo_maximo: str
    id: int = 1
    fecha_carga: datetime = field(default_factory=datetime.now)
    estado: str = "PENDIENTE"
    total_registros_sap: int = 0
    total_registros_maximo: int = 0
    total_inconsistencias: int = 0

    def __repr__(self) -> str:
        return (
            f"<Carga id={self.id} "
            f"sap='{self.nombre_archivo_sap}' "
            f"maximo='{self.nombre_archivo_maximo}' "
            f"estado='{self.estado}'>"
        )
