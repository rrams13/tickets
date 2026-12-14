"""
impresion.py — Generación e impresión de tickets en impresora térmica.
Usa ESC/POS (protocolo estándar para impresoras térmicas) enviado
directamente al puerto o impresora de Windows via subprocess / win32print.
En modo desarrollo genera un archivo .txt de previsualización.
"""
import os
import datetime
import struct
import io
import pathlib
import subprocess
import sys
import base64

from database import get_config

# ── Comandos ESC/POS ──────────────────────────────────────────────────────────

ESC = b'\x1b'
GS  = b'\x1d'

CMD_INIT          = ESC + b'@'
CMD_ALIGN_LEFT    = ESC + b'a\x00'
CMD_ALIGN_CENTER  = ESC + b'a\x01'
CMD_ALIGN_RIGHT   = ESC + b'a\x02'
CMD_BOLD_ON       = ESC + b'E\x01'
CMD_BOLD_OFF      = ESC + b'E\x00'
CMD_DOUBLE_HEIGHT = ESC + b'!\x10'
CMD_NORMAL_SIZE   = ESC + b'!\x00'
CMD_FEED_LINE     = b'\n'
CMD_CUT           = GS  + b'V\x41\x03'   # corte parcial

def _linea(texto: str, encoding='cp850') -> bytes:
    """Convierte texto a bytes con salto de línea."""
    return texto.encode(encoding, errors='replace') + b'\n'


def _separador(char='-', ancho=48) -> bytes:
    return _linea(char * ancho)


def _cols(izq: str, der: str, ancho: int = 48) -> bytes:
    """Texto en dos columnas."""
    espacio = ancho - len(izq) - len(der)
    if espacio < 1:
        espacio = 1
    return _linea(izq + ' ' * espacio + der)


def _cols4(c1, c2, c3, c4, widths=(6, 18, 7, 7)) -> bytes:
    """Cuatro columnas: cantidad, producto, precio, importe."""
    def fit(s, w):
        s = str(s)
        return s[:w].ljust(w) if len(s) <= w else s[:w-1] + '…'
    row = fit(c1, widths[0]) + fit(c2, widths[1]) + fit(c3, widths[2]) + fit(c4, widths[3])
    return _linea(row)


# ── Imagen BMP en ESC/POS ─────────────────────────────────────────────────────

def _png_to_escpos_raster(png_bytes: bytes, max_w_px: int = 384) -> bytes:
    """
    Convierte PNG RGBA (procesado, fondo transparente, contenido negro)
    a comandos ESC/POS GS v 0 (raster bit image).
    max_w_px: ancho máximo en pixels (384 = 80mm a 203dpi, 320 = 58mm).
    """
    from imagen_utils import _lee_png_bruto

    try:
        pixels, w, h = _lee_png_bruto(png_bytes)
    except Exception:
        return b''  # Si la imagen no es válida, omitir

    # Redimensionar si necesario
    if w > max_w_px:
        scale = max_w_px / w
        nw = max_w_px
        nh = max(1, int(h * scale))
        resized = []
        for ny in range(nh):
            sy = int(ny / scale)
            new_row = []
            for nx in range(nw):
                sx = int(nx / scale)
                new_row.append(pixels[min(sy, h-1)][min(sx, w-1)])
            resized.append(new_row)
        pixels, w, h = resized, nw, nh

    # Ancho en bytes (ceil al byte)
    byte_w = (w + 7) // 8
    # Ajustar w a múltiplo de 8
    padded_w = byte_w * 8

    raster_data = bytearray()
    for row in pixels:
        for byte_idx in range(byte_w):
            byte_val = 0
            for bit in range(8):
                px = byte_idx * 8 + bit
                if px < len(row):
                    r, g, b, a = row[px]
                    # Pixel oscuro y opaco → bit encendido (negro)
                    dark = (a > 127) and ((r + g + b) // 3 < 128)
                else:
                    dark = False
                if dark:
                    byte_val |= (0x80 >> bit)
            raster_data.append(byte_val)

    # GS v 0 header
    # m=0 normal; xL xH = bytes por fila; yL yH = número de filas
    xL = byte_w & 0xFF
    xH = (byte_w >> 8) & 0xFF
    yL = h & 0xFF
    yH = (h >> 8) & 0xFF
    cmd = GS + b'v0' + bytes([0, xL, xH, yL, yH]) + bytes(raster_data)
    return cmd


# ── Construcción del ticket ───────────────────────────────────────────────────

def construir_ticket(folio_num: int, proveedor_nombre: str,
                     logo_png: bytes | None, partidas: list[dict],
                     total: float) -> bytes:
    """
    Genera los bytes ESC/POS del ticket completo.
    partidas: lista de dicts {producto, unidad, cantidad, precio, importe}
    """
    cfg = {
        "negocio_nombre":    get_config("negocio_nombre", "Mi Negocio"),
        "negocio_domicilio": get_config("negocio_domicilio", ""),
        "negocio_telefono":  get_config("negocio_telefono", ""),
        "ticket_ancho":      get_config("ticket_ancho", "80"),
        "firma_texto":       get_config("firma_texto", "Recibí conforme"),
    }

    ancho = int(cfg["ticket_ancho"])
    max_px = 384 if ancho == 80 else 320
    col_ancho = 48 if ancho == 80 else 32

    buf = bytearray()

    # Inicializar
    buf += CMD_INIT
    buf += CMD_ALIGN_CENTER

    # ── Logo del proveedor ──
    if logo_png:
        logo_cmd = _png_to_escpos_raster(logo_png, max_px)
        if logo_cmd:
            buf += CMD_ALIGN_CENTER
            buf += logo_cmd
            buf += CMD_FEED_LINE

    # ── Encabezado ──
    buf += CMD_BOLD_ON + CMD_DOUBLE_HEIGHT
    buf += _linea(cfg["negocio_nombre"][:30])
    buf += CMD_NORMAL_SIZE + CMD_BOLD_OFF

    if cfg["negocio_domicilio"]:
        buf += _linea(cfg["negocio_domicilio"][:col_ancho])
    if cfg["negocio_telefono"]:
        buf += _linea(f"Tel: {cfg['negocio_telefono']}")

    buf += CMD_ALIGN_LEFT
    buf += _separador('=', col_ancho)

    # Proveedor
    if proveedor_nombre:
        buf += _linea(f"Proveedor: {proveedor_nombre}"[:col_ancho])

    # Folio y fecha
    now = datetime.datetime.now()
    buf += _cols(f"Folio: {folio_num:05d}",
                 now.strftime("%d/%m/%Y"), col_ancho)
    buf += _cols("Nota de remision",
                 now.strftime("%H:%M"), col_ancho)

    buf += _separador('-', col_ancho)

    # ── Encabezado de columnas ──
    if col_ancho >= 48:
        buf += CMD_BOLD_ON
        buf += _cols4("CANT", "PRODUCTO", "P.UNIT", "IMPORTE",
                      widths=(6, 18, 8, 10))
        buf += CMD_BOLD_OFF
        buf += _separador('-', col_ancho)

        for p in partidas:
            cant_str = _fmt_cant(p["cantidad"], p["unidad"])
            precio_str = f"${p['precio']:,.2f}"
            importe_str = f"${p['importe']:,.2f}"
            buf += _cols4(cant_str, p["producto"], precio_str, importe_str,
                          widths=(6, 18, 8, 10))
    else:
        # Formato comprimido para 58mm
        for p in partidas:
            cant_str = _fmt_cant(p["cantidad"], p["unidad"])
            buf += _linea(f"{cant_str} {p['producto']}"[:col_ancho])
            buf += _linea(f"  ${p['precio']:,.2f} = ${p['importe']:,.2f}"[:col_ancho])

    buf += _separador('=', col_ancho)

    # ── Total ──
    buf += CMD_BOLD_ON + CMD_DOUBLE_HEIGHT + CMD_ALIGN_RIGHT
    buf += _linea(f"TOTAL: ${total:,.2f}")
    buf += CMD_NORMAL_SIZE + CMD_BOLD_OFF

    # ── Firma ──
    buf += CMD_ALIGN_CENTER
    buf += CMD_FEED_LINE
    buf += _separador('_', col_ancho)
    buf += _linea(cfg["firma_texto"])
    buf += CMD_FEED_LINE * 4

    # Corte
    buf += CMD_ALIGN_LEFT
    buf += CMD_CUT

    return bytes(buf)


def _fmt_cant(cantidad: float, unidad: str) -> str:
    if cantidad == int(cantidad):
        return f"{int(cantidad)} {unidad}"
    return f"{cantidad:.3f} {unidad}".rstrip('0').rstrip('.')


# ── Impresión ─────────────────────────────────────────────────────────────────

def listar_impresoras_windows() -> list[str]:
    """Lista impresoras disponibles en Windows vía WMIC."""
    if sys.platform != 'win32':
        return []
    try:
        result = subprocess.run(
            ['wmic', 'printer', 'get', 'name'],
            capture_output=True, text=True, timeout=5
        )
        lines = [l.strip() for l in result.stdout.splitlines()
                 if l.strip() and l.strip() != 'Name']
        return lines
    except Exception:
        return []


def imprimir_ticket(ticket_bytes: bytes, impresora: str = None) -> tuple[bool, str]:
    """
    Envía el ticket a la impresora.
    Retorna (éxito, mensaje).
    """
    if sys.platform == 'win32':
        return _imprimir_windows(ticket_bytes, impresora)
    else:
        # Fallback: guardar en archivo temporal para previsualización / debug
        return _guardar_preview(ticket_bytes)


def _imprimir_windows(ticket_bytes: bytes, impresora: str) -> tuple[bool, str]:
    """Imprime en Windows vía win32print (pywin32) o copia cruda al puerto."""
    try:
        import win32print
        import win32api

        if not impresora:
            impresora = win32print.GetDefaultPrinter()

        hprinter = win32print.OpenPrinter(impresora)
        try:
            win32print.StartDocPrinter(hprinter, 1, ("Remision", None, "RAW"))
            win32print.StartPagePrinter(hprinter)
            win32print.WritePrinter(hprinter, ticket_bytes)
            win32print.EndPagePrinter(hprinter)
            win32print.EndDocPrinter(hprinter)
        finally:
            win32print.ClosePrinter(hprinter)
        return True, f"Impreso en: {impresora}"
    except ImportError:
        # pywin32 no disponible: intentar via copy /b (funciona con impresoras de red o puerto)
        return _imprimir_copy_b(ticket_bytes, impresora)
    except Exception as e:
        return False, f"Error de impresión: {e}"


def _imprimir_copy_b(ticket_bytes: bytes, impresora: str) -> tuple[bool, str]:
    """
    Fallback: envía datos raw a la impresora via archivo temporal + copy /b.
    Funciona para impresoras compartidas en Windows sin pywin32.
    """
    import tempfile
    tmp = pathlib.Path(tempfile.mktemp(suffix=".bin"))
    try:
        tmp.write_bytes(ticket_bytes)
        # Nombre de impresora en formato UNC o nombre local
        dest = f'"{impresora}"' if impresora else 'PRN'
        cmd = f'copy /b "{tmp}" {dest}'
        result = subprocess.run(cmd, shell=True, capture_output=True,
                                text=True, timeout=10)
        if result.returncode == 0:
            return True, f"Enviado a {impresora}"
        return False, f"copy /b falló: {result.stderr}"
    except Exception as e:
        return False, str(e)
    finally:
        try:
            tmp.unlink()
        except Exception:
            pass


def _guardar_preview(ticket_bytes: bytes) -> tuple[bool, str]:
    """Guarda un .bin de previsualización (modo desarrollo / no-Windows)."""
    from database import BASE_DIR
    out = BASE_DIR / "ultimo_ticket.bin"
    out.write_bytes(ticket_bytes)
    return True, f"Ticket guardado en: {out}"
