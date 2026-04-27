"""
views/carga_view.py
--------------------
Panel de carga de archivos Excel.

Permite al usuario:
  1. Seleccionar el archivo SAP (file dialog)
  2. Seleccionar el archivo Máximo (file dialog)
  3. (Opcional) elegir la hoja del Excel
  4. Iniciar el proceso (Carga → Conciliación) en un hilo separado
  5. Ver progreso en tiempo real mediante una ProgressBar y log de mensajes
"""

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Optional

from controllers.carga_controller import cargar_archivos
from controllers.conciliacion_controller import ejecutar_conciliacion
from models.inconsistencia import TipoInconsistencia
from utils.logger import get_logger

logger = get_logger(__name__)

# Colores reutilizados desde main_window (sin importar para evitar ciclos)
BG_DARK      = "#1E1E2E"
BG_CARD      = "#2A2A4A"
COLOR_ACCENT = "#7C3AED"
COLOR_TEXT   = "#CDD6F4"
COLOR_MUTED  = "#6C7086"
COLOR_SUCCESS = "#A6E3A1"
COLOR_ERROR   = "#F38BA8"


class CargaView(tk.Frame):
    """
    Panel de carga de archivos.

    Args:
        parent:            Frame padre donde se embebe.
        on_carga_exitosa:  Callback(carga_id: int) cuando todo termina OK.
        set_status:        Callback(msg: str) para la barra de estado global.
    """

    def __init__(
        self,
        parent: tk.Widget,
        on_carga_exitosa: Callable,
        set_status: Callable[[str], None],
        get_registros_sap: Callable[[], list] = None,
        get_registros_maximo: Callable[[], list] = None,
    ):
        super().__init__(parent, bg=BG_DARK)
        self._on_carga_exitosa = on_carga_exitosa
        self._set_status = set_status
        self._get_registros_sap = get_registros_sap or (lambda: [])
        self._get_registros_maximo = get_registros_maximo or (lambda: [])

        self._ruta_sap = tk.StringVar(value="")
        self._ruta_maximo = tk.StringVar(value="")
        self._progreso = tk.DoubleVar(value=0.0)
        self._procesando = False
        self._acumular = tk.BooleanVar(value=False)

        # Un BooleanVar por cada tipo de inconsistencia (todos activos por defecto)
        self._tipos_vars: dict[TipoInconsistencia, tk.BooleanVar] = {
            TipoInconsistencia.OT_FALTANTE_EN_MAXIMO:    tk.BooleanVar(value=True),
            TipoInconsistencia.OT_FALTANTE_EN_SAP:       tk.BooleanVar(value=True),
            TipoInconsistencia.VALOR_DIFERENTE:          tk.BooleanVar(value=True),
        }

        self._construir_ui()

    def _construir_ui(self):
        # ── Encabezado ───────────────────────────────────────────────────────
        header = tk.Frame(self, bg=BG_DARK)
        header.pack(fill="x", padx=32, pady=(32, 8))

        tk.Label(
            header,
            text="Cargar Archivos Excel",
            bg=BG_DARK,
            fg=COLOR_TEXT,
            font=("Segoe UI", 20, "bold"),
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Selecciona los archivos de SAP y Máximo para iniciar la conciliación.",
            bg=BG_DARK,
            fg=COLOR_MUTED,
            font=("Segoe UI", 11),
        ).pack(anchor="w", pady=(4, 0))

        # ── Card de selección ─────────────────────────────────────────────────
        card = tk.Frame(self, bg=BG_CARD, bd=0)
        card.pack(fill="x", padx=32, pady=16)

        self._fila_selector(card, "Archivo SAP:", self._ruta_sap, self._seleccionar_sap, 0)
        self._fila_selector(card, "Archivo Máximo:", self._ruta_maximo, self._seleccionar_maximo, 1)

        # ── Botón principal (ANTES del log para que siempre sea visible) ──────
        btn_frame = tk.Frame(self, bg=BG_DARK)
        btn_frame.pack(fill="x", padx=32, pady=(8, 4))

        self._btn_iniciar = tk.Button(
            btn_frame,
            text="▶  Iniciar Conciliación",
            bg=COLOR_ACCENT,
            fg="white",
            font=("Segoe UI", 11, "bold"),
            bd=0,
            padx=24,
            pady=10,
            cursor="hand2",
            activebackground="#6D28D9",
            command=self._iniciar_proceso,
        )
        self._btn_iniciar.pack(side="left")

        self._btn_limpiar = tk.Button(
            btn_frame,
            text="🗑  Limpiar",
            bg=BG_CARD,
            fg=COLOR_TEXT,
            font=("Segoe UI", 10),
            bd=0,
            padx=16,
            pady=10,
            cursor="hand2",
            command=self._limpiar,
        )
        self._btn_limpiar.pack(side="left", padx=(8, 0))

        # Checkbox Acumular
        tk.Checkbutton(
            btn_frame,
            text="Acumular con datos cargados previamente",
            variable=self._acumular,
            bg=BG_DARK,
            fg=COLOR_TEXT,
            selectcolor=BG_CARD,
            activebackground=BG_DARK,
            activeforeground=COLOR_ACCENT,
            font=("Segoe UI", 10),
            cursor="hand2",
        ).pack(side="left", padx=(24, 0))

        # ── Panel ¿Qué comparar? (checkboxes) ────────────────────────────────
        self._construir_checkboxes()

        # ── Progreso ─────────────────────────────────────────────────────────
        prog_frame = tk.Frame(self, bg=BG_DARK)
        prog_frame.pack(fill="x", padx=32, pady=(4, 2))

        self._label_progreso = tk.Label(
            prog_frame,
            text="",
            bg=BG_DARK,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            anchor="w",
        )
        self._label_progreso.pack(fill="x")

        self._barra = ttk.Progressbar(
            prog_frame,
            variable=self._progreso,
            maximum=100,
            mode="determinate",
            style="Accent.Horizontal.TProgressbar",
        )
        self._barra.pack(fill="x", pady=(4, 0))

        # ── Log de proceso (expand=True al final para no aplastar nada) ───────
        log_frame = tk.Frame(self, bg=BG_DARK)
        log_frame.pack(fill="both", expand=True, padx=32, pady=8)

        tk.Label(
            log_frame,
            text="Log del proceso:",
            bg=BG_DARK,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(fill="x")

        self._log_text = tk.Text(
            log_frame,
            bg=BG_CARD,
            fg=COLOR_TEXT,
            font=("Consolas", 9),
            height=6,
            state="disabled",
            bd=0,
            relief="flat",
            insertbackground=COLOR_TEXT,
        )
        scroll = ttk.Scrollbar(log_frame, command=self._log_text.yview)
        self._log_text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self._log_text.pack(fill="both", expand=True, pady=(4, 0))

    def _construir_checkboxes(self):
        """Panel con checkboxes para elegir qué tipos de inconsistencia detectar."""
        chk_frame = tk.Frame(self, bg=BG_DARK)
        chk_frame.pack(fill="x", padx=32, pady=(0, 8))

        tk.Label(
            chk_frame,
            text="¿Qué comparar?",
            bg=BG_DARK,
            fg=COLOR_TEXT,
            font=("Segoe UI", 10, "bold"),
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))

        # Etiquetas amigables por tipo
        etiquetas = [
            (TipoInconsistencia.OT_FALTANTE_EN_MAXIMO,    "OT faltante en Máximo",   0, 0),
            (TipoInconsistencia.OT_FALTANTE_EN_SAP,       "OT faltante en SAP",       0, 1),
            (TipoInconsistencia.VALOR_DIFERENTE,          "Valor diferente",          1, 0),
        ]

        for tipo, etiqueta, fila, col in etiquetas:
            cb = tk.Checkbutton(
                chk_frame,
                text=etiqueta,
                variable=self._tipos_vars[tipo],
                bg=BG_DARK,
                fg=COLOR_TEXT,
                selectcolor=BG_CARD,
                activebackground=BG_DARK,
                activeforeground=COLOR_ACCENT,
                font=("Segoe UI", 10),
                cursor="hand2",
            )
            cb.grid(row=fila + 1, column=col, sticky="w", padx=(0, 32), pady=2)

        # Botón para marcar/desmarcar todos
        def _toggle_todos():
            todos_activos = all(v.get() for v in self._tipos_vars.values())
            for v in self._tipos_vars.values():
                v.set(not todos_activos)

        tk.Button(
            chk_frame,
            text="Seleccionar / Deseleccionar todo",
            bg=BG_CARD,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8),
            bd=0,
            padx=8,
            pady=2,
            cursor="hand2",
            command=_toggle_todos,
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(6, 0))

    def _fila_selector(
        self,
        parent: tk.Widget,
        label: str,
        variable: tk.StringVar,
        comando: Callable,
        fila: int,
    ):
        """Fila con label, campo de ruta y botón explorar."""
        tk.Label(
            parent,
            text=label,
            bg=BG_CARD,
            fg=COLOR_TEXT,
            font=("Segoe UI", 10, "bold"),
            width=16,
            anchor="w",
        ).grid(row=fila, column=0, padx=(16, 8), pady=12, sticky="w")

        entry = tk.Entry(
            parent,
            textvariable=variable,
            bg="#1A1A2E",
            fg=COLOR_TEXT,
            font=("Segoe UI", 10),
            bd=0,
            insertbackground=COLOR_TEXT,
            state="readonly",
        )
        entry.grid(row=fila, column=1, sticky="ew", padx=(0, 8), pady=12)

        tk.Button(
            parent,
            text="📁 Explorar",
            bg=COLOR_ACCENT,
            fg="white",
            font=("Segoe UI", 9),
            bd=0,
            padx=12,
            pady=4,
            cursor="hand2",
            command=comando,
        ).grid(row=fila, column=2, padx=(0, 16), pady=12)

        parent.columnconfigure(1, weight=1)

    # ── Callbacks ─────────────────────────────────────────────────────────────

    def _seleccionar_sap(self):
        self._seleccionar_archivo(self._ruta_sap, "SAP")

    def _seleccionar_maximo(self):
        self._seleccionar_archivo(self._ruta_maximo, "Máximo")

    def _seleccionar_archivo(self, variable: tk.StringVar, nombre: str):
        ruta = filedialog.askopenfilename(
            title=f"Seleccionar archivo {nombre}",
            filetypes=[("Excel", "*.xlsx *.xls"), ("Todos", "*.*")],
        )
        if ruta:
            variable.set(ruta)
            self._log(f"✔ Archivo {nombre} seleccionado: {Path(ruta).name}")

    def _iniciar_proceso(self):
        if self._procesando:
            return

        ruta_sap = self._ruta_sap.get().strip()
        ruta_maximo = self._ruta_maximo.get().strip()

        if not ruta_sap:
            messagebox.showwarning("Falta archivo", "Por favor selecciona el archivo SAP.")
            return
        if not ruta_maximo:
            messagebox.showwarning("Falta archivo", "Por favor selecciona el archivo Máximo.")
            return

        self._procesando = True
        self._btn_iniciar.config(state="disabled", text="⏳  Procesando...")
        self._progreso.set(0)
        self._log("─" * 60)
        self._log("Iniciando proceso de conciliación...")

        # Ejecutar en hilo para no bloquear la UI
        hilo = threading.Thread(
            target=self._ejecutar_en_hilo,
            args=(ruta_sap, ruta_maximo),
            daemon=True,
        )
        hilo.start()

    def _ejecutar_en_hilo(self, ruta_sap: str, ruta_maximo: str):
        """Ejecutado en hilo secundario para no congelar la UI."""
        try:
            pasos = [
                (10, "Leyendo archivo SAP..."),
                (30, "Leyendo archivo Máximo..."),
                (50, "Cargando registros en memoria..."),
                (70, "Comparando registros..."),
                (90, "Generando resultados..."),
            ]

            paso_idx = 0

            def progress_cb(msg: str):
                nonlocal paso_idx
                self._log(f"  → {msg}")
                if paso_idx < len(pasos):
                    self._progreso.set(pasos[paso_idx][0])
                    paso_idx += 1
                self._set_status(msg)

            # Recoger tipos seleccionados
            tipos_activos = {
                tipo
                for tipo, var in self._tipos_vars.items()
                if var.get()
            }
            if not tipos_activos:
                self.after(0, lambda: messagebox.showwarning(
                    "Sin comparaciones",
                    "Debes seleccionar al menos un tipo de comparación.",
                ))
                return

            resultado_carga = cargar_archivos(ruta_sap, ruta_maximo, callback_progreso=progress_cb)
            
            # Acumulación de registros
            registros_sap_final = resultado_carga.registros_sap
            registros_maximo_final = resultado_carga.registros_maximo
            
            if self._acumular.get():
                registros_sap_final = self._get_registros_sap() + registros_sap_final
                registros_maximo_final = self._get_registros_maximo() + registros_maximo_final
                self._log(f"  → Acumulando: SAP ({len(registros_sap_final)}), Máximo ({len(registros_maximo_final)})")
            
            resultado_conc = ejecutar_conciliacion(
                registros_sap=registros_sap_final,
                registros_maximo=registros_maximo_final,
                carga_id=resultado_carga.carga_id,
                callback_progreso=progress_cb,
                tipos_activos=tipos_activos,
            )

            self._progreso.set(100)

            resumen = (
                f"\n✅ Conciliación completada exitosamente.\n"
                f"   SAP (Total Memoria): {len(registros_sap_final)} registros\n"
                f"   Máximo (Total Memoria): {len(registros_maximo_final)} registros\n"
                f"   Inconsistencias detectadas: {resultado_conc.total_inconsistencias}\n"
            )
            self._log(resumen)
            self._set_status(f"✔ Conciliación completada — {resultado_conc.total_inconsistencias} inconsistencias.")

            # Notificar a la ventana principal (en hilo UI)
            self.after(100, lambda: self._on_carga_exitosa(
                resultado_carga.carga_id,
                resultado_conc,
                registros_sap_final,
                registros_maximo_final
            ))

        except Exception as exc:
            logger.error("Error en proceso: %s", exc, exc_info=True)
            self._log(f"\n❌ Error: {exc}")
            self._set_status(f"Error: {exc}")
            self.after(0, lambda: messagebox.showerror("Error", str(exc)))
        finally:
            self._procesando = False
            self.after(0, lambda: self._btn_iniciar.config(
                state="normal", text="▶  Iniciar Conciliación"
            ))

    def _limpiar(self):
        self._ruta_sap.set("")
        self._ruta_maximo.set("")
        self._progreso.set(0)
        self._log_text.config(state="normal")
        self._log_text.delete("1.0", "end")
        self._log_text.config(state="disabled")
        self._label_progreso.config(text="")

    def _log(self, mensaje: str):
        """Escribe en el widget de log de forma thread-safe."""
        def _write():
            self._log_text.config(state="normal")
            self._log_text.insert("end", mensaje + "\n")
            self._log_text.see("end")
            self._log_text.config(state="disabled")
        self.after(0, _write)
