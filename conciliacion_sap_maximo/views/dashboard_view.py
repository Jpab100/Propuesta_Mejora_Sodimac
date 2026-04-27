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
            text="Impacto Económico por Tipo", 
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
            
        # Cambiamos título
        for widget in self._frame_pastel.winfo_children():
            if isinstance(widget, tk.Label) and "Distribución" in widget.cget("text"):
                widget.config(text="Impacto Económico")
                
        # Calcular sumas de impacto en vez de conteos
        impactos = {tipo: 0.0 for tipo in TipoInconsistencia}
        for inc in self._inconsistencias:
            if inc.tipo_inconsistencia == TipoInconsistencia.OT_FALTANTE_EN_MAXIMO:
                if inc.valor_sap is not None:
                    impactos[inc.tipo_inconsistencia] += float(inc.valor_sap)
            elif inc.tipo_inconsistencia == TipoInconsistencia.OT_FALTANTE_EN_SAP:
                if inc.valor_maximo is not None:
                    impactos[inc.tipo_inconsistencia] += float(inc.valor_maximo)
            elif inc.tipo_inconsistencia == TipoInconsistencia.VALOR_DIFERENTE:
                if inc.diferencia is not None:
                    impactos[inc.tipo_inconsistencia] += abs(float(inc.diferencia))
                    
        # Filtrar
        impactos_filtrados = {tipo: val for tipo, val in impactos.items() if val > 0}
        
        if not impactos_filtrados:
            return

        labels = []
        sizes = []
        colors = []
        
        for tipo, monto in impactos_filtrados.items():
            sizes.append(monto)
            colors.append(COLOR_CHART.get(tipo, "#A6ADC8"))

        fig, ax = plt.subplots(figsize=(5, 4), dpi=100)
        self._estilizar_grafico(fig, ax)
        
        wedges, texts, autotexts = ax.pie(
            sizes, 
            colors=colors, 
            autopct='%1.1f%%',
            pctdistance=0.75,
            startangle=140,
            textprops={'color': COLOR_TEXT, 'fontsize': 9},
            wedgeprops={'linewidth': 1.5, 'edgecolor': BG_CARD, 'width': 0.4}
        )
        
        for autotext in autotexts:
            autotext.set_color(BG_DARK)
            autotext.set_weight('bold')

        # Diferencia total en el centro
        suma_sap = getattr(self._resultado_conc, 'suma_sap', 0.0)
        suma_maximo = getattr(self._resultado_conc, 'suma_maximo', 0.0)
        diferencia_total = abs(suma_sap - suma_maximo)
        
        # Formatear diferencia total para que quepa (ej. $1.2M)
        def formato_corto(val):
            if val >= 1_000_000_000:
                return f"${val/1_000_000_000:.1f}B"
            elif val >= 1_000_000:
                return f"${val/1_000_000:.1f}M"
            elif val >= 1_000:
                return f"${val/1_000:.1f}K"
            return f"${val:,.0f}"

        centro_texto = f"Brecha\n{formato_corto(diferencia_total)}"
        ax.text(0, 0, centro_texto, ha='center', va='center', 
                fontsize=14, fontweight='bold', color=COLOR_TEXT)

        leyenda_labels = [ETIQUETA_TIPO.get(t, str(t)) for t in impactos_filtrados.keys()]
        ax.legend(
            wedges, leyenda_labels,
            title="Tipo de Inconsistencia",
            loc="center left",
            bbox_to_anchor=(1, 0, 0.5, 1),
            frameon=False,
            labelcolor=COLOR_TEXT,
            fontsize=8
        )
        plt.setp(ax.get_legend().get_title(), color=COLOR_TEXT)

        fig.tight_layout()

        self._canvas_pastel = FigureCanvasTkAgg(fig, master=self._frame_pastel)
        self._canvas_pastel.draw()
        widget = self._canvas_pastel.get_tk_widget()
        widget.pack(fill="both", expand=True, padx=16, pady=16)

    def _dibujar_grafico_barras(self):
        if self._canvas_barras:
            self._canvas_barras.get_tk_widget().destroy()
            
        # Actualizar título
        for widget in self._frame_barras.winfo_children():
            if isinstance(widget, tk.Label) and "Impacto Económico" in widget.cget("text"):
                widget.config(text="Balance Global")

        if not self._resultado_conc:
            tk.Label(
                self._frame_barras, 
                text="No hay datos financieros.", 
                bg=BG_CARD, fg=COLOR_MUTED, font=("Segoe UI", 10)
            ).pack(expand=True)
            return
            
        suma_sap = getattr(self._resultado_conc, 'suma_sap', 0.0)
        suma_maximo = getattr(self._resultado_conc, 'suma_maximo', 0.0)
        diferencia = abs(suma_sap - suma_maximo)
        
        # Colores personalizados para las columnas
        color_sap = "#89B4FA"    # Azul
        color_maximo = "#CBA6F7" # Morado
        color_dif = "#F38BA8"    # Rojo
        
        etiquetas = ['Total SAP', 'Total Máximo', 'Diferencia']
        valores = [suma_sap, suma_maximo, diferencia]
        colores = [color_sap, color_maximo, color_dif]
        
        fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
        self._estilizar_grafico(fig, ax)
        
        # Gráfico de columnas (vertical)
        barras = ax.bar(etiquetas, valores, color=colores, width=0.6)
        
        ax.set_ylabel('Monto ($)')
        
        # Grid horizontal
        ax.grid(axis='y', color=COLOR_MUTED, linestyle='--', alpha=0.3)
        ax.set_axisbelow(True)
        
        # Ocultar bordes innecesarios
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_visible(False)
        
        # Limpiar ticks Y
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, p: f"${x:,.0f}"))
        
        # Etiquetar barras arriba
        max_val = max(valores) if max(valores) > 0 else 1
        ax.set_ylim(0, max_val * 1.25) # Más espacio para el texto arriba
        
        def formato_corto(val):
            if val == 0: return "$0"
            if val >= 1_000_000_000: return f"${val/1_000_000_000:.2f}B"
            elif val >= 1_000_000: return f"${val/1_000_000:.2f}M"
            elif val >= 1_000: return f"${val/1_000:.1f}K"
            return f"${val:,.0f}"

        for barra in barras:
            height = barra.get_height()
            ax.text(
                barra.get_x() + barra.get_width()/2., 
                height + (max_val * 0.03),
                formato_corto(height), 
                ha='center', va='bottom', 
                color=COLOR_TEXT, fontsize=10, fontweight='bold'
            )
            
        fig.tight_layout()

        self._canvas_barras = FigureCanvasTkAgg(fig, master=self._frame_barras)
        self._canvas_barras.draw()
        widget = self._canvas_barras.get_tk_widget()
        widget.pack(fill="both", expand=True, padx=16, pady=16)
