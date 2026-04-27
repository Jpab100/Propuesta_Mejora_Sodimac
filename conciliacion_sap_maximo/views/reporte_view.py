"""
views/reporte_view.py
----------------------
Panel de exportación de reportes.

Permite al usuario elegir el directorio de destino y genera
el archivo Excel con el reporte detallado de la conciliación activa.
"""

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Optional, List

from models.inconsistencia import Inconsistencia
from controllers.reporte_controller import generar_reporte
from utils.logger import get_logger

logger = get_logger(__name__)

BG_DARK      = "#1E1E2E"
BG_CARD      = "#2A2A4A"
COLOR_ACCENT = "#7C3AED"
COLOR_TEXT   = "#CDD6F4"
COLOR_MUTED  = "#6C7086"
COLOR_SUCCESS = "#A6E3A1"


class ReporteView(tk.Frame):
    """
    Panel de exportación del reporte Excel.

    Args:
        parent:      Frame padre.
        get_carga_id: Función que retorna el carga_id activo.
        get_inconsistencias: Función que retorna la lista de inconsistencias en memoria.
        set_status:  Callback para la barra de estado global.
    """

    def __init__(
        self,
        parent: tk.Widget,
        get_carga_id: Callable[[], Optional[int]],
        get_inconsistencias: Callable[[], List[Inconsistencia]],
        set_status: Callable[[str], None],
    ):
        super().__init__(parent, bg=BG_DARK)
        self._get_carga_id = get_carga_id
        self._get_inconsistencias = get_inconsistencias
        self._set_status = set_status
        self._dir_salida = tk.StringVar(value=str(Path.home() / "Desktop"))

        self._construir_ui()

    def _construir_ui(self):
        # ── Encabezado ───────────────────────────────────────────────────────
        header = tk.Frame(self, bg=BG_DARK)
        header.pack(fill="x", padx=32, pady=(32, 8))

        tk.Label(
            header,
            text="Exportar Reporte",
            bg=BG_DARK,
            fg=COLOR_TEXT,
            font=("Segoe UI", 20, "bold"),
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Genera un archivo Excel con todas las inconsistencias detectadas.",
            bg=BG_DARK,
            fg=COLOR_MUTED,
            font=("Segoe UI", 11),
        ).pack(anchor="w", pady=(4, 0))

        # ── Card de configuración ─────────────────────────────────────────────
        card = tk.Frame(self, bg=BG_CARD)
        card.pack(fill="x", padx=32, pady=24)

        # Directorio destino
        tk.Label(
            card,
            text="Guardar en:",
            bg=BG_CARD,
            fg=COLOR_TEXT,
            font=("Segoe UI", 10, "bold"),
        ).grid(row=0, column=0, padx=(16, 8), pady=16, sticky="w")

        tk.Entry(
            card,
            textvariable=self._dir_salida,
            bg="#1A1A2E",
            fg=COLOR_TEXT,
            font=("Segoe UI", 10),
            bd=0,
            width=50,
            state="readonly",
        ).grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=16)

        tk.Button(
            card,
            text="📁 Seleccionar",
            bg=COLOR_ACCENT,
            fg="white",
            font=("Segoe UI", 9),
            bd=0,
            padx=12,
            pady=4,
            cursor="hand2",
            command=self._elegir_directorio,
        ).grid(row=0, column=2, padx=(0, 16), pady=16)

        card.columnconfigure(1, weight=1)

        # ── Info del reporte ──────────────────────────────────────────────────
        info_frame = tk.Frame(self, bg=BG_DARK)
        info_frame.pack(fill="x", padx=32, pady=(0, 16))

        tk.Label(
            info_frame,
            text="El reporte contendrá:",
            bg=BG_DARK,
            fg=COLOR_TEXT,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

        items = [
            "📋  Hoja de Resumen con estadísticas por tipo de inconsistencia",
            "📊  Hoja de Detalle con todas las inconsistencias (colores por tipo)",
            "📑  Formato profesional con bordes y encabezados destacados",
        ]
        for item in items:
            tk.Label(
                info_frame,
                text=item,
                bg=BG_DARK,
                fg=COLOR_MUTED,
                font=("Segoe UI", 10),
                anchor="w",
            ).pack(anchor="w", padx=(16, 0), pady=2)

        # ── Estado de exportación ─────────────────────────────────────────────
        self._label_estado = tk.Label(
            self,
            text="",
            bg=BG_DARK,
            fg=COLOR_SUCCESS,
            font=("Segoe UI", 10),
            anchor="w",
        )
        self._label_estado.pack(fill="x", padx=32, pady=(0, 8))

        # ── Botón exportar ────────────────────────────────────────────────────
        btn_frame = tk.Frame(self, bg=BG_DARK)
        btn_frame.pack(fill="x", padx=32, pady=8)

        self._btn_exportar = tk.Button(
            btn_frame,
            text="⬇  Exportar Reporte Excel",
            bg=COLOR_ACCENT,
            fg="white",
            font=("Segoe UI", 11, "bold"),
            bd=0,
            padx=24,
            pady=10,
            cursor="hand2",
            command=self._exportar,
        )
        self._btn_exportar.pack(side="left")

    # ── Eventos ───────────────────────────────────────────────────────────────

    def on_mostrar(self, carga_id: Optional[int]):
        """Llamado cuando el panel se hace visible."""
        if carga_id:
            self._label_estado.config(
                text=f"Carga en memoria activa — Lista para exportar.",
                fg=COLOR_SUCCESS,
            )
        else:
            self._label_estado.config(
                text="No hay datos cargados. Primero realiza una conciliación.",
                fg="#F38BA8",
            )

    def _elegir_directorio(self):
        directorio = filedialog.askdirectory(title="Seleccionar directorio de destino")
        if directorio:
            self._dir_salida.set(directorio)

    def _exportar(self):
        carga_id = self._get_carga_id()
        if carga_id is None:
            messagebox.showwarning(
                "Sin datos",
                "No hay ninguna conciliación activa. Carga los archivos primero.",
            )
            return

        self._btn_exportar.config(state="disabled", text="⏳  Generando...")
        self._label_estado.config(text="Generando reporte...", fg=COLOR_MUTED)

        inconsistencias = self._get_inconsistencias()

        hilo = threading.Thread(
            target=self._generar_en_hilo,
            args=(carga_id, inconsistencias, self._dir_salida.get()),
            daemon=True,
        )
        hilo.start()

    def _generar_en_hilo(self, carga_id: int, inconsistencias: List[Inconsistencia], directorio: str):
        try:
            ruta = generar_reporte(inconsistencias, carga_id, directorio)

            msg = f"✅ Reporte generado: {ruta.name}"
            self.after(0, lambda: self._label_estado.config(text=msg, fg=COLOR_SUCCESS))
            self._set_status(msg)
            self.after(
                0,
                lambda: messagebox.showinfo(
                    "Reporte generado",
                    f"El reporte fue guardado en:\n{ruta}",
                ),
            )
        except Exception as exc:
            logger.error("Error generando reporte: %s", exc)
            msg_err = f"❌ Error: {exc}"
            self.after(0, lambda: self._label_estado.config(text=msg_err, fg="#F38BA8"))
            self._set_status(msg_err)
            self.after(0, lambda: messagebox.showerror("Error", str(exc)))
        finally:
            self.after(
                0,
                lambda: self._btn_exportar.config(
                    state="normal", text="⬇  Exportar Reporte Excel"
                ),
            )
