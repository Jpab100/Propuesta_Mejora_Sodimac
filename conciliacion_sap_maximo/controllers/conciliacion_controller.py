"""
controllers/conciliacion_controller.py
---------------------------------------
Núcleo del sistema: compara registros SAP vs Máximo y detecta inconsistencias.

Algoritmo en tres pasadas:
  1. Comparar conjuntos de OT → detectar OTs faltantes en cada lado
  2. Para OTs en común, comparar conjuntos de Órdenes → detectar órdenes faltantes
  3. Para OT+Orden en común, comparar valores cotizados → detectar diferencias

Resultado: lista de Inconsistencias guardadas en BD + estadísticas.
"""

from dataclasses import dataclass
from typing import Callable, List, Optional

from sqlalchemy.orm import Session

from config.database import get_db
from config.settings import settings
from models.carga import Carga
from models.inconsistencia import Inconsistencia, TipoInconsistencia
from models.registro_sap import RegistroSAP
from models.registro_maximo import RegistroMaximo
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ResultadoConciliacion:
    """Resumen estadístico del proceso de conciliación."""
    carga_id: int
    total_inconsistencias: int
    ot_faltantes_maximo: int
    ot_faltantes_sap: int
    ordenes_faltantes_maximo: int
    ordenes_faltantes_sap: int
    valores_diferentes: int
    exitoso: bool
    mensaje: str


def ejecutar_conciliacion(
    carga_id: int,
    callback_progreso: Optional[Callable[[str], None]] = None,
) -> ResultadoConciliacion:
    """
    Ejecuta la conciliación completa para una Carga dada.

    Args:
        carga_id:          ID de la Carga previamente importada.
        callback_progreso: Función opcional para notificar progreso a la UI.

    Returns:
        ResultadoConciliacion con totales por tipo de inconsistencia.

    Raises:
        ValueError: Si la Carga no existe o no está en estado 'CARGADO'.
    """

    def _notificar(msg: str) -> None:
        logger.info(msg)
        if callback_progreso:
            callback_progreso(msg)

    with get_db() as db:
        carga = db.get(Carga, carga_id)
        if carga is None:
            raise ValueError(f"No existe una Carga con id={carga_id}.")
        if carga.estado not in ("CARGADO", "COMPLETADO"):
            raise ValueError(
                f"La Carga id={carga_id} está en estado '{carga.estado}'. "
                "Se requiere estado 'CARGADO'."
            )

        _notificar("Cargando registros de SAP desde la base de datos...")
        registros_sap = _obtener_registros_sap(db, carga_id)

        _notificar("Cargando registros de Máximo desde la base de datos...")
        registros_maximo = _obtener_registros_maximo(db, carga_id)

        _notificar("Comparando datos...")
        inconsistencias = _comparar(registros_sap, registros_maximo)

        _notificar(f"Se detectaron {len(inconsistencias)} inconsistencia(s). Guardando...")
        for inc in inconsistencias:
            inc.carga_id = carga_id
            db.add(inc)

        # Actualizar estadísticas en la Carga
        conteos = _contar_por_tipo(inconsistencias)
        carga.total_inconsistencias = len(inconsistencias)
        carga.estado = "COMPLETADO"

    _notificar("Conciliación finalizada.")

    return ResultadoConciliacion(
        carga_id=carga_id,
        total_inconsistencias=len(inconsistencias),
        ot_faltantes_maximo=conteos.get(TipoInconsistencia.OT_FALTANTE_EN_MAXIMO, 0),
        ot_faltantes_sap=conteos.get(TipoInconsistencia.OT_FALTANTE_EN_SAP, 0),
        ordenes_faltantes_maximo=conteos.get(TipoInconsistencia.ORDEN_FALTANTE_EN_MAXIMO, 0),
        ordenes_faltantes_sap=conteos.get(TipoInconsistencia.ORDEN_FALTANTE_EN_SAP, 0),
        valores_diferentes=conteos.get(TipoInconsistencia.VALOR_DIFERENTE, 0),
        exitoso=True,
        mensaje="Conciliación completada exitosamente.",
    )


# ── Helpers privados ─────────────────────────────────────────────────────────

def _obtener_registros_sap(db: Session, carga_id: int) -> List[RegistroSAP]:
    return db.query(RegistroSAP).filter(RegistroSAP.carga_id == carga_id).all()


def _obtener_registros_maximo(db: Session, carga_id: int) -> List[RegistroMaximo]:
    return db.query(RegistroMaximo).filter(RegistroMaximo.carga_id == carga_id).all()


def _comparar(
    registros_sap: List[RegistroSAP],
    registros_maximo: List[RegistroMaximo],
) -> List[Inconsistencia]:
    """
    Algoritmo central de comparación.

    Estructura de índices:
      - idx_sap    : {ot: {orden: valor_cotizado}}
      - idx_maximo : {ot: {orden: valor_cotizado}}
    """
    inconsistencias: List[Inconsistencia] = []
    tolerancia: float = settings.VALOR_TOLERANCIA

    # Construir índices anidados
    idx_sap = _construir_indice(registros_sap)
    idx_maximo = _construir_indice(registros_maximo)

    ots_sap = set(idx_sap.keys())
    ots_maximo = set(idx_maximo.keys())

    # ── Pasada 1: OTs ───────────────────────────────────────────────────────

    # OTs en SAP que no están en Máximo
    for ot in sorted(ots_sap - ots_maximo):
        inconsistencias.append(_crear(
            ot=ot,
            tipo=TipoInconsistencia.OT_FALTANTE_EN_MAXIMO,
            descripcion=f"OT '{ot}' existe en SAP pero no en Máximo.",
        ))

    # OTs en Máximo que no están en SAP
    for ot in sorted(ots_maximo - ots_sap):
        inconsistencias.append(_crear(
            ot=ot,
            tipo=TipoInconsistencia.OT_FALTANTE_EN_SAP,
            descripcion=f"OT '{ot}' existe en Máximo pero no en SAP.",
        ))

    # ── Pasadas 2 y 3: OTs comunes ──────────────────────────────────────────
    for ot in sorted(ots_sap & ots_maximo):
        ordenes_sap = set(idx_sap[ot].keys())
        ordenes_maximo = set(idx_maximo[ot].keys())

        # Pasada 2a: Órdenes en SAP ausentes en Máximo
        for orden in sorted(ordenes_sap - ordenes_maximo):
            inconsistencias.append(_crear(
                ot=ot,
                orden=orden,
                tipo=TipoInconsistencia.ORDEN_FALTANTE_EN_MAXIMO,
                descripcion=(
                    f"OT '{ot}' | Orden '{orden}' existe en SAP pero no en Máximo."
                ),
            ))

        # Pasada 2b: Órdenes en Máximo ausentes en SAP
        for orden in sorted(ordenes_maximo - ordenes_sap):
            inconsistencias.append(_crear(
                ot=ot,
                orden=orden,
                tipo=TipoInconsistencia.ORDEN_FALTANTE_EN_SAP,
                descripcion=(
                    f"OT '{ot}' | Orden '{orden}' existe en Máximo pero no en SAP."
                ),
            ))

        # Pasada 3: Comparar valores para órdenes que existen en ambos
        for orden in sorted(ordenes_sap & ordenes_maximo):
            val_sap = float(idx_sap[ot][orden])
            val_maximo = float(idx_maximo[ot][orden])
            diferencia = abs(val_sap - val_maximo)

            if diferencia > tolerancia:
                inconsistencias.append(_crear(
                    ot=ot,
                    orden=orden,
                    tipo=TipoInconsistencia.VALOR_DIFERENTE,
                    valor_sap=val_sap,
                    valor_maximo=val_maximo,
                    diferencia=diferencia,
                    descripcion=(
                        f"OT '{ot}' | Orden '{orden}' | "
                        f"SAP: {val_sap:,.4f} ≠ Máximo: {val_maximo:,.4f} "
                        f"(diferencia: {diferencia:,.4f})"
                    ),
                ))

    return inconsistencias


def _construir_indice(
    registros: List[RegistroSAP] | List[RegistroMaximo],
) -> dict[str, dict[str, float]]:
    """
    Construye un índice anidado {ot: {orden: valor_cotizado}}.

    Si una misma OT+Orden aparece más de una vez en el archivo,
    se suma el valor (comportamiento configurable).
    """
    indice: dict[str, dict[str, float]] = {}
    for reg in registros:
        ot = reg.ot.strip().upper()
        orden = reg.orden.strip().upper()
        valor = float(reg.valor_cotizado)

        if ot not in indice:
            indice[ot] = {}

        if orden in indice[ot]:
            # OT+Orden duplicada → acumular (log de advertencia)
            logger.warning(
                "Registro duplicado OT='%s' Orden='%s'. Se acumulan los valores.",
                ot, orden,
            )
            indice[ot][orden] += valor
        else:
            indice[ot][orden] = valor

    return indice


def _crear(
    ot: str,
    tipo: TipoInconsistencia,
    descripcion: str,
    orden: Optional[str] = None,
    valor_sap: Optional[float] = None,
    valor_maximo: Optional[float] = None,
    diferencia: Optional[float] = None,
) -> Inconsistencia:
    """Fábrica de objetos Inconsistencia."""
    return Inconsistencia(
        ot=ot,
        orden=orden,
        tipo_inconsistencia=tipo.value,
        valor_sap=valor_sap,
        valor_maximo=valor_maximo,
        diferencia=diferencia,
        descripcion=descripcion,
    )


def _contar_por_tipo(inconsistencias: List[Inconsistencia]) -> dict:
    conteos: dict = {}
    for inc in inconsistencias:
        key = inc.tipo_inconsistencia
        conteos[key] = conteos.get(key, 0) + 1
    return conteos


def obtener_inconsistencias(carga_id: int) -> List[Inconsistencia]:
    """
    Recupera las inconsistencias de una Carga para mostrarlas en la UI.

    Args:
        carga_id: ID de la Carga.

    Returns:
        Lista de Inconsistencia ordenada por tipo y OT.
    """
    with get_db() as db:
        return (
            db.query(Inconsistencia)
            .filter(Inconsistencia.carga_id == carga_id)
            .order_by(Inconsistencia.tipo_inconsistencia, Inconsistencia.ot)
            .all()
        )


def obtener_cargas_anteriores() -> List[Carga]:
    """Retorna todas las Cargas previas para el historial."""
    with get_db() as db:
        return (
            db.query(Carga)
            .order_by(Carga.fecha_carga.desc())
            .all()
        )
