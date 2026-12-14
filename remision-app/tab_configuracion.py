"""
tab_configuracion.py — Configuración general del negocio e impresión.
"""
import tkinter as tk
from tkinter import ttk, messagebox
import database as db
import impresion
from ui_widgets import (COLORS, FONTS, make_button, make_label)


class TabConfiguracion(ttk.Frame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, style="TFrame", **kwargs)
        self.app = app
        self._build_ui()
        self._cargar_config()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)

        # Scroll
        canvas = tk.Canvas(self, bg=COLORS["bg"], highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self._inner = ttk.Frame(canvas, style="TFrame", padding=20)
        self._inner.bind("<Configure>",
                         lambda e: canvas.configure(
                             scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self._inner, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        canvas.bind_all("<MouseWheel>",
                        lambda e: canvas.yview_scroll(
                            -1*(e.delta//120), "units"))

        frm = self._inner
        frm.columnconfigure(1, weight=1)

        row = 0

        # ── Negocio ──
        ttk.Label(frm, text="⚙️  Configuración del Negocio",
                  style="Subtitle.TLabel").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(0, 12))
        row += 1

        campos_negocio = [
            ("negocio_nombre",    "Nombre del negocio:",   "Mi Negocio"),
            ("negocio_domicilio", "Domicilio / Dirección:", ""),
            ("negocio_telefono",  "Teléfono:",              ""),
        ]
        self._vars_negocio = {}
        for clave, etiqueta, default in campos_negocio:
            ttk.Label(frm, text=etiqueta, style="TLabel").grid(
                row=row, column=0, sticky="w", pady=4, padx=(0, 12))
            var = tk.StringVar()
            ttk.Entry(frm, textvariable=var, width=40,
                      font=FONTS["body"]).grid(
                row=row, column=1, sticky="ew", pady=4)
            self._vars_negocio[clave] = var
            row += 1

        ttk.Separator(frm, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=12)
        row += 1

        # ── Ticket ──
        ttk.Label(frm, text="🖨️  Configuración del Ticket",
                  style="Subtitle.TLabel").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(0, 12))
        row += 1

        ttk.Label(frm, text="Ancho de ticket:", style="TLabel").grid(
            row=row, column=0, sticky="w", pady=4)
        self._var_ancho = tk.StringVar(value="80")
        ancho_frm = ttk.Frame(frm, style="TFrame")
        ancho_frm.grid(row=row, column=1, sticky="w")
        for val, lbl in [("80", "80 mm (estándar)"), ("58", "58 mm (compacto)")]:
            ttk.Radiobutton(ancho_frm, text=lbl,
                            variable=self._var_ancho, value=val).pack(
                side="left", padx=(0, 16))
        row += 1

        ttk.Label(frm, text="Texto de firma:", style="TLabel").grid(
            row=row, column=0, sticky="w", pady=4, padx=(0, 12))
        self._var_firma = tk.StringVar()
        ttk.Entry(frm, textvariable=self._var_firma, width=40,
                  font=FONTS["body"]).grid(
            row=row, column=1, sticky="ew", pady=4)
        row += 1

        ttk.Separator(frm, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=12)
        row += 1

        # ── Folios ──
        ttk.Label(frm, text="🔢  Control de Folios",
                  style="Subtitle.TLabel").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(0, 12))
        row += 1

        ttk.Label(frm, text="Siguiente folio:", style="TLabel").grid(
            row=row, column=0, sticky="w", pady=4, padx=(0, 12))
        self._var_folio = tk.StringVar()
        ttk.Spinbox(frm, from_=1, to=999999,
                    textvariable=self._var_folio,
                    width=10, font=FONTS["body"]).grid(
            row=row, column=1, sticky="w")
        row += 1

        ttk.Separator(frm, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=12)
        row += 1

        # ── Impresora ──
        ttk.Label(frm, text="🖨️  Impresora Térmica",
                  style="Subtitle.TLabel").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(0, 12))
        row += 1

        ttk.Label(frm, text="Impresora predeterminada:",
                  style="TLabel").grid(
            row=row, column=0, sticky="w", pady=4, padx=(0, 12))
        imp_frm = ttk.Frame(frm, style="TFrame")
        imp_frm.grid(row=row, column=1, sticky="ew")
        self._var_impresora = tk.StringVar()
        self._combo_imp = ttk.Combobox(
            imp_frm, textvariable=self._var_impresora,
            width=30, state="readonly")
        self._combo_imp.pack(side="left", padx=(0, 8))
        make_button(imp_frm, "🔄 Buscar",
                    self._refrescar_impresoras).pack(side="left")
        row += 1

        ttk.Label(
            frm,
            text="💡 Si la impresora no aparece, asegúrate de que esté\n"
                 "   instalada en Windows y vuelve a buscar.",
            style="Muted.TLabel"
        ).grid(row=row, column=0, columnspan=2, sticky="w", pady=(4, 0))
        row += 1

        ttk.Separator(frm, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=12)
        row += 1

        # ── Ticket de prueba ──
        ttk.Label(frm, text="🧪  Prueba de Impresión",
                  style="Subtitle.TLabel").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(0, 8))
        row += 1
        make_button(frm, "🖨️ Imprimir ticket de prueba",
                    self._ticket_prueba, "Warning.TButton").grid(
            row=row, column=0, columnspan=2, sticky="w")
        row += 1

        ttk.Separator(frm, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=12)
        row += 1

        # ── Guardar ──
        make_button(frm, "💾 Guardar configuración",
                    self._guardar, "Primary.TButton").grid(
            row=row, column=0, columnspan=2, sticky="w")

        self._refrescar_impresoras()

    def _cargar_config(self):
        cfg = db.get_all_config()
        for clave, var in self._vars_negocio.items():
            var.set(cfg.get(clave, ""))
        self._var_ancho.set(cfg.get("ticket_ancho", "80"))
        self._var_firma.set(cfg.get("firma_texto", "Recibí conforme"))
        self._var_folio.set(cfg.get("siguiente_folio", "1"))
        default_imp = cfg.get("impresora_default", "")
        self._var_impresora.set(default_imp)

    def _guardar(self):
        for clave, var in self._vars_negocio.items():
            db.set_config(clave, var.get().strip())
        db.set_config("ticket_ancho", self._var_ancho.get())
        db.set_config("firma_texto",  self._var_firma.get().strip())

        # Validar folio
        try:
            folio = int(self._var_folio.get())
            if folio < 1:
                raise ValueError
            db.set_config("siguiente_folio", str(folio))
        except ValueError:
            messagebox.showwarning("Folio inválido",
                "El número de folio debe ser entero mayor a 0.", parent=self)
            return

        db.set_config("impresora_default", self._var_impresora.get())

        messagebox.showinfo("Guardado",
            "Configuración guardada correctamente.", parent=self)

        # Actualizar folio en tab de nueva nota
        self.app.nueva_nota_tab._actualizar_folio()

    def _refrescar_impresoras(self):
        import sys
        impresoras = impresion.listar_impresoras_windows()
        if not impresoras:
            if sys.platform != 'win32':
                impresoras = ["(solo disponible en Windows)"]
            else:
                impresoras = ["(no se detectaron impresoras)"]
        self._combo_imp['values'] = impresoras
        actual = self._var_impresora.get()
        if actual not in impresoras and impresoras:
            self._var_impresora.set(impresoras[0])

    def _ticket_prueba(self):
        partidas = [
            {"producto": "Limón persa",   "unidad": "kg", "cantidad": 10.5,
             "precio": 18.0, "importe": 189.0},
            {"producto": "Tomate bola",   "unidad": "kg", "cantidad": 5.0,
             "precio": 22.0, "importe": 110.0},
            {"producto": "Cebolla blanca","unidad": "kg", "cantidad": 3.0,
             "precio": 15.0, "importe": 45.0},
        ]
        ticket_bytes = impresion.construir_ticket(
            folio_num=0,
            proveedor_nombre="Proveedor Prueba",
            logo_png=None,
            partidas=partidas,
            total=344.0
        )
        impresora = self._var_impresora.get() or None
        if impresora and "(no" in impresora:
            impresora = None
        ok, msg = impresion.imprimir_ticket(ticket_bytes, impresora)
        if ok:
            messagebox.showinfo("Ticket de prueba", f"Enviado.\n{msg}", parent=self)
        else:
            messagebox.showerror("Error", msg, parent=self)
