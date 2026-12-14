# -*- coding: utf-8 -*-
"""
gen_v7_rooms_and_ui.py
Genera:
  1. Texturas PBR tileables 512x512 (_D y _N) para Salas tematicas unicas:
     - Sala 1 Casa Abandonada: T_House_WoodFloor_D/N, T_House_WallPlaster_D/N, T_House_WoodRoof_D/N
     - Sala 3 BioLab Octogonal: T_Lab_CleanFloor_D/N, T_Lab_PanelWall_D/N
  2. Texturas UI RGBA estilizadas (botones tacticos biselados unicos, rail translucido para el
     diorama 3D en vivo del Jefe Final y Centro de Mando de Pausa de 3 columnas).
"""
import os
import json
import math
import numpy as np
from PIL import Image, ImageDraw

from gen_textures import periodic_fbm, height_to_normal, save_rgb, OUT_DIR


def _save_rgba(arr, filename):
    os.makedirs(OUT_DIR, exist_ok=True)
    clipped = np.clip(arr, 0, 255).astype(np.uint8)
    Image.fromarray(clipped, "RGBA").save(os.path.join(OUT_DIR, filename))
    print(f"[V7 TEX] Saved {filename} ({clipped.shape[1]}x{clipped.shape[0]})")


# =============================================================================
# A) TEXTURAS PBR PARA SALA 1 (CASA ABANDONADA) Y SALA 3 (BIOLAB OCTOGONAL)
# =============================================================================
def gen_house_textures(size=512):
    rng = np.random.default_rng(701)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)

    # 1. T_House_WoodFloor (Tablas de madera vieja con juntas, vetas y polvo)
    plank_h = 64.0
    plank_idx = np.floor(yy / plank_h).astype(np.int32)
    plank_y = (yy % plank_h) / plank_h
    stagger = ((plank_idx % 2) * (size * 0.5)).astype(np.float32)
    plank_x = ((xx + stagger) % 256.0) / 256.0
    seam_y = np.clip(1.0 - np.minimum(plank_y, 1.0 - plank_y) / 0.055, 0.0, 1.0)
    seam_x = np.clip(1.0 - np.minimum(plank_x, 1.0 - plank_x) / 0.018, 0.0, 1.0)
    seam = np.maximum(seam_y, seam_x)
    plank_var = ((plank_idx * 37 + np.floor((xx + stagger) / 256.0).astype(np.int32) * 19) % 7) / 7.0
    grain = np.sin((yy * 0.28 + periodic_fbm(size, 6, 3, rng) * 7.5)) * 0.5 + 0.5
    dust = periodic_fbm(size, 5, 4, rng)
    damp = np.clip((0.42 - dust) * 2.2, 0.0, 1.0)

    v = 0.24 + plank_var * 0.12 + grain * 0.12 - damp * 0.09 - seam * 0.16
    r = v * 1.24 + dust * 0.04
    g = v * 0.88 + dust * 0.03
    b = v * 0.60 + dust * 0.02
    save_rgb(np.stack([r, g, b], axis=-1) * 255.0, "T_House_WoodFloor_D.png")
    h_wf = 0.60 + grain * 0.18 + plank_var * 0.08 - seam * 0.52
    save_rgb(height_to_normal(h_wf, strength=4.8), "T_House_WoodFloor_N.png")

    # 2. T_House_WallPlaster (Papel tapiz viejo desgastado + yeso agrietado + humedad)
    stripe = (np.sin((xx / size) * math.pi * 24.0) * 0.5 + 0.5) * 0.07
    peel = periodic_fbm(size, 5, 4, rng)
    plaster_mask = np.clip((0.43 - peel) * 3.8, 0.0, 1.0)
    cracks = np.clip(1.0 - np.abs(periodic_fbm(size, 9, 3, rng) - 0.5) / 0.016, 0.0, 1.0)
    grime = periodic_fbm(size, 10, 4, rng)

    wp_r = 0.44 + stripe + (grime - 0.5) * 0.10
    wp_g = 0.42 + stripe * 0.95 + (grime - 0.5) * 0.09
    wp_b = 0.34 + stripe * 0.70 + (grime - 0.5) * 0.07
    pl_r = 0.30 + grime * 0.12
    pl_g = 0.28 + grime * 0.11
    pl_b = 0.25 + grime * 0.10

    rw = wp_r * (1.0 - plaster_mask) + pl_r * plaster_mask - cracks * 0.16
    gw = wp_g * (1.0 - plaster_mask) + pl_g * plaster_mask - cracks * 0.15
    bw = wp_b * (1.0 - plaster_mask) + pl_b * plaster_mask - cracks * 0.13
    save_rgb(np.stack([rw, gw, bw], axis=-1) * 255.0, "T_House_WallPlaster_D.png")
    h_wp = 0.65 - plaster_mask * 0.26 - cracks * 0.35 + grime * 0.14
    save_rgb(height_to_normal(h_wp, strength=4.5), "T_House_WallPlaster_N.png")

    # 3. T_House_WoodRoof (Vigas y tablones oscuros de desvan / techo a dos aguas)
    beam_y = (yy % 128.0) / 128.0
    rafter = np.clip(1.0 - np.abs(beam_y - 0.5) / 0.14, 0.0, 1.0)
    slat_seam = np.clip(1.0 - np.minimum((yy % 32.0) / 32.0, 1.0 - (yy % 32.0) / 32.0) / 0.09, 0.0, 1.0)
    wgr = periodic_fbm(size, 8, 4, rng)
    vr = 0.18 + wgr * 0.10 - slat_seam * 0.08 + rafter * 0.06
    save_rgb(np.stack([vr * 1.18, vr * 0.84, vr * 0.58], axis=-1) * 255.0, "T_House_WoodRoof_D.png")
    h_wr = 0.45 + rafter * 0.42 - slat_seam * 0.28 + wgr * 0.12
    save_rgb(height_to_normal(h_wr, strength=5.0), "T_House_WoodRoof_N.png")


def gen_lab_textures(size=512):
    rng = np.random.default_rng(703)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)

    # 1. T_Lab_CleanFloor (Baldosas limpias blancas/cian con canales bio-esmeralda)
    tile = 128.0
    tx = (xx % tile) / tile - 0.5
    ty = (yy % tile) / tile - 0.5
    seam = np.clip((np.maximum(np.abs(tx), np.abs(ty)) - 0.465) / 0.03, 0.0, 1.0)
    ch = np.exp(-((np.abs((xx % 256.0) - 128.0)) / 4.2) ** 2)
    scuff = periodic_fbm(size, 12, 4, rng)
    base = 0.54 + (scuff - 0.5) * 0.12 - seam * 0.24
    r = base * 0.84 + ch * 0.05
    g = base * 1.04 + ch * 0.34
    b = base * 1.02 + ch * 0.28
    save_rgb(np.stack([r, g, b], axis=-1) * 255.0, "T_Lab_CleanFloor_D.png")
    h_lf = 0.65 - seam * 0.40 - ch * 0.18 + scuff * 0.08
    save_rgb(height_to_normal(h_lf, strength=4.0), "T_Lab_CleanFloor_N.png")

    # 2. T_Lab_PanelWall (Paneles modulares de sala limpia con junta metalica y franja bio-teal)
    px = (xx % 128.0) / 128.0
    py = (yy % 256.0) / 256.0
    p_seam = np.maximum(
        np.clip(1.0 - np.minimum(px, 1.0 - px) / 0.035, 0.0, 1.0),
        np.clip(1.0 - np.minimum(py, 1.0 - py) / 0.025, 0.0, 1.0),
    )
    teal_band = ((yy > 224.0) & (yy < 252.0)).astype(np.float32)
    noise = periodic_fbm(size, 9, 3, rng)
    base_w = 0.52 + (noise - 0.5) * 0.08 - p_seam * 0.22
    rw = base_w * 0.86 * (1.0 - teal_band * 0.72) + teal_band * 0.12
    gw = base_w * 0.96 * (1.0 - teal_band * 0.20) + teal_band * 0.62
    bw = base_w * 0.98 * (1.0 - teal_band * 0.24) + teal_band * 0.56
    save_rgb(np.stack([rw, gw, bw], axis=-1) * 255.0, "T_Lab_PanelWall_D.png")
    h_lw = 0.60 - p_seam * 0.42 + teal_band * 0.08 + noise * 0.06
    save_rgb(height_to_normal(h_lw, strength=4.2), "T_Lab_PanelWall_N.png")

    manifest = {
        "T_House_WoodFloor_D.png":   "tiling_albedo",
        "T_House_WoodFloor_N.png":   "tiling_normal",
        "T_House_WallPlaster_D.png": "tiling_albedo",
        "T_House_WallPlaster_N.png": "tiling_normal",
        "T_House_WoodRoof_D.png":    "tiling_albedo",
        "T_House_WoodRoof_N.png":    "tiling_normal",
        "T_Lab_CleanFloor_D.png":    "tiling_albedo",
        "T_Lab_CleanFloor_N.png":    "tiling_normal",
        "T_Lab_PanelWall_D.png":     "tiling_albedo",
        "T_Lab_PanelWall_N.png":     "tiling_normal",
    }
    with open(os.path.join(OUT_DIR, "textures_v7_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print("[V7 TEX] Saved textures_v7_manifest.json")


# =============================================================================
# B) INTERFAZ TACTICA UNICA (BOTONES BISELADOS + RAIL 3D DIORAMA + PAUSA 3 COL)
# =============================================================================
def _gen_chamfered_button(filename, fill_top, fill_bot, border_col, accent_col, tab_col):
    w, h = 512, 112
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    cut = 22
    outer = [(cut, 4), (w - 6, 4), (w - 6, h - cut), (w - cut, h - 4), (6, h - 4), (6, cut)]
    draw.polygon(outer, fill=(fill_top[0], fill_top[1], fill_top[2], 242), outline=(border_col[0], border_col[1], border_col[2], 255), width=3)

    # Marco interno fino
    inner = [(cut + 4, 10), (w - 12, 10), (w - 12, h - cut - 4), (w - cut - 4, h - 10), (12, h - 10), (12, cut + 4)]
    draw.polygon(inner, outline=(accent_col[0], accent_col[1], accent_col[2], 125), width=1)

    # Pestana energetica izquierda + muescas hazard en la derecha
    draw.polygon([(12, cut + 2), (24, cut - 6), (24, h - 12), (12, h - 12)], fill=(tab_col[0], tab_col[1], tab_col[2], 255))
    for i in range(3):
        hx = w - 42 - i * 16
        draw.polygon([(hx, h - 14), (hx + 8, h - 14), (hx + 14, h - 26), (hx + 6, h - 26)], fill=(accent_col[0], accent_col[1], accent_col[2], 175))
    # Linea superior luminosa
    draw.rectangle([cut + 10, 6, w - 24, 9], fill=(tab_col[0], tab_col[1], tab_col[2], 200))

    arr = np.array(img, dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t_y = yy / float(h)
    mask = (arr[:, :, 3] > 200.0) & (xx > 26.0)
    # Degradado vertical metalico sutil + micro scanlines
    grad_r = fill_top[0] * (1.0 - t_y) + fill_bot[0] * t_y
    grad_g = fill_top[1] * (1.0 - t_y) + fill_bot[1] * t_y
    grad_b = fill_top[2] * (1.0 - t_y) + fill_bot[2] * t_y
    scan = 0.94 + 0.06 * np.sin(yy * 1.2)
    # Preservar bordes/acentos brillantes, aplicar degradado al cuerpo interior
    body = mask & (yy > 12.0) & (yy < h - 12.0) & (xx < w - 14.0)
    # Mezclar suavemente para no borrar las muescas
    keep_hi = (arr[:, :, 0] + arr[:, :, 1] + arr[:, :, 2]) > (sum(fill_top) + 95.0)
    body_clean = body & (~keep_hi)
    arr[body_clean, 0] = grad_r[body_clean] * scan[body_clean]
    arr[body_clean, 1] = grad_g[body_clean] * scan[body_clean]
    arr[body_clean, 2] = grad_b[body_clean] * scan[body_clean]
    _save_rgba(arr, filename)


def gen_menu_ui_v7():
    # 4 estilos distintos de botones biselados (Hero Verde, Tactico Acero, Ambar Reinicio, Carmesi Salida)
    _gen_chamfered_button("T_UI_BtnTactical_Hero.png",    (26, 86, 48),  (12, 42, 24),  (90, 235, 145), (140, 255, 180), (65, 255, 145))
    _gen_chamfered_button("T_UI_BtnTactical_Steel.png",   (28, 46, 68),  (14, 24, 38),  (95, 175, 235), (150, 210, 255), (75, 195, 255))
    _gen_chamfered_button("T_UI_BtnTactical_Amber.png",   (92, 54, 18),  (48, 26, 10),  (245, 180, 58), (255, 210, 105), (255, 195, 55))
    _gen_chamfered_button("T_UI_BtnTactical_Crimson.png", (86, 22, 26),  (42, 10, 12),  (235, 78, 72),  (255, 130, 118), (255, 72, 62))

    # T_UI_MenuVignette (1024x576): Oscurecimiento suave a la izquierda + bordes superior/inferior; derecha 100% limpia para ver al Jefe 3D en vivo!
    w, h = 1024, 576
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = xx / float(w)
    ny = yy / float(h)
    left_fade = np.clip((0.50 - nx) / 0.50, 0.0, 1.0) ** 1.45
    edge_y = np.clip((np.abs(ny - 0.5) - 0.34) / 0.16, 0.0, 1.0) ** 1.5
    alpha = np.clip(left_fade * 0.78 + edge_y * 0.42, 0.0, 0.88) * 255.0
    r = np.full((h, w), 7.0, dtype=np.float32)
    g = np.full((h, w), 8.0, dtype=np.float32)
    b = np.full((h, w), 13.0, dtype=np.float32)
    _save_rgba(np.stack([r, g, b, alpha], axis=-1), "T_UI_MenuVignette.png")

    # T_UI_MenuGlassRail (540x820): Panel izquierdo tipo cristal ahumado con columna carmesi-dorada y esquinas cortadas
    rw, rh = 540, 820
    img = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    poly = [(26, 6), (rw - 8, 6), (rw - 8, rh - 28), (rw - 28, rh - 6), (8, rh - 6), (8, 28)]
    d.polygon(poly, fill=(9, 12, 18, 212), outline=(120, 148, 178, 215), width=2)
    d.rectangle([10, 32, 17, rh - 24], fill=(235, 62, 46, 245))
    d.rectangle([28, 12, rw - 24, 16], fill=(245, 188, 55, 225))
    # Separador cabecera + pie
    d.line([(26, 172), (rw - 24, 172)], fill=(235, 68, 48, 210), width=2)
    d.line([(26, 510), (rw - 24, 510)], fill=(75, 110, 145, 165), width=2)
    # Corchetes tacticos en esquinas
    for cx, cy, dx, dy in ((8, 8, 30, 30), (rw - 9, 8, -30, 30), (8, rh - 9, 30, -30), (rw - 9, rh - 9, -30, -30)):
        d.line([(cx, cy), (cx + dx, cy)], fill=(245, 185, 55, 235), width=3)
        d.line([(cx, cy), (cx, cy + dy)], fill=(245, 185, 55, 235), width=3)
    arr = np.array(img, dtype=np.float32)
    yy2, xx2 = np.mgrid[0:rh, 0:rw].astype(np.float32)
    grid = (((xx2 % 36.0) < 1.0) | ((yy2 % 36.0) < 1.0)).astype(np.float32) * 7.0
    ins = (arr[:, :, 3] > 180.0) & (xx2 > 22.0) & (xx2 < rw - 16.0)
    arr[ins, 0] += grid[ins] * 0.5
    arr[ins, 1] += grid[ins] * 0.7
    arr[ins, 2] += grid[ins] * 1.0
    _save_rgba(arr, "T_UI_MenuGlassRail.png")

    # T_UI_PauseCommand (1120x660): Centro de Mando de 3 columnas translucido con cabecera tactica y barras luminosas
    pw, ph = 1120, 660
    pimg = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pimg)
    ppoly = [(28, 4), (pw - 28, 4), (pw - 4, 28), (pw - 4, ph - 28), (pw - 28, ph - 4), (28, ph - 4), (4, ph - 28), (4, 28)]
    pd.polygon(ppoly, fill=(8, 12, 18, 224), outline=(92, 152, 205, 235), width=3)
    # Cabecera
    pd.rectangle([18, 12, pw - 18, 92], fill=(15, 21, 32, 240))
    pd.rectangle([18, 12, 27, 92], fill=(245, 188, 52, 255))
    pd.rectangle([18, 92, pw - 18, 95], fill=(64, 198, 255, 230))
    # 2 divisores verticales para 3 columnas (355px | 385px | 340px)
    pd.rectangle([372, 114, 375, ph - 58], fill=(68, 112, 152, 185))
    pd.rectangle([758, 114, 761, ph - 58], fill=(68, 112, 152, 185))
    # Franja pie de controles
    pd.rectangle([18, ph - 48, pw - 18, ph - 14], fill=(12, 17, 26, 232))
    # Corchetes dorados
    for cx, cy, dx, dy in ((8, 8, 32, 32), (pw - 9, 8, -32, 32), (8, ph - 9, 32, -32), (pw - 9, ph - 9, -32, -32)):
        pd.line([(cx, cy), (cx + dx, cy)], fill=(250, 192, 55, 245), width=4)
        pd.line([(cx, cy), (cx, cy + dy)], fill=(250, 192, 55, 245), width=4)
    parr = np.array(pimg, dtype=np.float32)
    pyy, pxx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    pgrid = (((pxx % 42.0) < 1.1) | ((pyy % 42.0) < 1.1)).astype(np.float32) * 7.5
    pins = (parr[:, :, 3] > 200.0) & (pyy > 98.0) & (pyy < ph - 52.0)
    parr[pins, 0] += pgrid[pins] * 0.45
    parr[pins, 1] += pgrid[pins] * 0.72
    parr[pins, 2] += pgrid[pins] * 1.05
    _save_rgba(parr, "T_UI_PauseCommand.png")

    # T_UI_WeaponSlotCard (360x168): Tarjeta oscura biselada para armas equipadas
    cw, ch = 360, 168
    cimg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cimg)
    cpoly = [(16, 4), (cw - 4, 4), (cw - 4, ch - 18), (cw - 18, ch - 4), (4, ch - 4), (4, 16)]
    cd.polygon(cpoly, fill=(11, 17, 26, 232), outline=(82, 132, 175, 225), width=2)
    cd.rectangle([16, 4, 96, 8], fill=(75, 215, 255, 235))
    cd.rectangle([cw - 90, ch - 8, cw - 18, ch - 4], fill=(245, 190, 58, 225))
    _save_rgba(np.array(cimg, dtype=np.float32), "T_UI_WeaponSlotCard.png")


if __name__ == "__main__":
    gen_house_textures()
    gen_lab_textures()
    gen_menu_ui_v7()
    print("[V7 ROOMS & UI TEXTURES COMPLETE]")
