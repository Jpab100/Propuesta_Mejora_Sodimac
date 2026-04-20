"""
models/inconsistencia.py
------------------------
Modelo ORM para la tabla 'inconsistencias'.

Tipos de inconsistencia (campo 'tipo_inconsistencia'):
  - OT_FALTANTE_EN_MAXIMO   : OT presente en SAP, ausente en Máximo
  - OT_FALTANTE_EN_SAP      : OT presente en Máximo, ausente en SAP
  - ORDEN_FALTANTE_EN_MAXIMO: OT coincide, pero la orden no existe en Máximo
  - ORDEN_FALTANTE_EN_SAP   : OT coincide, pero la orden no existe en SAP
  - VALOR_DIFERENTE         : OT + Orden coinciden, pero el valor difiere
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base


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


class Inconsistencia(Base):
    __tablename__ = "inconsistencias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    carga_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("cargas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Datos de la discrepancia
    ot: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    orden: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Tipo de inconsistencia (almacenado como string en BD)
    tipo_inconsistencia: Mapped[str] = mapped_column(
        String(40), nullable=False, index=True
    )

    # Valores para tipo VALOR_DIFERENTE (nullable para otros tipos)
    valor_sap: Mapped[Optional[float]] = mapped_column(
        Numeric(precision=18, scale=4), nullable=True
    )
    valor_maximo: Mapped[Optional[float]] = mapped_column(
        Numeric(precision=18, scale=4), nullable=True
    )
    diferencia: Mapped[Optional[float]] = mapped_column(
        Numeric(precision=18, scale=4), nullable=True
    )

    # Descripción legible generada automáticamente
    descripcion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    detectada_en: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )

    carga: Mapped["Carga"] = relationship("Carga", back_populates="inconsistencias")

    def __repr__(self) -> str:
        return (
            f"<Inconsistencia ot='{self.ot}' orden='{self.orden}' "
            f"tipo='{self.tipo_inconsistencia}'>"
        )
