"""
tab_proveedores.py — Biblioteca de logos / proveedores.
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pathlib

import database as db
import imagen_utils as img_utils
from ui_widgets import (COLORS, FONTS, make_button, confirm_dialog)


class TabProveedores(ttk.Frame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, style="TFrame", **kwargs)
        self.app = app
        self._logos_cache = {}   # pid → PhotoImage
        self._build_ui()
        self._cargar_proveedores()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Toolbar
        toolbar = ttk.Frame(self, style="TFrame", padding=(12, 8))
        toolbar.grid(row=0, column=0, sticky="ew")

        ttk.Label(toolbar, text="🏷️  Biblioteca de Logos / Proveedores",
                  style="Subtitle.TLabel").pack(side="left", padx=(0, 20))
        make_button(toolbar, "➕ Nuevo proveedor",
                    self._nuevo_proveedor, "Success.TButton").pack(
            side="left", padx=(0, 8))

        # Layout: lista izquierda | detalle derecha
        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

        # Panel lista
        list_frame = ttk.Frame(paned, style="Surface.TFrame", padding=8)
        paned.add(list_frame, weight=1)
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(1, weight=1)

        # Búsqueda
        self._var_busq = tk.StringVar()
        self._var_busq.trace_add("write", lambda *a: self._cargar_proveedores())
        ttk.Entry(list_frame, textvariable=self._var_busq,
                  width=22, font=FONTS["body"]).grid(
            row=0, column=0, sticky="ew", pady=(0, 6))

        self._lb = tk.Listbox(
            list_frame, bg=COLORS["surface2"],
            fg=COLORS["text"], selectbackground=COLORS["primary"],
            selectforeground=COLORS["white"],
            font=FONTS["body"], borderwidth=0, relief="flat",
            activestyle="none"
        )
        sb = ttk.Scrollbar(list_frame, orient="vertical",
                           command=self._lb.yview)
        self._lb.configure(yscrollcommand=sb.set)
        self._lb.grid(row=1, column=0, sticky="nsew")
        sb.grid(row=1, column=1, sticky="ns")
        self._lb.bind("<<ListboxSelect>>", self._on_select)
        self._lb.bind("<Double-Button-1>", self._usar_en_nota)

        # Panel detalle
        det_frame = ttk.Frame(paned, style="Surface.TFrame", padding=16)
        paned.add(det_frame, weight=2)
        det_frame.columnconfigure(0, weight=1)

        # Canvas logo grande
        self._canvas = tk.Canvas(
            det_frame, width=320, height=130,
            bg=COLORS["surface2"], highlightthickness=1,
            highlightbackground=COLORS["border"]
        )
        self._canvas.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self._canvas.create_text(160, 65, text="Selecciona un proveedor",
                                  fill=COLORS["text_muted"],
                                  font=FONTS["small"], tags="hint")

        # Nombre
        ttk.Label(det_frame, text="Nombre:",
                  style="SurfaceMuted.TLabel").grid(
            row=1, column=0, sticky="w")
        self._entry_nombre = ttk.Entry(det_frame, width=32, font=FONTS["body"])
        self._entry_nombre.grid(row=2, column=0, sticky="ew", pady=(2, 8))

        # Botones de logo
        btn_logo = ttk.Frame(det_frame, style="Surface.TFrame")
        btn_logo.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        make_button(btn_logo, "📋 Pegar logo (Ctrl+V)",
                    self._pegar_logo, "Primary.TButton").pack(
            side="left", padx=(0, 6))
        make_button(btn_logo, "📁 Archivo",
                    self._cargar_archivo).pack(side="left", padx=(0, 6))
        make_button(btn_logo, "🗑 Sin logo",
                    self._quitar_logo).pack(side="left")

        # Acciones
        btn_act = ttk.Frame(det_frame, style="Surface.TFrame")
        btn_act.grid(row=4, column=0, sticky="ew")
        make_button(btn_act, "💾 Guardar",
                    self._guardar, "Primary.TButton").pack(side="left", padx=(0, 6))
        make_button(btn_act, "🖨️ Usar en nota",
                    self._usar_en_nota, "Success.TButton").pack(side="left", padx=(0, 6))
        make_button(btn_act, "🗑 Eliminar",
                    self._eliminar, "Danger.TButton").pack(side="left")

        # Bind Ctrl+V
        self.bind_all("<Control-v>", self._pegar_logo)
        self.bind_all("<Control-V>", self._pegar_logo)

        # Estado interno
        self._pid_actual = None
        self._logo_bytes_actual = None
        self._logo_changed = False

    def _cargar_proveedores(self):
        self._lb.delete(0, tk.END)
        busq = self._var_busq.get().strip() if hasattr(self, '_var_busq') else ""
        provs = db.get_proveedores()
        self._prov_list = [
            p for p in provs
            if not busq or busq.lower() in p["nombre"].lower()
        ]
        for p in self._prov_list:
            self._lb.insert(tk.END, f"  {p['nombre']}")

    def _on_select(self, event=None):
        sel = self._lb.curselection()
        if not sel:
            return
        idx = sel[0]
        if idx >= len(self._prov_list):
            return
        p = self._prov_list[idx]
        self._pid_actual = p["id"]
        self._logo_changed = False

        self._entry_nombre.delete(0, tk.END)
        self._entry_nombre.insert(0, p["nombre"])

        # Cargar logo
        if p["logo_path"] and pathlib.Path(p["logo_path"]).exists():
            self._logo_bytes_actual = pathlib.Path(p["logo_path"]).read_bytes()
            self._mostrar_logo(self._logo_bytes_actual)
        else:
            self._logo_bytes_actual = None
            self._canvas.delete("all")
            self._canvas.create_text(
                160, 65, text="Sin logo guardado",
                fill=COLORS["text_muted"], font=FONTS["small"])

    def _mostrar_logo(self, png_bytes: bytes):
        root = self.winfo_toplevel()
        try:
            ph = img_utils.png_bytes_to_photoimage(
                png_bytes, root, max_w=310, max_h=120)
            self._logos_cache[self._pid_actual] = ph
            self._canvas.delete("all")
            self._canvas.create_image(160, 65, image=ph, anchor="center")
        except Exception:
            self._canvas.delete("all")
            self._canvas.create_text(
                160, 65, text="✓ Logo cargado",
                fill=COLORS["success"], font=FONTS["body"])

    def _pegar_logo(self, event=None):
        """Pega imagen del portapapeles."""
        root = self.winfo_toplevel()
        try:
            from PIL import ImageGrab
            import io as _io
            img = ImageGrab.grabclipboard()
            if img is None:
                messagebox.showinfo("Sin imagen",
                    "No hay imagen en el portapapeles.\n"
                    "Copia una imagen y vuelve a intentar.",
                    parent=self)
                return
            buf = _io.BytesIO()
            img.save(buf, format='PNG')
            png_raw = buf.getvalue()
        except ImportError:
            messagebox.showinfo(
                "Portapapeles",
                "Para pegar imágenes instala Pillow:\n\n"
                "   pip install Pillow\n\n"
                "O usa el botón 📁 Archivo para cargar el logo.",
                parent=self
            )
            return
        except Exception as e:
            messagebox.showerror("Error", str(e), parent=self)
            return

        try:
            processed = img_utils.procesar_logo(png_raw)
            self._logo_bytes_actual = processed
            self._logo_changed = True
            self._mostrar_logo(processed)
        except Exception as e:
            messagebox.showerror("Error al procesar", str(e), parent=self)

    def _cargar_archivo(self):
        path = filedialog.askopenfilename(
            title="Seleccionar logo",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.bmp"),
                       ("Todos", "*.*")],
            parent=self
        )
        if not path:
            return
        try:
            png_bytes = self._a_png(path)
            processed = img_utils.procesar_logo(png_bytes)
            self._logo_bytes_actual = processed
            self._logo_changed = True
            self._mostrar_logo(processed)
        except Exception as e:
            messagebox.showerror("Error", str(e), parent=self)

    def _a_png(self, path: str) -> bytes:
        p = pathlib.Path(path)
        if p.suffix.lower() == '.png':
            return p.read_bytes()
        try:
            from PIL import Image
            import io as _io
            with Image.open(p) as im:
                buf = _io.BytesIO()
                im.save(buf, format='PNG')
                return buf.getvalue()
        except ImportError:
            return p.read_bytes()

    def _quitar_logo(self):
        self._logo_bytes_actual = None
        self._logo_changed = True
        self._canvas.delete("all")
        self._canvas.create_text(
            160, 65, text="Sin logo",
            fill=COLORS["text_muted"], font=FONTS["small"])

    def _guardar(self):
        nombre = self._entry_nombre.get().strip()
        if not nombre:
            messagebox.showwarning("Falta nombre",
                "El nombre del proveedor es obligatorio.", parent=self)
            return

        # Guardar logo en archivo si cambió
        logo_path = None
        if self._logo_changed and self._logo_bytes_actual:
            logo_path = img_utils.guardar_logo(self._logo_bytes_actual, nombre)
        elif self._pid_actual:
            p = db.get_proveedor(self._pid_actual)
            logo_path = p["logo_path"] if p else None
            if self._logo_changed and not self._logo_bytes_actual:
                logo_path = None

        if self._pid_actual:
            db.update_proveedor(self._pid_actual, nombre, logo_path)
            messagebox.showinfo("Guardado", f"Proveedor '{nombre}' actualizado.",
                                parent=self)
        else:
            pid = db.create_proveedor(nombre, logo_path)
            self._pid_actual = pid
            messagebox.showinfo("Guardado", f"Proveedor '{nombre}' creado.",
                                parent=self)

        self._logo_changed = False
        self._cargar_proveedores()

    def _nuevo_proveedor(self):
        self._pid_actual = None
        self._logo_bytes_actual = None
        self._logo_changed = False
        self._entry_nombre.delete(0, tk.END)
        self._canvas.delete("all")
        self._canvas.create_text(
            160, 65, text="Pega o carga un logo",
            fill=COLORS["text_muted"], font=FONTS["small"])
        self._entry_nombre.focus_set()

    def _eliminar(self):
        if not self._pid_actual:
            messagebox.showwarning("Sin selección",
                "Selecciona un proveedor primero.", parent=self)
            return
        p = db.get_proveedor(self._pid_actual)
        if not p:
            return
        if not confirm_dialog(self, "Eliminar proveedor",
                               f"¿Eliminar '{p['nombre']}'?"):
            return
        db.delete_proveedor(self._pid_actual)
        self._pid_actual = None
        self._logo_bytes_actual = None
        self._cargar_proveedores()
        self._canvas.delete("all")
        self._entry_nombre.delete(0, tk.END)

    def _usar_en_nota(self, event=None):
        """Carga este proveedor + logo en la tab de nueva nota."""
        if not self._pid_actual:
            sel = self._lb.curselection()
            if not sel:
                messagebox.showwarning("Sin selección",
                    "Selecciona un proveedor.", parent=self)
                return
            self._on_select()

        if not self._pid_actual:
            return

        p = db.get_proveedor(self._pid_actual)
        if not p:
            return

        logo_path = p["logo_path"]
        self.app.ir_a_tab("nueva_nota")
        if logo_path:
            self.app.nueva_nota_tab.cargar_logo_desde_proveedor(
                logo_path, p["nombre"])
        else:
            tab = self.app.nueva_nota_tab
            if hasattr(tab._entry_proveedor, 'set_value'):
                tab._entry_proveedor.set_value(p["nombre"])
            else:
                tab._entry_proveedor.delete(0, tk.END)
                tab._entry_proveedor.insert(0, p["nombre"])

    def refrescar(self):
        self._cargar_proveedores()
