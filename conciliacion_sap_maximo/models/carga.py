"""
models/carga.py
---------------
Modelo ORM para la tabla 'cargas'.

Representa cada proceso de importación / conciliación ejecutado.
Actúa como cabecera (header) que agrupa los registros SAP,
registros Máximo e inconsistencias de cada ejecución.

Esto permite mantener historial de conciliaciones.
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base


class Carga(Base):
    __tablename__ = "cargas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Nombres de los archivos cargados
    nombre_archivo_sap: Mapped[str] = mapped_column(String(255), nullable=False)
    nombre_archivo_maximo: Mapped[str] = mapped_column(String(255), nullable=False)

    # Timestamp automático de la carga
    fecha_carga: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )

    # Estado del proceso: 'PENDIENTE', 'COMPLETADO', 'ERROR'
    estado: Mapped[str] = mapped_column(String(20), default="PENDIENTE", nullable=False)

    # Resumen estadístico (se actualiza al finalizar la conciliación)
    total_registros_sap: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_registros_maximo: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_inconsistencias: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Relaciones (lazy="dynamic" permite filtrar sin cargar todos en memoria)
    registros_sap: Mapped[List["RegistroSAP"]] = relationship(
        "RegistroSAP",
        back_populates="carga",
        cascade="all, delete-orphan",
        lazy="select",
    )
    registros_maximo: Mapped[List["RegistroMaximo"]] = relationship(
        "RegistroMaximo",
        back_populates="carga",
        cascade="all, delete-orphan",
        lazy="select",
    )
    inconsistencias: Mapped[List["Inconsistencia"]] = relationship(
        "Inconsistencia",
        back_populates="carga",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self) -> str:
        return (
            f"<Carga id={self.id} "
            f"sap='{self.nombre_archivo_sap}' "
            f"maximo='{self.nombre_archivo_maximo}' "
            f"estado='{self.estado}'>"
        )
