"""
ui_widgets.py — Widgets reutilizables y estilos para la app.
"""
import tkinter as tk
from tkinter import ttk

# ── Paleta de colores ──────────────────────────────────────────────────────────

COLORS = {
    "bg":           "#1E1E2E",   # Fondo principal (oscuro)
    "surface":      "#2A2A3E",   # Paneles y tarjetas
    "surface2":     "#313147",   # Input backgrounds
    "primary":      "#7C6AF7",   # Acento violeta
    "primary_dark": "#5B4BD6",
    "success":      "#3FCF8E",   # Verde éxito
    "danger":       "#F56565",   # Rojo error/eliminar
    "warning":      "#F6AD55",   # Naranja advertencia
    "text":         "#E2E8F0",   # Texto principal
    "text_muted":   "#718096",   # Texto secundario
    "border":       "#3D3D5C",   # Bordes
    "white":        "#FFFFFF",
    "ticket_bg":    "#FAFAFA",   # Fondo previsualización ticket
}

FONTS = {
    "title":    ("Segoe UI", 20, "bold"),
    "subtitle": ("Segoe UI", 14, "bold"),
    "body":     ("Segoe UI", 11),
    "body_bold":("Segoe UI", 11, "bold"),
    "small":    ("Segoe UI", 9),
    "mono":     ("Consolas", 10),
    "ticket":   ("Courier New", 9),
}


def apply_theme(root: tk.Tk):
    """Aplica el tema oscuro a la ventana y widgets ttk."""
    root.configure(bg=COLORS["bg"])

    style = ttk.Style(root)
    style.theme_use('clam')

    # Frame
    style.configure("TFrame", background=COLORS["bg"])
    style.configure("Surface.TFrame", background=COLORS["surface"])
    style.configure("Surface2.TFrame", background=COLORS["surface2"])

    # Label
    style.configure("TLabel",
                    background=COLORS["bg"],
                    foreground=COLORS["text"],
                    font=FONTS["body"])
    style.configure("Surface.TLabel",
                    background=COLORS["surface"],
                    foreground=COLORS["text"],
                    font=FONTS["body"])
    style.configure("Title.TLabel",
                    background=COLORS["bg"],
                    foreground=COLORS["text"],
                    font=FONTS["title"])
    style.configure("Subtitle.TLabel",
                    background=COLORS["bg"],
                    foreground=COLORS["text"],
                    font=FONTS["subtitle"])
    style.configure("Muted.TLabel",
                    background=COLORS["bg"],
                    foreground=COLORS["text_muted"],
                    font=FONTS["small"])
    style.configure("SurfaceMuted.TLabel",
                    background=COLORS["surface"],
                    foreground=COLORS["text_muted"],
                    font=FONTS["small"])

    # Entry
    style.configure("TEntry",
                    fieldbackground=COLORS["surface2"],
                    foreground=COLORS["text"],
                    insertcolor=COLORS["text"],
                    bordercolor=COLORS["border"],
                    lightcolor=COLORS["border"],
                    darkcolor=COLORS["border"],
                    font=FONTS["body"])

    # Button base
    style.configure("TButton",
                    background=COLORS["surface2"],
                    foreground=COLORS["text"],
                    borderwidth=0,
                    focusthickness=0,
                    padding=(12, 8),
                    font=FONTS["body"])
    style.map("TButton",
              background=[("active", COLORS["border"])],
              foreground=[("active", COLORS["white"])])

    # Botón primario
    style.configure("Primary.TButton",
                    background=COLORS["primary"],
                    foreground=COLORS["white"],
                    padding=(14, 10),
                    font=FONTS["body_bold"])
    style.map("Primary.TButton",
              background=[("active", COLORS["primary_dark"])])

    # Botón éxito
    style.configure("Success.TButton",
                    background=COLORS["success"],
                    foreground=COLORS["bg"],
                    padding=(14, 10),
                    font=FONTS["body_bold"])
    style.map("Success.TButton",
              background=[("active", "#2FA870")])

    # Botón peligro
    style.configure("Danger.TButton",
                    background=COLORS["danger"],
                    foreground=COLORS["white"],
                    padding=(10, 7),
                    font=FONTS["body"])
    style.map("Danger.TButton",
              background=[("active", "#C53030")])

    # Botón warning
    style.configure("Warning.TButton",
                    background=COLORS["warning"],
                    foreground=COLORS["bg"],
                    padding=(10, 7),
                    font=FONTS["body"])

    # Combobox
    style.configure("TCombobox",
                    fieldbackground=COLORS["surface2"],
                    background=COLORS["surface2"],
                    foreground=COLORS["text"],
                    arrowcolor=COLORS["text"],
                    bordercolor=COLORS["border"],
                    font=FONTS["body"])
    style.map("TCombobox",
              fieldbackground=[("readonly", COLORS["surface2"])],
              selectbackground=[("readonly", COLORS["primary"])],
              selectforeground=[("readonly", COLORS["white"])])

    # Notebook
    style.configure("TNotebook",
                    background=COLORS["bg"],
                    borderwidth=0)
    style.configure("TNotebook.Tab",
                    background=COLORS["surface"],
                    foreground=COLORS["text_muted"],
                    padding=(16, 10),
                    font=FONTS["body"])
    style.map("TNotebook.Tab",
              background=[("selected", COLORS["primary"]),
                          ("active", COLORS["surface2"])],
              foreground=[("selected", COLORS["white"]),
                          ("active", COLORS["text"])])

    # Treeview
    style.configure("Treeview",
                    background=COLORS["surface"],
                    foreground=COLORS["text"],
                    fieldbackground=COLORS["surface"],
                    borderwidth=0,
                    rowheight=28,
                    font=FONTS["body"])
    style.configure("Treeview.Heading",
                    background=COLORS["surface2"],
                    foreground=COLORS["text"],
                    borderwidth=0,
                    font=FONTS["body_bold"])
    style.map("Treeview",
              background=[("selected", COLORS["primary"])],
              foreground=[("selected", COLORS["white"])])

    # Scrollbar
    style.configure("TScrollbar",
                    background=COLORS["surface2"],
                    troughcolor=COLORS["bg"],
                    borderwidth=0,
                    arrowsize=14)

    # Separator
    style.configure("TSeparator", background=COLORS["border"])

    # LabelFrame
    style.configure("TLabelframe",
                    background=COLORS["surface"],
                    bordercolor=COLORS["border"],
                    foreground=COLORS["text"])
    style.configure("TLabelframe.Label",
                    background=COLORS["surface"],
                    foreground=COLORS["primary"],
                    font=FONTS["body_bold"])

    # Spinbox
    style.configure("TSpinbox",
                    fieldbackground=COLORS["surface2"],
                    foreground=COLORS["text"],
                    insertcolor=COLORS["text"],
                    bordercolor=COLORS["border"],
                    arrowcolor=COLORS["text"],
                    font=FONTS["body"])

    # Scale
    style.configure("TScale",
                    background=COLORS["bg"],
                    troughcolor=COLORS["surface2"],
                    sliderlength=20)


class PlaceholderEntry(ttk.Entry):
    """Entry con texto placeholder en gris."""
    def __init__(self, master, placeholder="", **kwargs):
        super().__init__(master, **kwargs)
        self.placeholder = placeholder
        self._placeholder_active = False
        self.bind("<FocusIn>",  self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self._show_placeholder()

    def _show_placeholder(self):
        if not self.get():
            self.insert(0, self.placeholder)
            self.configure(foreground=COLORS["text_muted"])
            self._placeholder_active = True

    def _on_focus_in(self, _):
        if self._placeholder_active:
            self.delete(0, tk.END)
            self.configure(foreground=COLORS["text"])
            self._placeholder_active = False

    def _on_focus_out(self, _):
        if not self.get():
            self._show_placeholder()

    def get_value(self) -> str:
        """Retorna el valor real (vacío si es placeholder)."""
        if self._placeholder_active:
            return ""
        return self.get()

    def set_value(self, val: str):
        self.delete(0, tk.END)
        self._placeholder_active = False
        self.configure(foreground=COLORS["text"])
        if val:
            self.insert(0, val)
        else:
            self._show_placeholder()


class ScrollableFrame(ttk.Frame):
    """Frame con scrollbar vertical."""
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        canvas = tk.Canvas(self, bg=COLORS["surface"],
                           highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical",
                                  command=canvas.yview)
        self.inner = ttk.Frame(canvas, style="Surface.TFrame")

        self.inner.bind("<Configure>",
                        lambda e: canvas.configure(
                            scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Scroll con rueda del mouse
        canvas.bind_all("<MouseWheel>",
                        lambda e: canvas.yview_scroll(
                            -1 * (e.delta // 120), "units"))


class Badge(tk.Label):
    """Pequeña etiqueta de estado con color."""
    def __init__(self, master, text="", color="primary", **kwargs):
        bg = COLORS.get(color, COLORS["primary"])
        fg = COLORS["bg"] if color in ("success", "warning") else COLORS["white"]
        super().__init__(master, text=text,
                         bg=bg, fg=fg,
                         font=FONTS["small"],
                         padx=6, pady=2,
                         relief="flat", **kwargs)


class Divider(ttk.Separator):
    def __init__(self, master, **kwargs):
        super().__init__(master, orient="horizontal", **kwargs)
        self.pack(fill="x", pady=4)


def confirm_dialog(parent, title: str, message: str) -> bool:
    """Diálogo de confirmación simple."""
    from tkinter import messagebox
    return messagebox.askyesno(title, message, parent=parent)


def error_dialog(parent, message: str):
    from tkinter import messagebox
    messagebox.showerror("Error", message, parent=parent)


def success_dialog(parent, message: str):
    from tkinter import messagebox
    messagebox.showinfo("Éxito", message, parent=parent)


def make_label(master, text, style="TLabel", **kwargs):
    return ttk.Label(master, text=text, style=style, **kwargs)


def make_button(master, text, cmd, style="TButton", **kwargs):
    return ttk.Button(master, text=text, command=cmd,
                      style=style, **kwargs)
