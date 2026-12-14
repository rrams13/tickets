"""
imagen_utils.py — Procesamiento de imágenes para logos.
Usa SOLO stdlib: tkinter, base64, zlib, struct, io, os.
Implementa lectura/escritura PNG y conversión a B/N sin Pillow.
"""
import base64
import io
import os
import struct
import zlib
import pathlib
import tkinter as tk
from tkinter import messagebox

# ── PNG puro en stdlib ─────────────────────────────────────────────────────────

def _lee_png_bruto(data: bytes):
    """
    Decodifica un PNG en bytes crudos RGBA o RGB sin librerías externas.
    Retorna (pixels_list_of_rows, width, height, has_alpha).
    Cada fila es una lista de tuplas (R,G,B,A).
    Solo soporta PNG 8-bit truecolor (tipo 2 y 6), que es lo habitual.
    """
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError("No es un PNG válido")

    pos = 8
    chunks = {}
    idat_data = b''

    while pos < len(data):
        length = struct.unpack('>I', data[pos:pos+4])[0]
        chunk_type = data[pos+4:pos+8].decode('ascii', errors='replace')
        chunk_data = data[pos+8:pos+8+length]
        pos += 12 + length

        if chunk_type == 'IHDR':
            chunks['IHDR'] = chunk_data
        elif chunk_type == 'IDAT':
            idat_data += chunk_data
        elif chunk_type == 'IEND':
            break

    hdr = chunks['IHDR']
    width  = struct.unpack('>I', hdr[0:4])[0]
    height = struct.unpack('>I', hdr[4:8])[0]
    bit_depth   = hdr[8]
    color_type  = hdr[9]
    # interlace = hdr[12]

    if bit_depth != 8:
        raise ValueError(f"Solo soportado PNG 8-bit (encontrado {bit_depth}-bit)")
    if color_type not in (2, 6):
        raise ValueError(f"Solo PNG RGB (tipo 2) o RGBA (tipo 6). Tipo encontrado: {color_type}")

    has_alpha = (color_type == 6)
    channels = 4 if has_alpha else 3
    bpp = channels  # bytes per pixel (8-bit)

    raw = zlib.decompress(idat_data)

    def paeth(a, b, c):
        p = a + b - c
        pa, pb, pc = abs(p-a), abs(p-b), abs(p-c)
        if pa <= pb and pa <= pc:
            return a
        elif pb <= pc:
            return b
        return c

    pixels = []
    stride = 1 + width * bpp  # filter byte + row bytes
    prev_row = [0] * (width * bpp)

    for y in range(height):
        offset = y * stride
        flt = raw[offset]
        row_raw = list(raw[offset+1: offset+1+width*bpp])

        if flt == 0:   # None
            row = row_raw
        elif flt == 1: # Sub
            row = []
            for i, b in enumerate(row_raw):
                a = row[i - bpp] if i >= bpp else 0
                row.append((b + a) & 0xFF)
        elif flt == 2: # Up
            row = [(b + prev_row[i]) & 0xFF for i, b in enumerate(row_raw)]
        elif flt == 3: # Average
            row = []
            for i, b in enumerate(row_raw):
                a = row[i - bpp] if i >= bpp else 0
                up = prev_row[i]
                row.append((b + (a + up) // 2) & 0xFF)
        elif flt == 4: # Paeth
            row = []
            for i, b in enumerate(row_raw):
                a = row[i - bpp] if i >= bpp else 0
                up = prev_row[i]
                c  = prev_row[i - bpp] if i >= bpp else 0
                row.append((b + paeth(a, up, c)) & 0xFF)
        else:
            row = row_raw

        pixel_row = []
        for x in range(width):
            o = x * bpp
            if has_alpha:
                pixel_row.append((row[o], row[o+1], row[o+2], row[o+3]))
            else:
                pixel_row.append((row[o], row[o+1], row[o+2], 255))
        pixels.append(pixel_row)
        prev_row = row

    return pixels, width, height


def _escribe_png(pixels, width, height) -> bytes:
    """
    Genera bytes PNG 8-bit RGBA desde pixels (lista de filas de tuplas RGBA).
    """
    def chunk(ctype: bytes, data: bytes) -> bytes:
        c = ctype + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xFFFFFFFF)

    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
    raw_rows = []
    for row in pixels:
        row_bytes = bytearray()
        row_bytes.append(0)  # filter None
        for (r, g, b, a) in row:
            row_bytes += bytes([r, g, b, a])
        raw_rows.append(bytes(row_bytes))

    idat_raw = zlib.compress(b''.join(raw_rows), 6)
    out  = sig
    out += chunk(b'IHDR', ihdr)
    out += chunk(b'IDAT', idat_raw)
    out += chunk(b'IEND', b'')
    return out


# ── Procesamiento de logo ──────────────────────────────────────────────────────

def _luminancia(r, g, b) -> int:
    """Luminancia perceptual (0-255)."""
    return int(0.299*r + 0.587*g + 0.114*b)


def procesar_logo(png_bytes: bytes, umbral_bg: int = 230,
                  max_px: int = 400) -> bytes:
    """
    Recibe bytes PNG (RGB o RGBA), retorna bytes PNG con:
    - Fondo blanco/claro → transparente
    - Todo lo demás → negro puro
    - Redimensionado a max_px en el lado mayor
    """
    pixels, w, h = _lee_png_bruto(png_bytes)

    # ── 1. Detectar y eliminar fondo blanco/claro ──
    out = []
    for row in pixels:
        new_row = []
        for (r, g, b, a) in row:
            if a < 50:                        # ya transparente
                new_row.append((255, 255, 255, 0))
            elif _luminancia(r, g, b) >= umbral_bg:  # fondo claro → transparente
                new_row.append((255, 255, 255, 0))
            else:                             # contenido → negro opaco
                new_row.append((0, 0, 0, 255))
        out.append(new_row)

    # ── 2. Redimensionar (vecino más cercano) ─────
    if w > max_px or h > max_px:
        scale = max_px / max(w, h)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        resized = []
        for ny in range(nh):
            sy = int(ny / scale)
            new_row = []
            for nx in range(nw):
                sx = int(nx / scale)
                new_row.append(out[min(sy, h-1)][min(sx, w-1)])
            resized.append(new_row)
        out, w, h = resized, nw, nh

    return _escribe_png(out, w, h)


# ── Clipboard → PNG bytes ──────────────────────────────────────────────────────

def clipboard_to_png_bytes(root: tk.Tk) -> bytes | None:
    """
    Intenta leer una imagen del portapapeles de Windows.
    Retorna bytes PNG o None si no hay imagen.
    Estrategia: usar tkinter PhotoImage desde clipboard_get con 'image'.
    """
    try:
        # Método 1: tkinter soporta imágenes en portapapeles en Windows
        img = tk.PhotoImage(master=root)
        root.clipboard_get()  # solo para verificar
        # En Windows con Pillow disponible se usaría ImageGrab.grabclipboard()
        # Sin Pillow, leemos via widget
        try:
            img.tk.call(img, 'put', root.clipboard_get(type='image/png'))
        except Exception:
            pass
        w = img.width()
        h = img.height()
        if w == 0 or h == 0:
            return None
        return _photoimagen_to_png(img, w, h)
    except Exception:
        return None


def _photoimagen_to_png(img: tk.PhotoImage, w: int, h: int) -> bytes:
    """Convierte PhotoImage de tkinter a bytes PNG RGBA."""
    pixels = []
    for y in range(h):
        row = []
        for x in range(w):
            r, g, b = img.get(x, y)
            row.append((r, g, b, 255))
        pixels.append(row)
    return _escribe_png(pixels, w, h)


def png_bytes_to_photoimage(png_bytes: bytes, root: tk.Tk,
                             max_w: int = 300, max_h: int = 120) -> tk.PhotoImage:
    """
    Convierte bytes PNG a PhotoImage de tkinter con fondo transparente
    renderizado en blanco (para previsualización).
    """
    pixels, w, h = _lee_png_bruto(png_bytes)

    # Escalar para previsualización
    if w > max_w or h > max_h:
        scale = min(max_w / w, max_h / h)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        resized = []
        for ny in range(nh):
            sy = int(ny / scale)
            new_row = []
            for nx in range(nw):
                sx = int(nx / scale)
                new_row.append(pixels[min(sy, h-1)][min(sx, w-1)])
            resized.append(new_row)
        pixels, w, h = resized, nw, nh

    img = tk.PhotoImage(width=w, height=h, master=root)

    # Construir string PPM para cargar en PhotoImage (más rápido que pixel a pixel)
    ppm_rows = []
    for row in pixels:
        for (r, g, b, a) in row:
            # Compositar sobre blanco
            if a < 255:
                bg = 255
                r = int(r * a / 255 + bg * (255 - a) / 255)
                g = int(g * a / 255 + bg * (255 - a) / 255)
                b = int(b * a / 255 + bg * (255 - a) / 255)
            ppm_rows.append(bytes([r, g, b]))

    ppm_data = (f"P6\n{w} {h}\n255\n").encode() + b''.join(ppm_rows)
    img.put(base64.b64encode(ppm_data).decode(), format='PPM')
    return img


def guardar_logo(png_bytes: bytes, nombre: str) -> str:
    """Guarda bytes PNG en la carpeta de logos. Retorna la ruta."""
    from database import LOGOS_DIR
    # Nombre de archivo seguro
    safe = "".join(c for c in nombre if c.isalnum() or c in ' _-').strip()
    safe = safe.replace(' ', '_') or "logo"
    path = LOGOS_DIR / f"{safe}.png"
    # Evitar sobreescribir
    counter = 1
    while path.exists():
        path = LOGOS_DIR / f"{safe}_{counter}.png"
        counter += 1
    path.write_bytes(png_bytes)
    return str(path)


def cargar_logo(path: str) -> bytes | None:
    """Lee el PNG de disco. Retorna bytes o None."""
    p = pathlib.Path(path)
    if p.exists():
        return p.read_bytes()
    return None
