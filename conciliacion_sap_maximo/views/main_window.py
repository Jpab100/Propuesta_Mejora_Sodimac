"""
views/main_window.py
---------------------
Ventana principal de la aplicación Tkinter.

Responsabilidades:
  - Inicializar la ventana raíz (Tk)
  - Gestionar la navegación entre paneles (Carga, Resultados, Reportes)
  - Proveer la barra de estado global
  - Mantener el estado compartido de la última carga procesada
"""

import tkinter as tk
from tkinter import ttk, font as tkfont

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)

# ── Constantes de diseño ─────────────────────────────────────────────────────
BG_DARK      = "#1E1E2E"
BG_SIDEBAR   = "#181825"
BG_PANEL     = "#24243E"
BG_CARD      = "#2A2A4A"
COLOR_ACCENT = "#7C3AED"    # Violeta
COLOR_TEXT   = "#CDD6F4"
COLOR_MUTED  = "#6C7086"
COLOR_SUCCESS = "#A6E3A1"
COLOR_ERROR   = "#F38BA8"
COLOR_WARN    = "#FAB387"


class MainWindow:
    """
    Ventana principal de la aplicación.

    Uso:
        app = MainWindow()
        app.mainloop()
    """

    def __init__(self):
        self.root = tk.Tk()
        self._estado_carga_id: int | None = None
        self.inconsistencias = []  # ESTADO EN MEMORIA
        self.resultado_conciliacion = None
        self.registros_sap_global = []
        self.registros_maximo_global = []
        
        self._configurar_ventana()
        self._configurar_estilos()
        self._construir_layout()

    # ── Configuración ────────────────────────────────────────────────────────

    def _configurar_ventana(self):
        self.root.title(f"{settings.APP_NAME} v{settings.APP_VERSION}")
        self.root.geometry("1200x700")
        self.root.minsize(900, 600)
        self.root.configure(bg=BG_DARK)
        self.root.resizable(True, True)
        # Centrar en pantalla
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - 1200) // 2
        y = (self.root.winfo_screenheight() - 700) // 2
        self.root.geometry(f"1200x700+{x}+{y}")

    def _configurar_estilos(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(".", background=BG_DARK, foreground=COLOR_TEXT, font=("Segoe UI", 10))
        style.configure("TFrame", background=BG_DARK)
        style.configure("Card.TFrame", background=BG_CARD, relief="flat")

        style.configure(
            "Accent.TButton",
            background=COLOR_ACCENT,
            foreground="white",
            font=("Segoe UI", 10, "bold"),
            borderwidth=0,
            focuscolor="none",
            padding=(16, 8),
        )
        style.map("Accent.TButton", background=[("active", "#6D28D9"), ("pressed", "#5B21B6")])

        style.configure(
            "Secondary.TButton",
            background=BG_CARD,
            foreground=COLOR_TEXT,
            font=("Segoe UI", 10),
            borderwidth=1,
            padding=(12, 6),
        )

        style.configure(
            "TLabel",
            background=BG_DARK,
            foreground=COLOR_TEXT,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Title.TLabel",
            background=BG_DARK,
            foreground=COLOR_TEXT,
            font=("Segoe UI", 18, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background=BG_DARK,
            foreground=COLOR_MUTED,
            font=("Segoe UI", 11),
        )
        style.configure(
            "Status.TLabel",
            background=BG_SIDEBAR,
            foreground=COLOR_MUTED,
            font=("Segoe UI", 9),
        )

        # Treeview (tabla de resultados)
        style.configure(
            "Treeview",
            background=BG_CARD,
            foreground=COLOR_TEXT,
            fieldbackground=BG_CARD,
            rowheight=28,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background=COLOR_ACCENT,
            foreground="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
        )
        style.map("Treeview", background=[("selected", COLOR_ACCENT)])

        # Progressbar
        style.configure(
            "Accent.Horizontal.TProgressbar",
            troughcolor=BG_CARD,
            background=COLOR_ACCENT,
            thickness=6,
        )

    def _construir_layout(self):
        """Layout: Sidebar izquierdo + Panel de contenido derecho."""

        # ── Sidebar ──────────────────────────────────────────────────────────
        sidebar = tk.Frame(self.root, bg=BG_SIDEBAR, width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Logo / título en sidebar
        tk.Label(
            sidebar,
            text="⚖",
            bg=BG_SIDEBAR,
            fg=COLOR_ACCENT,
            font=("Segoe UI", 32),
        ).pack(pady=(24, 4))
        tk.Label(
            sidebar,
            text="Conciliación",
            bg=BG_SIDEBAR,
            fg=COLOR_TEXT,
            font=("Segoe UI", 12, "bold"),
        ).pack()
        tk.Label(
            sidebar,
            text="SAP vs Máximo",
            bg=BG_SIDEBAR,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
        ).pack(pady=(0, 24))

        ttk.Separator(sidebar, orient="horizontal").pack(fill="x", padx=16)

        # Botones de navegación
        self._nav_buttons: dict[str, tk.Button] = {}
        nav_items = [
            ("📂  Cargar Archivos", "carga"),
            ("📊  Resultados",      "resultados"),
            ("📈  Dashboard",       "dashboard"),
            ("📄  Exportar Reporte","reporte"),
        ]
        for label, key in nav_items:
            btn = tk.Button(
                sidebar,
                text=label,
                bg=BG_SIDEBAR,
                fg=COLOR_TEXT,
                font=("Segoe UI", 10),
                activebackground=BG_CARD,
                activeforeground=COLOR_ACCENT,
                bd=0,
                cursor="hand2",
                anchor="w",
                padx=24,
                pady=10,
                command=lambda k=key: self._navegar(k),
            )
            btn.pack(fill="x", pady=2)
            self._nav_buttons[key] = btn

        # Versión al fondo del sidebar
        tk.Label(
            sidebar,
            text=f"v{settings.APP_VERSION}",
            bg=BG_SIDEBAR,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8),
        ).pack(side="bottom", pady=12)

        # ── Panel de contenido ────────────────────────────────────────────────
        contenedor = tk.Frame(self.root, bg=BG_DARK)
        contenedor.pack(side="left", fill="both", expand=True)

        # Barra de estado inferior
        self._var_status = tk.StringVar(value="Listo.")
        barra_status = tk.Label(
            contenedor,
            textvariable=self._var_status,
            bg=BG_SIDEBAR,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            anchor="w",
            padx=12,
        )
        barra_status.pack(side="bottom", fill="x", ipady=4)

        # Frame donde se swapean los paneles
        self._frame_contenido = tk.Frame(contenedor, bg=BG_DARK)
        self._frame_contenido.pack(fill="both", expand=True, padx=0, pady=0)

        # Instanciar vistas (importación tardía para evitar circulares)
        self._inicializar_vistas()

        # Mostrar panel inicial
        self._navegar("carga")

    def _inicializar_vistas(self):
        from views.carga_view import CargaView
        from views.resultado_view import ResultadoView
        from views.reporte_view import ReporteView
        from views.dashboard_view import DashboardView

        self._vistas: dict[str, tk.Frame] = {}

        self._vistas["carga"] = CargaView(
            self._frame_contenido,
            on_carga_exitosa=self._on_carga_exitosa,
            set_status=self.set_status,
            get_registros_sap=lambda: self.registros_sap_global,
            get_registros_maximo=lambda: self.registros_maximo_global,
        )
        self._vistas["resultados"] = ResultadoView(
            self._frame_contenido,
            set_status=self.set_status,
        )
        self._vistas["dashboard"] = DashboardView(
            self._frame_contenido,
            set_status=self.set_status,
        )
        self._vistas["reporte"] = ReporteView(
            self._frame_contenido,
            get_carga_id=lambda: self._estado_carga_id,
            get_inconsistencias=lambda: self.inconsistencias,
            set_status=self.set_status,
        )

        for vista in self._vistas.values():
            vista.place(relx=0, rely=0, relwidth=1, relheight=1)

    # ── Navegación ────────────────────────────────────────────────────────────

    def _navegar(self, destino: str):
        """Muestra el panel destino y actualiza los botones del sidebar."""
        for key, btn in self._nav_buttons.items():
            is_active = key == destino
            btn.config(
                bg=BG_CARD if is_active else BG_SIDEBAR,
                fg=COLOR_ACCENT if is_active else COLOR_TEXT,
                font=("Segoe UI", 10, "bold") if is_active else ("Segoe UI", 10),
            )

        vista = self._vistas.get(destino)
        if vista:
            vista.lift()
            if hasattr(vista, "on_mostrar"):
                if destino == "dashboard":
                    vista.on_mostrar(self.resultado_conciliacion)
                elif destino == "resultados":
                    vista.on_mostrar(self._estado_carga_id, self.inconsistencias)
                else:
                    vista.on_mostrar(self._estado_carga_id)

    # ── Callbacks ────────────────────────────────────────────────────────────

    def _on_carga_exitosa(self, carga_id: int, resultado_conc, registros_sap: list, registros_maximo: list):
        """Llamado por CargaView cuando la carga + conciliación terminan."""
        self._estado_carga_id = carga_id
        self.resultado_conciliacion = resultado_conc
        self.inconsistencias = resultado_conc.inconsistencias
        self.registros_sap_global = registros_sap
        self.registros_maximo_global = registros_maximo
        self._navegar("resultados")

    def set_status(self, mensaje: str, color: str = COLOR_MUTED):
        """Actualiza la barra de estado inferior."""
        self._var_status.set(mensaje)
        # Buscar el widget label de la barra
        for child in self.root.winfo_children():
            pass  # La barra está en el contenedor, se actualiza vía StringVar
        logger.debug("Status: %s", mensaje)

    # ── Loop ─────────────────────────────────────────────────────────────────

    def mainloop(self):
        self.root.mainloop()
