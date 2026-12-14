# 🧾 RemisionApp — Notas de Remisión Membretadas

Aplicación de escritorio para Windows: generación e impresión rápida de
notas de remisión membretadas en impresora térmica (80 mm / 58 mm).

---

## ⚡ Inicio rápido

### Requisitos mínimos
- Python 3.11 o superior (incluye tkinter)
- Windows 10/11 con impresora térmica instalada

### Instalar y ejecutar (desarrollo)
```bat
# 1. Instalar dependencias opcionales (recomendado)
pip install Pillow pywin32

# 2. Ejecutar la app
python main.py
```

### Compilar instalable .exe
```bat
pip install pyinstaller
pyinstaller build_windows.spec
# El .exe queda en dist\RemisionApp.exe
```

---

## 📋 Funcionalidades

### 🧾 Nueva Nota (F1)
- **Logo del proveedor**: pega con `Ctrl+V` directamente desde el celular
  (copia la foto → Ctrl+V en la app). También puedes cargar desde archivo.
- El logo se procesa automáticamente: fondo eliminado, convertido a negro
  para impresión nítida en blanco y negro.
- **Búsqueda de productos** en tiempo real: escribe el nombre y aparecen
  los precios preconfigurados.
- **Captura de partidas**: cantidad, unidad (kg/lt/pz/etc.), precio unitario.
  El importe se calcula solo.
- **Previsualización** del ticket en pantalla antes de imprimir.
- **Impresión directa** sin cuadros de diálogo intermedios.

### 📦 Productos (F2)
- CRUD completo del catálogo de productos.
- Nombre, unidad de medida y precio de reventa preconfigurados.
- Búsqueda en tiempo real. Activar/desactivar productos.

### 🏷️ Proveedores (F3)
- Biblioteca de logos guardados para proveedores habituales.
- Un clic en "Usar en nota" carga el logo + nombre directo en la nueva nota.

### 📜 Historial (F4)
- Todos los folios emitidos con detalle de partidas.
- Función de reimpresión de cualquier ticket anterior.

### ⚙️ Configuración (F5)
- Nombre del negocio, domicilio, teléfono (aparecen en cada ticket).
- Formato de ticket: 80 mm o 58 mm.
- Texto de firma / conformidad.
- Control de folio consecutivo.
- Impresora predeterminada.
- Ticket de prueba.

---

## 🗄️ Datos

La base de datos y logos se guardan en:
```
%APPDATA%\RemisionApp\
  remision.db        — Base de datos SQLite
  logos\             — Logos de proveedores
  ultimo_ticket.bin  — Último ticket ESC/POS (debug)
```

No requiere internet. Todo es local.

---

## 🖨️ Impresoras térmicas compatibles

Cualquier impresora con soporte **ESC/POS** (prácticamente todas las
térmicas de ticket del mercado):
- Epson TM series
- Bixolon SRP series
- Star Micronics
- Genéricas USB/serial/red con driver Windows

### Sin pywin32 (fallback)
Si no está instalado `pywin32`, la app usa `copy /b` de Windows para enviar
los datos raw, lo que funciona con la mayoría de impresoras de red o compartidas.

---

## 📸 Flujo de uso típico

1. **Usuario en campo** toma foto al logo/comprobante del proveedor.
2. Envía la foto por WhatsApp/Telegram al equipo de escritorio.
3. **Lupe** abre la foto → `Ctrl+C` → va a la app → `Ctrl+V`.
4. App limpia el fondo automáticamente y muestra el logo.
5. Lupe escribe el nombre del proveedor (o lo busca en biblioteca).
6. Busca los productos, ingresa kilos/litros/piezas.
7. Presiona **🖨️ Imprimir ticket**.
8. El ticket sale impreso en segundos con membrete, folio, fecha/hora,
   desglose y espacio para firma.
