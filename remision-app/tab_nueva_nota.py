"""
tab_nueva_nota.py — Pantalla principal: crear nota de remisión.
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import datetime
import pathlib
import io

import database as db
import imagen_utils as img_utils
from ui_widgets import (COLORS, FONTS, PlaceholderEntry,
                         make_label, make_button, confirm_dialog,
                         error_dialog, success_dialog)
import impresion


class TabNuevaNota(ttk.Frame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, style="TFrame", **kwargs)
        self.app = app

        # Estado
        self._logo_png_bytes = None      # bytes PNG del logo actual
        self._logo_photo = None          # PhotoImage para previsualización
        self._proveedor_id = None
        self._proveedor_nombre = ""
        self._partidas = []              # [{producto,unidad,cantidad,precio,importe}]

        self._build_ui()
        self._actualizar_folio()

    # ── Construcción de UI ────────────────────────────────────────────────────

    def _build_ui(self):
        # Layout: izquierda (logo + proveedor + búsqueda + partidas) | derecha (previsualización ticket)
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(0, weight=1)

        left = ttk.Frame(self, style="TFrame", padding=12)
        left.grid(row=0, column=0, sticky="nsew")
        left.columnconfigure(0, weight=1)
        left.rowconfigure(3, weight=1)

        right = ttk.Frame(self, style="Surface.TFrame", padding=12)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        self._build_header(left)
        self._build_logo_panel(left)
        self._build_producto_panel(left)
        self._build_partidas_panel(left)
        self._build_actions(left)
        self._build_preview(right)

    def _build_header(self, parent):
        frm = ttk.Frame(parent, style="TFrame")
        frm.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        frm.columnconfigure(1, weight=1)

        ttk.Label(frm, text="📋  Nueva Nota de Remisión",
                  style="Subtitle.TLabel").grid(row=0, column=0, sticky="w")

        self._lbl_folio = ttk.Label(frm, text="Folio #00001",
                                    style="Muted.TLabel")
        self._lbl_folio.grid(row=0, column=1, sticky="e")

    def _build_logo_panel(self, parent):
        lf = ttk.LabelFrame(parent, text="  Membrete / Proveedor  ", padding=10)
        lf.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        lf.columnconfigure(1, weight=1)

        # Canvas de previsualización del logo
        self._canvas_logo = tk.Canvas(
            lf, width=220, height=90,
            bg=COLORS["surface2"], highlightthickness=1,
            highlightbackground=COLORS["border"]
        )
        self._canvas_logo.grid(row=0, column=0, rowspan=3,
                                padx=(0, 12), sticky="ns")
        self._canvas_logo.create_text(
            110, 45, text="Sin logo\nCtrl+V para pegar",
            fill=COLORS["text_muted"], font=FONTS["small"],
            justify="center", tags="placeholder"
        )

        # Nombre del proveedor
        ttk.Label(lf, text="Proveedor:", style="SurfaceMuted.TLabel").grid(
            row=0, column=1, sticky="w")
        self._entry_proveedor = PlaceholderEntry(
            lf, placeholder="Nombre del proveedor...", width=28)
        self._entry_proveedor.grid(row=1, column=1, sticky="ew", pady=2)

        # Botones
        btn_frame = ttk.Frame(lf, style="TFrame")
        btn_frame.grid(row=2, column=1, sticky="w", pady=(4, 0))

        make_button(btn_frame, "📋 Pegar logo (Ctrl+V)",
                    self._pegar_logo, "Primary.TButton").pack(
            side="left", padx=(0, 4))
        make_button(btn_frame, "📁 Archivo",
                    self._cargar_logo_archivo).pack(side="left", padx=(0, 4))
        make_button(btn_frame, "🏷️ Biblioteca",
                    self._abrir_biblioteca).pack(side="left", padx=(0, 4))
        make_button(btn_frame, "🗑",
                    self._limpiar_logo, "Danger.TButton").pack(side="left")

        # Bind Ctrl+V en toda la ventana (se registra en _build_ui final)
        self.bind_all("<Control-v>", self._pegar_logo)
        self.bind_all("<Control-V>", self._pegar_logo)

    def _build_producto_panel(self, parent):
        lf = ttk.LabelFrame(parent, text="  Agregar Producto  ", padding=10)
        lf.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        lf.columnconfigure(1, weight=1)

        # Búsqueda
        ttk.Label(lf, text="Buscar:", style="SurfaceMuted.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 6))
        self._var_busqueda = tk.StringVar()
        self._var_busqueda.trace_add("write", self._on_busqueda)
        self._entry_busqueda = ttk.Entry(lf, textvariable=self._var_busqueda,
                                          width=22, font=FONTS["body"])
        self._entry_busqueda.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        self._entry_busqueda.bind("<Return>", self._on_enter_busqueda)
        self._entry_busqueda.bind("<Down>", lambda e: self._lb_productos.focus_set())

        # Listbox de resultados
        lb_frame = ttk.Frame(lf, style="TFrame")
        lb_frame.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(4, 0))
        lb_frame.columnconfigure(0, weight=1)

        self._lb_productos = tk.Listbox(
            lb_frame, height=4, bg=COLORS["surface2"],
            fg=COLORS["text"], selectbackground=COLORS["primary"],
            selectforeground=COLORS["white"],
            font=FONTS["body"], borderwidth=0, relief="flat",
            activestyle="none"
        )
        self._lb_productos.grid(row=0, column=0, sticky="ew")
        self._lb_productos.bind("<Double-Button-1>", self._seleccionar_producto)
        self._lb_productos.bind("<Return>", self._seleccionar_producto)

        # Campos de captura
        campos = ttk.Frame(lf, style="TFrame")
        campos.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(8, 0))

        ttk.Label(campos, text="Producto:", style="SurfaceMuted.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 4))
        self._entry_prod_nombre = ttk.Entry(campos, width=20, font=FONTS["body"])
        self._entry_prod_nombre.grid(row=0, column=1, sticky="ew", padx=(0, 8))

        ttk.Label(campos, text="Unidad:", style="SurfaceMuted.TLabel").grid(
            row=0, column=2, sticky="w", padx=(0, 4))
        self._var_unidad = tk.StringVar(value="kg")
        self._combo_unidad = ttk.Combobox(
            campos, textvariable=self._var_unidad,
            values=["kg", "lt", "pz", "caja", "bulto", "bolsa", "docena", "metro"],
            width=8, state="readonly"
        )
        self._combo_unidad.grid(row=0, column=3, padx=(0, 8))

        ttk.Label(campos, text="Cantidad:", style="SurfaceMuted.TLabel").grid(
            row=1, column=0, sticky="w", padx=(0, 4), pady=(4, 0))
        self._entry_cantidad = ttk.Entry(campos, width=10, font=FONTS["body"])
        self._entry_cantidad.grid(row=1, column=1, sticky="ew",
                                   padx=(0, 8), pady=(4, 0))
        self._entry_cantidad.bind("<Return>", self._agregar_partida)

        ttk.Label(campos, text="Precio unit.:", style="SurfaceMuted.TLabel").grid(
            row=1, column=2, sticky="w", padx=(0, 4), pady=(4, 0))
        self._entry_precio = ttk.Entry(campos, width=10, font=FONTS["body"])
        self._entry_precio.grid(row=1, column=3, sticky="ew",
                                 padx=(0, 8), pady=(4, 0))

        make_button(campos, "➕ Agregar",
                    self._agregar_partida, "Success.TButton").grid(
            row=1, column=4, padx=(4, 0), pady=(4, 0))

        campos.columnconfigure(1, weight=1)

    def _build_partidas_panel(self, parent):
        lf = ttk.LabelFrame(parent, text="  Partidas  ", padding=8)
        lf.grid(row=3, column=0, sticky="nsew", pady=(0, 8))
        lf.columnconfigure(0, weight=1)
        lf.rowconfigure(0, weight=1)

        cols = ("cantidad", "producto", "unidad", "precio", "importe")
        self._tree = ttk.Treeview(
            lf, columns=cols, show="headings", height=8
        )
        col_config = [
            ("cantidad", "Cantidad", 70),
            ("producto", "Producto",  180),
            ("unidad",   "Unidad",    60),
            ("precio",   "Precio",    80),
            ("importe",  "Importe",   90),
        ]
        for cid, ctext, cw in col_config:
            self._tree.heading(cid, text=ctext)
            anchor = "e" if cid in ("precio", "importe", "cantidad") else "w"
            self._tree.column(cid, width=cw, minwidth=cw, anchor=anchor)

        sb = ttk.Scrollbar(lf, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=sb.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")

        # Botones de partida
        btn_row = ttk.Frame(lf, style="TFrame")
        btn_row.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))

        make_button(btn_row, "✏️ Editar",
                    self._editar_partida).pack(side="left", padx=(0, 4))
        make_button(btn_row, "🗑 Quitar",
                    self._quitar_partida, "Danger.TButton").pack(side="left")

        self._lbl_total = ttk.Label(
            btn_row, text="TOTAL: $0.00",
            style="Subtitle.TLabel",
            foreground=COLORS["success"]
        )
        self._lbl_total.pack(side="right", padx=(0, 4))

    def _build_actions(self, parent):
        frm = ttk.Frame(parent, style="TFrame")
        frm.grid(row=4, column=0, sticky="ew", pady=(4, 0))

        make_button(frm, "🖨️  Imprimir ticket",
                    self._imprimir, "Primary.TButton").pack(
            side="left", padx=(0, 8))
        make_button(frm, "👁️  Previsualizar",
                    self._previsualizar).pack(side="left", padx=(0, 8))
        make_button(frm, "🗑  Limpiar todo",
                    self._limpiar_todo, "Danger.TButton").pack(side="left")

    def _build_preview(self, parent):
        ttk.Label(parent, text="Previsualización del Ticket",
                  style="SurfaceMuted.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 6))

        frm = ttk.Frame(parent, style="Surface2.TFrame")
        frm.grid(row=1, column=0, sticky="nsew")
        frm.columnconfigure(0, weight=1)
        frm.rowconfigure(0, weight=1)

        sb_v = ttk.Scrollbar(frm, orient="vertical")
        self._txt_preview = tk.Text(
            frm, font=FONTS["ticket"],
            bg="#FAFAFA", fg="#222222",
            relief="flat", borderwidth=0,
            wrap="none", state="disabled",
            yscrollcommand=sb_v.set,
            width=42, height=35
        )
        sb_v.config(command=self._txt_preview.yview)
        self._txt_preview.grid(row=0, column=0, sticky="nsew")
        sb_v.grid(row=0, column=1, sticky="ns")

        # Configuración de impresora
        cfg_frm = ttk.Frame(parent, style="Surface.TFrame")
        cfg_frm.grid(row=2, column=0, sticky="ew", pady=(8, 0))

        ttk.Label(cfg_frm, text="Impresora:",
                  style="SurfaceMuted.TLabel").pack(side="left", padx=(0, 6))
        self._var_impresora = tk.StringVar()
        self._combo_impresora = ttk.Combobox(
            cfg_frm, textvariable=self._var_impresora,
            width=22, state="readonly"
        )
        self._combo_impresora.pack(side="left", padx=(0, 6))
        make_button(cfg_frm, "🔄", self._refrescar_impresoras,
                    width=3).pack(side="left")

        ancho_frm = ttk.Frame(parent, style="Surface.TFrame")
        ancho_frm.grid(row=3, column=0, sticky="ew", pady=(4, 0))
        ttk.Label(ancho_frm, text="Ticket:",
                  style="SurfaceMuted.TLabel").pack(side="left", padx=(0, 6))
        self._var_ancho = tk.StringVar(
            value=db.get_config("ticket_ancho", "80"))
        for val, lbl in [("80", "80 mm"), ("58", "58 mm")]:
            ttk.Radiobutton(
                ancho_frm, text=lbl,
                variable=self._var_ancho, value=val,
                command=self._previsualizar
            ).pack(side="left", padx=(0, 8))

        self._refrescar_impresoras()
        self._previsualizar()

    # ── Lógica de logo ────────────────────────────────────────────────────────

    def _pegar_logo(self, event=None):
        """Lee imagen del portapapeles (Ctrl+V)."""
        root = self.winfo_toplevel()
        # En Windows tkinter puede leer imágenes BMP/PNG del clipboard
        try:
            # Intentar leer como imagen (Windows)
            data = root.clipboard_get(type='image/png')
            png_bytes = bytes(data)
        except Exception:
            try:
                # Fallback: leer datos brutos
                data = root.clipboard_get(type='STRING')
                messagebox.showinfo(
                    "Portapapeles",
                    "No se detectó una imagen en el portapapeles.\n"
                    "Copia una imagen (foto del logo) y vuelve a intentar.\n\n"
                    "Tip: En Windows, abre la imagen en el visor de fotos,\n"
                    "pulsa Ctrl+C y luego Ctrl+V aquí.",
                    parent=self
                )
                return
            except Exception:
                # Intentar ImageGrab si disponible
                self._intentar_imagegrab()
                return

        if png_bytes:
            self._cargar_logo_desde_bytes(png_bytes)

    def _intentar_imagegrab(self):
        """Intenta capturar imagen del clipboard via ImageGrab (Pillow)."""
        try:
            from PIL import ImageGrab, Image
            import io as _io
            img = ImageGrab.grabclipboard()
            if img is None:
                messagebox.showinfo("Sin imagen",
                    "No hay imagen en el portapapeles.", parent=self)
                return
            buf = _io.BytesIO()
            img.save(buf, format='PNG')
            self._cargar_logo_desde_bytes(buf.getvalue())
        except ImportError:
            messagebox.showinfo(
                "Portapapeles",
                "Para pegar imágenes instala Pillow:\n\n"
                "   pip install Pillow\n\n"
                "O usa el botón 📁 Archivo para cargar el logo.",
                parent=self
            )
        except Exception as e:
            messagebox.showerror("Error", str(e), parent=self)

    def _cargar_logo_archivo(self):
        """Abre diálogo para cargar logo desde archivo."""
        path = filedialog.askopenfilename(
            title="Seleccionar logo",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.bmp *.gif"),
                       ("Todos", "*.*")],
            parent=self
        )
        if not path:
            return
        try:
            png_bytes = self._convertir_a_png(path)
            self._cargar_logo_desde_bytes(png_bytes)
        except Exception as e:
            messagebox.showerror("Error al cargar imagen", str(e), parent=self)

    def _convertir_a_png(self, path: str) -> bytes:
        """Convierte cualquier imagen a PNG. Usa Pillow si disponible."""
        path = pathlib.Path(path)
        if path.suffix.lower() == '.png':
            return path.read_bytes()
        try:
            from PIL import Image
            import io as _io
            with Image.open(path) as im:
                buf = _io.BytesIO()
                im.save(buf, format='PNG')
                return buf.getvalue()
        except ImportError:
            # Solo PNG sin Pillow
            messagebox.showwarning(
                "Formato limitado",
                "Sin Pillow solo se soportan archivos PNG.\n"
                "Instala Pillow (pip install Pillow) para JPG/BMP/etc.",
                parent=self
            )
            return path.read_bytes()

    def _cargar_logo_desde_bytes(self, png_bytes: bytes):
        """Procesa y muestra el logo."""
        try:
            processed = img_utils.procesar_logo(png_bytes)
            self._logo_png_bytes = processed
            self._mostrar_logo_canvas(processed)
            self._previsualizar()
        except Exception as e:
            messagebox.showerror("Error al procesar logo", str(e), parent=self)

    def _mostrar_logo_canvas(self, png_bytes: bytes):
        """Renderiza el logo procesado en el canvas."""
        root = self.winfo_toplevel()
        try:
            self._logo_photo = img_utils.png_bytes_to_photoimage(
                png_bytes, root, max_w=210, max_h=84)
            self._canvas_logo.delete("all")
            self._canvas_logo.create_image(
                110, 45, image=self._logo_photo, anchor="center")
        except Exception:
            self._canvas_logo.delete("all")
            self._canvas_logo.create_text(
                110, 45, text="✓ Logo cargado\n(no se puede previsualizar)",
                fill=COLORS["success"], font=FONTS["small"], justify="center")

    def _limpiar_logo(self):
        self._logo_png_bytes = None
        self._logo_photo = None
        self._canvas_logo.delete("all")
        self._canvas_logo.create_text(
            110, 45, text="Sin logo\nCtrl+V para pegar",
            fill=COLORS["text_muted"], font=FONTS["small"],
            justify="center", tags="placeholder")
        self._proveedor_id = None
        self._previsualizar()

    def _abrir_biblioteca(self):
        """Abre el tab de biblioteca de logos."""
        # Navegar al tab de proveedores en la app principal
        self.app.ir_a_tab("proveedores")

    # ── Búsqueda de productos ─────────────────────────────────────────────────

    def _on_busqueda(self, *args):
        txt = self._var_busqueda.get().strip()
        self._lb_productos.delete(0, tk.END)
        if not txt:
            return
        productos = db.get_productos(busqueda=txt)
        for p in productos:
            self._lb_productos.insert(
                tk.END,
                f"{p['nombre']}  ·  ${p['precio_reventa']:,.2f}/{p['unidad']}"
            )
        self._productos_cache = list(productos)

    def _on_enter_busqueda(self, event=None):
        items = self._lb_productos.size()
        if items == 1:
            self._lb_productos.selection_set(0)
            self._seleccionar_producto()
        elif items > 1:
            self._lb_productos.focus_set()
            self._lb_productos.selection_set(0)

    def _seleccionar_producto(self, event=None):
        sel = self._lb_productos.curselection()
        if not sel:
            return
        idx = sel[0]
        if not hasattr(self, '_productos_cache') or idx >= len(self._productos_cache):
            return
        p = self._productos_cache[idx]
        self._entry_prod_nombre.delete(0, tk.END)
        self._entry_prod_nombre.insert(0, p['nombre'])
        self._var_unidad.set(p['unidad'])
        self._entry_precio.delete(0, tk.END)
        self._entry_precio.insert(0, f"{p['precio_reventa']:.2f}")
        self._entry_cantidad.focus_set()
        self._entry_cantidad.select_range(0, tk.END)
        # Limpiar búsqueda
        self._var_busqueda.set("")
        self._lb_productos.delete(0, tk.END)

    # ── Partidas ──────────────────────────────────────────────────────────────

    def _agregar_partida(self, event=None):
        nombre   = self._entry_prod_nombre.get().strip()
        unidad   = self._var_unidad.get()
        cant_str = self._entry_cantidad.get().strip()
        prec_str = self._entry_precio.get().strip()

        if not nombre:
            messagebox.showwarning("Falta producto",
                "Ingresa el nombre del producto.", parent=self)
            return
        try:
            cantidad = float(cant_str.replace(',', '.'))
            if cantidad <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Cantidad inválida",
                "Ingresa una cantidad mayor a cero.", parent=self)
            self._entry_cantidad.focus_set()
            return
        try:
            precio = float(prec_str.replace(',', '.').replace('$', ''))
            if precio < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Precio inválido",
                "Ingresa un precio válido.", parent=self)
            self._entry_precio.focus_set()
            return

        importe = round(cantidad * precio, 2)

        self._partidas.append({
            "producto": nombre,
            "unidad":   unidad,
            "cantidad": cantidad,
            "precio":   precio,
            "importe":  importe,
        })

        self._refrescar_tree()
        self._limpiar_campos_partida()
        self._entry_busqueda.focus_set()
        self._previsualizar()

    def _quitar_partida(self):
        sel = self._tree.selection()
        if not sel:
            return
        idx = self._tree.index(sel[0])
        if 0 <= idx < len(self._partidas):
            del self._partidas[idx]
        self._refrescar_tree()
        self._previsualizar()

    def _editar_partida(self):
        sel = self._tree.selection()
        if not sel:
            return
        idx = self._tree.index(sel[0])
        if idx < 0 or idx >= len(self._partidas):
            return
        p = self._partidas[idx]
        # Cargar en campos de captura
        self._entry_prod_nombre.delete(0, tk.END)
        self._entry_prod_nombre.insert(0, p["producto"])
        self._var_unidad.set(p["unidad"])
        self._entry_cantidad.delete(0, tk.END)
        self._entry_cantidad.insert(0, str(p["cantidad"]))
        self._entry_precio.delete(0, tk.END)
        self._entry_precio.insert(0, f"{p['precio']:.2f}")
        # Eliminar de la lista para que se reingrese
        del self._partidas[idx]
        self._refrescar_tree()
        self._entry_cantidad.focus_set()

    def _refrescar_tree(self):
        for item in self._tree.get_children():
            self._tree.delete(item)
        total = 0.0
        for p in self._partidas:
            cant_str = impresion._fmt_cant(p["cantidad"], p["unidad"])
            self._tree.insert("", tk.END, values=(
                cant_str,
                p["producto"],
                p["unidad"],
                f"${p['precio']:,.2f}",
                f"${p['importe']:,.2f}",
            ))
            total += p["importe"]
        self._lbl_total.configure(text=f"TOTAL: ${total:,.2f}")

    def _limpiar_campos_partida(self):
        self._entry_prod_nombre.delete(0, tk.END)
        self._entry_cantidad.delete(0, tk.END)
        self._entry_precio.delete(0, tk.END)

    # ── Previsualización ──────────────────────────────────────────────────────

    def _previsualizar(self, event=None):
        """Genera una representación de texto del ticket."""
        cfg = db.get_all_config()
        ancho_mm = int(self._var_ancho.get()) if hasattr(self, '_var_ancho') else 80
        col = 48 if ancho_mm == 80 else 32

        def sep(c='─'):
            return c * col + '\n'

        prov = self._entry_proveedor.get_value() if hasattr(self._entry_proveedor, 'get_value') \
            else self._entry_proveedor.get()
        folio = db.next_folio_number()
        now   = datetime.datetime.now()
        total = sum(p["importe"] for p in self._partidas)

        lines = []
        lines.append(sep('═'))
        if self._logo_png_bytes:
            lines.append(f"  [🖼  Logo: {prov or 'proveedor'}]\n")
        lines.append(f"  {cfg.get('negocio_nombre','Mi Negocio').center(col-2)}\n")
        if cfg.get("negocio_domicilio"):
            lines.append(f"  {cfg['negocio_domicilio'][:col-2]}\n")
        if cfg.get("negocio_telefono"):
            lines.append(f"  Tel: {cfg['negocio_telefono']}\n")
        lines.append(sep('─'))
        if prov:
            lines.append(f"Proveedor: {prov}\n")
        folio_str  = f"Folio: {folio:05d}"
        fecha_str  = now.strftime("%d/%m/%Y %H:%M")
        pad = max(0, col - len(folio_str) - len(fecha_str))
        lines.append(folio_str + ' ' * pad + fecha_str + '\n')
        lines.append(sep('─'))

        # Cabecera columnas
        if col >= 48:
            lines.append(
                f"{'CANT':6s}{'PRODUCTO':18s}{'PRECIO':8s}{'IMPORTE':>10s}\n")
            lines.append(sep('─'))
            for p in self._partidas:
                cant_s = impresion._fmt_cant(p["cantidad"], p["unidad"])
                pr_s   = f"${p['precio']:,.2f}"
                im_s   = f"${p['importe']:,.2f}"
                lines.append(
                    f"{cant_s:6s}{p['producto'][:18]:18s}{pr_s:>8s}{im_s:>10s}\n")
        else:
            for p in self._partidas:
                cant_s = impresion._fmt_cant(p["cantidad"], p["unidad"])
                lines.append(f"{cant_s} {p['producto'][:col]}\n")
                lines.append(f"  ${p['precio']:,.2f} = ${p['importe']:,.2f}\n")

        lines.append(sep('═'))
        lines.append(f"{'TOTAL: $'+f'{total:,.2f}':>{col}}\n")
        lines.append('\n')
        lines.append(sep('─'))
        firma = cfg.get('firma_texto', 'Recibí conforme')
        lines.append(f"{firma.center(col)}\n")
        lines.append('\n\n\n')

        txt = ''.join(lines)
        self._txt_preview.configure(state="normal")
        self._txt_preview.delete("1.0", tk.END)
        self._txt_preview.insert(tk.END, txt)
        self._txt_preview.configure(state="disabled")

    # ── Impresión ─────────────────────────────────────────────────────────────

    def _imprimir(self):
        if not self._partidas:
            messagebox.showwarning("Sin partidas",
                "Agrega al menos un producto antes de imprimir.", parent=self)
            return

        db.set_config("ticket_ancho", self._var_ancho.get())

        prov_nombre = ""
        if hasattr(self._entry_proveedor, 'get_value'):
            prov_nombre = self._entry_proveedor.get_value()
        else:
            prov_nombre = self._entry_proveedor.get()

        total = sum(p["importe"] for p in self._partidas)

        # Guardar logo como snapshot base64 si hay
        logo_snap = None
        if self._logo_png_bytes:
            import base64 as _b64
            logo_snap = _b64.b64encode(self._logo_png_bytes).decode()

        # Guardar folio
        folio_num = db.save_folio(
            proveedor_id=self._proveedor_id,
            proveedor_nombre=prov_nombre,
            logo_snapshot=logo_snap,
            partidas=self._partidas,
            total=total
        )

        # Construir ticket ESC/POS
        ticket_bytes = impresion.construir_ticket(
            folio_num=folio_num,
            proveedor_nombre=prov_nombre,
            logo_png=self._logo_png_bytes,
            partidas=self._partidas,
            total=total
        )

        impresora = self._var_impresora.get() or None
        ok, msg = impresion.imprimir_ticket(ticket_bytes, impresora)

        if ok:
            messagebox.showinfo(
                "✅ Impreso",
                f"Folio #{folio_num:05d} impreso correctamente.\n{msg}",
                parent=self
            )
            self._limpiar_todo(confirmar=False)
            self._actualizar_folio()
            # Refrescar historial si existe
            self.app.refrescar_historial()
        else:
            messagebox.showerror("Error de impresión", msg, parent=self)

    # ── Utilitarios ───────────────────────────────────────────────────────────

    def _actualizar_folio(self):
        folio = db.next_folio_number()
        self._lbl_folio.configure(text=f"Folio #{folio:05d}")

    def _refrescar_impresoras(self):
        import sys
        impresoras = impresion.listar_impresoras_windows()
        if not impresoras:
            impresoras = ["(sin impresoras detectadas)"]
        self._combo_impresora['values'] = impresoras
        default_p = db.get_config("impresora_default", "")
        if default_p in impresoras:
            self._var_impresora.set(default_p)
        elif impresoras:
            self._var_impresora.set(impresoras[0])

    def _limpiar_todo(self, confirmar=True):
        if confirmar:
            if not confirm_dialog(self, "Limpiar",
                                  "¿Limpiar todos los datos de la nota actual?"):
                return
        self._partidas.clear()
        self._refrescar_tree()
        self._limpiar_logo()
        self._limpiar_campos_partida()
        if hasattr(self._entry_proveedor, 'set_value'):
            self._entry_proveedor.set_value("")
        else:
            self._entry_proveedor.delete(0, tk.END)
        self._var_busqueda.set("")
        self._lb_productos.delete(0, tk.END)
        self._previsualizar()
        self._actualizar_folio()

    def cargar_logo_desde_proveedor(self, logo_path: str, nombre: str):
        """Carga logo desde biblioteca de proveedores."""
        png_bytes = img_utils.cargar_logo(logo_path)
        if png_bytes:
            self._logo_png_bytes = png_bytes
            self._mostrar_logo_canvas(png_bytes)
            if hasattr(self._entry_proveedor, 'set_value'):
                self._entry_proveedor.set_value(nombre)
            else:
                self._entry_proveedor.delete(0, tk.END)
                self._entry_proveedor.insert(0, nombre)
            self._previsualizar()
        else:
            messagebox.showerror("No encontrado",
                f"No se encontró el logo en: {logo_path}", parent=self)
