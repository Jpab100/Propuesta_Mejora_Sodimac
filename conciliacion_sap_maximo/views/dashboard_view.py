"""
views/dashboard_view.py
------------------------
Panel de Dashboard que muestra gráficos interactivos sobre los resultados de la conciliación.

Características:
  - Gráfico de pastel interactivo (Tipos de inconsistencias)
  - Gráfico de barras (Top 10 diferencias de valores)
"""

import tkinter as tk
from tkinter import ttk
from typing import Callable, List, Optional
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from models.inconsistencia import Inconsistencia, TipoInconsistencia, ETIQUETA_TIPO
from utils.logger import get_logger

matplotlib.use('TkAgg')

logger = get_logger(__name__)

# Paleta de colores Dark Theme
BG_DARK      = "#1E1E2E"
BG_CARD      = "#2A2A4A"
COLOR_TEXT   = "#CDD6F4"
COLOR_MUTED  = "#6C7086"

# Colores para gráficos (Catppuccin Mocha)
COLOR_CHART = {
    TipoInconsistencia.OT_FALTANTE_EN_MAXIMO:    "#F38BA8", # Rojo
    TipoInconsistencia.OT_FALTANTE_EN_SAP:       "#FAB387", # Naranja
    TipoInconsistencia.ORDEN_FALTANTE_EN_MAXIMO: "#F9E2AF", # Amarillo
    TipoInconsistencia.ORDEN_FALTANTE_EN_SAP:    "#A6E3A1", # Verde
    TipoInconsistencia.VALOR_DIFERENTE:          "#89DCEB", # Celeste
}

class DashboardView(tk.Frame):
    def __init__(self, parent: tk.Widget, set_status: Callable[[str], None]):
        super().__init__(parent, bg=BG_DARK)
        self._set_status = set_status
        self._carga_id: Optional[int] = None
        self._inconsistencias: List[Inconsistencia] = []
        self._resultado_conc = None

        self._construir_ui()

    def _construir_ui(self):
        # ── Encabezado ────────────────────────────────────────────────────────
        header = tk.Frame(self, bg=BG_DARK)
        header.pack(fill="x", padx=32, pady=(32, 8))

        tk.Label(
            header,
            text="Dashboard Estadístico",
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

        # ── Panel de Resumen (Totales) ───────────────────────────────────────
        self._frame_resumen = tk.Frame(self, bg=BG_DARK)
        self._frame_resumen.pack(fill="x", padx=32, pady=(0, 16))

        # ── Contenedor de gráficos ───────────────────────────────────────────
        self._frame_graficos = tk.Frame(self, bg=BG_DARK)
        self._frame_graficos.pack(fill="both", expand=True, padx=32, pady=(0, 32))
        
        # Dos columnas iguales
        self._frame_graficos.grid_columnconfigure(0, weight=1)
        self._frame_graficos.grid_columnconfigure(1, weight=1)
        self._frame_graficos.grid_rowconfigure(0, weight=1)
        
        # Frame para Pastel
        self._frame_pastel = tk.Frame(self._frame_graficos, bg=BG_CARD)
        self._frame_pastel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        
        tk.Label(
            self._frame_pastel, 
            text="Distribución por Tipo", 
            bg=BG_CARD, fg=COLOR_TEXT, 
            font=("Segoe UI", 14, "bold")
        ).pack(pady=(16, 0))
        
        # Frame para Barras
        self._frame_barras = tk.Frame(self._frame_graficos, bg=BG_CARD)
        self._frame_barras.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        
        tk.Label(
            self._frame_barras, 
            text="Top 10 Diferencias de Valor", 
            bg=BG_CARD, fg=COLOR_TEXT, 
            font=("Segoe UI", 14, "bold")
        ).pack(pady=(16, 0))

        # Canvas para Matplotlib
        self._canvas_pastel = None
        self._canvas_barras = None

    def on_mostrar(self, resultado_conc=None):
        """Llamado cuando la vista se hace visible."""
        if resultado_conc is None:
            self._label_subtitulo.config(text="Sin datos cargados. Ve al panel de Carga primero.")
            self._limpiar_resumen()
            self._limpiar_graficos()
            return
            
        if resultado_conc.carga_id == self._carga_id:
            return  # Ya cargado, no recargar
            
        self._carga_id = resultado_conc.carga_id
        self._inconsistencias = resultado_conc.inconsistencias
        self._resultado_conc = resultado_conc
        self._cargar_datos()

    def _cargar_datos(self):
        if self._carga_id is None or not self._inconsistencias:
            self._limpiar_graficos()
            return
            
        try:
            self._label_subtitulo.config(
                text=f"Generando gráficos para {len(self._inconsistencias)} inconsistencia(s)..."
            )
            
            self._dibujar_resumen()
            self._dibujar_grafico_pastel()
            self._dibujar_grafico_barras()
            
            self._label_subtitulo.config(
                text=f"Dashboard actualizado — {len(self._inconsistencias)} inconsistencia(s) visualizadas."
            )
            self._set_status("Gráficos generados correctamente.")
        except Exception as exc:
            logger.error("Error generando dashboard: %s", exc)
            self._set_status(f"Error generando gráficas: {exc}")

    def _limpiar_resumen(self):
        for widget in self._frame_resumen.winfo_children():
            widget.destroy()

    def _limpiar_graficos(self):
        if self._canvas_pastel:
            self._canvas_pastel.get_tk_widget().destroy()
            self._canvas_pastel = None
        if self._canvas_barras:
            self._canvas_barras.get_tk_widget().destroy()
            self._canvas_barras = None

    def _estilizar_grafico(self, fig, ax):
        """Aplica el tema oscuro a un gráfico de matplotlib"""
        fig.patch.set_facecolor(BG_CARD)
        ax.set_facecolor(BG_CARD)
        
        # Color de los ejes y texto
        ax.tick_params(colors=COLOR_TEXT)
        for spine in ax.spines.values():
            spine.set_color(COLOR_MUTED)
            
        ax.yaxis.label.set_color(COLOR_TEXT)
        ax.xaxis.label.set_color(COLOR_TEXT)
        if ax.title:
            ax.title.set_color(COLOR_TEXT)

    def _dibujar_resumen(self):
        self._limpiar_resumen()
        
        if not self._resultado_conc:
            return
            
        suma_sap = getattr(self._resultado_conc, 'suma_sap', 0.0)
        suma_maximo = getattr(self._resultado_conc, 'suma_maximo', 0.0)
        diferencia = abs(suma_sap - suma_maximo)
        
        # En lugar de tarjetas, usar un Treeview (tabla real)
        self._frame_resumen.grid_columnconfigure(0, weight=1)
        
        columnas = ("suma_sap", "suma_maximo", "diferencia")
        tree = ttk.Treeview(
            self._frame_resumen,
            columns=columnas,
            show="headings",
            height=1,
            selectmode="none",
        )
        
        tree.heading("suma_sap", text="Suma Total SAP")
        tree.heading("suma_maximo", text="Suma Total Máximo")
        tree.heading("diferencia", text="Diferencia")
        
        tree.column("suma_sap", anchor="center")
        tree.column("suma_maximo", anchor="center")
        tree.column("diferencia", anchor="center")
        
        # Insertar única fila con los valores
        tree.insert("", "end", values=(
            f"${suma_sap:,.2f}",
            f"${suma_maximo:,.2f}",
            f"${diferencia:,.2f}"
        ))
        
        tree.grid(row=0, column=0, sticky="ew", padx=16, pady=8)

    def _dibujar_grafico_pastel(self):
        if self._canvas_pastel:
            self._canvas_pastel.get_tk_widget().destroy()
            
        conteos = {}
        for inc in self._inconsistencias:
            conteos[inc.tipo_inconsistencia] = conteos.get(inc.tipo_inconsistencia, 0) + 1
            
        if not conteos:
            return

        labels = []
        sizes = []
        colors = []
        
        for tipo, count in conteos.items():
            # Texto multilínea para que no ocupe tanto ancho
            etiqueta = ETIQUETA_TIPO.get(tipo, str(tipo)).replace(" en ", "\nen ")
            labels.append(f"{etiqueta}\n({count})")
            sizes.append(count)
            colors.append(COLOR_CHART.get(tipo, "#A6ADC8"))

        fig, ax = plt.subplots(figsize=(5, 4), dpi=100)
        self._estilizar_grafico(fig, ax)
        
        wedges, texts, autotexts = ax.pie(
            sizes, 
            labels=labels, 
            colors=colors, 
            autopct='%1.1f%%',
            startangle=140,
            textprops={'color': COLOR_TEXT, 'fontsize': 9},
            wedgeprops={'linewidth': 1.5, 'edgecolor': BG_CARD}
        )
        
        # Estilizar porcentajes internos
        for autotext in autotexts:
            autotext.set_color(BG_DARK)
            autotext.set_weight('bold')

        fig.tight_layout()

        self._canvas_pastel = FigureCanvasTkAgg(fig, master=self._frame_pastel)
        self._canvas_pastel.draw()
        widget = self._canvas_pastel.get_tk_widget()
        widget.pack(fill="both", expand=True, padx=16, pady=16)

    def _dibujar_grafico_barras(self):
        if self._canvas_barras:
            self._canvas_barras.get_tk_widget().destroy()
            
        # Filtrar solo los que son diferencia de valor
        diferencias = [
            inc for inc in self._inconsistencias 
            if inc.tipo_inconsistencia == TipoInconsistencia.VALOR_DIFERENTE and inc.diferencia is not None
        ]
        
        if not diferencias:
            tk.Label(
                self._frame_barras, 
                text="No hay diferencias de valor para mostrar.", 
                bg=BG_CARD, fg=COLOR_MUTED, font=("Segoe UI", 10)
            ).pack(expand=True)
            return
            
        # Ordenar por diferencia absoluta descendente y tomar top 10
        diferencias.sort(key=lambda x: abs(float(x.diferencia)), reverse=True)
        top_10 = diferencias[:10]
        
        # Crear etiquetas descriptivas que incluyan OT y Orden
        etiquetas_y = [f"OT: {inc.ot}\nOrd: {inc.orden}" if inc.orden else f"OT: {inc.ot}" for inc in top_10]
        valores = [abs(float(inc.diferencia)) for inc in top_10]
        
        fig, ax = plt.subplots(figsize=(5, 4), dpi=100)
        self._estilizar_grafico(fig, ax)
        
        barras = ax.barh(etiquetas_y, valores, color=COLOR_CHART[TipoInconsistencia.VALOR_DIFERENTE])
        
        ax.set_xlabel('Diferencia Absoluta ($)')
        ax.invert_yaxis()  # Orden con mayor diferencia arriba
        
        # Ajustar grid solo para el eje X
        ax.grid(axis='x', color=COLOR_MUTED, linestyle='--', alpha=0.3)
        ax.set_axisbelow(True)
        
        # Ocultar bordes superior y derecho
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        # Etiquetar barras con el valor
        for barra in barras:
            width = barra.get_width()
            ax.text(
                width + (max(valores)*0.02), 
                barra.get_y() + barra.get_height()/2, 
                f"${width:,.2f}", 
                ha='left', va='center', 
                color=COLOR_TEXT, fontsize=8
            )
            
        fig.tight_layout()

        self._canvas_barras = FigureCanvasTkAgg(fig, master=self._frame_barras)
        self._canvas_barras.draw()
        widget = self._canvas_barras.get_tk_widget()
        widget.pack(fill="both", expand=True, padx=16, pady=16)
