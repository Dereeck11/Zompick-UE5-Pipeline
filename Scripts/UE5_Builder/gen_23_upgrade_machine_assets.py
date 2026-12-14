# -*- coding: utf-8 -*-
"""
gen_23_upgrade_machine_assets.py
Genera de forma 100% procedural con NumPy + struct/zlib (sin dependencias externas, CERO voces):
1. Texturas PBR 1K/2K para la nueva Skin de Arma Mejorada (Pack-a-Punch / Forja Elite):
   - T_Wpn_PackAPunch_D / _N / _ORM.png      (Obsidiana damasco grabada con venas energeticas cian-doradas)
   - T_Wpn_PackAPunchGold_D / _N / _ORM.png  (Filigrana de oro solar cepillado y titanio templado)
2. Emblema HUD 512x512:
   - T_UI_Badge_Upgrade.png                  (Insignia dorada/cian de Arma Mejorada Nivel Elite)
3. Efectos de Sonido Limpios (CERO voces!):
   - SFX_Upgrade_Forge.wav                   (Forja mecanica + acorde cristalino de mejora de arma)
   - SFX_Event_Blackout.wav                  (Corte electrico grave de Apagon de Emergencia)
   - SFX_Fat_Pop.wav                         (Estallido bio-acido leve para algunos Zombis Gordos)
"""
import os
import sys
import math
import struct
import zlib
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
TEX_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
AUDIO_DIR = os.path.join(PROJECT_DIR, "Scripts", "Audio_Builder", "out")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import audio_v3 as av3

SR = 44100


def _save_png_uint8(filepath, arr_uint8):
    """Guarda un array HxWx3 (RGB) o HxWx4 (RGBA) uint8 como PNG usando solo struct + zlib."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    h, w, ch = arr_uint8.shape
    color_type = 6 if ch == 4 else 2
    raw_rows = b"".join(b"\x00" + arr_uint8[y].tobytes() for y in range(h))

    def _chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
    png_bytes = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(raw_rows, 6)) + _chunk(b"IEND", b"")
    with open(filepath, "wb") as f:
        f.write(png_bytes)


def _normal_from_height(h_map, strength=3.4):
    gy, gx = np.gradient(h_map.astype(np.float32))
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(nx)
    inv_len = 1.0 / np.maximum(1e-6, np.sqrt(nx * nx + ny * ny + nz * nz))
    rgb = np.zeros((h_map.shape[0], h_map.shape[1], 3), dtype=np.uint8)
    rgb[..., 0] = np.clip((nx * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 1] = np.clip((ny * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip((nz * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return rgb


def _save_pbr_set(prefix, d_rgb, h_map, ao, rough, metal, normal_strength=3.4):
    _save_png_uint8(os.path.join(TEX_DIR, f"{prefix}_D.png"), np.clip(d_rgb * 255.0, 0, 255).astype(np.uint8))
    _save_png_uint8(os.path.join(TEX_DIR, f"{prefix}_N.png"), _normal_from_height(h_map, strength=normal_strength))
    orm = np.zeros_like(d_rgb)
    orm[..., 0] = np.clip(ao, 0.82, 1.0)
    orm[..., 1] = np.clip(rough, 0.14, 0.90)
    orm[..., 2] = np.clip(metal, 0.0, 1.0)
    _save_png_uint8(os.path.join(TEX_DIR, f"{prefix}_ORM.png"), np.clip(orm * 255.0, 0, 255).astype(np.uint8))


def build_pack_a_punch_textures():
    res = 1024
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi

    w1 = np.sin(tau * (6.0 * x + 4.0 * y) + 1.35 * np.sin(tau * (3.0 * x - 2.0 * y)))
    w2 = np.cos(tau * (5.0 * x - 7.0 * y) + 1.15 * np.cos(tau * (4.0 * x + 3.0 * y)))
    damascus = 0.5 + 0.5 * np.sin((w1 + w2) * 3.6)

    vein_cyan = np.exp(-((np.abs(np.sin((w1 * 1.4 - w2 * 0.9) * 4.2))) ** 1.6) * 28.0)
    vein_gold = np.exp(-((np.abs(np.cos((w1 * 0.8 + w2 * 1.5) * 3.8))) ** 1.6) * 32.0)
    hx = np.abs(np.sin(tau * 18.0 * x) * np.cos(tau * 18.0 * y))
    micro = 0.5 + 0.5 * np.sin(tau * 42.0 * x) * np.sin(tau * 38.0 * y)

    # 1. T_Wpn_PackAPunch (Cuerpo principal: Titanio Obsidiana Azul-Cobalto + Venas Cian y Oro Brillante)
    base_dark = np.stack([
        0.11 + 0.09 * damascus + 0.03 * hx,
        0.16 + 0.15 * damascus + 0.05 * hx,
        0.30 + 0.24 * damascus + 0.08 * hx,
    ], axis=-1)
    cyan_col = np.array([0.18, 0.96, 1.00], dtype=np.float32)
    gold_col = np.array([1.00, 0.84, 0.24], dtype=np.float32)

    d_body = base_dark * np.clip(1.0 - 0.72 * vein_cyan[..., None] - 0.72 * vein_gold[..., None], 0.15, 1.0)
    d_body += cyan_col * (vein_cyan[..., None] * 0.98)
    d_body += gold_col * (vein_gold[..., None] * 0.94)

    h_body = 0.45 * damascus - 0.55 * vein_cyan - 0.45 * vein_gold + 0.08 * micro
    ao_body = 0.88 + 0.12 * np.clip(damascus, 0.0, 1.0)
    rough_body = 0.26 + 0.18 * (1.0 - damascus) - 0.10 * np.maximum(vein_cyan, vein_gold)
    metal_body = np.full((res, res), 0.88, dtype=np.float32)
    _save_pbr_set("T_Wpn_PackAPunch", d_body, h_body, ao_body, rough_body, metal_body, normal_strength=3.6)

    # 2. T_Wpn_PackAPunchGold (Acentos secundarios: Oro Solar Forjado + Grabados Cian)
    gold_base = np.stack([
        0.88 + 0.12 * damascus,
        0.66 + 0.16 * damascus,
        0.20 + 0.10 * damascus,
    ], axis=-1)
    d_gold = gold_base * np.clip(1.0 - 0.65 * vein_cyan[..., None], 0.20, 1.0) + cyan_col * (vein_cyan[..., None] * 0.88)
    h_gold = 0.40 * damascus - 0.50 * vein_cyan + 0.06 * micro
    ao_gold = 0.90 + 0.10 * damascus
    rough_gold = 0.22 + 0.14 * (1.0 - damascus)
    metal_gold = np.full((res, res), 0.94, dtype=np.float32)
    _save_pbr_set("T_Wpn_PackAPunchGold", d_gold, h_gold, ao_gold, rough_gold, metal_gold, normal_strength=3.2)


def build_upgrade_ui_badge():
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cx = cy = (S - 1) * 0.5
    nx = (xx - cx) / (S * 0.5)
    ny = (yy - cy) / (S * 0.5)
    rr = np.hypot(nx, ny)
    ang = np.arctan2(ny, nx)

    img = np.zeros((S, S, 4), dtype=np.float32)
    halo = np.clip((0.96 - rr) / 0.24, 0.0, 1.0) ** 2 * 0.68
    for c, gc in enumerate((0.20, 0.88, 1.0)):
        img[:, :, c] = gc * halo
    img[:, :, 3] = halo

    oct_r = np.cos(np.pi / 8.0) / np.maximum(1e-4, np.cos(((ang + np.pi / 8.0) % (np.pi / 4.0)) - np.pi / 8.0))
    d_oct = rr / oct_r
    inside = d_oct <= 0.78
    rim = (d_oct > 0.66) & (d_oct <= 0.78)
    bevel = 0.78 + 0.32 * (-nx * 0.6 - ny * 0.8)
    for c, bgc, rmc in ((0, 0.05, 1.0), (1, 0.11, 0.84), (2, 0.22, 0.25)):
        img[:, :, c] = np.where(inside, bgc * (1.2 - 0.4 * d_oct), img[:, :, c])
        img[:, :, c] = np.where(rim, np.clip(rmc * bevel, 0.0, 1.0), img[:, :, c])
    img[:, :, 3] = np.where(inside, 0.96, img[:, :, 3])

    # Doble chevron ascendente de Mejora Elite (^) en Cian Electrico y Oro Solar
    for y_off, col_rgb in ((0.14, (0.20, 0.94, 1.0)), (-0.12, (1.0, 0.84, 0.22))):
        cy_v = ny - y_off + 0.92 * np.abs(nx)
        chev = (np.abs(nx) <= 0.36) & (cy_v >= -0.18) & (cy_v <= -0.02)
        for c in range(3):
            img[:, :, c] = np.where(chev, col_rgb[c], img[:, :, c])
        img[:, :, 3] = np.where(chev, 1.0, img[:, :, 3])

    _save_png_uint8(os.path.join(TEX_DIR, "T_UI_Badge_Upgrade.png"), (np.clip(img, 0.0, 1.0) * 255).astype(np.uint8))


def build_clean_sfx():
    os.makedirs(AUDIO_DIR, exist_ok=True)
    rng = np.random.default_rng(2027)

    # 1. SFX_Upgrade_Forge.wav (Forja mecanica + barrido de plasma + acorde cristalino, CERO voz!)
    dur = 1.35
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    anvil = np.sin(2.0 * np.pi * 145.0 * t) * np.exp(-t * 14.0) * 0.55
    anvil += av3._fft_bandpass(rng.normal(0, 1, n).astype(np.float32), 900.0, 3800.0) * np.exp(-t * 22.0) * 0.45
    f_sweep = 260.0 + 980.0 * ((t / dur) ** 1.5)
    ph_sw = 2.0 * np.pi * np.cumsum(f_sweep) / SR
    sweep = np.sin(ph_sw) * np.exp(-((t - 0.45) ** 2) / 0.12) * 0.34
    chord = np.zeros(n, dtype=np.float32)
    for idx_f, freq in enumerate((523.25, 659.25, 783.99, 1046.50)):
        t0 = 0.16 + idx_f * 0.055
        tm = np.maximum(0.0, t - t0)
        mk = (t >= t0).astype(np.float32)
        tone = (np.sin(2.0 * np.pi * freq * tm) + 0.35 * np.sin(4.0 * np.pi * freq * tm)) * np.exp(-tm * 2.9) * mk
        chord += tone * 0.28
    av3._write_wav(os.path.join(AUDIO_DIR, "SFX_Upgrade_Forge.wav"), av3._diffuse_bunker_reverb(anvil + sweep + chord, seed=51, tail_s=0.32, wet_mix=0.28))

    # 2. SFX_Event_Blackout.wav (Caida grave de transformador electrico + chisporroteo corto)
    dur_b = 1.10
    nb = int(SR * dur_b)
    tb = np.arange(nb, dtype=np.float32) / SR
    f_drop = 190.0 * np.exp(-tb * 2.6) + 36.0
    ph_b = 2.0 * np.pi * np.cumsum(f_drop) / SR
    sub_drop = np.tanh(np.sin(ph_b) * 1.8) * np.exp(-tb * 2.2) * 0.72
    spark = av3._fft_bandpass(rng.normal(0, 1, nb).astype(np.float32), 1400.0, 5200.0) * np.exp(-tb * 14.0) * 0.38
    av3._write_wav(os.path.join(AUDIO_DIR, "SFX_Event_Blackout.wav"), sub_drop + spark)

    # 3. SFX_Fat_Pop.wav (Estallido organico leve y corto para Zombi Gordo volatil)
    dur_p = 0.46
    np_s = int(SR * dur_p)
    tp = np.arange(np_s, dtype=np.float32) / SR
    f_pop = 155.0 * np.exp(-tp * 9.5) + 48.0
    ph_p = 2.0 * np.pi * np.cumsum(f_pop) / SR
    pop = np.sin(ph_p) * np.exp(-tp * 8.8) * 0.62
    wet = av3._fft_bandpass(rng.normal(0, 1, np_s).astype(np.float32), 350.0, 1650.0) * np.exp(-tp * 13.0) * 0.38
    av3._write_wav(os.path.join(AUDIO_DIR, "SFX_Fat_Pop.wav"), pop + wet)


if __name__ == "__main__":
    build_pack_a_punch_textures()
    build_upgrade_ui_badge()
    build_clean_sfx()
    print("=== SKIN PACK-A-PUNCH 2K, EMBLEMA UPGRADE Y SFX LIMPIOS GENERADOS ===")
