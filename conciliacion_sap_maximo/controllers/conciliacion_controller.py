"""
controllers/conciliacion_controller.py
---------------------------------------
Núcleo del sistema: compara registros SAP vs Máximo y detecta inconsistencias en memoria.
"""

from dataclasses import dataclass
from typing import Callable, List, Optional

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
    valores_diferentes: int
    exitoso: bool
    mensaje: str
    inconsistencias: List[Inconsistencia] = None
    suma_sap: float = 0.0
    suma_maximo: float = 0.0


def ejecutar_conciliacion(
    registros_sap: List[RegistroSAP],
    registros_maximo: List[RegistroMaximo],
    carga_id: int = 1,
    callback_progreso: Optional[Callable[[str], None]] = None,
    tipos_activos: Optional[set] = None,
) -> ResultadoConciliacion:
    """
    Ejecuta la conciliación completa.

    Args:
        registros_sap:     Lista de registros de SAP cargados en memoria.
        registros_maximo:  Lista de registros de Máximo cargados en memoria.
        carga_id:          ID simulado de la carga.
        callback_progreso: Función opcional para notificar progreso a la UI.
        tipos_activos:     Set de TipoInconsistencia a detectar.
    """

    if tipos_activos is None:
        tipos_activos = set(TipoInconsistencia)

    def _notificar(msg: str) -> None:
        logger.info(msg)
        if callback_progreso:
            callback_progreso(msg)

    tipos_str = ", ".join(t.value for t in tipos_activos)
    _notificar(f"Comparando datos ({tipos_str})...")
    
    inconsistencias = _comparar(registros_sap, registros_maximo, tipos_activos)

    _notificar(f"Se detectaron {len(inconsistencias)} inconsistencia(s).")
    for inc in inconsistencias:
        inc.carga_id = carga_id

    conteos = _contar_por_tipo(inconsistencias)

    _notificar("Conciliación finalizada.")

    return ResultadoConciliacion(
        carga_id=carga_id,
        total_inconsistencias=len(inconsistencias),
        ot_faltantes_maximo=conteos.get(TipoInconsistencia.OT_FALTANTE_EN_MAXIMO, 0),
        ot_faltantes_sap=conteos.get(TipoInconsistencia.OT_FALTANTE_EN_SAP, 0),
        valores_diferentes=conteos.get(TipoInconsistencia.VALOR_DIFERENTE, 0),
        exitoso=True,
        mensaje="Conciliación completada exitosamente.",
        inconsistencias=inconsistencias,
        suma_sap=sum(float(reg.valor_cotizado) for reg in registros_sap if reg.valor_cotizado is not None),
        suma_maximo=sum(float(reg.valor_cotizado) for reg in registros_maximo if reg.valor_cotizado is not None)
    )


# ── Helpers privados ─────────────────────────────────────────────────────────

def _comparar(
    registros_sap: List[RegistroSAP],
    registros_maximo: List[RegistroMaximo],
    tipos_activos: set,
) -> List[Inconsistencia]:
    inconsistencias: List[Inconsistencia] = []
    tolerancia: float = settings.VALOR_TOLERANCIA

    idx_sap = _construir_indice(registros_sap)
    idx_maximo = _construir_indice(registros_maximo)

    ots_sap = set(idx_sap.keys())
    ots_maximo = set(idx_maximo.keys())

    if TipoInconsistencia.OT_FALTANTE_EN_MAXIMO in tipos_activos:
        for ot in sorted(ots_sap - ots_maximo):
            valor_total_sap = idx_sap[ot]
            inconsistencias.append(_crear(
                ot=ot,
                tipo=TipoInconsistencia.OT_FALTANTE_EN_MAXIMO,
                valor_sap=valor_total_sap,
                descripcion=f"OT '{ot}' existe en SAP pero no en Máximo.",
            ))

    if TipoInconsistencia.OT_FALTANTE_EN_SAP in tipos_activos:
        for ot in sorted(ots_maximo - ots_sap):
            valor_total_maximo = idx_maximo[ot]
            inconsistencias.append(_crear(
                ot=ot,
                tipo=TipoInconsistencia.OT_FALTANTE_EN_SAP,
                valor_maximo=valor_total_maximo,
                descripcion=f"OT '{ot}' existe en Máximo pero no en SAP.",
            ))

    if TipoInconsistencia.VALOR_DIFERENTE in tipos_activos:
        for ot in sorted(ots_sap & ots_maximo):
            val_sap = idx_sap[ot]
            val_maximo = idx_maximo[ot]
            diferencia = abs(val_sap - val_maximo)

            if diferencia > tolerancia:
                inconsistencias.append(_crear(
                    ot=ot,
                    tipo=TipoInconsistencia.VALOR_DIFERENTE,
                    valor_sap=val_sap,
                    valor_maximo=val_maximo,
                    diferencia=diferencia,
                    descripcion=(
                        f"OT '{ot}' | SAP: {val_sap:,.4f} ≠ Máximo: {val_maximo:,.4f} "
                        f"(diferencia: {diferencia:,.4f})"
                    ),
                ))

    return inconsistencias


def _construir_indice(
    registros: List[RegistroSAP] | List[RegistroMaximo],
) -> dict[str, float]:
    indice: dict[str, float] = {}
    for reg in registros:
        ot = reg.ot.strip().upper()
        valor = float(reg.valor_cotizado)

        if ot in indice:
            indice[ot] += valor
        else:
            indice[ot] = valor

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

