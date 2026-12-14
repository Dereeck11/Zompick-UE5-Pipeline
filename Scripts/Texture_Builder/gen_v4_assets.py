# -*- coding: utf-8 -*-
"""
gen_v4_assets.py
Genera texturas UI RGBA v4 (HUD exotico Vida/Escudo, Pause Dossier, Notificaciones Toast,
Banner Alerta Roja Jefe Final) y texturas PBR tileables unicas del Sector 5 Reactor Nucleo
(T_Reactor_Floor_D/N, T_Reactor_Wall_D/N).
"""
import os
import json
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from gen_textures import periodic_fbm, height_to_normal, save_rgb, OUT_DIR


def _save_rgba(arr, filename):
    os.makedirs(OUT_DIR, exist_ok=True)
    clipped = np.clip(arr, 0, 255).astype(np.uint8)
    Image.fromarray(clipped, "RGBA").save(os.path.join(OUT_DIR, filename))
    print(f"[V4 TEX] Saved {filename} ({clipped.shape[1]}x{clipped.shape[0]})")


def gen_hp_frame():
    """T_UI_HPFrame (640x168): Chasis cibernetico bio-tactico con esquinas cortadas, rejilla hex sutil y brillos cian/esmeralda."""
    w, h = 640, 168
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    poly = [(18, 4), (w - 6, 4), (w - 6, h - 22), (w - 24, h - 4), (4, h - 4), (4, 18)]
    draw.polygon(poly, fill=(8, 12, 18, 224), outline=(45, 195, 225, 225), width=2)

    # Marco interior biselado + franja izquierda de pulso vital
    draw.polygon([(22, 9), (w - 11, 9), (w - 11, h - 24), (w - 26, h - 9), (9, h - 9), (9, 22)],
                 outline=(35, 95, 120, 155), width=1)
    draw.rectangle([10, 22, 16, h // 2 - 2], fill=(45, 245, 130, 245))
    draw.rectangle([10, h // 2 + 4, 16, h - 14], fill=(40, 185, 255, 245))

    # Linea divisoria media entre Bio-Vida y Matriz Escudo
    draw.line([(24, 92), (w - 22, 92)], fill=(40, 140, 185, 175), width=2)

    # Acentos en esquinas superior derecha / inferior izquierda
    draw.rectangle([w - 92, 4, w - 12, 8], fill=(55, 235, 170, 235))
    draw.rectangle([18, h - 7, 130, h - 4], fill=(45, 175, 255, 230))

    arr = np.array(img, dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # Patrón micro-hex / rejilla tenue en la zona interior
    hex_pat = ((np.sin(xx * 0.24) * np.sin(yy * 0.24)) > 0.35).astype(np.float32) * 8.0
    scan = 0.94 + 0.06 * np.sin(yy * 1.05)
    inside = arr[:, :, 3] > 20.0
    arr[inside, 0] = (arr[inside, 0] + hex_pat[inside] * 0.4) * scan[inside]
    arr[inside, 1] = (arr[inside, 1] + hex_pat[inside] * 0.9) * scan[inside]
    arr[inside, 2] = (arr[inside, 2] + hex_pat[inside] * 1.1) * scan[inside]
    _save_rgba(arr, "T_UI_HPFrame.png")


def gen_bar_segmented():
    """T_UI_BarSegmented (512x64): Muescas diagonales futuristas semitransparentes para superponer en barras HP/Escudo."""
    w, h = 512, 64
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.full((h, w), 255.0, dtype=np.float32)
    g = np.full((h, w), 255.0, dtype=np.float32)
    b = np.full((h, w), 255.0, dtype=np.float32)
    a = np.zeros((h, w), dtype=np.float32)

    # Cortes diagonales cada 32px
    diag_phase = (x + y * 0.42) % 32.0
    gap = (diag_phase < 4.0)
    a[gap] = 210.0
    r[gap], g[gap], b[gap] = 6.0, 10.0, 14.0

    # Brillo especular horizontal superior
    rim = (y < 4.0) & (~gap)
    a[rim] = 115.0
    r[rim], g[rim], b[rim] = 235.0, 250.0, 255.0

    # Borde inferior sutil
    bot = (y >= h - 3.0)
    a[bot] = 195.0
    r[bot], g[bot], b[bot] = 10.0, 14.0, 20.0

    _save_rgba(np.stack([r, g, b, a], axis=-1), "T_UI_BarSegmented.png")


def gen_toast_frame():
    """T_UI_ToastFrame (768x96): Placa tactica oscura modulable para notificaciones y prompts [E]."""
    w, h = 768, 96
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    poly = [(18, 6), (w - 18, 6), (w - 6, h // 2), (w - 18, h - 6), (18, h - 6), (6, h // 2)]
    draw.polygon(poly, fill=(10, 14, 20, 232), outline=(140, 165, 195, 225), width=2)
    draw.polygon([(22, 11), (w - 22, 11), (w - 12, h // 2), (w - 22, h - 11), (22, h - 11), (12, h // 2)],
                 outline=(210, 230, 250, 90), width=1)
    # Chevrons laterales blancos (modulables en runtime)
    for sx in (18, w - 34):
        draw.rectangle([sx, h // 2 - 14, sx + 14, h // 2 + 14], fill=(245, 250, 255, 180))
    _save_rgba(np.array(img, dtype=np.float32), "T_UI_ToastFrame.png")


def gen_alert_red_banner():
    """T_UI_AlertRedBanner (1024x128): Banner de emergencia bio-nuclear roja para entrada de Jefe Final."""
    w, h = 1024, 128
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    poly = [(28, 6), (w - 28, 6), (w - 6, 36), (w - 6, h - 36), (w - 28, h - 6), (28, h - 6), (6, h - 36), (6, 36)]
    draw.polygon(poly, fill=(28, 6, 8, 240), outline=(255, 48, 42, 250), width=4)
    draw.rectangle([32, 12, w - 32, 16], fill=(255, 85, 50, 235))
    draw.rectangle([32, h - 16, w - 32, h - 12], fill=(255, 85, 50, 235))

    # Franjas diagonales hazard izquierda y derecha
    for x0 in range(18, 130, 24):
        draw.polygon([(x0, 22), (x0 + 12, 22), (x0 - 4, h - 22), (x0 - 16, h - 22)], fill=(235, 38, 30, 220))
        rx = w - x0
        draw.polygon([(rx - 12, 22), (rx, 22), (rx + 16, h - 22), (rx + 4, h - 22)], fill=(235, 38, 30, 220))

    arr = np.array(img, dtype=np.float32)
    yy = np.mgrid[0:h, 0:w][0].astype(np.float32)
    scan = 0.90 + 0.10 * np.sin(yy * 0.9)
    inside = arr[:, :, 3] > 20.0
    arr[inside, :3] *= scan[inside, None]
    _save_rgba(arr, "T_UI_AlertRedBanner.png")


def gen_pause_backdrop():
    """T_UI_PauseBackdrop (1024x640): Tarjeta de Centro de Mando tactico bi-columna para el Menu de Pausa."""
    w, h = 1024, 640
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    poly = [(22, 4), (w - 22, 4), (w - 4, 22), (w - 4, h - 22), (w - 22, h - 4), (22, h - 4), (4, h - 22), (4, 22)]
    draw.polygon(poly, fill=(10, 14, 21, 246), outline=(88, 120, 155, 235), width=3)

    # Franja superior carmesi-dorada de cabecera
    draw.rectangle([16, 12, w - 16, 86], fill=(18, 22, 32, 245))
    draw.rectangle([16, 12, 24, 86], fill=(240, 180, 48, 255))
    draw.rectangle([16, 86, w - 16, 89], fill=(220, 62, 42, 240))

    # Separador central vertical entre Telemetria (izq) y Acciones (der)
    draw.rectangle([504, 108, 507, h - 56], fill=(64, 92, 125, 190))

    # Soportes de esquina tacticos dorados
    for x0, y0, dx, dy in [
        (8, 8, 28, 28), (w - 9, 8, -28, 28), (8, h - 9, 28, -28), (w - 9, h - 9, -28, -28)
    ]:
        draw.line([(x0, y0), (x0 + dx, y0)], fill=(245, 185, 55, 240), width=4)
        draw.line([(x0, y0), (x0, y0 + dy)], fill=(245, 185, 55, 240), width=4)

    arr = np.array(img, dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    grid = (((xx % 40.0) < 1.2) | ((yy % 40.0) < 1.2)).astype(np.float32) * 8.0
    inside = (arr[:, :, 3] > 200.0) & (yy > 92.0) & (yy < h - 20.0)
    arr[inside, 0] += grid[inside] * 0.45
    arr[inside, 1] += grid[inside] * 0.65
    arr[inside, 2] += grid[inside] * 0.95
    _save_rgba(arr, "T_UI_PauseBackdrop.png")


def gen_hud_icons():
    """Iconos exoticos BioMonitor (corazon/pulso) y Escudo Hexagonal RGBA 128x128."""
    s = 128
    # BioMonitorIcon
    img1 = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(img1)
    d1.polygon([(64, 12), (110, 38), (110, 90), (64, 116), (18, 90), (18, 38)],
               fill=(16, 42, 34, 220), outline=(65, 245, 145, 255), width=4)
    # Pulso ECG
    d1.line([(24, 66), (42, 66), (52, 40), (64, 92), (76, 32), (86, 66), (104, 66)],
            fill=(155, 255, 195, 255), width=5)
    _save_rgba(np.array(img1, dtype=np.float32), "T_UI_BioMonitorIcon.png")

    # ShieldHexIcon
    img2 = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(img2)
    d2.polygon([(64, 10), (108, 28), (102, 78), (64, 118), (26, 78), (20, 28)],
               fill=(12, 36, 58, 225), outline=(70, 205, 255, 255), width=4)
    d2.polygon([(64, 24), (92, 38), (88, 74), (64, 100), (40, 74), (36, 38)],
               outline=(160, 235, 255, 220), width=3)
    d2.line([(64, 26), (64, 98)], fill=(120, 225, 255, 210), width=3)
    _save_rgba(np.array(img2, dtype=np.float32), "T_UI_ShieldHexIcon.png")


def gen_reactor_sector5_pbr(size=512):
    """Genera T_Reactor_Floor_D/N y T_Reactor_Wall_D/N para que la Sala 5 sea visualmente unica."""
    rng = np.random.default_rng(509)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)

    # --- 1. T_Reactor_Floor (Placas hexagonales/octogonales oscuras + canales de plasma carmesi) ---
    tile = 128.0
    tx = (xx % tile) / tile - 0.5
    ty = (yy % tile) / tile - 0.5
    bevel = np.maximum(np.abs(tx), np.abs(ty))
    seam = np.clip((bevel - 0.45) / 0.04, 0.0, 1.0)
    # Canal luminoso central en cruz cada 256px
    ch_x = np.exp(-((np.abs((xx % 256.0) - 128.0)) / 4.8) ** 2)
    ch_y = np.exp(-((np.abs((yy % 256.0) - 128.0)) / 4.8) ** 2)
    conduit = np.clip(ch_x + ch_y, 0.0, 1.0)

    grit = periodic_fbm(size, 10, 4, rng)
    base_f = 0.14 + grit * 0.12 - seam * 0.08
    rf = base_f * 1.05 + conduit * 0.72
    gf = base_f * 1.02 + conduit * 0.16
    bf = base_f * 1.15 + conduit * 0.10
    save_rgb(np.stack([rf, gf, bf], axis=-1) * 255.0, "T_Reactor_Floor_D.png")
    h_floor = 0.65 - seam * 0.45 - conduit * 0.25 + grit * 0.14
    save_rgb(height_to_normal(h_floor, strength=5.0), "T_Reactor_Floor_N.png")

    # --- 2. T_Reactor_Wall (Mamparos blindados acanalados oscuros con franjas hazard ambar/rojo) ---
    rib = np.sin((yy / size) * math.pi * 16.0) * 0.5 + 0.5
    vbeam = np.clip(1.0 - np.abs(((xx % 256.0) - 128.0)) / 14.0, 0.0, 1.0)
    stripe_band = ((yy > 195.0) & (yy < 228.0)).astype(np.float32)
    chev = ((np.floor((xx + yy) / 28.0) % 2.0) == 0).astype(np.float32) * stripe_band
    grit_w = periodic_fbm(size, 8, 4, rng)

    base_w = 0.16 + rib * 0.08 + grit_w * 0.10 + vbeam * 0.09
    rw = base_w * 0.96 + chev * 0.52 + stripe_band * 0.10
    gw = base_w * 1.00 + chev * 0.18
    bw = base_w * 1.12
    save_rgb(np.stack([rw, gw, bw], axis=-1) * 255.0, "T_Reactor_Wall_D.png")
    h_wall = 0.45 + rib * 0.35 + vbeam * 0.28 + grit_w * 0.10
    save_rgb(height_to_normal(h_wall, strength=5.2), "T_Reactor_Wall_N.png")

    manifest = {
        "T_Reactor_Floor_D.png": "tiling_albedo",
        "T_Reactor_Floor_N.png": "tiling_normal",
        "T_Reactor_Wall_D.png":  "tiling_albedo",
        "T_Reactor_Wall_N.png":  "tiling_normal",
    }
    with open(os.path.join(OUT_DIR, "textures_v4_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print("[V4 TEX] Saved textures_v4_manifest.json")


if __name__ == "__main__":
    gen_hp_frame()
    gen_bar_segmented()
    gen_toast_frame()
    gen_alert_red_banner()
    gen_pause_backdrop()
    gen_hud_icons()
    gen_reactor_sector5_pbr()
    print("[V4 TEXTURES COMPLETE]")
