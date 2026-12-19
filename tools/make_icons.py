#!/usr/bin/env python3
"""Regenera los iconos PNG de la PWA (requiere pillow)."""
from PIL import Image, ImageDraw
import pathlib
out = pathlib.Path(__file__).resolve().parent.parent / "icons"
BG, FG = (14, 15, 17), (217, 214, 204)

def draw(size, scale=1.0):
    S = 1024
    im = Image.new("RGB", (S, S), BG)
    d = ImageDraw.Draw(im)
    cx = cy = S // 2
    h, w, t = int(S * 0.50 * scale), int(S * 0.34 * scale), int(S * 0.075 * scale)
    d.rounded_rectangle([cx - t // 2, cy - h // 2, cx + t // 2, cy + h // 2], 8, fill=FG)
    d.rounded_rectangle([cx - w // 2, cy - h // 2 + int(h * 0.30), cx + w // 2, cy - h // 2 + int(h * 0.30) + t], 8, fill=FG)
    return im.resize((size, size), Image.LANCZOS)

draw(192).save(out / "icon-192.png")
draw(512).save(out / "icon-512.png")
draw(512, 0.8).save(out / "icon-maskable-512.png")
print("iconos listos")
