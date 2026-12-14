"""
main.py — Punto de entrada de la app de Notas de Remisión.
Ejecutar: python main.py
Compilar: pyinstaller --onefile --windowed --name RemisionApp main.py
"""
import sys
import tkinter as tk
from tkinter import ttk

import database as db
from ui_widgets import apply_theme, COLORS, FONTS


class RemisionApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Notas de Remisión")
        self.geometry("1200x740")
        self.minsize(900, 600)
        self.configure(bg=COLORS["bg"])

        # Icono (si existe)
        try:
            self.iconbitmap("assets/icon.ico")
        except Exception:
            pass

        # Inicializar base de datos
        db.init_db()

        # Aplicar tema
        apply_theme(self)

        self._build_ui()
        self._center_window()

        # Atajo de teclado global
        self.bind("<F1>", lambda e: self.ir_a_tab("nueva_nota"))
        self.bind("<F2>", lambda e: self.ir_a_tab("productos"))
        self.bind("<F3>", lambda e: self.ir_a_tab("proveedores"))
        self.bind("<F4>", lambda e: self.ir_a_tab("historial"))
        self.bind("<F5>", lambda e: self.ir_a_tab("configuracion"))

    def _build_ui(self):
        # Barra superior
        header = tk.Frame(self, bg=COLORS["surface"], height=52)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="  🧾  Notas de Remisión",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["subtitle"]
        ).pack(side="left", padx=16, pady=12)

        # Nombre del negocio dinámico
        self._lbl_negocio = tk.Label(
            header,
            text=db.get_config("negocio_nombre", "Mi Negocio"),
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            font=FONTS["body"]
        )
        self._lbl_negocio.pack(side="right", padx=16)

        # Atajos de teclado hint
        tk.Label(
            header,
            text="F1 Nueva  F2 Productos  F3 Proveedores  F4 Historial  F5 Config",
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            font=("Segoe UI", 8)
        ).pack(side="right", padx=8)

        # Notebook principal
        self._notebook = ttk.Notebook(self)
        self._notebook.pack(fill="both", expand=True, padx=0, pady=0)

        # Importar tabs
        from tab_nueva_nota    import TabNuevaNota
        from tab_productos     import TabProductos
        from tab_proveedores   import TabProveedores
        from tab_historial     import TabHistorial
        from tab_configuracion import TabConfiguracion

        self.nueva_nota_tab    = TabNuevaNota(self._notebook, self)
        self.productos_tab     = TabProductos(self._notebook, self)
        self.proveedores_tab   = TabProveedores(self._notebook, self)
        self.historial_tab     = TabHistorial(self._notebook, self)
        self.configuracion_tab = TabConfiguracion(self._notebook, self)

        self._tabs = {
            "nueva_nota":    self.nueva_nota_tab,
            "productos":     self.productos_tab,
            "proveedores":   self.proveedores_tab,
            "historial":     self.historial_tab,
            "configuracion": self.configuracion_tab,
        }

        self._notebook.add(self.nueva_nota_tab,
                            text="  🧾 Nueva Nota  ")
        self._notebook.add(self.productos_tab,
                            text="  📦 Productos  ")
        self._notebook.add(self.proveedores_tab,
                            text="  🏷️ Proveedores  ")
        self._notebook.add(self.historial_tab,
                            text="  📜 Historial  ")
        self._notebook.add(self.configuracion_tab,
                            text="  ⚙️ Configuración  ")

        self._notebook.bind("<<NotebookTabChanged>>", self._on_tab_change)

    def _on_tab_change(self, event):
        current = self._notebook.select()
        idx = self._notebook.index(current)
        # Refrescar label del negocio
        self._lbl_negocio.configure(
            text=db.get_config("negocio_nombre", "Mi Negocio"))

    def ir_a_tab(self, nombre: str):
        """Cambia al tab indicado por nombre."""
        tab = self._tabs.get(nombre)
        if tab:
            self._notebook.select(tab)

    def refrescar_historial(self):
        """Llamado después de emitir un ticket."""
        self.historial_tab.refrescar()

    def _center_window(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")


def main():
    app = RemisionApp()
    app.mainloop()


if __name__ == "__main__":
    main()
