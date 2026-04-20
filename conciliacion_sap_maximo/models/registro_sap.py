"""
models/registro_sap.py
----------------------
Modelo ORM para la tabla 'registros_sap'.

Almacena los datos importados desde el archivo Excel de SAP,
asociados a una Carga específica.
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base


class RegistroSAP(Base):
    __tablename__ = "registros_sap"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Referencia a la carga que originó este registro
    carga_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("cargas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Datos de negocio
    ot: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    orden: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    valor_cotizado: Mapped[float] = mapped_column(
        Numeric(precision=18, scale=4), nullable=False
    )

    # Timestamp automático
    creado_en: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )

    # Relación inversa
    carga: Mapped["Carga"] = relationship("Carga", back_populates="registros_sap")

    def __repr__(self) -> str:
        return (
            f"<RegistroSAP ot='{self.ot}' orden='{self.orden}' "
            f"valor={self.valor_cotizado}>"
        )
