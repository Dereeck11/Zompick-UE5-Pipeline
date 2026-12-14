# -*- coding: utf-8 -*-
"""
download_phase2_room_and_ui_pbr.py
Ejecutado en Blender 4.2 LTS (--background --python):
1. Descarga 8 nuevos sets PBR escaneados CC0 2K-PNG desde AmbientCG para arquitectura de las 5 salas y props:
   - WoodFloor (Planks023 / WoodFloor051) -> Casa Abandonada (pisos y vigas)
   - PlasterWall (Plaster003 / Plaster001) -> Casa Abandonada (paredes agrietadas)
   - ConcreteFloor (Concrete034 / Concrete042A) -> Almacen, BioLab, Arena
   - ConcreteWall (Concrete031 / Concrete036) -> Muros industriales de concreto armado
   - LabTile (Tiles074 / Tiles093) -> Piso ceramico esteril de BioLab
   - MetalFloor (DiamondPlate006C / MetalPlates006) -> Piso metalico de Turbina y Reactor
   - MetalPanel (MetalPlates006 / CorrugatedSteel007C) -> Paneles de muro/techo de Laboratorio, Turbina y Puertas
   - ConcreteStone (Concrete022 / Rock030) -> Escombros, columnas y brechas
2. Compone 21 sets PBR completos de 2048x2048 (_D, _N, _ORM = 63 mapas 2K) para TODAS las salas, materiales de
   objetos, llave, drops, barras 3D de vida de zombis y efectos balisticos (cero materiales planos sin textura!).
3. Genera texturas UI de Alta Definicion (RGBA supersampled) para las barras de Vida y Escudo del jugador y HUD.
"""
import os
import sys
import json
import math
import struct
import zlib
import zipfile
import urllib.request
import bpy
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PBR_LIB_DIR = os.path.join(SCRIPT_DIR, "pbr_library")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

AMBIENTCG_PHASE2_SLOTS = {
    "WoodFloor":     ["Planks023", "WoodFloor051", "WoodFloor043", "Wood066"],
    "PlasterWall":   ["Plaster003", "Plaster001", "Concrete031", "Rock035"],
    "ConcreteFloor": ["Concrete034", "Concrete042A", "Concrete030", "Ground054"],
    "ConcreteWall":  ["Concrete031", "Concrete036", "Concrete025", "Rock035"],
    "LabTile":       ["Tiles074", "Tiles093", "Tiles101", "Plastic013A"],
    "MetalFloor":    ["DiamondPlate006C", "DiamondPlate008C", "Metal049A"],
    "MetalPanel":    ["MetalPlates006", "MetalPlates008", "Metal032"],
    "ConcreteStone": ["Concrete022", "Rock030", "Rock035"],
}


def download_slot_sets():
    os.makedirs(PBR_LIB_DIR, exist_ok=True)
    resolved = {}
    for slot, candidates in AMBIENTCG_PHASE2_SLOTS.items():
        chosen = None
        for cid in candidates:
            dest_dir = os.path.join(PBR_LIB_DIR, cid)
            if os.path.isdir(dest_dir) and any(f.lower().endswith(".png") for f in os.listdir(dest_dir)):
                print(f"[PBR Cache OK] {slot} -> {cid}")
                chosen = cid
                break
            url = f"https://ambientcg.com/get?file={cid}_2K-PNG.zip"
            zip_path = os.path.join(PBR_LIB_DIR, f"{cid}_2K.zip")
            try:
                print(f"[Descargando 2K PBR] {slot}: {cid} <- {url}")
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
                with urllib.request.urlopen(req, timeout=90) as resp, open(zip_path, "wb") as wf:
                    while True:
                        chunk = resp.read(262144)
                        if not chunk:
                            break
                        wf.write(chunk)
                os.makedirs(dest_dir, exist_ok=True)
                with zipfile.ZipFile(zip_path, "r") as zf:
                    for member in zf.namelist():
                        low = member.lower()
                        if low.endswith(".png") or low.endswith(".jpg"):
                            zf.extract(member, dest_dir)
                try:
                    os.remove(zip_path)
                except Exception:
                    pass
                if any(f.lower().endswith(".png") for f in os.listdir(dest_dir)):
                    print(f"[PBR Extraido] {slot} -> {cid} ({len(os.listdir(dest_dir))} mapas)")
                    chosen = cid
                    break
            except Exception as exc:
                print(f"[WARN] Fallo candidato {cid} ({exc}), probando siguiente...")
                try:
                    if os.path.exists(zip_path):
                        os.remove(zip_path)
                except Exception:
                    pass
        if not chosen:
            raise RuntimeError(f"No se pudo obtener ningun set PBR para {slot}")
        resolved[slot] = chosen
    return resolved


def _write_png_fast(arr_01, filepath):
    """Escribe PNG 8-bit RGB (H,W,3) o RGBA (H,W,4) exacto sin alteracion de curvas de color."""
    u8 = np.clip(arr_01 * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    h, w, c = u8.shape
    color_type = 6 if c == 4 else 2
    raw = np.concatenate([np.zeros((h, 1), dtype=np.uint8), u8.reshape(h, w * c)], axis=1).tobytes()

    def _chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
    idat = zlib.compress(raw, level=4)
    with open(filepath, "wb") as wf:
        wf.write(b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b""))


def _load_png_array(filepath, res=2048, is_srgb=False):
    img = bpy.data.images.load(filepath, check_existing=False)
    img.colorspace_settings.name = 'sRGB' if is_srgb else 'Non-Color'
    if img.size[0] != res or img.size[1] != res:
        img.scale(res, res)
    w, h = img.size[0], img.size[1]
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    # En Blender row 0 es abajo; voltear verticalmente para mantener orientacion estandar de imagen
    arr = arr.reshape((h, w, 4))[::-1, :, :3]
    if is_srgb:
        arr = np.clip(arr, 0.0, 1.0)
        arr = np.where(arr <= 0.0031308, arr * 12.92, 1.055 * (np.power(arr, 1.0 / 2.4)) - 0.055)
    return np.clip(arr, 0.0, 1.0)


def _find_maps(set_name, res=2048):
    folder = os.path.join(PBR_LIB_DIR, set_name)
    files = os.listdir(folder)
    maps = {}
    for f in files:
        low = f.lower()
        p = os.path.join(folder, f)
        if not (low.endswith(".png") or low.endswith(".jpg")):
            continue
        if "color" in low:
            maps["d"] = _load_png_array(p, res=res, is_srgb=True)
        elif "normalgl" in low:
            maps["n"] = _load_png_array(p, res=res, is_srgb=False)
        elif "normaldx" in low and "n" not in maps:
            ndx = _load_png_array(p, res=res, is_srgb=False)
            ndx[..., 1] = 1.0 - ndx[..., 1]
            maps["n"] = ndx
        elif "roughness" in low:
            maps["r"] = _load_png_array(p, res=res, is_srgb=False)[..., 0]
        elif "metalness" in low:
            maps["m"] = _load_png_array(p, res=res, is_srgb=False)[..., 0]
        elif "ambientocclusion" in low:
            maps["ao"] = _load_png_array(p, res=res, is_srgb=False)[..., 0]
    if "d" not in maps:
        maps["d"] = np.full((res, res, 3), 0.5, dtype=np.float32)
    if "ao" not in maps:
        maps["ao"] = np.ones((res, res), dtype=np.float32)
    if "m" not in maps:
        maps["m"] = np.full((res, res), 0.03, dtype=np.float32)
    if "r" not in maps:
        maps["r"] = np.full((res, res), 0.65, dtype=np.float32)
    if "n" not in maps:
        n_def = np.zeros((res, res, 3), dtype=np.float32)
        n_def[..., 0] = 0.5
        n_def[..., 1] = 0.5
        n_def[..., 2] = 1.0
        maps["n"] = n_def
    return maps


def _periodic_fbm(res, freq, octaves, rng):
    acc = np.zeros((res, res), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    f = freq
    for _ in range(octaves):
        g = min(f, res // 2)
        grid = rng.random((g, g), dtype=np.float32)
        ys = (np.arange(res, dtype=np.float32) / res) * g
        xs = (np.arange(res, dtype=np.float32) / res) * g
        y0 = np.floor(ys).astype(np.int32) % g
        x0 = np.floor(xs).astype(np.int32) % g
        y1 = (y0 + 1) % g
        x1 = (x0 + 1) % g
        fy = (ys - np.floor(ys))
        fx = (xs - np.floor(xs))
        fy = (fy * fy * (3.0 - 2.0 * fy))[:, None]
        fx = (fx * fx * (3.0 - 2.0 * fx))[None, :]
        val = (grid[y0[:, None], x0[None, :]] * (1.0 - fx) + grid[y0[:, None], x1[None, :]] * fx) * (1.0 - fy) + \
              (grid[y1[:, None], x0[None, :]] * (1.0 - fx) + grid[y1[:, None], x1[None, :]] * fx) * fy
        acc += amp * val
        norm += amp
        amp *= 0.52
        f *= 2
    return acc / max(1e-6, norm)


def _blend_normals(n1, n2, weight2=0.5):
    a = n1 * 2.0 - 1.0
    b = n2 * 2.0 - 1.0
    nx = a[..., 0] + b[..., 0] * weight2
    ny = a[..., 1] + b[..., 1] * weight2
    nz = a[..., 2]
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)


def _height_to_normal(height_2d, strength=3.0):
    dx = np.roll(height_2d, -1, axis=1) - np.roll(height_2d, 1, axis=1)
    dy = np.roll(height_2d, -1, axis=0) - np.roll(height_2d, 1, axis=0)
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(height_2d)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)


def build_room_and_prop_2k_pbr(resolved_slots, res=2048):
    os.makedirs(TEX_OUT_DIR, exist_ok=True)
    rng = np.random.default_rng(20261127)

    m_wfloor = _find_maps(resolved_slots["WoodFloor"], res)
    m_plast  = _find_maps(resolved_slots["PlasterWall"], res)
    m_cfloor = _find_maps(resolved_slots["ConcreteFloor"], res)
    m_cwall  = _find_maps(resolved_slots["ConcreteWall"], res)
    m_ltile  = _find_maps(resolved_slots["LabTile"], res)
    m_mfloor = _find_maps(resolved_slots["MetalFloor"], res)
    m_mpanel = _find_maps(resolved_slots["MetalPanel"], res)
    m_cstone = _find_maps(resolved_slots["ConcreteStone"], res)

    # Sets previos ya cacheados en pbr_library
    m_worn  = _find_maps("Metal049A", res)
    m_dark  = _find_maps("Metal032", res)
    m_brass = _find_maps("Metal055A", res)
    m_rust  = _find_maps("Rust004", res)
    m_wood  = _find_maps("Wood066", res)
    m_leath = _find_maps("Leather034D", res)
    m_poly  = _find_maps("Plastic013A", res)
    m_rock  = _find_maps("Rock035", res)

    grime_a = _periodic_fbm(res, 6, 4, rng)
    grime_b = _periodic_fbm(res, 9, 4, rng)
    blood_sp = np.clip((_periodic_fbm(res, 7, 4, rng) - 0.68) * 3.8, 0.0, 1.0)

    outputs = {}

    # --- A. 13 SETS ARQUITECTONICOS 2K DE LAS 5 SALAS ---
    # 1. Sala 1 Casa Abandonada: Piso de tablones envejecidos con polvo y rastro sutil
    wf_d = m_wfloor["d"] * np.array([0.80, 0.72, 0.64], dtype=np.float32) * (0.78 + 0.28 * grime_a[..., None])
    wf_d = wf_d * (1.0 - blood_sp[..., None] * 0.42) + np.array([0.14, 0.02, 0.015], dtype=np.float32) * (blood_sp[..., None] * 0.42)
    outputs["T_House_WoodFloor"] = (
        np.clip(wf_d, 0.0, 1.0),
        _blend_normals(m_wfloor["n"], m_wood["n"], 0.25),
        np.stack([
            np.clip(m_wfloor["ao"] * (0.85 + 0.15 * grime_a), 0.28, 1.0),
            np.clip(m_wfloor["r"] * (1.0 - blood_sp * 0.45), 0.22, 0.94),
            np.full((res, res), 0.03, dtype=np.float32),
        ], axis=-1),
    )

    # 2. Sala 1 Casa Abandonada: Pared de yeso agrietado con humedad
    damp = np.clip((0.52 - grime_b) * 2.4, 0.0, 1.0)
    wp_d = m_plast["d"] * np.array([0.84, 0.82, 0.74], dtype=np.float32) * (1.0 - damp[..., None] * 0.34) + \
           m_cwall["d"] * np.array([0.45, 0.42, 0.36], dtype=np.float32) * (damp[..., None] * 0.28)
    outputs["T_House_WallPlaster"] = (
        np.clip(wp_d, 0.0, 1.0),
        _blend_normals(m_plast["n"], m_cwall["n"], 0.38),
        np.stack([
            np.minimum(m_plast["ao"], m_cwall["ao"] * 0.96 + 0.04),
            np.clip(m_plast["r"] * (1.0 - damp * 0.22), 0.38, 0.96),
            np.full((res, res), 0.02, dtype=np.float32),
        ], axis=-1),
    )

    # 3. Sala 1 Techo de vigas/madera vieja
    wr_d = (0.65 * m_wfloor["d"] + 0.35 * m_wood["d"]) * np.array([0.58, 0.48, 0.40], dtype=np.float32)
    outputs["T_House_WoodRoof"] = (
        np.clip(wr_d, 0.0, 1.0),
        _blend_normals(m_wfloor["n"], m_wood["n"], 0.45),
        np.stack([m_wfloor["ao"], np.clip(m_wfloor["r"] * 1.04, 0.42, 0.95), np.full((res, res), 0.02, dtype=np.float32)], axis=-1),
    )

    # 4. Piso Industrial de Concreto Manchado (Almacen / Pasillos / BioLab sucio)
    puddle = np.clip((grime_a - 0.66) * 3.4, 0.0, 1.0)
    fc_d = m_cfloor["d"] * np.array([0.82, 0.82, 0.80], dtype=np.float32) * (1.0 - puddle[..., None] * 0.26)
    outputs["T_Floor_Concrete"] = (
        np.clip(fc_d, 0.0, 1.0),
        _blend_normals(m_cfloor["n"], m_rock["n"], 0.22),
        np.stack([
            m_cfloor["ao"],
            np.clip(m_cfloor["r"] * (1.0 - puddle * 0.62) + puddle * 0.14, 0.14, 0.94),
            np.full((res, res), 0.04, dtype=np.float32),
        ], axis=-1),
    )

    # 5. Muro de Concreto Armado Brutalista (Almacen / Turbina / Arena)
    rust_streak = np.clip((grime_b - 0.64) * 3.0, 0.0, 1.0)
    wc_d = m_cwall["d"] * np.array([0.84, 0.83, 0.80], dtype=np.float32) * (1.0 - rust_streak[..., None] * 0.28) + \
           m_rust["d"] * np.array([0.62, 0.38, 0.28], dtype=np.float32) * (rust_streak[..., None] * 0.28)
    outputs["T_Wall_Concrete"] = (
        np.clip(wc_d, 0.0, 1.0),
        _blend_normals(m_cwall["n"], m_rust["n"], 0.25),
        np.stack([
            m_cwall["ao"],
            np.clip(m_cwall["r"], 0.35, 0.95),
            np.clip(0.03 + rust_streak * 0.12, 0.02, 0.30),
        ], axis=-1),
    )

    # 6. Sala 3 BioLab: Piso de baldosa ceramica de laboratorio con juntas nitidas
    bio_spill = np.clip((_periodic_fbm(res, 5, 4, rng) - 0.70) * 3.5, 0.0, 1.0)
    lt_d = m_ltile["d"] * np.array([0.86, 0.92, 0.90], dtype=np.float32) * (1.0 - bio_spill[..., None] * 0.30) + \
           np.array([0.14, 0.36, 0.26], dtype=np.float32) * (bio_spill[..., None] * 0.30)
    outputs["T_Lab_CleanFloor"] = (
        np.clip(lt_d, 0.0, 1.0),
        m_ltile["n"],
        np.stack([
            m_ltile["ao"],
            np.clip(m_ltile["r"] * 0.72 * (1.0 - bio_spill * 0.45), 0.12, 0.78),
            np.clip(m_ltile["m"], 0.04, 0.25),
        ], axis=-1),
    )

    # 7. Sala 3 BioLab: Paneles modulares de pared limpios con biseles metalicos
    lp_d = 0.68 * (m_mpanel["d"] * np.array([0.88, 0.93, 0.92], dtype=np.float32)) + 0.32 * m_poly["d"]
    outputs["T_Lab_PanelWall"] = (
        np.clip(lp_d, 0.0, 1.0),
        _blend_normals(m_mpanel["n"], m_poly["n"], 0.25),
        np.stack([
            m_mpanel["ao"],
            np.clip(m_mpanel["r"] * 0.78, 0.18, 0.72),
            np.clip(m_mpanel["m"] * 0.55 + 0.15, 0.12, 0.85),
        ], axis=-1),
    )

    # 8. Sala 4 Turbina: Piso de placa diamantada de acero industrial
    mf_wear = np.clip((grime_a - 0.55) * 2.5, 0.0, 1.0)
    mf_d = m_mfloor["d"] * np.array([0.78, 0.82, 0.86], dtype=np.float32) * (1.0 - mf_wear[..., None] * 0.22) + \
           m_rust["d"] * np.array([0.55, 0.32, 0.24], dtype=np.float32) * (mf_wear[..., None] * 0.22)
    outputs["T_Floor_Metal"] = (
        np.clip(mf_d, 0.0, 1.0),
        _blend_normals(m_mfloor["n"], m_worn["n"], 0.30),
        np.stack([
            m_mfloor["ao"],
            np.clip(m_mfloor["r"] * 0.88, 0.16, 0.84),
            np.clip(m_mfloor["m"] * (1.0 - mf_wear * 0.35), 0.38, 0.98),
        ], axis=-1),
    )

    # 9. Paneles de Techo Industrial (BioLab, Turbina, Reactor)
    cp_d = m_mpanel["d"] * np.array([0.72, 0.75, 0.78], dtype=np.float32)
    outputs["T_Ceiling_Panel"] = (
        np.clip(cp_d, 0.0, 1.0),
        m_mpanel["n"],
        np.stack([
            m_mpanel["ao"],
            np.clip(m_mpanel["r"] * 0.90, 0.22, 0.86),
            np.clip(m_mpanel["m"] * 0.75 + 0.15, 0.18, 0.95),
        ], axis=-1),
    )

    # 10. Sala 5 Reactor del Jefe Final: Piso blindado pesado con hollin termico y oxido
    scorch = np.clip((grime_b - 0.56) * 2.6, 0.0, 1.0)
    rf_d = m_mfloor["d"] * np.array([0.52, 0.50, 0.54], dtype=np.float32) * (1.0 - scorch[..., None] * 0.38) + \
           m_rust["d"] * np.array([0.64, 0.26, 0.20], dtype=np.float32) * (scorch[..., None] * 0.38)
    outputs["T_Reactor_Floor"] = (
        np.clip(rf_d, 0.0, 1.0),
        _blend_normals(m_mfloor["n"], m_rust["n"], 0.35),
        np.stack([
            np.minimum(m_mfloor["ao"], m_rust["ao"]),
            np.clip(m_mfloor["r"] * 0.85, 0.16, 0.82),
            np.clip(0.84 - scorch * 0.38, 0.30, 0.96),
        ], axis=-1),
    )

    # 11. Sala 5 Reactor del Jefe Final: Muros y Pilares de acero oscuro acorazado
    rw_d = (0.62 * m_mpanel["d"] + 0.38 * m_dark["d"]) * np.array([0.56, 0.54, 0.58], dtype=np.float32)
    rw_d = rw_d * (1.0 - scorch[..., None] * 0.30) + m_rust["d"] * np.array([0.62, 0.24, 0.18], dtype=np.float32) * (scorch[..., None] * 0.30)
    outputs["T_Reactor_Wall"] = (
        np.clip(rw_d, 0.0, 1.0),
        _blend_normals(m_mpanel["n"], m_dark["n"], 0.45),
        np.stack([
            m_mpanel["ao"],
            np.clip(m_mpanel["r"] * 0.88, 0.18, 0.84),
            np.clip(0.82 - scorch * 0.32, 0.32, 0.96),
        ], axis=-1),
    )

    # 12. Acero Pesado de Puertas de Seguridad
    ds_d = (0.55 * m_mpanel["d"] + 0.45 * m_worn["d"]) * np.array([0.68, 0.72, 0.76], dtype=np.float32)
    outputs["T_Door_Steel"] = (
        np.clip(ds_d, 0.0, 1.0),
        _blend_normals(m_mpanel["n"], m_worn["n"], 0.45),
        np.stack([
            m_mpanel["ao"],
            np.clip(m_worn["r"] * 0.90, 0.16, 0.80),
            np.clip(0.85 * m_worn["m"] + 0.12, 0.65, 0.98),
        ], axis=-1),
    )

    # 13. Franjas Industriales de Peligro 2K (Pintura amarilla/negra descascarada sobre acero cepillado!)
    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32),
                         np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32), indexing="ij")
    stripe_phase = ((xx + yy) * 8.0) % 1.0
    stripe_mask = np.clip((np.abs(stripe_phase - 0.5) - 0.25) * 48.0 + 0.5, 0.0, 1.0)
    chip_mask = np.clip((grime_a - 0.63) * 3.8, 0.0, 1.0)
    paint_col = stripe_mask[..., None] * np.array([0.92, 0.70, 0.08], dtype=np.float32) + \
                (1.0 - stripe_mask[..., None]) * np.array([0.10, 0.10, 0.11], dtype=np.float32)
    paint_col *= (0.76 + 0.30 * np.mean(m_poly["d"], axis=-1, keepdims=True))
    hz_d = paint_col * (1.0 - chip_mask[..., None]) + m_worn["d"] * chip_mask[..., None]
    hz_h = (1.0 - chip_mask) * 0.5 + stripe_mask * 0.08
    outputs["T_Hazard_Stripe"] = (
        np.clip(hz_d, 0.0, 1.0),
        _blend_normals(_blend_normals(m_worn["n"], m_poly["n"], 0.40), _height_to_normal(hz_h, 2.5), 0.45),
        np.stack([
            m_worn["ao"],
            np.clip(0.46 * (1.0 - chip_mask) + m_worn["r"] * chip_mask, 0.16, 0.86),
            np.clip(0.06 * (1.0 - chip_mask) + 0.90 * chip_mask, 0.04, 0.96),
        ], axis=-1),
    )

    # --- B. 8 SETS PBR 2K PARA PROPS, LLAVE, DROPS, BARRAS 3D Y EFECTOS ---
    # 14. T_Concrete_Stone (Escombros, barricadas, muros rotos y brechas)
    cs_d = 0.65 * m_cstone["d"] + 0.35 * m_rock["d"]
    outputs["T_Concrete_Stone"] = (
        np.clip(cs_d * np.array([0.84, 0.82, 0.78], dtype=np.float32), 0.0, 1.0),
        _blend_normals(m_cstone["n"], m_rock["n"], 0.45),
        np.stack([
            np.minimum(m_cstone["ao"], m_rock["ao"]),
            np.clip(0.55 * m_cstone["r"] + 0.45 * m_rock["r"], 0.42, 0.96),
            np.full((res, res), 0.02, dtype=np.float32),
        ], axis=-1),
    )

    # 15. T_Gold_Bullion (Oro forjado 24K grabado para SM_RoomKey y SM_Drop_Points!)
    fine_etch = 0.5 + 0.5 * np.sin(xx * math.tau * 24.0) * np.cos(yy * math.tau * 24.0)
    gb_d = m_brass["d"] * np.array([1.18, 0.94, 0.36], dtype=np.float32) * (0.90 + 0.14 * fine_etch[..., None])
    outputs["T_Gold_Bullion"] = (
        np.clip(gb_d, 0.0, 1.0),
        _blend_normals(m_brass["n"], _height_to_normal(fine_etch, 1.6), 0.35),
        np.stack([
            m_brass["ao"],
            np.clip(m_brass["r"] * 0.62, 0.12, 0.48),
            np.full((res, res), 0.96, dtype=np.float32),
        ], axis=-1),
    )

    # 16. T_Med_Polymer (Polimero medico tactico con micro-trama para Botiquin / Placas limpias)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * math.tau * 48.0) * np.sin((xx - yy) * math.tau * 48.0)
    mp_d = m_poly["d"] * 0.45 + 0.52 + 0.03 * weave[..., None]
    outputs["T_Med_Polymer"] = (
        np.clip(mp_d, 0.0, 1.0),
        _blend_normals(m_poly["n"], _height_to_normal(weave, 1.4), 0.35),
        np.stack([
            m_poly["ao"],
            np.clip(m_poly["r"] * 0.68, 0.18, 0.62),
            np.full((res, res), 0.06, dtype=np.float32),
        ], axis=-1),
    )

    # 17. T_Shield_Hex (Blindaje reactivo hexagonal de carbono-titanio para Drop Escudo y Lentes!)
    # Malla hexagonal matematica real en 2K!
    hx = xx * 18.0
    hy = yy * 18.0 * (2.0 / math.sqrt(3.0))
    # Distancia al borde hexagonal mas cercano
    q1 = np.abs((hx % 1.0) - 0.5)
    q2 = np.abs(((hx * 0.5 + hy * 0.8660254) % 1.0) - 0.5)
    q3 = np.abs(((hx * 0.5 - hy * 0.8660254) % 1.0) - 0.5)
    hex_edge = np.minimum(np.minimum(q1, q2), q3)
    hex_cell = np.clip((hex_edge - 0.055) * 28.0, 0.0, 1.0)
    sh_d = hex_cell[..., None] * (m_dark["d"] * np.array([0.28, 0.72, 0.98], dtype=np.float32) + 0.08) + \
           (1.0 - hex_cell[..., None]) * np.array([0.55, 0.94, 1.00], dtype=np.float32)
    outputs["T_Shield_Hex"] = (
        np.clip(sh_d, 0.0, 1.0),
        _blend_normals(m_dark["n"], _height_to_normal(hex_cell, 4.2), 0.75),
        np.stack([
            np.clip(0.55 + 0.45 * hex_cell, 0.45, 1.0),
            np.clip(0.16 + 0.24 * (1.0 - hex_cell) + m_dark["r"] * 0.20, 0.12, 0.58),
            np.clip(0.78 * hex_cell + 0.15, 0.15, 0.95),
        ], axis=-1),
    )

    # 18. T_Skin_Glove (Tejido tactico Nomex/cuero perforado para guantes FPS)
    perf = np.clip(np.sin(xx * math.tau * 64.0) * np.sin(yy * math.tau * 64.0), -1.0, 1.0) * 0.5 + 0.5
    gl_d = m_leath["d"] * np.array([0.36, 0.35, 0.38], dtype=np.float32) * (0.85 + 0.20 * perf[..., None])
    outputs["T_Skin_Glove"] = (
        np.clip(gl_d, 0.0, 1.0),
        _blend_normals(m_leath["n"], _height_to_normal(perf, 2.2), 0.45),
        np.stack([
            np.clip(m_leath["ao"] * (0.80 + 0.20 * perf), 0.35, 1.0),
            np.clip(m_leath["r"] * 0.95, 0.35, 0.88),
            np.full((res, res), 0.05, dtype=np.float32),
        ], axis=-1),
    )

    # 19. T_FX_Ballistic (Cobre/laton supersonico estriado para balas 3D, trazadoras y fogonazos)
    rifling = 0.5 + 0.5 * np.sin((yy * 32.0 + xx * 4.0) * math.tau)
    bal_d = m_brass["d"] * np.array([1.15, 0.78, 0.42], dtype=np.float32) * (0.86 + 0.22 * rifling[..., None])
    outputs["T_FX_Ballistic"] = (
        np.clip(bal_d, 0.0, 1.0),
        _blend_normals(m_brass["n"], _height_to_normal(rifling, 2.0), 0.45),
        np.stack([
            m_brass["ao"],
            np.clip(m_brass["r"] * 0.55, 0.10, 0.42),
            np.full((res, res), 0.94, dtype=np.float32),
        ], axis=-1),
    )

    # 20. T_Blood_Visceral (Sangre arterial coagulada brillante 2K para impactos 3D y charcos)
    clot = _periodic_fbm(res, 8, 4, rng)
    bl_lum = np.mean(0.5 * m_rock["d"] + 0.5 * m_leath["d"], axis=-1, keepdims=True)
    bl_d = np.concatenate([
        0.16 + bl_lum * 0.52 + clot[..., None] * 0.12,
        0.008 + bl_lum * 0.045,
        0.008 + bl_lum * 0.040,
    ], axis=-1)
    outputs["T_Blood_Visceral"] = (
        np.clip(bl_d, 0.0, 1.0),
        _blend_normals(m_rock["n"], m_leath["n"], 0.55),
        np.stack([
            np.clip(m_rock["ao"], 0.45, 1.0),
            np.clip(0.10 + clot * 0.22, 0.09, 0.36),
            np.full((res, res), 0.06, dtype=np.float32),
        ], axis=-1),
    )

    # 21. T_UI_EnemyBar (Textura PBR 3D segmentada con bisel cristalino para barras flotantes de Zombis/Perros!)
    seg_x = (xx * 10.0) % 1.0
    seg_gap = np.clip((np.minimum(seg_x, 1.0 - seg_x) - 0.045) * 45.0, 0.0, 1.0)
    bar_bevel_y = np.sin(np.clip(yy, 0.0, 1.0) * math.pi)
    eb_h = seg_gap * (0.65 + 0.35 * bar_bevel_y)
    eb_d = (0.28 + 0.72 * seg_gap[..., None]) * (0.65 + 0.42 * bar_bevel_y[..., None]) * np.ones((1, 1, 3), dtype=np.float32)
    outputs["T_UI_EnemyBar"] = (
        np.clip(eb_d, 0.0, 1.0),
        _height_to_normal(eb_h, 3.6),
        np.stack([
            np.clip(0.45 + 0.55 * seg_gap, 0.35, 1.0),
            np.clip(0.16 + 0.38 * (1.0 - seg_gap), 0.12, 0.65),
            np.full((res, res), 0.18, dtype=np.float32),
        ], axis=-1),
    )

    # Guardar los 21 sets (63 mapas PNG 2048x2048) y actualizar manifiestos
    man_v3_path = os.path.join(TEX_OUT_DIR, "textures_v3_polish_manifest.json")
    manifest = {}
    if os.path.exists(man_v3_path):
        try:
            with open(man_v3_path, "r", encoding="utf-8") as rf:
                manifest.update(json.load(rf))
        except Exception:
            pass

    for base_name, (d_arr, n_arr, orm_arr) in outputs.items():
        d_f = f"{base_name}_D.png"
        n_f = f"{base_name}_N.png"
        o_f = f"{base_name}_ORM.png"
        _write_png_fast(d_arr, os.path.join(TEX_OUT_DIR, d_f))
        _write_png_fast(n_arr, os.path.join(TEX_OUT_DIR, n_f))
        _write_png_fast(orm_arr, os.path.join(TEX_OUT_DIR, o_f))
        manifest[d_f] = "tiling_albedo"
        manifest[n_f] = "tiling_normal"
        manifest[o_f] = "tiling_orm"
        print(f"[2K Room/Prop PBR OK] {base_name} (2048x2048 D+N+ORM)")

    with open(man_v3_path, "w", encoding="utf-8") as wf:
        json.dump(manifest, wf, indent=2)
    print(f"[Fase 2 PBR] {len(outputs)} sets (63 texturas 2048x2048) exportados y registrados.")


# =============================================================================
# C. GENERADOR DE TEXTURAS UI HD (RGBA SUPERSAMPLED) PARA VIDA, ESCUDO Y HUD
# =============================================================================
def _sd_chamfer_rect(x, y, cx, cy, hw, hh, ch):
    dx = np.abs(x - cx) - hw
    dy = np.abs(y - cy) - hh
    outside = np.maximum(dx, dy)
    diag = (dx + dy + ch) * 0.70710678
    return np.maximum(outside, diag)


def build_hd_ui_textures():
    os.makedirs(TEX_OUT_DIR, exist_ok=True)

    # 1. T_UI_HPFrame.png (1024x320 RGBA): Chasis tactico biselado en fibra de carbono + borde metalico + rieles neon
    w, h = 1024, 320
    yy, xx = np.meshgrid(np.arange(h, dtype=np.float32), np.arange(w, dtype=np.float32), indexing="ij")
    sd = _sd_chamfer_rect(xx, yy, w * 0.5, h * 0.5, w * 0.5 - 6.0, h * 0.5 - 6.0, 26.0)
    alpha = np.clip(1.0 - sd * 0.65, 0.0, 1.0)
    border_outer = np.clip(1.0 - np.abs(sd + 3.0) * 0.38, 0.0, 1.0)
    border_inner = np.clip(1.0 - np.abs(sd + 11.0) * 0.45, 0.0, 1.0)
    carbon = 0.5 + 0.5 * np.sin((xx + yy) * 0.65) * np.sin((xx - yy) * 0.65)
    grad_y = 1.0 - (yy / h) * 0.35
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[..., 0] = (0.045 + 0.018 * carbon) * grad_y
    rgb[..., 1] = (0.062 + 0.022 * carbon) * grad_y
    rgb[..., 2] = (0.088 + 0.028 * carbon) * grad_y
    # Divisor horizontal sutil entre seccion Vida (arriba) y Escudo (abajo)
    div_line = np.exp(-((yy - h * 0.58) ** 2) / 5.0) * np.clip((xx - 48.0) / 30.0, 0.0, 1.0) * np.clip((w - 36.0 - xx) / 30.0, 0.0, 1.0)
    # Acento izquierdo verde bio arriba y cian escudo abajo
    left_bar_hp = np.clip(1.0 - np.abs(xx - 15.0) * 0.22, 0.0, 1.0) * ((yy > 28.0) & (yy < h * 0.54)).astype(np.float32)
    left_bar_sh = np.clip(1.0 - np.abs(xx - 15.0) * 0.22, 0.0, 1.0) * ((yy > h * 0.62) & (yy < h - 28.0)).astype(np.float32)
    rgb += border_outer[..., None] * np.array([0.34, 0.46, 0.58], dtype=np.float32)
    rgb += border_inner[..., None] * np.array([0.14, 0.24, 0.32], dtype=np.float32) * 0.65
    rgb += div_line[..., None] * np.array([0.18, 0.32, 0.42], dtype=np.float32) * 0.75
    rgb += left_bar_hp[..., None] * np.array([0.22, 0.95, 0.48], dtype=np.float32) * 0.85
    rgb += left_bar_sh[..., None] * np.array([0.18, 0.78, 1.00], dtype=np.float32) * 0.85
    rgba = np.concatenate([np.clip(rgb, 0.0, 1.0), alpha[..., None] * 0.94], axis=-1)
    _write_png_fast(rgba, os.path.join(TEX_OUT_DIR, "T_UI_HPFrame.png"))

    # 2. T_UI_BarSegmented.png (1024x128 RGBA): Overlay cristalino de 20 celdas con reflejo superior especular y bisel oscuro
    w, h = 1024, 128
    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, h, dtype=np.float32), np.linspace(0.0, 1.0, w, dtype=np.float32), indexing="ij")
    cell_u = (xx * 20.0) % 1.0
    gap = np.clip(1.0 - (np.minimum(cell_u, 1.0 - cell_u) / 0.055), 0.0, 1.0)
    major_tick = np.clip(1.0 - (np.minimum((xx * 4.0) % 1.0, 1.0 - ((xx * 4.0) % 1.0)) / 0.016), 0.0, 1.0)
    top_gloss = np.exp(-((yy - 0.20) ** 2) / 0.018) * (1.0 - gap)
    bot_shade = np.clip((yy - 0.68) / 0.32, 0.0, 1.0) * (1.0 - gap)
    frame_edge = np.clip(np.maximum(1.0 - yy / 0.09, (yy - 0.91) / 0.09), 0.0, 1.0)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb += top_gloss[..., None] * np.array([1.0, 1.0, 1.0], dtype=np.float32) * 0.95
    rgb += frame_edge[..., None] * np.array([0.75, 0.88, 0.98], dtype=np.float32) * 0.55
    a_seg = np.clip(gap * 0.82 + major_tick * 0.25 + top_gloss * 0.36 + bot_shade * 0.42 + frame_edge * 0.58, 0.0, 0.95)
    # Donde hay gap o sombra inferior oscurecemos, donde hay gloss iluminamos
    dark_w = np.clip(gap + bot_shade * 0.8, 0.0, 1.0)
    rgb = rgb * (1.0 - dark_w[..., None] * 0.88) + np.array([0.02, 0.03, 0.05], dtype=np.float32) * (dark_w[..., None] * 0.88)
    _write_png_fast(np.concatenate([np.clip(rgb, 0.0, 1.0), a_seg[..., None]], axis=-1), os.path.join(TEX_OUT_DIR, "T_UI_BarSegmented.png"))

    # 3. T_UI_ShieldBarHex.png (1024x96 RGBA): Overlay hexagonal energetico exclusivo para la barra de Escudo!
    w, h = 1024, 96
    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, h, dtype=np.float32), np.linspace(0.0, 1.0, w, dtype=np.float32), indexing="ij")
    hx = xx * 26.0
    hy = yy * 2.4
    q1 = np.abs((hx % 1.0) - 0.5)
    q2 = np.abs(((hx * 0.5 + hy * 0.866) % 1.0) - 0.5)
    q3 = np.abs(((hx * 0.5 - hy * 0.866) % 1.0) - 0.5)
    hedge = np.clip(1.0 - np.minimum(np.minimum(q1, q2), q3) / 0.08, 0.0, 1.0)
    seg10 = np.clip(1.0 - np.minimum((xx * 10.0) % 1.0, 1.0 - ((xx * 10.0) % 1.0)) / 0.035, 0.0, 1.0)
    gloss = np.exp(-((yy - 0.22) ** 2) / 0.02)
    rgb_s = hedge[..., None] * np.array([0.55, 0.92, 1.00], dtype=np.float32) * 0.75 + \
            gloss[..., None] * np.array([0.90, 0.98, 1.00], dtype=np.float32) * 0.85
    rgb_s = rgb_s * (1.0 - seg10[..., None] * 0.90)
    a_sh = np.clip(hedge * 0.42 + seg10 * 0.85 + gloss * 0.34, 0.0, 0.94)
    _write_png_fast(np.concatenate([np.clip(rgb_s, 0.0, 1.0), a_sh[..., None]], axis=-1), os.path.join(TEX_OUT_DIR, "T_UI_ShieldBarHex.png"))

    # 4. T_UI_BioMonitorIcon.png (256x256 RGBA): Icono nitido de pulso ECG + cruz medica biselada
    s = 256
    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, s, dtype=np.float32), np.linspace(-1.0, 1.0, s, dtype=np.float32), indexing="ij")
    rr = np.sqrt(xx * xx + yy * yy)
    ring = np.clip(1.0 - np.abs(rr - 0.84) * 18.0, 0.0, 1.0)
    bg_disc = np.clip((0.84 - rr) * 16.0, 0.0, 1.0)
    cross_h = (np.abs(xx) < 0.52) & (np.abs(yy) < 0.18)
    cross_v = (np.abs(yy) < 0.52) & (np.abs(xx) < 0.18)
    cross = np.clip((cross_h | cross_v).astype(np.float32), 0.0, 1.0)
    # Onda ECG brillante atravesando el centro
    ecg_y = (
        -0.42 * np.exp(-((xx + 0.08) / 0.075) ** 2)
        + 0.34 * np.exp(-((xx - 0.06) / 0.065) ** 2)
        - 0.16 * np.exp(-((xx - 0.20) / 0.08) ** 2)
    )
    ecg_line = np.clip(1.0 - np.abs(yy - ecg_y) * 22.0, 0.0, 1.0) * (np.abs(xx) < 0.76).astype(np.float32)
    rgb_b = bg_disc[..., None] * np.array([0.05, 0.18, 0.11], dtype=np.float32) + \
            cross[..., None] * np.array([0.20, 0.72, 0.42], dtype=np.float32) * 0.55 + \
            ring[..., None] * np.array([0.45, 1.00, 0.66], dtype=np.float32) + \
            ecg_line[..., None] * np.array([0.85, 1.00, 0.90], dtype=np.float32)
    a_b = np.clip(bg_disc * 0.78 + ring + ecg_line + cross * 0.5, 0.0, 1.0)
    _write_png_fast(np.concatenate([np.clip(rgb_b, 0.0, 1.0), a_b[..., None]], axis=-1), os.path.join(TEX_OUT_DIR, "T_UI_BioMonitorIcon.png"))

    # 5. T_UI_ShieldHexIcon.png (256x256 RGBA): Escudo hexagonal doble de alta definicion
    ang = np.arctan2(yy, xx)
    hex_r = rr * np.cos(((ang + math.pi / 6.0) % (math.pi / 3.0)) - math.pi / 6.0) / 0.8660254
    h_outer = np.clip(1.0 - np.abs(hex_r - 0.82) * 18.0, 0.0, 1.0)
    h_inner = np.clip(1.0 - np.abs(hex_r - 0.52) * 20.0, 0.0, 1.0)
    h_fill = np.clip((0.82 - hex_r) * 16.0, 0.0, 1.0)
    h_core = np.clip((0.30 - hex_r) * 18.0, 0.0, 1.0)
    rgb_si = h_fill[..., None] * np.array([0.04, 0.16, 0.28], dtype=np.float32) + \
             h_outer[..., None] * np.array([0.38, 0.88, 1.00], dtype=np.float32) + \
             h_inner[..., None] * np.array([0.24, 0.72, 0.98], dtype=np.float32) * 0.85 + \
             h_core[..., None] * np.array([0.75, 0.96, 1.00], dtype=np.float32)
    a_si = np.clip(h_fill * 0.76 + h_outer + h_inner + h_core, 0.0, 1.0)
    _write_png_fast(np.concatenate([np.clip(rgb_si, 0.0, 1.0), a_si[..., None]], axis=-1), os.path.join(TEX_OUT_DIR, "T_UI_ShieldHexIcon.png"))

    # 6. T_UI_PanelBg.png (768x280 RGBA) y T_UI_WeaponSlotCard.png (512x192 RGBA) biselados nitidos
    for fname, pw, ph, ch_sz, ac_col in (
        ("T_UI_PanelBg.png", 768, 280, 22.0, (0.32, 0.52, 0.68)),
        ("T_UI_WeaponSlotCard.png", 512, 192, 16.0, (0.38, 0.68, 0.52)),
    ):
        py, px = np.meshgrid(np.arange(ph, dtype=np.float32), np.arange(pw, dtype=np.float32), indexing="ij")
        psd = _sd_chamfer_rect(px, py, pw * 0.5, ph * 0.5, pw * 0.5 - 4.0, ph * 0.5 - 4.0, ch_sz)
        pa = np.clip(1.0 - psd * 0.7, 0.0, 1.0)
        pbrd = np.clip(1.0 - np.abs(psd + 2.5) * 0.42, 0.0, 1.0)
        pgrid = 0.5 + 0.5 * np.sin((px + py) * 0.55) * np.sin((px - py) * 0.55)
        prgb = (0.06 + 0.02 * pgrid[..., None]) * np.array([0.85, 0.92, 1.0], dtype=np.float32) + \
               pbrd[..., None] * np.array(ac_col, dtype=np.float32)
        _write_png_fast(np.concatenate([np.clip(prgb, 0.0, 1.0), pa[..., None] * 0.92], axis=-1), os.path.join(TEX_OUT_DIR, fname))

    print("[HD UI Textures] T_UI_HPFrame, T_UI_BarSegmented, T_UI_ShieldBarHex, iconos y paneles HD listos.")


if __name__ == "__main__":
    slots = download_slot_sets()
    build_room_and_prop_2k_pbr(slots, res=2048)
    build_hd_ui_textures()
