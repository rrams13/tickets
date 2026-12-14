"""
database.py — Capa de acceso a datos con SQLite.
Toda la lógica de base de datos está aquí.
"""
import sqlite3
import os
import pathlib

# Ruta de la base de datos junto al ejecutable / script
BASE_DIR = pathlib.Path(os.getenv("APPDATA", pathlib.Path.home())) / "RemisionApp"
BASE_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = BASE_DIR / "remision.db"

LOGOS_DIR = BASE_DIR / "logos"
LOGOS_DIR.mkdir(parents=True, exist_ok=True)


def get_connection():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Crea todas las tablas si no existen."""
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS configuracion (
            clave   TEXT PRIMARY KEY,
            valor   TEXT
        );

        CREATE TABLE IF NOT EXISTS proveedores (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre      TEXT NOT NULL,
            logo_path   TEXT,
            creado_en   TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS productos (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre          TEXT NOT NULL,
            unidad          TEXT NOT NULL DEFAULT 'kg',
            precio_reventa  REAL NOT NULL DEFAULT 0.0,
            activo          INTEGER NOT NULL DEFAULT 1,
            creado_en       TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS folios (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            folio           INTEGER NOT NULL,
            proveedor_id    INTEGER REFERENCES proveedores(id),
            proveedor_nombre TEXT,
            logo_snapshot   TEXT,
            total           REAL NOT NULL DEFAULT 0.0,
            creado_en       TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS folio_partidas (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            folio_id    INTEGER NOT NULL REFERENCES folios(id) ON DELETE CASCADE,
            producto    TEXT NOT NULL,
            unidad      TEXT NOT NULL,
            cantidad    REAL NOT NULL,
            precio      REAL NOT NULL,
            importe     REAL NOT NULL
        );
    """)

    # Valores por defecto de configuración
    defaults = {
        "negocio_nombre": "Mi Negocio",
        "negocio_domicilio": "",
        "negocio_telefono": "",
        "ticket_ancho": "80",          # mm: 58 o 80
        "siguiente_folio": "1",
        "firma_texto": "Recibí conforme",
    }
    for clave, valor in defaults.items():
        cur.execute(
            "INSERT OR IGNORE INTO configuracion (clave, valor) VALUES (?,?)",
            (clave, valor)
        )

    conn.commit()
    conn.close()


# ── Configuración ──────────────────────────────────────────────────────────────

def get_config(clave: str, default="") -> str:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT valor FROM configuracion WHERE clave=?", (clave,)
        ).fetchone()
    return row["valor"] if row else default


def set_config(clave: str, valor: str):
    with get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO configuracion (clave,valor) VALUES (?,?)",
            (clave, valor)
        )


def get_all_config() -> dict:
    with get_connection() as conn:
        rows = conn.execute("SELECT clave, valor FROM configuracion").fetchall()
    return {r["clave"]: r["valor"] for r in rows}


# ── Proveedores ────────────────────────────────────────────────────────────────

def get_proveedores():
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM proveedores ORDER BY nombre"
        ).fetchall()


def get_proveedor(pid: int):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM proveedores WHERE id=?", (pid,)
        ).fetchone()


def create_proveedor(nombre: str, logo_path: str = None) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO proveedores (nombre, logo_path) VALUES (?,?)",
            (nombre, logo_path)
        )
        return cur.lastrowid


def update_proveedor(pid: int, nombre: str, logo_path: str = None):
    with get_connection() as conn:
        conn.execute(
            "UPDATE proveedores SET nombre=?, logo_path=? WHERE id=?",
            (nombre, logo_path, pid)
        )


def delete_proveedor(pid: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM proveedores WHERE id=?", (pid,))


# ── Productos ──────────────────────────────────────────────────────────────────

def get_productos(busqueda: str = "", solo_activos: bool = True):
    with get_connection() as conn:
        q = "SELECT * FROM productos WHERE 1=1"
        params = []
        if solo_activos:
            q += " AND activo=1"
        if busqueda:
            q += " AND nombre LIKE ?"
            params.append(f"%{busqueda}%")
        q += " ORDER BY nombre"
        return conn.execute(q, params).fetchall()


def get_producto(pid: int):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM productos WHERE id=?", (pid,)
        ).fetchone()


def create_producto(nombre: str, unidad: str, precio: float) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO productos (nombre, unidad, precio_reventa) VALUES (?,?,?)",
            (nombre, unidad, precio)
        )
        return cur.lastrowid


def update_producto(pid: int, nombre: str, unidad: str, precio: float):
    with get_connection() as conn:
        conn.execute(
            "UPDATE productos SET nombre=?, unidad=?, precio_reventa=? WHERE id=?",
            (nombre, unidad, precio, pid)
        )


def toggle_producto(pid: int):
    with get_connection() as conn:
        conn.execute(
            "UPDATE productos SET activo = CASE WHEN activo=1 THEN 0 ELSE 1 END WHERE id=?",
            (pid,)
        )


def delete_producto(pid: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM productos WHERE id=?", (pid,))


# ── Folios / Tickets ───────────────────────────────────────────────────────────

def next_folio_number() -> int:
    n = int(get_config("siguiente_folio", "1"))
    return n


def save_folio(proveedor_id, proveedor_nombre, logo_snapshot, partidas, total) -> int:
    folio_num = next_folio_number()
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO folios
               (folio, proveedor_id, proveedor_nombre, logo_snapshot, total)
               VALUES (?,?,?,?,?)""",
            (folio_num, proveedor_id, proveedor_nombre, logo_snapshot, total)
        )
        folio_id = cur.lastrowid
        for p in partidas:
            conn.execute(
                """INSERT INTO folio_partidas
                   (folio_id, producto, unidad, cantidad, precio, importe)
                   VALUES (?,?,?,?,?,?)""",
                (folio_id, p["producto"], p["unidad"],
                 p["cantidad"], p["precio"], p["importe"])
            )
    # Incrementar folio
    set_config("siguiente_folio", str(folio_num + 1))
    return folio_num


def get_folios(limit=100):
    with get_connection() as conn:
        return conn.execute(
            """SELECT id, folio, proveedor_nombre, total, creado_en
               FROM folios ORDER BY id DESC LIMIT ?""",
            (limit,)
        ).fetchall()


def get_folio_detalle(folio_id: int):
    with get_connection() as conn:
        cab = conn.execute(
            "SELECT * FROM folios WHERE id=?", (folio_id,)
        ).fetchone()
        partidas = conn.execute(
            "SELECT * FROM folio_partidas WHERE folio_id=?", (folio_id,)
        ).fetchall()
    return cab, partidas
