#!/usr/bin/env python3
"""Genera el QR (SVG vectorial + PNG grande) con zona tranquila de 4 módulos.
  pip install segno
  python3 tools/make_qr.py https://tu-sitio.example/ [salida]
Reglas: negro sobre blanco (nunca invertido), corrección 'Q', URL lo más corta posible.
"""
import sys
try:
    import segno
except ImportError:
    sys.exit("Falta segno:  pip install segno")

if len(sys.argv) < 2:
    sys.exit("Uso: python3 tools/make_qr.py https://tu-url/ [nombre_salida]")
url = sys.argv[1]
if not url.startswith("https://"):
    sys.exit("Usa una URL https:// completa (si no, la cámara puede mostrar avisos).")
name = sys.argv[2] if len(sys.argv) > 2 else "qr-versiculo"

qr = segno.make(url, error="q", micro=False)
qr.save(f"{name}.svg", scale=10, border=4, dark="#000000", light="#ffffff", xmldecl=False)
qr.save(f"{name}.png", scale=24, border=4, dark="#000000", light="#ffffff")
mods = qr.symbol_size(border=0)[0]
print(f"OK -> {name}.svg y {name}.png · {mods}x{mods} módulos (+4 de margen por lado)")
print(f"Tamaño mínimo sugerido impreso (sin margen): {max(2.5, round(mods * 0.1, 1))} cm  (≥ 0.4 mm por módulo)")
