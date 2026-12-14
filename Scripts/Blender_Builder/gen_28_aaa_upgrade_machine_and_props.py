# -*- coding: utf-8 -*-
"""
gen_28_aaa_upgrade_machine_and_props.py
Ejecutado en Blender 4.2 LTS (--background --python):
1. Reconstruye en Alta Definicion AAA (HDMeshBuilder) la Maquina Mejoradora de Armas de 3000 PTS
   (SM_Prop_UpgradeMachine.fbx) manteniendo EXACTAMENTE las mismas dimensiones de huella (X: +-0.46m, Y: +-0.88m, Z: 0..2.24m)
   para encajar limpia en Sala 3 y Sala 4:
   - Chasis blindado biselado con paneles remachados y rejillas de ventilacion
   - Dos torres laterales con bobinas de contencion de plasma cian, anillos de cobre/oro forjado y espirales inductoras
   - Yunque magnetico central con cuna holografica y soportes dorados donde levita el arma mejorada
   - Arco superior industrial con placa luminosa de forja elite y tuberia presurizada
2. Construye en 2048x2048 los nuevos sets PBR escaneados (AmbientCG + Poly Haven CC0, sin doble-gamma!) para:
   - Caja de Armas '?' (SM_WeaponCrate_Body/Lid): madera militar con veta profunda, acero remachado y oro bruñido
   - Maquina Mejoradora 3000 PTS: acero carbono forjado + paneles hexagonales cian-dorado
   - Objetos del Mundo: barriles explosivos rojos con pintura descascarada y oxido, muebles/sofas con tapiceria rasgada,
     mesas/libreros/ventanas tapiadas con tablones envejecidos, placas metalicas remachadas para puertas/estanterias/jaulas.
"""
import os
import sys
import math
import struct
import zlib
import bpy
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
STAGING_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")
PBR_LIB_DIR = os.path.join(SCRIPT_DIR, "pbr_library")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_utils as bu
import hd_aaa_builder as hd

bu.PALETTE.update({
    "Mat_Forge_Chassis":   {"color": (0.14, 0.16, 0.20, 1.0), "metallic": 0.85, "roughness": 0.36},
    "Mat_Forge_Core":      {"color": (0.12, 0.88, 1.00, 1.0), "metallic": 0.25, "roughness": 0.18},
    "Mat_Sign_EmblemGold": {"color": (0.96, 0.76, 0.22, 1.0), "metallic": 0.90, "roughness": 0.26},
    "Mat_BioTank_Glow":    {"color": (0.18, 0.96, 0.72, 1.0), "metallic": 0.12, "roughness": 0.16},
})


def build_hd_upgrade_machine():
    """SM_Prop_UpgradeMachine AAA (X: -0.46..+0.46m, Y: -0.88..+0.88m, Z: 0..2.24m)."""
    os.makedirs(STAGING_DIR, exist_ok=True)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Prop_UpgradeMachine")

    # 1. Plataforma base blindada con chaflanes, 4 anclajes de suelo y borde dorado luminoso
    b.add_beveled_box((0.0, 0.0, 0.085), (0.92, 1.78, 0.17), "Mat_Forge_Chassis", bevel_width=0.018, bevel_segments=3)
    b.add_beveled_box((0.0, 0.0, 0.195), (0.82, 1.66, 0.06), "Mat_Steel_Worn", bevel_width=0.010, bevel_segments=2)
    b.add_beveled_box((0.45, 0.0, 0.09), (0.045, 1.66, 0.075), "Mat_Sign_EmblemGold", bevel_width=0.008)
    for fx in (-0.42, 0.42):
        for fy in (-0.82, 0.82):
            b.add_cylinder_hd((fx, fy, 0.045), 0.055, 0.065, 0.09, "Mat_Steel_Dark", segments=16)

    # 2. Pedestal central de forja + consola frontal inclinada + nucleo energetico cian-dorado
    b.add_beveled_box((-0.05, 0.0, 0.58), (0.72, 1.50, 0.74), "Mat_Forge_Chassis", bevel_width=0.020, bevel_segments=3)
    # Panel frontal con marco de oro forjado + rejilla de nucleo + pantalla holografica inclinada
    b.add_beveled_box((0.325, 0.0, 0.57), (0.05, 1.32, 0.56), "Mat_Sign_EmblemGold", bevel_width=0.010, bevel_segments=2)
    b.add_beveled_box((0.348, 0.0, 0.57), (0.036, 1.16, 0.40), "Mat_Forge_Core", bevel_width=0.006)
    # 5 costillas horizontales de proteccion delante del nucleo frontal
    for gz in (0.43, 0.50, 0.57, 0.64, 0.71):
        b.add_beveled_box((0.372, 0.0, gz), (0.020, 1.20, 0.022), "Mat_Steel_Dark", bevel_width=0.004)
    # Botones tactiles / calibradores dorados en el borde de la mesa de forja
    for by in (-0.36, -0.18, 0.0, 0.18, 0.36):
        b.add_cylinder_hd((0.33, by, 0.96), 0.032, 0.032, 0.036, "Mat_Sign_EmblemGold", segments=16)

    # 3. Cuna magnetica levitadora de armas (Z = 0.96..1.14) con 2 emisores cian y 2 mordazas doradas
    b.add_beveled_box((0.02, 0.0, 0.965), (0.50, 1.16, 0.06), "Mat_Steel_Worn", bevel_width=0.008)
    b.add_beveled_box((0.02, 0.0, 1.002), (0.38, 1.02, 0.028), "Mat_Forge_Core", bevel_width=0.005)
    for my in (-0.44, 0.44):
        b.add_beveled_box((0.02, my, 1.075), (0.26, 0.10, 0.15), "Mat_Sign_EmblemGold", bevel_width=0.010, bevel_segments=2)
        b.add_cylinder_hd((0.02, my * 0.78, 1.06), 0.042, 0.030, 0.10, "Mat_Forge_Core", segments=18, rot_deg=(0.0, 0.0, 0.0))

    # 4. Dos torres laterales blindadas con tubos de plasma, anillos inductores de oro y conductos traseros
    for sy in (-0.70, 0.70):
        b.add_beveled_box((-0.14, sy, 1.50), (0.44, 0.30, 1.16), "Mat_Forge_Chassis", bevel_width=0.018, bevel_segments=3)
        # Base y capuchon metalico del tubo de plasma
        b.add_cylinder_hd((0.08, sy, 1.02), 0.165, 0.155, 0.10, "Mat_Steel_Worn", segments=24)
        b.add_cylinder_hd((0.08, sy, 1.98), 0.155, 0.165, 0.10, "Mat_Steel_Worn", segments=24)
        # Tubo principal de plasma cian
        b.add_cylinder_hd((0.08, sy, 1.50), 0.125, 0.125, 0.88, "Mat_Forge_Core", segments=24)
        # 5 anillos dorados inductores alrededor de cada bobina + 3 varillas protectoras verticales
        for rz in (1.14, 1.32, 1.50, 1.68, 1.86):
            b.add_cylinder_hd((0.08, sy, rz), 0.158, 0.158, 0.042, "Mat_Sign_EmblemGold", segments=24)
        for ang_deg in (-55.0, 0.0, 55.0):
            ar = math.radians(ang_deg)
            b.add_cylinder_hd(
                (0.08 + math.cos(ar) * 0.152, sy + math.sin(ar) * 0.152, 1.50),
                0.014, 0.014, 0.90, "Mat_Steel_Dark", segments=10
            )
        # Tuberia presurizada lateral hacia la base
        sign_y = -1.0 if sy < 0 else 1.0
        b.add_lofted_tube(
            [
                ((-0.18, sy + sign_y * 0.14, 1.86), 0.032, 0.032),
                ((-0.26, sy + sign_y * 0.17, 1.48), 0.032, 0.032),
                ((-0.26, sy + sign_y * 0.16, 0.65), 0.034, 0.034),
                ((-0.16, sy + sign_y * 0.12, 0.25), 0.036, 0.036),
            ],
            "Mat_Brass_Aged", segs_u=14, segs_v=14
        )

    # 5. Respaldo energetico blindado + Arco superior con visera, barras doradas y franja holografica
    b.add_beveled_box((-0.28, 0.0, 1.50), (0.14, 1.16, 1.14), "Mat_Forge_Chassis", bevel_width=0.014, bevel_segments=2)
    b.add_beveled_box((-0.205, 0.0, 1.50), (0.035, 0.94, 0.84), "Mat_Forge_Core", bevel_width=0.006)
    # Emblema de diamante dorado en el centro del respaldo energetico
    b.add_beveled_box((-0.182, 0.0, 1.52), (0.030, 0.34, 0.34), "Mat_Sign_EmblemGold", rot_deg=(45.0, 0.0, 0.0), bevel_width=0.008)
    b.add_beveled_box((-0.166, 0.0, 1.52), (0.025, 0.18, 0.18), "Mat_BioTank_Glow", rot_deg=(45.0, 0.0, 0.0), bevel_width=0.005)

    # Corona / Arco superior (Z = 2.04..2.24)
    b.add_beveled_box((-0.04, 0.0, 2.13), (0.64, 1.76, 0.20), "Mat_Forge_Chassis", bevel_width=0.020, bevel_segments=3)
    b.add_beveled_box((0.28, 0.0, 2.13), (0.045, 1.60, 0.12), "Mat_Sign_EmblemGold", bevel_width=0.008)
    b.add_beveled_box((0.305, 0.0, 2.13), (0.028, 1.42, 0.056), "Mat_Forge_Core", bevel_width=0.005)
    # 2 focos superiores apuntando a la cuna donde levita el arma
    for ly in (-0.30, 0.30):
        b.add_cylinder_hd((0.12, ly, 2.01), 0.065, 0.048, 0.05, "Mat_Steel_Dark", segments=16)
        b.add_cylinder_hd((0.12, ly, 1.985), 0.046, 0.046, 0.016, "Mat_Forge_Core", segments=16)

    b.finish_and_export(
        STAGING_DIR,
        uniform_scale=100.0,
        uv_mode="box",
        uv_box_cm=42.0,
        sharp_angle_deg=42.0,
        material_loader=bu.get_or_create_material,
    )
    print("[HD AAA UpgradeMachine Exportado] SM_Prop_UpgradeMachine.fbx listo.")


def _write_png_fast(arr_01, filepath):
    u8 = np.clip(arr_01 * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    h, w, c = u8.shape
    raw = np.concatenate([np.zeros((h, 1), dtype=np.uint8), u8.reshape(h, w * c)], axis=1).tobytes()
    def _chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    idat = zlib.compress(raw, level=4)
    with open(filepath, "wb") as wf:
        wf.write(b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b""))


def _load_png_noncolor(filepath, res=2048):
    img = bpy.data.images.load(filepath, check_existing=False)
    img.colorspace_settings.name = 'Non-Color'
    if img.size[0] != res or img.size[1] != res:
        img.scale(res, res)
    w, h = img.size[0], img.size[1]
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return np.clip(arr.reshape((h, w, 4))[::-1, :, :3], 0.0, 1.0)


def _find_pbr_maps(candidates, res=2048):
    chosen = None
    for c in candidates:
        d = os.path.join(PBR_LIB_DIR, c)
        if os.path.isdir(d) and any(f.lower().endswith((".png", ".jpg")) for f in os.listdir(d)):
            chosen = c
            break
    if not chosen:
        chosen = candidates[-1]
    folder = os.path.join(PBR_LIB_DIR, chosen)
    maps = {}
    if os.path.isdir(folder):
        for f in os.listdir(folder):
            low = f.lower()
            if not low.endswith((".png", ".jpg")):
                continue
            p = os.path.join(folder, f)
            if "color" in low or "diff" in low or "albedo" in low:
                maps["d"] = _load_png_noncolor(p, res)
            elif "normalgl" in low or ("normal" in low and "dx" not in low):
                maps["n"] = _load_png_noncolor(p, res)
            elif "normaldx" in low and "n" not in maps:
                ndx = _load_png_noncolor(p, res)
                ndx[..., 1] = 1.0 - ndx[..., 1]
                maps["n"] = ndx
            elif "rough" in low:
                maps["r"] = _load_png_noncolor(p, res)[..., 0]
            elif "metal" in low:
                maps["m"] = _load_png_noncolor(p, res)[..., 0]
            elif "ambientocclusion" in low or "_ao" in low:
                maps["ao"] = _load_png_noncolor(p, res)[..., 0]
    maps.setdefault("d", np.full((res, res, 3), 0.45, dtype=np.float32))
    maps.setdefault("ao", np.ones((res, res), dtype=np.float32))
    maps.setdefault("r", np.full((res, res), 0.65, dtype=np.float32))
    maps.setdefault("m", np.full((res, res), 0.04, dtype=np.float32))
    if "n" not in maps:
        ndef = np.zeros((res, res, 3), dtype=np.float32)
        ndef[..., 0] = 0.5
        ndef[..., 1] = 0.5
        ndef[..., 2] = 1.0
        maps["n"] = ndef
    return maps, chosen


def _blend_normals(n1, n2, w2=0.45):
    a = n1 * 2.0 - 1.0
    b = n2 * 2.0 - 1.0
    nx = a[..., 0] + b[..., 0] * w2
    ny = a[..., 1] + b[..., 1] * w2
    nz = np.maximum(0.15, a[..., 2])
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)


def _height_to_normal(h2d, strength=2.4):
    dx = np.roll(h2d, -1, axis=1) - np.roll(h2d, 1, axis=1)
    dy = np.roll(h2d, -1, axis=0) - np.roll(h2d, 1, axis=0)
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(h2d)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)


def build_2k_prop_pbr_textures(res=2048):
    """Genera 5 nuevos sets 2048x2048 PBR reales para Caja de Armas, Maquina 3000 PTS, barriles, muebles y puertas."""
    os.makedirs(TEX_OUT_DIR, exist_ok=True)
    yy, xx = np.meshgrid(
        np.linspace(0.0, 1.0, res, dtype=np.float32, endpoint=False),
        np.linspace(0.0, 1.0, res, dtype=np.float32, endpoint=False),
        indexing="ij",
    )

    m_pmetal, s_pm = _find_pbr_maps(["PaintedMetal017", "PaintedMetal004", "PH_PaintedMetal", "Metal046B"], res)
    m_rust,   s_rs = _find_pbr_maps(["Rust009", "PH_RustArmor", "Rust004"], res)
    m_wood,   s_wd = _find_pbr_maps(["Wood050", "PH_WoodCrate", "Planks037A", "Wood062", "Wood051"], res)
    m_plates, s_pl = _find_pbr_maps(["MetalPlates013", "MetalPlates008", "MetalPlates006", "Metal046B"], res)
    m_fabric, s_fb = _find_pbr_maps(["Fabric055", "PH_FabricTorn", "Fabric061", "Fabric030"], res)
    m_tech,   s_tc = _find_pbr_maps(["Metal048B", "DiamondPlate006C", "Metal046B"], res)
    m_gold,   s_gd = _find_pbr_maps(["Metal055A", "Metal049A"], res)

    print(f"[Props 2K Fuentes] PaintedMetal={s_pm} | Rust={s_rs} | Wood={s_wd} | Plates={s_pl} | Fabric={s_fb} | Tech={s_tc} | Gold={s_gd}")

    sets = {}

    # 1. T_Prop_CrateWood: Tablones de madera militar envejecida (Caja de Armas '?', ventanas tapiadas, mesas, libreros)
    plank_seam = np.exp(-((np.abs(((yy * 6.0) % 1.0) - 0.5) - 0.485).clip(min=0.0) / 0.008) ** 2)
    wood_d = m_wood["d"] * np.array([0.86, 0.72, 0.58], dtype=np.float32) * (1.0 - 0.42 * plank_seam[..., None])
    wood_n = _blend_normals(m_wood["n"], _height_to_normal(-plank_seam, 2.2), 0.55)
    wood_orm = np.stack([
        np.clip(m_wood["ao"] * (1.0 - 0.25 * plank_seam), 0.65, 1.0),
        np.clip(m_wood["r"] * 1.02, 0.48, 0.94),
        np.full((res, res), 0.02, dtype=np.float32),
    ], axis=-1)
    sets["T_Prop_CrateWood"] = (np.clip(wood_d, 0.0, 1.0), wood_n, wood_orm)

    # 2. T_Prop_RedBarrel: Metal pintado rojo peligro con desconchados, abolladuras y oxido real (Barriles explosivos!)
    chip_mask = np.clip((m_rust["r"] - 0.52) * 3.2, 0.0, 1.0)
    barrel_base = m_pmetal["d"] * np.array([1.05, 0.20, 0.16], dtype=np.float32) + np.array([0.14, 0.015, 0.01], dtype=np.float32)
    barrel_rust = m_rust["d"] * np.array([0.52, 0.24, 0.16], dtype=np.float32)
    # Franja blanca/amarilla de peligro industrial desgastada en el centro del bidon
    stripe = ((yy > 0.44) & (yy < 0.56)).astype(np.float32) * (1.0 - chip_mask * 0.65)
    barrel_d = barrel_base * (1.0 - chip_mask[..., None] * 0.55) + barrel_rust * (chip_mask[..., None] * 0.55)
    barrel_d = barrel_d * (1.0 - stripe[..., None] * 0.72) + np.array([0.92, 0.76, 0.22], dtype=np.float32) * (stripe[..., None] * 0.72)
    barrel_n = _blend_normals(m_pmetal["n"], m_rust["n"], 0.48)
    barrel_orm = np.stack([
        np.clip(np.minimum(m_pmetal["ao"], m_rust["ao"]), 0.66, 1.0),
        np.clip(m_pmetal["r"] * (1.0 - chip_mask * 0.15) + chip_mask * 0.35, 0.30, 0.92),
        np.clip(0.32 + chip_mask * 0.42, 0.20, 0.88),
    ], axis=-1)
    sets["T_Prop_RedBarrel"] = (np.clip(barrel_d, 0.0, 1.0), barrel_n, barrel_orm)

    # 3. T_Prop_RivetedMetal: Placas de acero remachadas oscuras (Puertas, Estanterias, Jaulas, Contenedores)
    riv_d = (0.72 * m_plates["d"] + 0.28 * m_tech["d"]) * np.array([0.74, 0.78, 0.84], dtype=np.float32)
    riv_n = _blend_normals(m_plates["n"], m_tech["n"], 0.42)
    riv_orm = np.stack([
        np.clip(m_plates["ao"], 0.68, 1.0),
        np.clip(m_plates["r"] * 0.94, 0.22, 0.86),
        np.clip(np.maximum(m_plates["m"], 0.72), 0.68, 0.96),
    ], axis=-1)
    sets["T_Prop_RivetedMetal"] = (np.clip(riv_d, 0.0, 1.0), riv_n, riv_orm)

    # 4. T_Prop_TornFabric: Tapiceria envejecida con trama de tela real (Sofas arruinados, Camillas, Cojines)
    fab_d = m_fabric["d"] * np.array([0.84, 0.74, 0.64], dtype=np.float32)
    fab_orm = np.stack([
        np.clip(m_fabric["ao"], 0.72, 1.0),
        np.clip(m_fabric["r"] * 1.06, 0.68, 0.96),
        np.full((res, res), 0.02, dtype=np.float32),
    ], axis=-1)
    sets["T_Prop_TornFabric"] = (np.clip(fab_d, 0.0, 1.0), m_fabric["n"], fab_orm)

    # 5. T_Prop_ForgeChassis: Chasis carbono-acero grabado con filigrana dorada para la Maquina Mejoradora 3000 PTS!
    grid_h = np.abs(np.sin(xx * math.tau * 12.0)) * np.abs(np.sin(yy * math.tau * 12.0))
    trim = ((grid_h < 0.055)).astype(np.float32)
    fg_d = m_tech["d"] * np.array([0.36, 0.40, 0.48], dtype=np.float32) * (1.0 - trim[..., None] * 0.65) + \
           m_gold["d"] * np.array([0.96, 0.76, 0.34], dtype=np.float32) * (trim[..., None] * 0.65)
    fg_n = _blend_normals(m_tech["n"], _height_to_normal(trim, 2.0), 0.50)
    fg_orm = np.stack([
        np.clip(m_tech["ao"], 0.70, 1.0),
        np.clip(m_tech["r"] * (1.0 - trim * 0.40), 0.16, 0.72),
        np.clip(0.84 + trim * 0.14, 0.78, 0.98),
    ], axis=-1)
    sets["T_Prop_ForgeChassis"] = (np.clip(fg_d, 0.0, 1.0), fg_n, fg_orm)

    # 6. T_Prop_ForgeCore: Celda energetica hexagonal de plasma cian-turquesa para bobinas y cuna de la Maquina 3000 PTS!
    hx = (xx * 24.0) % 1.0
    hy = (yy * 24.0) % 1.0
    hex_edge = np.exp(-((np.minimum(np.abs(hx - 0.5), np.abs(hy - 0.5)) - 0.44).clip(min=0.0) / 0.025) ** 2)
    pulse = 0.5 + 0.5 * np.sin((xx * 6.0 + yy * 6.0) * math.tau)
    core_d = np.stack([
        0.08 + 0.25 * hex_edge + 0.08 * pulse,
        0.72 + 0.26 * hex_edge + 0.10 * pulse,
        0.92 + 0.08 * hex_edge,
    ], axis=-1)
    core_n = _blend_normals(m_tech["n"], _height_to_normal(hex_edge, 2.5), 0.65)
    core_orm = np.stack([
        np.full((res, res), 0.92, dtype=np.float32),
        np.clip(0.18 + 0.22 * (1.0 - hex_edge), 0.12, 0.48),
        np.clip(0.25 + 0.55 * hex_edge, 0.15, 0.85),
    ], axis=-1)
    sets["T_Prop_ForgeCore"] = (np.clip(core_d, 0.0, 1.0), core_n, core_orm)

    for pref, (d_a, n_a, o_a) in sets.items():
        _write_png_fast(d_a, os.path.join(TEX_OUT_DIR, f"{pref}_D.png"))
        _write_png_fast(n_a, os.path.join(TEX_OUT_DIR, f"{pref}_N.png"))
        _write_png_fast(o_a, os.path.join(TEX_OUT_DIR, f"{pref}_ORM.png"))
        print(f"[Textura Prop 2K OK] {pref} (_D, _N, _ORM)")


def main():
    build_hd_upgrade_machine()
    build_2k_prop_pbr_textures(res=2048)
    print("=== PASO 28 BLENDER (MAQUINA 3000 PTS AAA + 6 SETS PBR 2K DE OBJETOS) COMPLETADO ===")


if __name__ == "__main__":
    main()
