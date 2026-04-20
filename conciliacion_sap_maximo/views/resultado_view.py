"""
views/resultado_view.py
------------------------
Panel de resultados: tabla de inconsistencias con filtros.

Características:
  - Tabla (Treeview) con todas las inconsistencias de la carga activa
  - Filtro por tipo de inconsistencia (Combobox)
  - Estadísticas rápidas en la parte superior (cards)
  - Colores diferenciados por tipo en cada fila
"""

import tkinter as tk
from tkinter import ttk
from typing import Callable, List, Optional

from controllers.conciliacion_controller import obtener_inconsistencias
from models.inconsistencia import Inconsistencia, TipoInconsistencia, ETIQUETA_TIPO
from utils.logger import get_logger

logger = get_logger(__name__)

BG_DARK      = "#1E1E2E"
BG_CARD      = "#2A2A4A"
COLOR_ACCENT = "#7C3AED"
COLOR_TEXT   = "#CDD6F4"
COLOR_MUTED  = "#6C7086"

# Colores por tipo para las filas del Treeview (hex sin #)
COLOR_FILA: dict[str, str] = {
    TipoInconsistencia.OT_FALTANTE_EN_MAXIMO:    "#3D1A1A",
    TipoInconsistencia.OT_FALTANTE_EN_SAP:       "#3D3310",
    TipoInconsistencia.ORDEN_FALTANTE_EN_MAXIMO: "#3D2810",
    TipoInconsistencia.ORDEN_FALTANTE_EN_SAP:    "#1C3020",
    TipoInconsistencia.VALOR_DIFERENTE:          "#10253D",
}


class ResultadoView(tk.Frame):
    """
    Panel que muestra las inconsistencias detectadas en la última carga.

    Args:
        parent:     Frame padre.
        set_status: Callback para actualizar barra de estado global.
    """

    def __init__(self, parent: tk.Widget, set_status: Callable[[str], None]):
        super().__init__(parent, bg=BG_DARK)
        self._set_status = set_status
        self._carga_id: Optional[int] = None
        self._inconsistencias: List[Inconsistencia] = []
        self._filtro_tipo = tk.StringVar(value="Todos")

        self._construir_ui()

    def _construir_ui(self):
        # ── Encabezado ────────────────────────────────────────────────────────
        header = tk.Frame(self, bg=BG_DARK)
        header.pack(fill="x", padx=32, pady=(32, 8))

        tk.Label(
            header,
            text="Resultados de la Conciliación",
            bg=BG_DARK,
            fg=COLOR_TEXT,
            font=("Segoe UI", 20, "bold"),
        ).pack(anchor="w")

        self._label_subtitulo = tk.Label(
            header,
            text="Sin datos cargados.",
            bg=BG_DARK,
            fg=COLOR_MUTED,
            font=("Segoe UI", 11),
        )
        self._label_subtitulo.pack(anchor="w", pady=(4, 0))

        # ── Cards de estadísticas ─────────────────────────────────────────────
        self._frame_stats = tk.Frame(self, bg=BG_DARK)
        self._frame_stats.pack(fill="x", padx=32, pady=(8, 0))
        self._cards_stats: dict[str, tk.Label] = {}
        self._construir_cards_stats()

        # ── Filtro ────────────────────────────────────────────────────────────
        filtro_frame = tk.Frame(self, bg=BG_DARK)
        filtro_frame.pack(fill="x", padx=32, pady=(12, 4))

        tk.Label(
            filtro_frame,
            text="Filtrar por tipo:",
            bg=BG_DARK,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(0, 8))

        opciones = ["Todos"] + [ETIQUETA_TIPO[t.value] for t in TipoInconsistencia]
        self._combo_filtro = ttk.Combobox(
            filtro_frame,
            textvariable=self._filtro_tipo,
            values=opciones,
            state="readonly",
            width=30,
        )
        self._combo_filtro.pack(side="left")
        self._combo_filtro.bind("<<ComboboxSelected>>", lambda _: self._aplicar_filtro())

        tk.Button(
            filtro_frame,
            text="↺ Limpiar filtro",
            bg=BG_CARD,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9),
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._limpiar_filtro,
        ).pack(side="left", padx=(8, 0))

        # Contador visible
        self._label_conteo = tk.Label(
            filtro_frame,
            text="",
            bg=BG_DARK,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
        )
        self._label_conteo.pack(side="right")

        # ── Tabla ─────────────────────────────────────────────────────────────
        tabla_frame = tk.Frame(self, bg=BG_DARK)
        tabla_frame.pack(fill="both", expand=True, padx=32, pady=(0, 16))

        columnas = ("ot", "orden", "tipo", "valor_sap", "valor_maximo", "diferencia", "descripcion")
        self._tree = ttk.Treeview(
            tabla_frame,
            columns=columnas,
            show="headings",
            selectmode="browse",
        )

        anchos = {"ot": 120, "orden": 120, "tipo": 200, "valor_sap": 130,
                  "valor_maximo": 130, "diferencia": 120, "descripcion": 350}
        titulos = {"ot": "OT", "orden": "Orden", "tipo": "Tipo",
                   "valor_sap": "Valor SAP", "valor_maximo": "Valor Máximo",
                   "diferencia": "Diferencia", "descripcion": "Descripción"}

        for col in columnas:
            self._tree.heading(col, text=titulos[col], anchor="w")
            self._tree.column(col, width=anchos[col], minwidth=80, anchor="w")

        # Registrar tags de color por tipo
        for tipo, color in COLOR_FILA.items():
            self._tree.tag_configure(tipo, background=color)

        # Scrollbars
        sb_y = ttk.Scrollbar(tabla_frame, orient="vertical", command=self._tree.yview)
        sb_x = ttk.Scrollbar(tabla_frame, orient="horizontal", command=self._tree.xview)
        self._tree.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)

        sb_y.pack(side="right", fill="y")
        sb_x.pack(side="bottom", fill="x")
        self._tree.pack(fill="both", expand=True)

    def _construir_cards_stats(self):
        definiciones = [
            ("OT Faltante\nen Máximo",    TipoInconsistencia.OT_FALTANTE_EN_MAXIMO,    "#F38BA8"),
            ("OT Faltante\nen SAP",       TipoInconsistencia.OT_FALTANTE_EN_SAP,       "#FAB387"),
            ("Orden Faltante\nen Máximo", TipoInconsistencia.ORDEN_FALTANTE_EN_MAXIMO, "#F9E2AF"),
            ("Orden Faltante\nen SAP",    TipoInconsistencia.ORDEN_FALTANTE_EN_SAP,    "#A6E3A1"),
            ("Valores\nDiferentes",       TipoInconsistencia.VALOR_DIFERENTE,          "#89DCEB"),
        ]
        for titulo, tipo, color in definiciones:
            frame = tk.Frame(self._frame_stats, bg=BG_CARD, padx=16, pady=10)
            frame.pack(side="left", padx=(0, 8), pady=4)

            lbl_val = tk.Label(frame, text="0", bg=BG_CARD, fg=color, font=("Segoe UI", 22, "bold"))
            lbl_val.pack()
            tk.Label(frame, text=titulo, bg=BG_CARD, fg=COLOR_MUTED, font=("Segoe UI", 8), justify="center").pack()

            self._cards_stats[tipo.value] = lbl_val

    # ── Ciclo de vida ─────────────────────────────────────────────────────────

    def on_mostrar(self, carga_id: Optional[int]):
        """Llamado cuando la vista se hace visible."""
        if carga_id is None:
            self._label_subtitulo.config(text="Sin datos cargados. Ve al panel de Carga primero.")
            return
        if carga_id == self._carga_id:
            return  # Ya cargado, no recargar
        self._carga_id = carga_id
        self._cargar_datos()

    def _cargar_datos(self):
        if self._carga_id is None:
            return
        try:
            self._inconsistencias = obtener_inconsistencias(self._carga_id)
            self._actualizar_stats()
            self._poblar_tabla(self._inconsistencias)
            self._label_subtitulo.config(
                text=f"Carga #{self._carga_id} — {len(self._inconsistencias)} inconsistencia(s) detectadas."
            )
            self._set_status(f"Resultados cargados: {len(self._inconsistencias)} inconsistencias.")
        except Exception as exc:
            logger.error("Error cargando resultados: %s", exc)
            self._set_status(f"Error: {exc}")

    def _actualizar_stats(self):
        conteos: dict[str, int] = {}
        for inc in self._inconsistencias:
            conteos[inc.tipo_inconsistencia] = conteos.get(inc.tipo_inconsistencia, 0) + 1
        for tipo, lbl in self._cards_stats.items():
            lbl.config(text=str(conteos.get(tipo, 0)))

    def _poblar_tabla(self, datos: list[Inconsistencia]):
        """Limpia y rellena el Treeview."""
        for item in self._tree.get_children():
            self._tree.delete(item)

        for inc in datos:
            etiqueta = ETIQUETA_TIPO.get(inc.tipo_inconsistencia, inc.tipo_inconsistencia)
            val_sap = f"{float(inc.valor_sap):,.4f}" if inc.valor_sap is not None else "—"
            val_max = f"{float(inc.valor_maximo):,.4f}" if inc.valor_maximo is not None else "—"
            dif = f"{float(inc.diferencia):,.4f}" if inc.diferencia is not None else "—"

            self._tree.insert(
                "",
                "end",
                values=(
                    inc.ot,
                    inc.orden or "—",
                    etiqueta,
                    val_sap,
                    val_max,
                    dif,
                    inc.descripcion or "",
                ),
                tags=(inc.tipo_inconsistencia,),
            )

        self._label_conteo.config(text=f"{len(datos)} registros")

    # ── Filtro ────────────────────────────────────────────────────────────────

    def _aplicar_filtro(self):
        tipo_seleccionado = self._filtro_tipo.get()
        if tipo_seleccionado == "Todos":
            filtrado = self._inconsistencias
        else:
            # Buscar el enum value por etiqueta
            tipo_valor = next(
                (k for k, v in ETIQUETA_TIPO.items() if v == tipo_seleccionado),
                None,
            )
            filtrado = [i for i in self._inconsistencias if i.tipo_inconsistencia == tipo_valor]

        self._poblar_tabla(filtrado)

    def _limpiar_filtro(self):
        self._filtro_tipo.set("Todos")
        self._poblar_tabla(self._inconsistencias)
