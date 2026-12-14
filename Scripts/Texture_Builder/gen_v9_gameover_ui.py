# -*- coding: utf-8 -*-
"""
gen_v9_gameover_ui.py
Genera texturas RGBA dedicadas de terror para la pantalla de Derrota (WBP_GameOver):
  - T_UI_GameOverCard.png     (920x640): Chasis carmesi-obsidiana SIN lineas de 3 columnas, con electrocardiograma flatline y sangre
  - T_UI_GameOverVignette.png (1280x720): Viñeta carmesi-negra traslucida que deja ver la sala oscura al caer
  - T_UI_DeathSkullIcon.png   (256x256): Emblema craneo / señal vital perdida de terror
"""
import os
import math
import numpy as np
from PIL import Image

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT_DIR, exist_ok=True)


def _save_rgba(arr, fname):
    p = os.path.join(OUT_DIR, fname)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(p)
    print(f"[UI-V9] {fname} ({arr.shape[1]}x{arr.shape[0]})")


def _make_gameover_card():
    W, H = 920, 640
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / W
    v = yy / H

    cut = 30.0
    m = (
        (xx + yy >= cut)
        & ((W - 1 - xx) + yy >= cut)
        & (xx + (H - 1 - yy) >= cut)
        & ((W - 1 - xx) + (H - 1 - yy) >= cut)
    )
    img = np.zeros((H, W, 4), dtype=np.float32)

    # Fondo obsidiana carmesi oscuro con halo sangriento arriba y sombras en esquinas
    top_glow = np.exp(-(((u - 0.5) / 0.42) ** 2 + ((v - 0.14) / 0.24) ** 2))
    vig_c = np.clip(((u - 0.5) * 1.8) ** 2 + ((v - 0.5) * 1.8) ** 2, 0.0, 1.0)
    r = 14.0 + 38.0 * top_glow - 5.0 * vig_c
    g = 8.0 + 4.0 * top_glow - 3.0 * vig_c
    b = 11.0 + 5.0 * top_glow - 4.0 * vig_c

    # Scanlines muy sutiles (estetica monitor medico caido)
    scan = (yy.astype(np.int32) % 4 == 0).astype(np.float32)
    r -= scan * 2.5
    g -= scan * 1.5
    b -= scan * 2.0

    # Franja superior de alerta roja (y = 0..24) con rayas diagonales hazard
    top_bar = m & (yy <= 22)
    stripe = (((xx + yy).astype(np.int32) // 14) % 2 == 0)
    r = np.where(top_bar, np.where(stripe, 175.0, 58.0), r)
    g = np.where(top_bar, np.where(stripe, 22.0, 10.0), g)
    b = np.where(top_bar, np.where(stripe, 22.0, 12.0), b)

    # Linea electrocardiograma FLATLINE bajo el subtitulo (y ~ 226)
    ecg_y = np.full(W, 226.0, dtype=np.float32)
    for x in range(W):
        xf = x / W
        if 0.16 <= xf <= 0.20:
            ecg_y[x] -= 10.0 * math.sin((xf - 0.16) / 0.04 * math.pi)
        elif 0.21 <= xf <= 0.235:
            ecg_y[x] += 9.0 * math.sin((xf - 0.21) / 0.025 * math.pi)
        elif 0.235 <= xf <= 0.265:
            ecg_y[x] -= 34.0 * math.sin((xf - 0.235) / 0.03 * math.pi)
        elif 0.265 <= xf <= 0.29:
            ecg_y[x] += 18.0 * math.sin((xf - 0.265) / 0.025 * math.pi)
        elif 0.30 <= xf <= 0.35:
            ecg_y[x] -= 8.0 * math.sin((xf - 0.30) / 0.05 * math.pi)
        # Resto del monitor: FLATLINE total (pulso muerto!)
    ecg_dist = np.abs(yy - ecg_y[None, :])
    ecg_mask = (xx >= 44) & (xx <= W - 44)
    ecg_core = ecg_mask & (ecg_dist <= 1.8)
    ecg_glow = ecg_mask & (ecg_dist <= 7.0)
    g_fall = np.exp(-((ecg_dist / 3.2) ** 2)) * np.where(ecg_mask, 1.0, 0.0)
    r = np.where(ecg_core, 255.0, r + 135.0 * g_fall)
    g = np.where(ecg_core, 58.0, g + 16.0 * g_fall)
    b = np.where(ecg_core, 48.0, b + 16.0 * g_fall)

    # Manchas sutiles de sangre oscura en esquinas inferiores
    rng = np.random.default_rng(909)
    for bx, by, br in [
        (78, 565, 68), (132, 598, 44), (842, 560, 74), (788, 595, 42),
        (76, 86, 48), (846, 92, 52),
    ]:
        d2 = ((xx - bx) ** 2 + (yy - by) ** 2) / (br * br)
        bl = np.clip(1.0 - d2, 0.0, 1.0) ** 1.6
        r += bl * 52.0
        g -= bl * 4.0
        b -= bl * 4.0

    # Borde exterior carmesi brillante + doble marco interior fino
    d_edge = np.minimum.reduce([
        xx, W - 1 - xx, yy, H - 1 - yy,
        (xx + yy - cut) * 0.7071,
        ((W - 1 - xx) + yy - cut) * 0.7071,
        (xx + (H - 1 - yy) - cut) * 0.7071,
        ((W - 1 - xx) + (H - 1 - yy) - cut) * 0.7071,
    ])
    outer_b = m & (d_edge <= 4.0)
    inner_b = m & (d_edge > 8.0) & (d_edge <= 10.0)
    r = np.where(outer_b, 224.0, np.where(inner_b, 125.0, r))
    g = np.where(outer_b, 36.0,  np.where(inner_b, 20.0, g))
    b = np.where(outer_b, 32.0,  np.where(inner_b, 24.0, b))

    # Escuadras rojas reforzadas en los costados
    side_tab = m & ((xx <= 10) | (xx >= W - 11)) & (yy >= 160) & (yy <= 480)
    r = np.where(side_tab, 235.0, r)
    g = np.where(side_tab, 38.0, g)
    b = np.where(side_tab, 32.0, b)

    img[..., 0] = r
    img[..., 1] = g
    img[..., 2] = b
    img[..., 3] = np.where(m, 238.0, 0.0)
    _save_rgba(img, "T_UI_GameOverCard.png")


def _make_gameover_vignette():
    W, H = 1280, 720
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx / W - 0.5) * 2.0
    v = (yy / H - 0.5) * 2.0
    rad = np.sqrt(u * u * 0.85 + v * v * 1.05)

    # Centro semitransparente oscuro (deja entrever el escenario donde caiste) + bordes rojo sangre opacos
    edge = np.clip((rad - 0.25) / 0.95, 0.0, 1.0) ** 1.35
    img = np.zeros((H, W, 4), dtype=np.float32)
    img[..., 0] = 36.0 + 72.0 * edge
    img[..., 1] = 4.0 + 3.0 * edge
    img[..., 2] = 6.0 + 4.0 * edge
    img[..., 3] = 152.0 + 96.0 * edge
    _save_rgba(img, "T_UI_GameOverVignette.png")


def _make_death_skull_icon():
    W, H = 256, 256
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx / W - 0.5) * 2.0
    v = (yy / H - 0.5) * 2.0
    r_d = np.sqrt(u * u + v * v)

    img = np.zeros((H, W, 4), dtype=np.float32)

    # Halo radial carmesi de alerta
    glow = np.exp(-((r_d / 0.72) ** 2))
    ring = np.exp(-(((r_d - 0.86) / 0.035) ** 2))
    img[..., 0] = 225.0 * glow * 0.55 + 245.0 * ring
    img[..., 1] = 24.0 * glow * 0.55 + 36.0 * ring
    img[..., 2] = 24.0 * glow * 0.55 + 32.0 * ring
    alpha = np.clip((glow * 0.42 + ring * 0.92) * 255.0, 0.0, 255.0)

    # Silueta craneo estilizado low-poly tactico
    cranium = ((u / 0.48) ** 2 + ((v + 0.14) / 0.44) ** 2) <= 1.0
    jaw = (np.abs(u) <= 0.28) & (v >= 0.12) & (v <= 0.52)
    cheek_l = ((u + 0.30) ** 2 + (v - 0.12) ** 2) <= 0.16 ** 2
    cheek_r = ((u - 0.30) ** 2 + (v - 0.12) ** 2) <= 0.16 ** 2
    skull = cranium | jaw | cheek_l | cheek_r

    # Cuencas oculares oscuras + brillo carmesi interno + fosa nasal + dientes
    eye_l = (((u + 0.18) / 0.13) ** 2 + ((v + 0.04) / 0.12) ** 2) <= 1.0
    eye_r = (((u - 0.18) / 0.13) ** 2 + ((v + 0.04) / 0.12) ** 2) <= 1.0
    pupil_l = (((u + 0.18) / 0.045) ** 2 + ((v + 0.04) / 0.045) ** 2) <= 1.0
    pupil_r = (((u - 0.18) / 0.045) ** 2 + ((v + 0.04) / 0.045) ** 2) <= 1.0
    nose = (np.abs(u) <= 0.065 * np.clip((v - 0.06) / 0.16, 0.0, 1.0)) & (v >= 0.06) & (v <= 0.22)
    teeth_gap = (v >= 0.33) & (v <= 0.52) & (
        (np.abs(u) < 0.022) | (np.abs(np.abs(u) - 0.11) < 0.020) | (np.abs(np.abs(u) - 0.21) < 0.020)
    )
    hollow = eye_l | eye_r | nose | teeth_gap

    bone_shade = np.clip(1.0 - 0.28 * np.sqrt(u * u + (v + 0.1) ** 2), 0.65, 1.0)
    img[..., 0] = np.where(skull & ~hollow, 238.0 * bone_shade, img[..., 0])
    img[..., 1] = np.where(skull & ~hollow, 212.0 * bone_shade, img[..., 1])
    img[..., 2] = np.where(skull & ~hollow, 206.0 * bone_shade, img[..., 2])
    alpha = np.where(skull & ~hollow, 250.0, alpha)

    # Cuencas negras + pupilas rojas amenazantes
    img[..., 0] = np.where(skull & hollow, 18.0, img[..., 0])
    img[..., 1] = np.where(skull & hollow, 6.0, img[..., 1])
    img[..., 2] = np.where(skull & hollow, 8.0, img[..., 2])
    alpha = np.where(skull & hollow, 245.0, alpha)

    pupils = pupil_l | pupil_r
    img[..., 0] = np.where(pupils, 255.0, img[..., 0])
    img[..., 1] = np.where(pupils, 42.0, img[..., 1])
    img[..., 2] = np.where(pupils, 28.0, img[..., 2])
    alpha = np.where(pupils, 255.0, alpha)

    img[..., 3] = alpha
    _save_rgba(img, "T_UI_DeathSkullIcon.png")


if __name__ == "__main__":
    _make_gameover_card()
    _make_gameover_vignette()
    _make_death_skull_icon()
    print("[UI-V9] OK")
