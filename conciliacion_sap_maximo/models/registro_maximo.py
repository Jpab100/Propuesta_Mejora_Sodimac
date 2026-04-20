"""
models/registro_maximo.py
-------------------------
Modelo ORM para la tabla 'registros_maximo'.

Almacena los datos importados desde el archivo Excel de Máximo,
asociados a una Carga específica.

Nota: Misma estructura que RegistroSAP de forma intencional —
cada tabla tiene su propio historial independiente.
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base


class RegistroMaximo(Base):
    __tablename__ = "registros_maximo"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    carga_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("cargas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    ot: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    orden: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    valor_cotizado: Mapped[float] = mapped_column(
        Numeric(precision=18, scale=4), nullable=False
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )

    carga: Mapped["Carga"] = relationship("Carga", back_populates="registros_maximo")

    def __repr__(self) -> str:
        return (
            f"<RegistroMaximo ot='{self.ot}' orden='{self.orden}' "
            f"valor={self.valor_cotizado}>"
        )
