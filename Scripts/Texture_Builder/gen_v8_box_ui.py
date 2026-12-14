# -*- coding: utf-8 -*-
"""
gen_v8_box_ui.py
Genera texturas RGBA AAA para el recuadro de la Caja Militar de Armas (Mystery Box HUD Card):
  - T_UI_LockerCard_Spin.png  (1024x320): Chasis tactico biselado dorado-ambar con franjas hazard y foco de arma
  - T_UI_LockerCard_Offer.png (1024x320): Chasis tactico biselado esmeralda-oro con visor holografico y panel de stats
  - T_UI_WeaponSpotlight.png  (384x224): Pedestal holografico radial con reticulas de esquina para resaltar el arma
"""
import os
import numpy as np
from PIL import Image

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT_DIR, exist_ok=True)


def _save_rgba(arr, fname):
    p = os.path.join(OUT_DIR, fname)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(p)
    print(f"[UI-V8] {fname} ({arr.shape[1]}x{arr.shape[0]})")


def _make_locker_card(fname, accent_rgb, accent2_rgb, bg_tint):
    W, H = 1024, 320
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / W
    v = yy / H

    # Forma octogonal biselada (esquinas cortadas a 45 deg tipo armamento militar)
    cut = 28.0
    m = (
        (xx + yy >= cut)
        & ((W - 1 - xx) + yy >= cut)
        & (xx + (H - 1 - yy) >= cut)
        & ((W - 1 - xx) + (H - 1 - yy) >= cut)
    )
    img = np.zeros((H, W, 4), dtype=np.float32)

    # Fondo obsidiana con gradiente vertical + brillo sutil en lado izquierdo (vitrina del arma)
    grad_v = 1.0 - 0.35 * v
    spot_left = np.exp(-(((u - 0.19) / 0.18) ** 2 + ((v - 0.50) / 0.42) ** 2))
    r = bg_tint[0] * grad_v + accent_rgb[0] * 0.18 * spot_left
    g = bg_tint[1] * grad_v + accent_rgb[1] * 0.18 * spot_left
    b = bg_tint[2] * grad_v + accent_rgb[2] * 0.18 * spot_left

    # Rejilla tactica fina + scanlines suaves
    grid = ((xx.astype(np.int32) % 32 == 0) | (yy.astype(np.int32) % 32 == 0)).astype(np.float32)
    scan = (yy.astype(np.int32) % 4 == 0).astype(np.float32)
    r += grid * 7.0 - scan * 3.0
    g += grid * 9.0 - scan * 3.0
    b += grid * 12.0 - scan * 3.0

    # Franja de cabecera superior (y = 8..46)
    hdr = (yy >= 6) & (yy <= 46)
    r = np.where(hdr, r * 0.55 + accent_rgb[0] * 0.18, r)
    g = np.where(hdr, g * 0.55 + accent_rgb[1] * 0.18, g)
    b = np.where(hdr, b * 0.55 + accent_rgb[2] * 0.18, b)

    # Linea luminosa bajo cabecera
    hline = (yy >= 46) & (yy <= 49) & (xx >= 20) & (xx <= W - 20)
    r = np.where(hline, accent_rgb[0], r)
    g = np.where(hline, accent_rgb[1], g)
    b = np.where(hline, accent_rgb[2], b)

    # Patron diagonal hazard sutil en las puntas de la cabecera
    stripe = (((xx + yy).astype(np.int32) // 12) % 2 == 0)
    haz_l = hdr & (xx >= 24) & (xx <= 98) & stripe
    haz_r = hdr & (xx >= W - 98) & (xx <= W - 24) & stripe
    haz = haz_l | haz_r
    r = np.where(haz, accent2_rgb[0] * 0.72, r)
    g = np.where(haz, accent2_rgb[1] * 0.72, g)
    b = np.where(haz, accent2_rgb[2] * 0.72, b)

    # Panel vitrina izquierdo para el arma (x = 24..348, y = 62..246)
    vp_in = (xx >= 24) & (xx <= 348) & (yy >= 62) & (yy <= 246)
    vp_bd = (
        vp_in
        & ((xx <= 27) | (xx >= 345) | (yy <= 65) | (yy >= 243))
    )
    r = np.where(vp_in, r * 0.68 + accent_rgb[0] * 0.08, r)
    g = np.where(vp_in, g * 0.68 + accent_rgb[1] * 0.08, g)
    b = np.where(vp_in, b * 0.68 + accent_rgb[2] * 0.08, b)
    r = np.where(vp_bd, accent_rgb[0] * 0.85, r)
    g = np.where(vp_bd, accent_rgb[1] * 0.85, g)
    b = np.where(vp_bd, accent_rgb[2] * 0.85, b)

    # Divisor vertical elegante entre vitrina y estadisticas
    vdiv = (xx >= 364) & (xx <= 367) & (yy >= 64) & (yy <= 244)
    r = np.where(vdiv, accent_rgb[0] * 0.55, r)
    g = np.where(vdiv, accent_rgb[1] * 0.55, g)
    b = np.where(vdiv, accent_rgb[2] * 0.55, b)

    # Franja inferior de acciones (y = 266..312)
    ftr = (yy >= 266) & (yy <= 314)
    r = np.where(ftr, r * 0.52 + 6.0, r)
    g = np.where(ftr, g * 0.52 + 8.0, g)
    b = np.where(ftr, b * 0.52 + 12.0, b)
    fline = (yy >= 264) & (yy <= 266) & (xx >= 20) & (xx <= W - 20)
    r = np.where(fline, accent_rgb[0] * 0.72, r)
    g = np.where(fline, accent_rgb[1] * 0.72, g)
    b = np.where(fline, accent_rgb[2] * 0.72, b)

    # Borde exterior luminoso + escuadras reforzadas en las 4 esquinas
    d_edge = np.minimum.reduce([
        xx, W - 1 - xx, yy, H - 1 - yy,
        (xx + yy - cut) * 0.7071,
        ((W - 1 - xx) + yy - cut) * 0.7071,
        (xx + (H - 1 - yy) - cut) * 0.7071,
        ((W - 1 - xx) + (H - 1 - yy) - cut) * 0.7071,
    ])
    outer_b = m & (d_edge <= 4.0)
    inner_b = m & (d_edge > 4.0) & (d_edge <= 7.0)
    r = np.where(outer_b, accent_rgb[0], np.where(inner_b, accent2_rgb[0] * 0.55, r))
    g = np.where(outer_b, accent_rgb[1], np.where(inner_b, accent2_rgb[1] * 0.55, g))
    b = np.where(outer_b, accent_rgb[2], np.where(inner_b, accent2_rgb[2] * 0.55, b))

    # Escuadras tacticas laterales (barras verticales de acento)
    side_tab = m & ((xx <= 10) | (xx >= W - 11)) & (yy >= 78) & (yy <= 238)
    r = np.where(side_tab, accent2_rgb[0], r)
    g = np.where(side_tab, accent2_rgb[1], g)
    b = np.where(side_tab, accent2_rgb[2], b)

    img[..., 0] = r
    img[..., 1] = g
    img[..., 2] = b
    img[..., 3] = np.where(m, 240.0, 0.0)
    _save_rgba(img, fname)


def _make_weapon_spotlight():
    W, H = 384, 224
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx / W - 0.5) * 2.0
    v = (yy / H - 0.5) * 2.0
    rad = np.sqrt(u * u * 0.85 + v * v * 1.15)

    glow = np.exp(-(rad ** 2) * 2.6)
    ring = np.exp(-((rad - 0.72) / 0.045) ** 2) * 0.55
    img = np.zeros((H, W, 4), dtype=np.float32)
    img[..., 0] = 220.0 * glow + 255.0 * ring
    img[..., 1] = 235.0 * glow + 255.0 * ring
    img[..., 2] = 255.0 * glow + 255.0 * ring
    alpha = np.clip((glow * 0.62 + ring * 0.55) * 255.0, 0.0, 235.0)

    # Reticulas finas en las 4 esquinas del foco
    c_len = 26
    c_th = 3
    corners = (
        ((xx < c_len) & (yy < c_th)) | ((xx < c_th) & (yy < c_len))
        | ((xx >= W - c_len) & (yy < c_th)) | ((xx >= W - c_th) & (yy < c_len))
        | ((xx < c_len) & (yy >= H - c_th)) | ((xx < c_th) & (yy >= H - c_len))
        | ((xx >= W - c_len) & (yy >= H - c_th)) | ((xx >= W - c_th) & (yy >= H - c_len))
    )
    img[..., 0] = np.where(corners, 255.0, img[..., 0])
    img[..., 1] = np.where(corners, 255.0, img[..., 1])
    img[..., 2] = np.where(corners, 255.0, img[..., 2])
    img[..., 3] = np.where(corners, 215.0, alpha)
    _save_rgba(img, "T_UI_WeaponSpotlight.png")


if __name__ == "__main__":
    _make_locker_card(
        "T_UI_LockerCard_Spin.png",
        accent_rgb=(248.0, 178.0, 42.0),
        accent2_rgb=(255.0, 118.0, 32.0),
        bg_tint=(14.0, 13.0, 18.0),
    )
    _make_locker_card(
        "T_UI_LockerCard_Offer.png",
        accent_rgb=(54.0, 224.0, 138.0),
        accent2_rgb=(248.0, 198.0, 56.0),
        bg_tint=(10.0, 18.0, 18.0),
    )
    _make_weapon_spotlight()
    print("[UI-V8] OK")
