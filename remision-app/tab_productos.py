"""
tab_productos.py — Catálogo de productos: CRUD completo.
"""
import tkinter as tk
from tkinter import ttk, messagebox
import database as db
from ui_widgets import (COLORS, FONTS, PlaceholderEntry,
                         make_label, make_button, confirm_dialog)


class TabProductos(ttk.Frame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, style="TFrame", **kwargs)
        self.app = app
        self._build_ui()
        self._cargar_productos()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Barra de herramientas
        toolbar = ttk.Frame(self, style="TFrame", padding=(12, 8))
        toolbar.grid(row=0, column=0, sticky="ew")

        ttk.Label(toolbar, text="📦  Catálogo de Productos",
                  style="Subtitle.TLabel").pack(side="left", padx=(0, 20))

        make_button(toolbar, "➕ Nuevo producto",
                    self._nuevo_producto, "Success.TButton").pack(side="left", padx=(0, 8))

        # Búsqueda
        self._var_busq = tk.StringVar()
        self._var_busq.trace_add("write", lambda *a: self._cargar_productos())
        ttk.Entry(toolbar, textvariable=self._var_busq,
                  width=22, font=FONTS["body"]).pack(side="left", padx=(0, 4))
        ttk.Label(toolbar, text="🔍", style="TLabel").pack(side="left")

        self._var_solo_activos = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            toolbar, text="Solo activos",
            variable=self._var_solo_activos,
            command=self._cargar_productos
        ).pack(side="left", padx=(12, 0))

        # Tabla
        frame_tree = ttk.Frame(self, style="Surface.TFrame", padding=8)
        frame_tree.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        frame_tree.columnconfigure(0, weight=1)
        frame_tree.rowconfigure(0, weight=1)

        cols = ("id", "nombre", "unidad", "precio", "estado")
        self._tree = ttk.Treeview(
            frame_tree, columns=cols, show="headings", selectmode="browse"
        )
        hdrs = [
            ("id",      "#",       50,  "center"),
            ("nombre",  "Producto", 280, "w"),
            ("unidad",  "Unidad",   80,  "center"),
            ("precio",  "Precio reventa", 120, "e"),
            ("estado",  "Estado",  80,  "center"),
        ]
        for cid, ctext, cw, anch in hdrs:
            self._tree.heading(cid, text=ctext,
                               command=lambda c=cid: self._sort(c))
            self._tree.column(cid, width=cw, minwidth=cw, anchor=anch)

        sb = ttk.Scrollbar(frame_tree, orient="vertical",
                           command=self._tree.yview)
        self._tree.configure(yscrollcommand=sb.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")

        self._tree.bind("<Double-Button-1>", lambda e: self._editar_producto())
        self._tree.tag_configure("inactivo",
                                  foreground=COLORS["text_muted"])

        # Acciones
        actions = ttk.Frame(self, style="TFrame", padding=(12, 4))
        actions.grid(row=2, column=0, sticky="ew")

        make_button(actions, "✏️ Editar",
                    self._editar_producto, "Primary.TButton").pack(side="left", padx=(0, 8))
        make_button(actions, "🔁 Activar/Desactivar",
                    self._toggle_producto).pack(side="left", padx=(0, 8))
        make_button(actions, "🗑 Eliminar",
                    self._eliminar_producto, "Danger.TButton").pack(side="left")

    def _cargar_productos(self):
        busq = self._var_busq.get().strip() if hasattr(self, '_var_busq') else ""
        solo = self._var_solo_activos.get() if hasattr(self, '_var_solo_activos') else True

        for item in self._tree.get_children():
            self._tree.delete(item)

        productos = db.get_productos(busqueda=busq, solo_activos=solo)
        for p in productos:
            estado = "✅ Activo" if p["activo"] else "⛔ Inactivo"
            tags = () if p["activo"] else ("inactivo",)
            self._tree.insert("", tk.END, iid=str(p["id"]), tags=tags, values=(
                p["id"],
                p["nombre"],
                p["unidad"],
                f"${p['precio_reventa']:,.2f}",
                estado,
            ))

    def _get_selected_id(self) -> int | None:
        sel = self._tree.selection()
        if not sel:
            messagebox.showwarning("Sin selección",
                "Selecciona un producto de la lista.", parent=self)
            return None
        return int(sel[0])

    def _nuevo_producto(self):
        self._abrir_dialogo(None)

    def _editar_producto(self):
        pid = self._get_selected_id()
        if pid is None:
            return
        self._abrir_dialogo(pid)

    def _toggle_producto(self):
        pid = self._get_selected_id()
        if pid is None:
            return
        db.toggle_producto(pid)
        self._cargar_productos()

    def _eliminar_producto(self):
        pid = self._get_selected_id()
        if pid is None:
            return
        p = db.get_producto(pid)
        if not confirm_dialog(self, "Eliminar producto",
                              f"¿Eliminar '{p['nombre']}'?\nEsta acción no se puede deshacer."):
            return
        db.delete_producto(pid)
        self._cargar_productos()

    def _sort(self, col):
        """Ordena la tabla por columna."""
        rows = [(self._tree.set(iid, col), iid)
                for iid in self._tree.get_children()]
        rows.sort(key=lambda x: x[0].replace('$', '').replace(',', ''))
        for idx, (_, iid) in enumerate(rows):
            self._tree.move(iid, '', idx)

    def _abrir_dialogo(self, pid: int | None):
        dlg = ProductoDialog(self, pid)
        self.wait_window(dlg)
        self._cargar_productos()

    def refrescar(self):
        self._cargar_productos()


class ProductoDialog(tk.Toplevel):
    def __init__(self, parent, pid: int | None):
        super().__init__(parent)
        self.pid = pid
        titulo = "Editar producto" if pid else "Nuevo producto"
        self.title(titulo)
        self.resizable(False, False)
        self.grab_set()
        self.configure(bg=COLORS["bg"])

        # Centrar en parent
        parent.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() // 2) - 220
        y = parent.winfo_rooty() + (parent.winfo_height() // 2) - 150
        self.geometry(f"440x280+{x}+{y}")

        self._build()
        if pid:
            self._cargar(pid)

    def _build(self):
        frm = ttk.Frame(self, style="TFrame", padding=20)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        ttk.Label(frm, text="Nombre del producto:",
                  style="TLabel").grid(row=0, column=0, sticky="w", pady=6)
        self._entry_nombre = ttk.Entry(frm, width=30, font=FONTS["body"])
        self._entry_nombre.grid(row=0, column=1, sticky="ew", pady=6, padx=(8, 0))

        ttk.Label(frm, text="Unidad de medida:",
                  style="TLabel").grid(row=1, column=0, sticky="w", pady=6)
        self._var_unidad = tk.StringVar(value="kg")
        ttk.Combobox(
            frm, textvariable=self._var_unidad,
            values=["kg", "lt", "pz", "caja", "bulto",
                    "bolsa", "docena", "metro", "g", "ml"],
            width=14, state="readonly"
        ).grid(row=1, column=1, sticky="w", pady=6, padx=(8, 0))

        ttk.Label(frm, text="Precio de reventa ($):",
                  style="TLabel").grid(row=2, column=0, sticky="w", pady=6)
        self._entry_precio = ttk.Entry(frm, width=16, font=FONTS["body"])
        self._entry_precio.grid(row=2, column=1, sticky="w", pady=6, padx=(8, 0))

        # Botones
        btn_frm = ttk.Frame(frm, style="TFrame")
        btn_frm.grid(row=3, column=0, columnspan=2, sticky="e", pady=(16, 0))

        make_button(btn_frm, "Cancelar",
                    self.destroy).pack(side="left", padx=(0, 8))
        make_button(btn_frm, "💾 Guardar",
                    self._guardar, "Primary.TButton").pack(side="left")

        self._entry_nombre.focus_set()
        self.bind("<Return>", lambda e: self._guardar())
        self.bind("<Escape>", lambda e: self.destroy())

    def _cargar(self, pid: int):
        p = db.get_producto(pid)
        if not p:
            return
        self._entry_nombre.insert(0, p["nombre"])
        self._var_unidad.set(p["unidad"])
        self._entry_precio.insert(0, f"{p['precio_reventa']:.2f}")

    def _guardar(self):
        nombre = self._entry_nombre.get().strip()
        unidad = self._var_unidad.get()
        precio_str = self._entry_precio.get().strip()

        if not nombre:
            messagebox.showwarning("Falta nombre",
                "El nombre del producto es obligatorio.", parent=self)
            return
        try:
            precio = float(precio_str.replace(',', '.').replace('$', ''))
            if precio < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Precio inválido",
                "Ingresa un precio numérico válido.", parent=self)
            return

        if self.pid:
            db.update_producto(self.pid, nombre, unidad, precio)
        else:
            db.create_producto(nombre, unidad, precio)

        self.destroy()
