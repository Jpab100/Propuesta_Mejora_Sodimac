"""
controllers/reporte_controller.py
----------------------------------
Genera el reporte de inconsistencias en formato Excel (.xlsx).

Características del reporte:
  - Hoja resumen con estadísticas por tipo
  - Hoja de detalle con todas las inconsistencias
  - Formato condicional por tipo (colores diferenciados)
  - Columnas con ancho ajustado automáticamente
"""

from datetime import datetime
from pathlib import Path
from typing import List

import openpyxl
from openpyxl.styles import (
    Alignment,
    Border,
    Font,
    PatternFill,
    Side,
)
from openpyxl.utils import get_column_letter

from models.inconsistencia import Inconsistencia, TipoInconsistencia, ETIQUETA_TIPO
from utils.logger import get_logger

logger = get_logger(__name__)

# ── Paleta de colores por tipo de inconsistencia ─────────────────────────────
COLOR_POR_TIPO: dict[str, str] = {
    TipoInconsistencia.OT_FALTANTE_EN_MAXIMO:    "FFC7CE",  # Rojo claro
    TipoInconsistencia.OT_FALTANTE_EN_SAP:       "FFEB9C",  # Amarillo
    TipoInconsistencia.ORDEN_FALTANTE_EN_MAXIMO: "FCE4D6",  # Naranja claro
    TipoInconsistencia.ORDEN_FALTANTE_EN_SAP:    "E2EFDA",  # Verde claro
    TipoInconsistencia.VALOR_DIFERENTE:          "DDEBF7",  # Azul claro
}

COLOR_HEADER = "2F4F8F"   # Azul oscuro para encabezados
COLOR_RESUMEN_HEADER = "1F3864"


def generar_reporte(
    inconsistencias: List[Inconsistencia],
    carga_id: int,
    directorio_salida: str | Path = ".",
) -> Path:
    """
    Genera un archivo Excel con el reporte de inconsistencias.

    Args:
        inconsistencias:    Lista de inconsistencias a reportar.
        carga_id:           ID de la carga (para el nombre del archivo).
        directorio_salida:  Directorio donde se guardará el archivo.

    Returns:
        Ruta al archivo Excel generado.
    """
    directorio_salida = Path(directorio_salida)
    directorio_salida.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_archivo = f"reporte_conciliacion_carga{carga_id}_{timestamp}.xlsx"
    ruta_archivo = directorio_salida / nombre_archivo

    wb = openpyxl.Workbook()

    # Eliminar hoja predeterminada
    wb.remove(wb.active)

    # Crear hojas
    _crear_hoja_resumen(wb, inconsistencias, carga_id)
    _crear_hoja_detalle(wb, inconsistencias)

    wb.save(ruta_archivo)
    logger.info("Reporte generado: %s", ruta_archivo)
    return ruta_archivo


# ── Hoja Resumen ─────────────────────────────────────────────────────────────

def _crear_hoja_resumen(wb: openpyxl.Workbook, inconsistencias: list, carga_id: int):
    ws = wb.create_sheet("Resumen")
    ws.column_dimensions["A"].width = 35
    ws.column_dimensions["B"].width = 15

    # Título
    ws.merge_cells("A1:B1")
    ws["A1"] = f"Reporte de Conciliación — Carga #{carga_id}"
    ws["A1"].font = Font(bold=True, size=14, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor=COLOR_RESUMEN_HEADER)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    # Fecha
    ws.merge_cells("A2:B2")
    ws["A2"] = f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    ws["A2"].font = Font(italic=True, size=10)
    ws["A2"].alignment = Alignment(horizontal="center")

    # Encabezados de tabla
    _escribir_celda(ws, 4, 1, "Tipo de Inconsistencia", header=True)
    _escribir_celda(ws, 4, 2, "Cantidad", header=True)

    # Contar por tipo
    conteos: dict[str, int] = {}
    for inc in inconsistencias:
        conteos[inc.tipo_inconsistencia] = conteos.get(inc.tipo_inconsistencia, 0) + 1

    fila = 5
    for tipo in TipoInconsistencia:
        cantidad = conteos.get(tipo.value, 0)
        ws.cell(row=fila, column=1, value=ETIQUETA_TIPO.get(tipo.value, tipo.value))
        ws.cell(row=fila, column=2, value=cantidad)
        color = COLOR_POR_TIPO.get(tipo.value, "FFFFFF")
        for col in (1, 2):
            ws.cell(row=fila, column=col).fill = PatternFill("solid", fgColor=color)
            _aplicar_borde(ws.cell(row=fila, column=col))
        fila += 1

    # Total
    _escribir_celda(ws, fila, 1, "TOTAL", header=True)
    _escribir_celda(ws, fila, 2, str(len(inconsistencias)), header=True)


# ── Hoja Detalle ─────────────────────────────────────────────────────────────

COLUMNAS_DETALLE = [
    ("OT", 20),
    ("Orden", 20),
    ("Tipo", 30),
    ("Valor SAP", 18),
    ("Valor Máximo", 18),
    ("Diferencia", 18),
    ("Descripción", 60),
]


def _crear_hoja_detalle(wb: openpyxl.Workbook, inconsistencias: list):
    ws = wb.create_sheet("Detalle Inconsistencias")

    # Encabezados
    for col_idx, (nombre, ancho) in enumerate(COLUMNAS_DETALLE, start=1):
        letra = get_column_letter(col_idx)
        ws.column_dimensions[letra].width = ancho
        _escribir_celda(ws, 1, col_idx, nombre, header=True)

    ws.freeze_panes = "A2"

    # Datos
    for fila_idx, inc in enumerate(inconsistencias, start=2):
        color = COLOR_POR_TIPO.get(inc.tipo_inconsistencia, "FFFFFF")
        etiqueta = ETIQUETA_TIPO.get(inc.tipo_inconsistencia, inc.tipo_inconsistencia)

        valores = [
            inc.ot,
            inc.orden or "—",
            etiqueta,
            f"{float(inc.valor_sap):,.4f}" if inc.valor_sap is not None else "—",
            f"{float(inc.valor_maximo):,.4f}" if inc.valor_maximo is not None else "—",
            f"{float(inc.diferencia):,.4f}" if inc.diferencia is not None else "—",
            inc.descripcion or "",
        ]

        for col_idx, valor in enumerate(valores, start=1):
            celda = ws.cell(row=fila_idx, column=col_idx, value=valor)
            celda.fill = PatternFill("solid", fgColor=color)
            celda.alignment = Alignment(vertical="center", wrap_text=False)
            _aplicar_borde(celda)


# ── Utilidades de formato ────────────────────────────────────────────────────

def _escribir_celda(ws, fila: int, col: int, valor: str, header: bool = False):
    celda = ws.cell(row=fila, column=col, value=valor)
    if header:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor=COLOR_HEADER)
        celda.alignment = Alignment(horizontal="center", vertical="center")
    _aplicar_borde(celda)
    return celda


def _aplicar_borde(celda):
    lado = Side(style="thin", color="AAAAAA")
    celda.border = Border(left=lado, right=lado, top=lado, bottom=lado)
