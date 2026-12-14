# -*- coding: utf-8 -*-
"""
gen_textures.py - Genera texturas PBR procedurales 100% tileables (seamless)
para pisos, paredes, techos, acero, franjas de peligro, ademas de texturas UI RGBA
(viñeta de daño roja, borde direccional de daño, icono headshot, hitmarker).
"""
import os
import json
import numpy as np
from PIL import Image, ImageDraw

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
SEED = 42026


def periodic_noise_2d(res, grid_res, rng):
    """Genera ruido de valor bicubico/bilineal periodico 100% tileable en [0, 1]."""
    grid = rng.random((grid_res, grid_res), dtype=np.float32)
    ys = (np.arange(res, dtype=np.float32) / res) * grid_res
    xs = (np.arange(res, dtype=np.float32) / res) * grid_res

    y0 = np.floor(ys).astype(np.int32) % grid_res
    x0 = np.floor(xs).astype(np.int32) % grid_res
    y1 = (y0 + 1) % grid_res
    x1 = (x0 + 1) % grid_res

    fy = ys - np.floor(ys)
    fx = xs - np.floor(xs)
    # Suavizado quintic/cubic smoothstep
    fy = fy * fy * (3.0 - 2.0 * fy)
    fx = fx * fx * (3.0 - 2.0 * fx)

    fy = fy[:, None]
    fx = fx[None, :]

    v00 = grid[y0[:, None], x0[None, :]]
    v10 = grid[y0[:, None], x1[None, :]]
    v01 = grid[y1[:, None], x0[None, :]]
    v11 = grid[y1[:, None], x1[None, :]]

    top = v00 * (1.0 - fx) + v10 * fx
    bot = v01 * (1.0 - fx) + v11 * fx
    return top * (1.0 - fy) + bot * fy


def periodic_fbm(res, base_freq, octaves, rng, persistence=0.52):
    acc = np.zeros((res, res), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    freq = base_freq
    for _ in range(octaves):
        acc += amp * periodic_noise_2d(res, min(freq, res // 2), rng)
        norm += amp
        amp *= persistence
        freq *= 2
    return acc / max(norm, 1e-6)


def height_to_normal(height, strength=3.5):
    """Deriva Normal Map tangent-space (OpenGL/UE: +Y arriba, flat=(128,128,255)) con wrap periodico."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # En imagen Y crece hacia abajo; +Y arriba del normal tangent-space implica signo +dy
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len
    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_rgb(arr, name):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(os.path.join(OUT_DIR, name))


def save_rgba(arr, name):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGBA").save(os.path.join(OUT_DIR, name))


def gen_floor_concrete(rng, size=1024):
    # Losas 4x4 (1m x 1m cada losa en tile 4m x 4m)
    fbm_large = periodic_fbm(size, 6, 4, rng)
    fbm_fine = periodic_fbm(size, 32, 4, rng)
    fbm_grime = periodic_fbm(size, 10, 3, rng)

    yy, xx = np.mgrid[0:size, 0:size]
    cell = size // 4  # 256 px
    cx = (xx % cell).astype(np.float32)
    cy = (yy % cell).astype(np.float32)
    tile_ix = xx // cell
    tile_iy = yy // cell

    # Variacion sutil por losa
    tile_tint_grid = rng.uniform(-0.045, 0.045, (4, 4)).astype(np.float32)
    tile_tint = tile_tint_grid[tile_iy, tile_ix]

    # Juntas oscuras entre losas (grosor ~5px)
    dist_edge = np.minimum(np.minimum(cx, cell - 1 - cx), np.minimum(cy, cell - 1 - cy))
    seam = np.clip(1.0 - dist_edge / 5.5, 0.0, 1.0)
    seam_dirt = np.clip(1.0 - dist_edge / 26.0, 0.0, 1.0) * (0.5 + 0.5 * fbm_grime)

    # Grietas sutiles usando isolinea de fbm
    crack_field = np.abs(periodic_fbm(size, 8, 4, rng) - 0.5)
    cracks = np.clip(1.0 - crack_field / 0.011, 0.0, 1.0) * (fbm_grime > 0.48)

    # Manchas de aceite / humedad
    oil_mask = np.clip((periodic_fbm(size, 5, 3, rng) - 0.62) * 3.8, 0.0, 1.0)

    # Marcas de roce / neumaticos
    scuff = np.clip((periodic_fbm(size, 20, 2, rng) - 0.65) * 2.5, 0.0, 1.0) * 0.12

    base = 0.34 + (fbm_large - 0.5) * 0.14 + (fbm_fine - 0.5) * 0.09 + tile_tint
    base -= seam * 0.20 + seam_dirt * 0.08 + cracks * 0.14 + oil_mask * 0.10 + scuff

    r = base * 0.96 + (fbm_grime - 0.5) * 0.03
    g = base * 0.98
    b = base * 1.02 - oil_mask * 0.02

    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = 0.65 + fbm_fine * 0.22 + fbm_large * 0.10 - seam * 0.45 - cracks * 0.28
    normal = height_to_normal(height, strength=4.2)
    return albedo, normal


def gen_floor_metal(rng, size=1024):
    # Placa metalica antiderrapante (diamond plate) en paneles de 1m (4x4)
    fbm_wear = periodic_fbm(size, 12, 4, rng)
    fbm_rust = periodic_fbm(size, 8, 4, rng)
    fbm_blood = periodic_fbm(size, 6, 3, rng)

    yy, xx = np.mgrid[0:size, 0:size]
    # Patron de diamantes inclinados repetido 32 veces por lado
    u = ((xx + yy) / 32.0) * np.pi * 2.0
    v = ((xx - yy) / 32.0) * np.pi * 2.0
    d1 = np.exp(-((np.sin(u) ** 2) * 5.0 + (np.cos(v) ** 2) * 22.0))
    d2 = np.exp(-((np.cos(u) ** 2) * 22.0 + (np.sin(v) ** 2) * 5.0))
    diamonds = np.maximum(d1, d2)

    cell = size // 4
    cx = (xx % cell).astype(np.float32)
    cy = (yy % cell).astype(np.float32)
    dist_edge = np.minimum(np.minimum(cx, cell - 1 - cx), np.minimum(cy, cell - 1 - cy))
    seam = np.clip(1.0 - dist_edge / 4.0, 0.0, 1.0)

    # Remaches en las 4 esquinas de cada panel (offset 16px)
    rx = np.minimum(np.abs(cx - 16.0), np.abs(cx - (cell - 16.0)))
    ry = np.minimum(np.abs(cy - 16.0), np.abs(cy - (cell - 16.0)))
    rivet = np.clip(1.0 - np.hypot(rx, ry) / 6.5, 0.0, 1.0)

    rust = np.clip((fbm_rust - 0.56) * 3.0, 0.0, 1.0)
    stain = np.clip((fbm_blood - 0.68) * 4.0, 0.0, 1.0)

    metal = 0.24 + diamonds * 0.14 + (fbm_wear - 0.5) * 0.10 - seam * 0.15 + rivet * 0.12
    r = metal * (1.0 - rust * 0.4 + stain * 0.15) + rust * 0.22 + stain * 0.10
    g = metal * (1.0 - rust * 0.65 - stain * 0.5) + rust * 0.10
    b = metal * (1.0 - rust * 0.75 - stain * 0.55) + rust * 0.06

    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = 0.45 + diamonds * 0.35 + rivet * 0.28 + fbm_wear * 0.08 - seam * 0.40
    normal = height_to_normal(height, strength=4.8)
    return albedo, normal


def gen_wall_concrete(rng, size=1024):
    # Muro de concreto pintado (2 paneles verticales de 2m por tile, SIN bandas horizontales repetidas)
    fbm_base = periodic_fbm(size, 8, 4, rng)
    fbm_fine = periodic_fbm(size, 32, 4, rng)
    # Estrias verticales de humedad/escurrimiento (frecuencia alta en X, baja en Y)
    streak_grid_x = periodic_fbm(size, 24, 3, rng)
    streaks = np.mean(streak_grid_x, axis=0, keepdims=True) * 0.55 + periodic_fbm(size, 12, 3, rng) * 0.45
    streaks = np.clip((streaks - 0.56) * 2.8, 0.0, 1.0)

    yy, xx = np.mgrid[0:size, 0:size]
    panel_w = size // 2  # 512 px = 2m
    px = (xx % panel_w).astype(np.float32)
    dist_v = np.minimum(px, panel_w - 1 - px)
    v_seam = np.clip(1.0 - dist_v / 5.0, 0.0, 1.0)

    # Filas de pernos verticales cerca de las juntas (cada 128px en Y)
    bolt_x = np.minimum(np.abs(px - 22.0), np.abs(px - (panel_w - 22.0)))
    bolt_y = np.abs((yy % 128).astype(np.float32) - 64.0)
    bolts = np.clip(1.0 - np.hypot(bolt_x, bolt_y) / 6.0, 0.0, 1.0)

    # Pintura descascarada revelando concreto mas oscuro debajo
    flake = np.clip((fbm_base - 0.58) * 6.0, 0.0, 1.0)
    paint_r, paint_g, paint_b = 0.34, 0.37, 0.36  # Gris azulado/verdoso bunker apagado
    conc_r, conc_g, conc_b = 0.25, 0.25, 0.24

    r = paint_r * (1.0 - flake) + conc_r * flake + (fbm_fine - 0.5) * 0.08
    g = paint_g * (1.0 - flake) + conc_g * flake + (fbm_fine - 0.5) * 0.08
    b = paint_b * (1.0 - flake) + conc_b * flake + (fbm_fine - 0.5) * 0.08

    dark = v_seam * 0.16 + streaks * 0.10
    r = r - dark + bolts * 0.12
    g = g - dark + bolts * 0.12
    b = b - dark + bolts * 0.12

    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = 0.65 - flake * 0.14 + fbm_fine * 0.12 - v_seam * 0.38 + bolts * 0.24
    normal = height_to_normal(height, strength=4.0)
    return albedo, normal


def gen_ceiling_panel(rng, size=1024):
    # Placas de techo metalicas remachadas 4x4 (1m cada una)
    fbm_grime = periodic_fbm(size, 8, 4, rng)
    fbm_fine = periodic_fbm(size, 28, 3, rng)
    yy, xx = np.mgrid[0:size, 0:size]
    cell = size // 4
    cx = (xx % cell).astype(np.float32)
    cy = (yy % cell).astype(np.float32)
    dist_edge = np.minimum(np.minimum(cx, cell - 1 - cx), np.minimum(cy, cell - 1 - cy))
    seam = np.clip(1.0 - dist_edge / 5.5, 0.0, 1.0)

    # Nervadura central ligera en cada placa
    rib = np.exp(-((cx - cell * 0.5) ** 2) / 90.0) * 0.06
    rust = np.clip((fbm_grime - 0.60) * 3.0, 0.0, 1.0)

    base = 0.24 + (fbm_fine - 0.5) * 0.08 - seam * 0.15 + rib
    r = base + rust * 0.14
    g = base + rust * 0.05
    b = base + 0.01 - rust * 0.02

    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = 0.58 + rib * 2.0 + fbm_fine * 0.10 - seam * 0.42
    normal = height_to_normal(height, strength=4.0)
    return albedo, normal


def gen_hazard_stripe(rng, size=1024):
    fbm = periodic_fbm(size, 16, 4, rng)
    yy, xx = np.mgrid[0:size, 0:size]
    # 8 franjas diagonales a 45 grados perfectamente periodicas
    phase = ((xx + yy) / (size / 8.0)) % 1.0
    is_yellow = (phase < 0.5).astype(np.float32)
    wear = np.clip((fbm - 0.62) * 3.2, 0.0, 1.0)

    yr, yg, yb = 0.78, 0.58, 0.06
    br, bg, bb = 0.08, 0.08, 0.09
    r = is_yellow * yr + (1.0 - is_yellow) * br
    g = is_yellow * yg + (1.0 - is_yellow) * bg
    b = is_yellow * yb + (1.0 - is_yellow) * bb

    # Desgaste/rayones revelando acero debajo
    sr, sg, sb = 0.28, 0.29, 0.31
    r = r * (1.0 - wear * 0.65) + sr * (wear * 0.65) + (fbm - 0.5) * 0.06
    g = g * (1.0 - wear * 0.65) + sg * (wear * 0.65) + (fbm - 0.5) * 0.06
    b = b * (1.0 - wear * 0.65) + sb * (wear * 0.65) + (fbm - 0.5) * 0.06

    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = 0.60 + is_yellow * 0.05 - wear * 0.18 + fbm * 0.10
    normal = height_to_normal(height, strength=3.0)
    return albedo, normal


def gen_door_steel(rng, size=1024):
    # Placa de acero cepillado con rayones, oxido y grilla de remaches
    fbm_metal = periodic_fbm(size, 14, 4, rng)
    # Rayado horizontal cepillado
    brush = np.mean(periodic_fbm(size, 32, 3, rng), axis=1, keepdims=True) * 0.6 + periodic_fbm(size, 24, 3, rng) * 0.4
    rust = np.clip((periodic_fbm(size, 7, 4, rng) - 0.58) * 3.4, 0.0, 1.0)

    yy, xx = np.mgrid[0:size, 0:size]
    cell = size // 4
    cx = (xx % cell).astype(np.float32)
    cy = (yy % cell).astype(np.float32)
    dist_edge = np.minimum(np.minimum(cx, cell - 1 - cx), np.minimum(cy, cell - 1 - cy))
    seam = np.clip(1.0 - dist_edge / 4.5, 0.0, 1.0)
    rx = np.minimum(np.abs(cx - 18.0), np.abs(cx - (cell - 18.0)))
    ry = np.minimum(np.abs(cy - 18.0), np.abs(cy - (cell - 18.0)))
    rivet = np.clip(1.0 - np.hypot(rx, ry) / 6.0, 0.0, 1.0)

    base = 0.25 + (brush - 0.5) * 0.10 + (fbm_metal - 0.5) * 0.08 - seam * 0.15 + rivet * 0.14
    r = base * (1.0 - rust * 0.35) + rust * 0.24
    g = base * (1.0 - rust * 0.65) + rust * 0.10
    b = base * (1.0 - rust * 0.72) + rust * 0.06

    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = 0.55 + brush * 0.12 + rivet * 0.30 - seam * 0.38
    normal = height_to_normal(height, strength=4.0)
    return albedo, normal


def gen_ui_textures(rng):
    # 1. T_UI_DamageVignette (1024x1024 RGBA)
    sz = 1024
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    nx = (xx / (sz - 1)) * 2.0 - 1.0
    ny = (yy / (sz - 1)) * 2.0 - 1.0
    # Distancia super-eliptica para cubrir bordes y esquinas con centro limpio
    rad = np.sqrt((nx * 0.92) ** 2 + (ny * 1.02) ** 2)
    noise = periodic_fbm(sz, 10, 4, rng) - 0.5
    t = np.clip((rad + noise * 0.14 - 0.42) / 0.70, 0.0, 1.0)
    alpha = (t * t * (3.0 - 2.0 * t)) * 255.0
    vignette = np.zeros((sz, sz, 4), dtype=np.uint8)
    vignette[..., 0] = 230
    vignette[..., 1] = 16
    vignette[..., 2] = 16
    vignette[..., 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    save_rgba(vignette, "T_UI_DamageVignette.png")

    # 2. T_UI_DamageEdge (512x128 RGBA - alfa 255 a la izquierda cayendo a 0 a la derecha)
    w, h = 512, 128
    yy_e, xx_e = np.mgrid[0:h, 0:w].astype(np.float32)
    tx = 1.0 - (xx_e / (w - 1))
    # Atenuar ligeramente esquinas extremas en Y para aspecto suave de arco
    ty = 1.0 - 0.45 * ((yy_e / (h - 1)) * 2.0 - 1.0) ** 2
    ea = np.clip((tx ** 1.65) * ty, 0.0, 1.0) * 255.0
    edge = np.zeros((h, w, 4), dtype=np.uint8)
    edge[..., 0] = 245
    edge[..., 1] = 22
    edge[..., 2] = 18
    edge[..., 3] = ea.astype(np.uint8)
    save_rgba(edge, "T_UI_DamageEdge.png")

    # 3. T_UI_HitCross (128x128 RGBA - X blanca limpia)
    img_x = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img_x)
    for (x0, y0, x1, y1) in [(22, 22, 48, 48), (106, 22, 80, 48), (22, 106, 48, 80), (106, 106, 80, 80)]:
        dr.line((x0, y0, x1, y1), fill=(255, 255, 255, 255), width=6)
    img_x.save(os.path.join(OUT_DIR, "T_UI_HitCross.png"))

    # 4. T_UI_HeadshotIcon (128x128 RGBA - craneo + mira critica blanco)
    img_hs = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img_hs)
    # Mira exterior circular discontinua
    dr.arc((10, 10, 118, 118), start=15, end=75, fill=(255, 255, 255, 235), width=5)
    dr.arc((10, 10, 118, 118), start=105, end=165, fill=(255, 255, 255, 235), width=5)
    dr.arc((10, 10, 118, 118), start=195, end=255, fill=(255, 255, 255, 235), width=5)
    dr.arc((10, 10, 118, 118), start=285, end=345, fill=(255, 255, 255, 235), width=5)
    # Craneo estilizado en el centro
    dr.ellipse((36, 28, 92, 80), fill=(255, 255, 255, 255))
    dr.rectangle((48, 70, 80, 92), fill=(255, 255, 255, 255))
    # Ojos y nariz huecos
    dr.ellipse((45, 48, 60, 63), fill=(0, 0, 0, 0))
    dr.ellipse((68, 48, 83, 63), fill=(0, 0, 0, 0))
    dr.polygon([(64, 62), (59, 73), (69, 73)], fill=(0, 0, 0, 0))
    # Dientes
    for tx in (53, 61, 69, 75):
        dr.line((tx, 82, tx, 92), fill=(0, 0, 0, 0), width=3)
    img_hs.save(os.path.join(OUT_DIR, "T_UI_HeadshotIcon.png"))


def build_preview_sheet(albedos):
    """Genera preview_sheet.png tiling cada textura 2x2 para comprobar ausencia de costuras."""
    tile_sz = 256
    cols = 3
    rows = 2
    sheet = Image.new("RGB", (cols * tile_sz * 2, rows * tile_sz * 2), (20, 20, 20))
    for i, (name, arr) in enumerate(albedos):
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").resize((tile_sz, tile_sz), Image.Resampling.BILINEAR)
        c = i % cols
        r = i // cols
        ox = c * tile_sz * 2
        oy = r * tile_sz * 2
        for tx in range(2):
            for ty in range(2):
                sheet.paste(im, (ox + tx * tile_sz, oy + ty * tile_sz))
    sheet.save(os.path.join(OUT_DIR, "preview_sheet.png"))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rng = np.random.default_rng(SEED)

    generators = [
        ("T_Floor_Concrete", gen_floor_concrete, 400),
        ("T_Floor_Metal",    gen_floor_metal,    400),
        ("T_Wall_Concrete",  gen_wall_concrete,  400),
        ("T_Ceiling_Panel",  gen_ceiling_panel,  400),
        ("T_Hazard_Stripe",  gen_hazard_stripe,  200),
        ("T_Door_Steel",     gen_door_steel,     400),
    ]

    manifest = {}
    albedo_list = []
    for name, fn, world_cm in generators:
        alb, nrm = fn(rng, 1024)
        d_file = f"{name}_D.png"
        n_file = f"{name}_N.png"
        save_rgb(alb, d_file)
        save_rgb(nrm, n_file)
        albedo_list.append((name, alb))
        manifest[d_file] = {"kind": "tiling_albedo", "world_size_cm": world_cm, "srgb": True}
        manifest[n_file] = {"kind": "tiling_normal", "world_size_cm": world_cm, "srgb": False}
        print(f"[Texture OK] {d_file} + {n_file}")

    gen_ui_textures(rng)
    for ui_file in ["T_UI_DamageVignette.png", "T_UI_DamageEdge.png", "T_UI_HitCross.png", "T_UI_HeadshotIcon.png"]:
        manifest[ui_file] = {"kind": "ui", "srgb": True}
        print(f"[UI Texture OK] {ui_file}")

    for w_file in [
        "T_Weapon_Knife.png", "T_Weapon_SmallPistol.png", "T_Weapon_HeavyPistol.png",
        "T_Weapon_SMG.png", "T_Weapon_Shotgun.png", "T_Weapon_AssaultRifle.png"
    ]:
        manifest[w_file] = {"kind": "ui", "srgb": True}

    build_preview_sheet(albedo_list)
    with open(os.path.join(OUT_DIR, "textures_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[Manifest OK] {os.path.join(OUT_DIR, 'textures_manifest.json')}")


if __name__ == "__main__":
    main()
