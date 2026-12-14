"""
tab_historial.py — Historial de tickets emitidos.
"""
import tkinter as tk
from tkinter import ttk, messagebox
import base64
import database as db
import impresion
from ui_widgets import (COLORS, FONTS, make_button)


class TabHistorial(ttk.Frame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, style="TFrame", **kwargs)
        self.app = app
        self._build_ui()
        self._cargar_historial()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Toolbar
        toolbar = ttk.Frame(self, style="TFrame", padding=(12, 8))
        toolbar.grid(row=0, column=0, sticky="ew")

        ttk.Label(toolbar, text="📜  Historial de Tickets",
                  style="Subtitle.TLabel").pack(side="left", padx=(0, 20))
        make_button(toolbar, "🔄 Actualizar",
                    self._cargar_historial).pack(side="left", padx=(0, 8))
        make_button(toolbar, "🖨️ Reimprimir",
                    self._reimprimir, "Primary.TButton").pack(side="left")

        # Layout: lista arriba | detalle abajo
        paned = ttk.PanedWindow(self, orient="vertical")
        paned.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

        # Tabla de folios
        top = ttk.Frame(paned, style="Surface.TFrame", padding=8)
        paned.add(top, weight=2)
        top.columnconfigure(0, weight=1)
        top.rowconfigure(0, weight=1)

        cols = ("folio", "proveedor", "total", "fecha")
        self._tree = ttk.Treeview(
            top, columns=cols, show="headings", selectmode="browse"
        )
        hdrs = [
            ("folio",     "Folio",      80,  "center"),
            ("proveedor", "Proveedor",  200, "w"),
            ("total",     "Total",      100, "e"),
            ("fecha",     "Fecha/Hora", 160, "center"),
        ]
        for cid, ctext, cw, anch in hdrs:
            self._tree.heading(cid, text=ctext)
            self._tree.column(cid, width=cw, minwidth=cw, anchor=anch)

        sb_top = ttk.Scrollbar(top, orient="vertical",
                               command=self._tree.yview)
        self._tree.configure(yscrollcommand=sb_top.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        sb_top.grid(row=0, column=1, sticky="ns")
        self._tree.bind("<<TreeviewSelect>>", self._on_select)

        # Detalle del folio seleccionado
        bot = ttk.Frame(paned, style="Surface.TFrame", padding=8)
        paned.add(bot, weight=1)
        bot.columnconfigure(0, weight=1)
        bot.rowconfigure(0, weight=1)

        ttk.Label(bot, text="Partidas del ticket seleccionado:",
                  style="SurfaceMuted.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 4))

        cols2 = ("cantidad", "producto", "unidad", "precio", "importe")
        self._tree_det = ttk.Treeview(
            bot, columns=cols2, show="headings", height=5
        )
        hdrs2 = [
            ("cantidad", "Cantidad",  80,  "center"),
            ("producto", "Producto",  200, "w"),
            ("unidad",   "Unidad",    70,  "center"),
            ("precio",   "Precio",    90,  "e"),
            ("importe",  "Importe",   90,  "e"),
        ]
        for cid, ctext, cw, anch in hdrs2:
            self._tree_det.heading(cid, text=ctext)
            self._tree_det.column(cid, width=cw, minwidth=cw, anchor=anch)

        sb_bot = ttk.Scrollbar(bot, orient="vertical",
                               command=self._tree_det.yview)
        self._tree_det.configure(yscrollcommand=sb_bot.set)
        self._tree_det.grid(row=1, column=0, sticky="nsew")
        sb_bot.grid(row=1, column=1, sticky="ns")

        self._lbl_det_total = ttk.Label(
            bot, text="", style="Subtitle.TLabel",
            foreground=COLORS["success"])
        self._lbl_det_total.grid(row=2, column=0, sticky="e", pady=(4, 0))

        self._folio_ids = []  # mapeo índice → db id

    def _cargar_historial(self):
        for item in self._tree.get_children():
            self._tree.delete(item)
        self._folio_ids.clear()

        folios = db.get_folios(limit=200)
        for f in folios:
            self._folio_ids.append(f["id"])
            self._tree.insert("", tk.END, iid=str(f["id"]), values=(
                f"{f['folio']:05d}",
                f["proveedor_nombre"] or "—",
                f"${f['total']:,.2f}",
                f["creado_en"],
            ))

    def _on_select(self, event=None):
        sel = self._tree.selection()
        if not sel:
            return
        folio_id = int(sel[0])
        cab, partidas = db.get_folio_detalle(folio_id)
        if not cab:
            return

        for item in self._tree_det.get_children():
            self._tree_det.delete(item)

        for p in partidas:
            cant_s = impresion._fmt_cant(p["cantidad"], p["unidad"])
            self._tree_det.insert("", tk.END, values=(
                cant_s, p["producto"], p["unidad"],
                f"${p['precio']:,.2f}",
                f"${p['importe']:,.2f}",
            ))
        self._lbl_det_total.configure(
            text=f"TOTAL: ${cab['total']:,.2f}")

    def _reimprimir(self):
        sel = self._tree.selection()
        if not sel:
            messagebox.showwarning("Sin selección",
                "Selecciona un ticket para reimprimir.", parent=self)
            return
        folio_id = int(sel[0])
        cab, partidas = db.get_folio_detalle(folio_id)
        if not cab:
            return

        # Reconstruir logo desde snapshot
        logo_png = None
        if cab["logo_snapshot"]:
            try:
                logo_png = base64.b64decode(cab["logo_snapshot"])
            except Exception:
                pass

        partidas_dicts = [
            {
                "producto": p["producto"],
                "unidad":   p["unidad"],
                "cantidad": p["cantidad"],
                "precio":   p["precio"],
                "importe":  p["importe"],
            }
            for p in partidas
        ]

        ticket_bytes = impresion.construir_ticket(
            folio_num=cab["folio"],
            proveedor_nombre=cab["proveedor_nombre"] or "",
            logo_png=logo_png,
            partidas=partidas_dicts,
            total=cab["total"]
        )

        impresora = db.get_config("impresora_default", None)
        ok, msg = impresion.imprimir_ticket(ticket_bytes, impresora or None)

        if ok:
            messagebox.showinfo("Reimpreso",
                f"Folio #{cab['folio']:05d} reenviado.\n{msg}", parent=self)
        else:
            messagebox.showerror("Error", msg, parent=self)

    def refrescar(self):
        self._cargar_historial()
