# -*- coding: utf-8 -*-
"""
gen_ui_menus.py
Genera texturas PNG RGBA de alta calidad para la interfaz de Menus (Inicio, Pausa, Ajustes, Game Over, Victoria):
- T_UI_MenuBg.png (1280x720): Fondo oscuro atmosferico estilo bunker bio-militar con viñeta carmesi/ambar y textura metalica
- T_UI_PanelBg.png (512x512): Tarjeta tactica oscura con borde biselado sutil y acento superior
- T_UI_BtnBg.png (512x128): Placa de boton militar biselada lista para colorear en estado Normal/Hover/Pressed
- T_UI_BiohazardEmblem.png (256x256): Emblema tactico de contencion Zompick sobre fondo transparente
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def _save_rgba(arr, filename):
    os.makedirs(OUT_DIR, exist_ok=True)
    clipped = np.clip(arr, 0, 255).astype(np.uint8)
    Image.fromarray(clipped, "RGBA").save(os.path.join(OUT_DIR, filename))
    print(f"[UI TEX] Saved {filename} ({clipped.shape[1]}x{clipped.shape[0]})")


def gen_menu_bg():
    w, h = 1280, 720
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (x / w) * 2.0 - 1.0
    ny = (y / h) * 2.0 - 1.0

    # Viñeta radial + resplandor oscuro carmesi a la izquierda / centro-abajo
    rad = np.sqrt(nx * nx * 0.9 + ny * ny * 1.15)
    base_v = np.clip(1.0 - rad * 0.65, 0.0, 1.0)

    # Scanlines sutiles + ruido de grano metalico
    rng = np.random.default_rng(77)
    grain = rng.normal(0.0, 4.5, (h, w))
    scan = 0.92 + 0.08 * np.sin(y * math.pi * 0.5)

    # Diagonal tactical grid subtly etched
    diag = ((np.floor((x + y) / 48.0) + np.floor((x - y) / 48.0)) % 2.0 == 0).astype(np.float32) * 3.0

    ember = np.exp(-((nx - 0.35) ** 2 * 1.4 + (ny + 0.25) ** 2 * 2.0))
    crimson_rim = np.exp(-((nx + 0.72) ** 2 * 2.2 + (ny) ** 2 * 1.6))

    r = (12.0 + base_v * 14.0 + crimson_rim * 42.0 + ember * 26.0 + diag + grain) * scan
    g = (14.0 + base_v * 15.0 + crimson_rim * 10.0 + ember * 16.0 + diag + grain) * scan
    b = (18.0 + base_v * 19.0 + crimson_rim * 10.0 + ember * 12.0 + diag + grain) * scan
    a = np.full((h, w), 255.0, dtype=np.float32)
    _save_rgba(np.stack([r, g, b, a], axis=-1), "T_UI_MenuBg.png")


def gen_panel_bg():
    w, h = 512, 512
    img = Image.new("RGBA", (w, h), (10, 13, 18, 240))
    draw = ImageDraw.Draw(img)
    # Borde metalico sutil + linea de acento superior
    draw.rectangle([0, 0, w - 1, h - 1], outline=(78, 90, 108, 220), width=3)
    draw.rectangle([3, 3, w - 4, h - 4], outline=(24, 29, 38, 200), width=2)
    draw.rectangle([0, 0, w - 1, 6], fill=(210, 58, 42, 255))
    # Esquinas cortadas tacticas en blanco neutro (modulable)
    for cx, cy in ((8, 12), (w - 14, 12), (8, h - 14), (w - 14, h - 14)):
        draw.rectangle([cx, cy, cx + 5, cy + 5], fill=(135, 148, 165, 160))
    _save_rgba(np.array(img, dtype=np.float32), "T_UI_PanelBg.png")


def gen_btn_bg():
    # Boton en escala gris claro/blanca modulable via WidgetStyle Tint!
    w, h = 512, 128
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    # Gradiente vertical metalico sutil
    grad = 232.0 - (y / h) * 34.0
    r = grad.copy()
    g = grad.copy()
    b = grad + 6.0
    a = np.full((h, w), 245.0, dtype=np.float32)

    # Franja izquierda resaltada
    left_stripe = x < 14.0
    r[left_stripe] = 255.0
    g[left_stripe] = 255.0
    b[left_stripe] = 255.0

    # Borde superior e inferior nitido
    border = (y < 3.0) | (y >= h - 3.0) | (x >= w - 3.0)
    r[border] = 255.0
    g[border] = 255.0
    b[border] = 255.0
    _save_rgba(np.stack([r, g, b, a], axis=-1), "T_UI_BtnBg.png")


def gen_biohazard_emblem():
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    c = size // 2

    # Anillo exterior roto estilo militar
    draw.ellipse([16, 16, size - 16, size - 16], outline=(215, 55, 38, 235), width=8)
    draw.ellipse([30, 30, size - 30, size - 30], outline=(245, 175, 45, 195), width=3)

    # 3 arcos de peligro biologico (trefoil)
    for k in range(3):
        ang = math.radians(k * 120.0 - 90.0)
        ox = c + int(math.cos(ang) * 44)
        oy = c + int(math.sin(ang) * 44)
        draw.ellipse([ox - 36, oy - 36, ox + 36, oy + 36], outline=(245, 185, 50, 245), width=10)
        # Recorte interior para darle silueta biohazard limpia
        ix = c + int(math.cos(ang) * 58)
        iy = c + int(math.sin(ang) * 58)
        draw.ellipse([ix - 20, iy - 20, ix + 20, iy + 20], fill=(0, 0, 0, 0))

    # Centro con reticulo rojo
    draw.ellipse([c - 22, c - 22, c + 22, c + 22], fill=(22, 26, 32, 255), outline=(225, 62, 42, 255), width=5)
    draw.ellipse([c - 7, c - 7, c + 7, c + 7], fill=(235, 190, 55, 255))
    img = img.filter(ImageFilter.SMOOTH)
    _save_rgba(np.array(img, dtype=np.float32), "T_UI_BiohazardEmblem.png")


if __name__ == "__main__":
    gen_menu_bg()
    gen_panel_bg()
    gen_btn_bg()
    gen_biohazard_emblem()
    print("[UI TEXTURES COMPLETE]")
