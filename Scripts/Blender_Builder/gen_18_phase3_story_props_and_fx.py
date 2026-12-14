# -*- coding: utf-8 -*-
"""
gen_18_phase3_story_props_and_fx.py
Genera para la Fase 3 (Pulido Total Visual + Game Feel AAA):
A) Texturas 2K PBR y Texturas UI HD RGBA:
   - T_Decal_BulletHole_D/N/ORM.png (2K): Impacto balistico en concreto/acero con crater y grietas radiales.
   - T_Decal_Scorch_D/N/ORM.png (2K): Crater de hollin termico y escoria quemada para explosiones/bombas.
   - T_FX_SmokeWisp_D/N/ORM.png (2K): Volutas suaves de humo/vapor/polvo volumetrico.
   - T_UI_ShieldScreenHex.png (1280x720 RGBA): Visor perimetral hexagonal cian reactivo en pantalla completa.
   - T_UI_CrosshairPip.png (128x32 RGBA), T_UI_CrosshairDot.png (64x64 RGBA), T_UI_ShotgunReticle.png (256x256 RGBA),
     T_UI_ScopeOverlay.png (1024x1024 RGBA).

B) Mallas 3D de Combate, Cargadores Moviles, Decals, Gore y Particulas Volumetricas:
   - SM_ReloadMag_Curved (cargador STANAG/rifle con balas de laton visibles arriba!)
   - SM_ReloadMag_Pistol (cargador de pistola doble hilera con bala 9mm visible!)
   - SM_ReloadShell_12G  (cartucho rojo calibre 12 con culote de laton!)
   - SM_Decal_BulletHole, SM_Decal_BloodPool, SM_Decal_ScorchMark (discos octogonales/organicos ultradelgados al ras!)
   - SM_FX_SmokePuff, SM_FX_EmberCluster, SM_Prop_GoreChunk (desmembramiento craneal y humo/vapor/brasas 3D!)

C) 9 Props de Narrativa Ambiental AAA en Alta Definicion para las 5 Salas:
   - Sala 1 Casa Abandonada: SM_Story_OverturnedTable, SM_Story_OldBookshelf
   - Sala 2 Almacen en Cruz: SM_Story_WarehouseRack, SM_Story_PalletStack
   - Sala 3 BioLab Octogonal: SM_Story_BioCryoPod, SM_Story_MedGurney
   - Sala 4 Tunel Turbinas:  SM_Story_TurbineGenerator, SM_Story_CableSpool
   - Sala 5 Reactor Jefe:    SM_Story_ReactorPylon
"""
import os
import sys
import json
import math
import struct
import zlib
import bpy
import bmesh
import numpy as np
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PBR_LIB_DIR = os.path.join(SCRIPT_DIR, "pbr_library")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
STAGING_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_utils as bu
import hd_aaa_builder as hd
import download_phase2_room_and_ui_pbr as p2tex


PHASE3_MATS = {
    "Mat_Decal_BulletHole": {"color": (0.14, 0.14, 0.15, 1.0), "metallic": 0.35, "roughness": 0.65},
    "Mat_Decal_Scorch":     {"color": (0.06, 0.05, 0.05, 1.0), "metallic": 0.08, "roughness": 0.88},
    "Mat_FX_Smoke":         {"color": (0.52, 0.55, 0.58, 1.0), "metallic": 0.02, "roughness": 0.92},
    "Mat_FX_Ember":         {"color": (1.00, 0.36, 0.08, 1.0), "metallic": 0.05, "roughness": 0.20},
    "Mat_Lamp_Red":         {"color": (0.94, 0.16, 0.10, 1.0), "metallic": 0.10, "roughness": 0.22},
    "Mat_BioTank_Glow":     {"color": (0.16, 0.96, 0.68, 1.0), "metallic": 0.10, "roughness": 0.14},
    "Mat_Scope_Lens":       {"color": (0.18, 0.72, 0.95, 1.0), "metallic": 0.35, "roughness": 0.08},
    "Mat_Crate_Glow":       {"color": (0.98, 0.68, 0.16, 1.0), "metallic": 0.10, "roughness": 0.22},
    "Mat_Blood_Dark":       {"color": (0.48, 0.03, 0.03, 1.0), "metallic": 0.08, "roughness": 0.14},
    "Mat_Bone_Fangs":       {"color": (0.82, 0.76, 0.62, 1.0), "metallic": 0.03, "roughness": 0.55},
    "Mat_Boss_Core":        {"color": (1.00, 0.22, 0.08, 1.0), "metallic": 0.08, "roughness": 0.18},
    "Mat_Concrete_Stone":   {"color": (0.36, 0.35, 0.34, 1.0), "metallic": 0.04, "roughness": 0.86},
    "Mat_Barrel_Rust":      {"color": (0.38, 0.16, 0.11, 1.0), "metallic": 0.48, "roughness": 0.62},
    "Mat_Plate_White":      {"color": (0.90, 0.94, 0.92, 1.0), "metallic": 0.08, "roughness": 0.34},
    "Mat_Ammo_Label":       {"color": (0.94, 0.76, 0.14, 1.0), "metallic": 0.25, "roughness": 0.35},
}
bu.PALETTE.update(PHASE3_MATS)


def _exp(b, uv_cm=32.0, sharp_deg=42.0):
    os.makedirs(STAGING_DIR, exist_ok=True)
    return b.finish_and_export(
        STAGING_DIR,
        uniform_scale=100.0,
        uv_mode="box",
        uv_box_cm=uv_cm,
        sharp_angle_deg=sharp_deg,
        material_loader=bu.get_or_create_material,
    )


# =============================================================================
# A. TEXTURAS PBR 2K DE DECALS/HUMO Y TEXTURAS HD DE RETICULA / ESCUDO PANTALLA
# =============================================================================
def build_phase3_textures():
    os.makedirs(TEX_OUT_DIR, exist_ok=True)
    res = 1024
    rng = np.random.default_rng(20261128)
    m_rock = p2tex._find_maps("Rock035", res)
    m_worn = p2tex._find_maps("Metal049A", res)

    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, res, dtype=np.float32),
                         np.linspace(-1.0, 1.0, res, dtype=np.float32), indexing="ij")
    rr = np.sqrt(xx * xx + yy * yy)
    ang = np.arctan2(yy, xx)

    # 1. T_Decal_BulletHole (Crater central oscuro + borde astillado + grietas radiales)
    crater = np.clip(1.0 - rr / 0.28, 0.0, 1.0) ** 1.5
    rim = np.exp(-((rr - 0.32) / 0.11) ** 2)
    cracks = np.clip(np.sin(ang * 9.0 + rr * 12.0) * np.sin(ang * 5.0 - rr * 8.0), 0.0, 1.0) * np.clip(1.0 - rr / 0.92, 0.0, 1.0)
    bh_h = rim * 0.55 - crater * 0.95 - cracks * 0.35
    bh_d = m_rock["d"] * np.array([0.42, 0.41, 0.40], dtype=np.float32) * (1.0 - crater[..., None] * 0.88) + \
           m_worn["d"] * (rim[..., None] * 0.28)
    bh_n = p2tex._blend_normals(m_rock["n"], p2tex._height_to_normal(bh_h, 4.5), 0.85)
    bh_orm = np.stack([
        np.clip(1.0 - crater * 0.82 - cracks * 0.35, 0.12, 1.0),
        np.clip(0.82 - rim * 0.35 + crater * 0.15, 0.22, 0.96),
        np.clip(rim * 0.55, 0.04, 0.80),
    ], axis=-1)

    # 2. T_Decal_Scorch (Crater de hollin negro carbonizado + brasas tenues en el centro)
    fbm_s = p2tex._periodic_fbm(res, 7, 4, rng)
    scorch_w = np.clip((1.0 - rr / 0.95) * (0.65 + 0.55 * fbm_s), 0.0, 1.0)
    ember_c = np.clip((0.28 - rr) * 3.5, 0.0, 1.0) * np.clip((fbm_s - 0.52) * 3.2, 0.0, 1.0)
    sc_d = m_rock["d"] * np.array([0.16, 0.15, 0.15], dtype=np.float32) * (1.0 - scorch_w[..., None] * 0.78) + \
           ember_c[..., None] * np.array([0.85, 0.24, 0.05], dtype=np.float32)
    sc_n = p2tex._blend_normals(m_rock["n"], p2tex._height_to_normal(fbm_s * scorch_w, 2.8), 0.60)
    sc_orm = np.stack([
        np.clip(1.0 - scorch_w * 0.65, 0.20, 1.0),
        np.clip(0.88 + scorch_w * 0.08 - ember_c * 0.45, 0.25, 0.98),
        np.full((res, res), 0.03, dtype=np.float32),
    ], axis=-1)

    # 3. T_FX_SmokeWisp (Textura nubosa suave de humo de canon y vapor)
    fbm_w = p2tex._periodic_fbm(res, 5, 4, rng)
    sm_d = (0.42 + 0.48 * fbm_w[..., None]) * np.array([0.92, 0.95, 0.98], dtype=np.float32)
    sm_n = p2tex._height_to_normal(fbm_w, 1.4)
    sm_orm = np.stack([
        np.clip(0.65 + 0.35 * fbm_w, 0.5, 1.0),
        np.full((res, res), 0.92, dtype=np.float32),
        np.full((res, res), 0.01, dtype=np.float32),
    ], axis=-1)

    man_path = os.path.join(TEX_OUT_DIR, "textures_v3_polish_manifest.json")
    manifest = {}
    if os.path.exists(man_path):
        with open(man_path, "r", encoding="utf-8") as rf:
            manifest.update(json.load(rf))

    for bname, (da, na, oa) in (
        ("T_Decal_BulletHole", (bh_d, bh_n, bh_orm)),
        ("T_Decal_Scorch",     (sc_d, sc_n, sc_orm)),
        ("T_FX_SmokeWisp",     (sm_d, sm_n, sm_orm)),
    ):
        p2tex._write_png_fast(np.clip(da, 0.0, 1.0), os.path.join(TEX_OUT_DIR, f"{bname}_D.png"))
        p2tex._write_png_fast(np.clip(na, 0.0, 1.0), os.path.join(TEX_OUT_DIR, f"{bname}_N.png"))
        p2tex._write_png_fast(np.clip(oa, 0.0, 1.0), os.path.join(TEX_OUT_DIR, f"{bname}_ORM.png"))
        manifest[f"{bname}_D.png"] = "tiling_albedo"
        manifest[f"{bname}_N.png"] = "tiling_normal"
        manifest[f"{bname}_ORM.png"] = "tiling_orm"

    with open(man_path, "w", encoding="utf-8") as wf:
        json.dump(manifest, wf, indent=2)

    # 4. T_UI_ShieldScreenHex.png (1280x720 RGBA): Visor perimetral hexagonal cian cuando el escudo esta activo!
    w, h = 1280, 720
    uy, ux = np.meshgrid(np.linspace(-1.0, 1.0, h, dtype=np.float32),
                         np.linspace(-1.0, 1.0, w, dtype=np.float32), indexing="ij")
    edge_dist = np.maximum(np.abs(ux) ** 1.6, np.abs(uy) ** 1.6)
    vign = np.clip((edge_dist - 0.58) / 0.42, 0.0, 1.0) ** 1.6
    hx = (ux * 0.5 + 0.5) * 34.0
    hy = (uy * 0.5 + 0.5) * 19.0 * (2.0 / math.sqrt(3.0))
    q1 = np.abs((hx % 1.0) - 0.5)
    q2 = np.abs(((hx * 0.5 + hy * 0.8660254) % 1.0) - 0.5)
    q3 = np.abs(((hx * 0.5 - hy * 0.8660254) % 1.0) - 0.5)
    hex_line = np.clip(1.0 - np.minimum(np.minimum(q1, q2), q3) / 0.075, 0.0, 1.0)
    sh_rgb = hex_line[..., None] * np.array([0.42, 0.92, 1.00], dtype=np.float32) + \
             vign[..., None] * np.array([0.08, 0.52, 0.88], dtype=np.float32) * 0.45
    sh_a = np.clip(vign * (0.28 + 0.72 * hex_line), 0.0, 0.88)
    p2tex._write_png_fast(np.concatenate([np.clip(sh_rgb, 0.0, 1.0), sh_a[..., None]], axis=-1), os.path.join(TEX_OUT_DIR, "T_UI_ShieldScreenHex.png"))

    # 5. Texturas HD para Reticula Dinamica (Pip con contorno oscuro para contraste perfecto, Dot y Anillo Escopeta!)
    # Pip horizontal (64x16): borde negro fino exterior + nucleo blanco brillante interior
    pw, ph = 64, 16
    py, px = np.meshgrid(np.linspace(-1.0, 1.0, ph, dtype=np.float32), np.linspace(-1.0, 1.0, pw, dtype=np.float32), indexing="ij")
    in_outer = (np.abs(px) < 0.90) & (np.abs(py) < 0.52)
    in_inner = (np.abs(px) < 0.82) & (np.abs(py) < 0.26)
    pip_rgb = in_inner[..., None].astype(np.float32) * np.ones((1, 1, 3), dtype=np.float32)
    pip_a = np.clip(in_outer.astype(np.float32) * 0.85 + in_inner.astype(np.float32), 0.0, 1.0)
    pip_rgba = np.concatenate([pip_rgb, pip_a[..., None]], axis=-1)
    p2tex._write_png_fast(pip_rgba, os.path.join(TEX_OUT_DIR, "T_UI_CrosshairPip.png"))
    p2tex._write_png_fast(np.transpose(pip_rgba, (1, 0, 2)), os.path.join(TEX_OUT_DIR, "T_UI_CrosshairPipV.png"))

    # Dot central (64x64)
    s = 64
    dy, dx = np.meshgrid(np.linspace(-1.0, 1.0, s, dtype=np.float32), np.linspace(-1.0, 1.0, s, dtype=np.float32), indexing="ij")
    dr = np.sqrt(dx * dx + dy * dy)
    dot_out = np.clip((0.52 - dr) * 10.0, 0.0, 1.0)
    dot_in = np.clip((0.34 - dr) * 12.0, 0.0, 1.0)
    p2tex._write_png_fast(np.concatenate([dot_in[..., None] * np.ones((1, 1, 3), dtype=np.float32), np.clip(dot_out * 0.85 + dot_in, 0.0, 1.0)[..., None]], axis=-1), os.path.join(TEX_OUT_DIR, "T_UI_CrosshairDot.png"))

    # Anillo segmentado de dispersion para Escopetas (256x256)
    s = 256
    sy, sx = np.meshgrid(np.linspace(-1.0, 1.0, s, dtype=np.float32), np.linspace(-1.0, 1.0, s, dtype=np.float32), indexing="ij")
    sr = np.sqrt(sx * sx + sy * sy)
    sang = np.arctan2(sy, sx)
    arc_mask = (np.abs(np.cos(sang * 2.0)) < 0.82).astype(np.float32)  # 4 arcos curvos estilo tactico!
    ring_in = np.clip(1.0 - np.abs(sr - 0.78) * 32.0, 0.0, 1.0) * arc_mask
    ring_out = np.clip(1.0 - np.abs(sr - 0.78) * 18.0, 0.0, 1.0) * arc_mask
    p2tex._write_png_fast(np.concatenate([ring_in[..., None] * np.ones((1, 1, 3), dtype=np.float32), np.clip(ring_out * 0.65 + ring_in, 0.0, 1.0)[..., None]], axis=-1), os.path.join(TEX_OUT_DIR, "T_UI_ShotgunReticle.png"))

    # Visor Telescopico Mil-Dot HD (1280x720 RGBA) para Francotiradores y Railgun en ADS!
    sw, sh = 1280, 720
    ocy, ocx = np.meshgrid(np.linspace(-1.0, 1.0, sh, dtype=np.float32),
                           np.linspace(-1.0 * (sw / sh), 1.0 * (sw / sh), sw, dtype=np.float32), indexing="ij")
    ocr = np.sqrt(ocx * ocx + ocy * ocy)
    outer_mask = np.clip((ocr - 0.76) * 28.0, 0.0, 1.0)
    bezel_ring = np.clip(1.0 - np.abs(ocr - 0.76) * 42.0, 0.0, 1.0)
    in_lens = (ocr < 0.755).astype(np.float32)
    thin_h = (np.abs(ocy) < 0.0028).astype(np.float32) * (np.abs(ocx) > 0.035).astype(np.float32) * in_lens
    thin_v = (np.abs(ocx) < 0.0028).astype(np.float32) * (np.abs(ocy) > 0.035).astype(np.float32) * in_lens
    thick_post = (((np.abs(ocy) < 0.009) & (np.abs(ocx) > 0.38)) | ((np.abs(ocx) < 0.009) & (ocy > 0.38))).astype(np.float32) * in_lens
    ticks_h = ((np.abs((np.abs(ocx) * 10.0) - np.round(np.abs(ocx) * 10.0)) < 0.045) & (np.abs(ocx) > 0.08) & (np.abs(ocx) < 0.36) & (np.abs(ocy) < 0.018)).astype(np.float32)
    ticks_v = ((np.abs((np.abs(ocy) * 10.0) - np.round(np.abs(ocy) * 10.0)) < 0.045) & (np.abs(ocy) > 0.08) & (np.abs(ocy) < 0.36) & (np.abs(ocx) < 0.018)).astype(np.float32)
    c_chev = np.clip((0.016 - ocr) * 120.0, 0.0, 1.0)
    ret_red = np.clip(c_chev + (thin_h + thin_v) * 0.45 + (ticks_h + ticks_v) * 0.75, 0.0, 1.0)
    sc_rgb = ret_red[..., None] * np.array([1.0, 0.22, 0.16], dtype=np.float32) + \
             bezel_ring[..., None] * np.array([0.16, 0.20, 0.24], dtype=np.float32)
    sc_a = np.clip(outer_mask * 0.94 + bezel_ring * 0.98 + thick_post * 0.90 + ret_red * 0.92, 0.0, 0.98)
    p2tex._write_png_fast(np.concatenate([np.clip(sc_rgb, 0.0, 1.0), sc_a[..., None]], axis=-1), os.path.join(TEX_OUT_DIR, "T_UI_ScopeOverlay.png"))
    print("[Phase 3 Textures] Decals 2K, Humo 2K, Escudo Hexagonal de Pantalla, Scope Mil-Dot y Reticulas Dinamicas HD listas.")


# =============================================================================
# B. CARGADORES MOVILES 3D, DECALS DE IMPACTO/SANGRE/HOLLIN, HUMO Y GORE
# =============================================================================
def build_reload_mags_decals_and_vfx_meshes():
    # 1. SM_ReloadMag_Curved: Cargador STANAG/AK curvo con 2 cartuchos de laton/cobre asomando arriba!
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_ReloadMag_Curved")
    b.add_curved_magazine((0.0, 0.0, 0.0), length=0.165, chord=0.062, width=0.026, curve_deg=15.0, mat_body="Mat_Steel_Worn", ribs=4)
    for sy, sz in ((-0.004, 0.008), (0.004, 0.014)):
        b.add_lathe_x(
            (-0.015, sy, sz),
            [(0.0, 0.0), (0.001, 0.0055), (0.032, 0.0052), (0.042, 0.0038), (0.056, 0.0)],
            "Mat_Brass_Aged", segments=18
        )
    _exp(b, uv_cm=16.0)

    # 2. SM_ReloadMag_Pistol: Cargador recto de pistola con municion 9mm de laton arriba
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_ReloadMag_Pistol")
    b.add_beveled_box((0.0, 0.0, -0.055), (0.032, 0.021, 0.115), "Mat_Steel_Dark", rot_deg=(0.0, -14.0, 0.0), bevel_width=0.003)
    b.add_beveled_box((-0.015, 0.0, -0.112), (0.038, 0.026, 0.012), "Mat_Black_Matte", rot_deg=(0.0, -14.0, 0.0), bevel_width=0.002)
    b.add_cylinder_hd((0.002, 0.0, 0.004), 0.0048, 0.0048, 0.026, "Mat_Brass_Aged", segments=18, rot_deg=(0.0, 90.0, 0.0))
    _exp(b, uv_cm=12.0)

    # 3. SM_ReloadShell_12G: Cartucho calibre 12 rojo con culote de laton
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_ReloadShell_12G")
    b.add_cylinder_hd((0.012, 0.0, 0.0), 0.010, 0.010, 0.052, "Mat_Lamp_Red", segments=22, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.002)
    b.add_cylinder_hd((-0.020, 0.0, 0.0), 0.0108, 0.0108, 0.018, "Mat_Brass_Aged", segments=22, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0015)
    _exp(b, uv_cm=10.0)

    # 4. Decals 3D de Superficie con UVs exactas [0..1] (SM_Decal_BulletHole, SM_Decal_BloodPool, SM_Decal_ScorchMark)
    def _build_uv_disc(mesh_name, radius_m, height_m, mat_name, irregular_amp=0.0, segs=24):
        hd.clear_scene()
        bd = hd.HDMeshBuilder(mesh_name)
        bm = bd.bm
        mat_idx = bd._get_mat_idx(mat_name)
        v_top = bm.verts.new((0.0, 0.0, height_m))
        v_bot = bm.verts.new((0.0, 0.0, 0.0))
        ring_t = []
        ring_b = []
        for i in range(segs):
            a = (math.tau * i) / segs
            mod = 1.0 + irregular_amp * (math.sin(a * 3.0 + 0.7) * 0.55 + math.cos(a * 5.0 - 1.2) * 0.45)
            rx = math.cos(a) * radius_m * mod
            ry = math.sin(a) * radius_m * mod
            ring_t.append(bm.verts.new((rx, ry, height_m * 0.35)))
            ring_b.append(bm.verts.new((rx, ry, 0.0)))
        for i in range(segs):
            inext = (i + 1) % segs
            for fv in ((v_top, ring_t[i], ring_t[inext]), (ring_t[i], ring_b[i], ring_b[inext], ring_t[inext])):
                f = bm.faces.new(fv)
                f.material_index = mat_idx
                f.smooth = True
        bmesh.ops.scale(bm, vec=Vector((100.0, 100.0, 100.0)), verts=bm.verts)
        uv_lay = bm.loops.layers.uv.verify()
        denom = max(1.0, radius_m * 200.0 * (1.0 + irregular_amp))
        for f in bm.faces:
            for lp in f.loops:
                u = 0.5 + lp.vert.co.x / denom
                v = 0.5 + lp.vert.co.y / denom
                lp[uv_lay].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v)))
        obj = bd.build_blender_object(uniform_scale=1.0, uv_mode="none", sharp_angle_deg=60.0, material_loader=bu.get_or_create_material)
        hd.export_object_fbx(obj, STAGING_DIR, mesh_name)

    _build_uv_disc("SM_Decal_BulletHole", 0.085, 0.004, "Mat_Decal_BulletHole", irregular_amp=0.14, segs=18)
    _build_uv_disc("SM_Decal_BloodPool",  0.580, 0.007, "Mat_Blood_Dark",       irregular_amp=0.28, segs=28)
    _build_uv_disc("SM_Decal_ScorchMark", 1.350, 0.008, "Mat_Decal_Scorch",     irregular_amp=0.18, segs=28)

    # 5. SM_FX_SmokePuff (Nube volumetrica organica multicapa para humo de canon, polvo de brecha y vapor de puertas!)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FX_SmokePuff")
    for lx, ly, lz, rx, ry, rz in (
        (0.0, 0.0, 0.0, 0.16, 0.15, 0.13),
        (0.09, 0.07, 0.05, 0.12, 0.11, 0.10),
        (-0.08, -0.06, 0.06, 0.11, 0.12, 0.09),
        (0.04, -0.08, -0.04, 0.10, 0.10, 0.09),
    ):
        b.add_sculpted_sphere((lx, ly, lz), (rx, ry, rz), "Mat_FX_Smoke", subdivisions=3, noise_amp=0.018, seed_offset=lx * 11.0)
    _exp(b, uv_cm=28.0)

    # 6. SM_FX_EmberCluster (Enjambre de 7 brasas incandescentes ascendentes para el Reactor Sala 5!)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FX_EmberCluster")
    for ex, ey, ez in (
        (0.0, 0.0, 0.0), (0.28, -0.22, 0.35), (-0.32, 0.18, 0.55),
        (0.18, 0.34, 0.82), (-0.24, -0.30, 1.05), (0.35, 0.08, 1.28), (-0.12, 0.22, 1.52),
    ):
        b.add_sculpted_sphere((ex, ey, ez), (0.022, 0.016, 0.032), "Mat_FX_Ember", subdivisions=2, rot_deg=(15.0, -10.0, ex * 90.0))
    _exp(b, uv_cm=16.0)

    # 7. SM_Prop_GoreChunk (Fragmento visceral de craneo oseo + tejido carmesi para desmembramiento por Headshot!)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Prop_GoreChunk")
    b.add_sculpted_sphere((0.0, 0.0, 0.0), (0.068, 0.055, 0.045), "Mat_Blood_Dark", subdivisions=3, noise_amp=0.012, seed_offset=4.2)
    b.add_sculpted_sphere((0.022, 0.015, 0.020), (0.052, 0.042, 0.024), "Mat_Bone_Fangs", subdivisions=2, noise_amp=0.006, seed_offset=1.7)
    _exp(b, uv_cm=14.0)


# =============================================================================
# C. 9 PROPS DE NARRATIVA AMBIENTAL AAA EN ALTA DEFINICION PARA LAS 5 SALAS
# =============================================================================
def build_room_storytelling_props():
    # --- SALA 1 (CASA ABANDONADA) ---
    # 1. SM_Story_OverturnedTable: Mesa de comedor en madera envejecida volcada de costado como trinchera!
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Story_OverturnedTable")
    # Tablero grueso biselado apoyado de canto en el suelo (Z: 0.04..0.96m, ancho Y=1.65m)
    b.add_beveled_box((0.0, 0.0, 0.49), (0.065, 1.68, 0.94), "Mat_Wood_Dark", rot_deg=(0.0, -14.0, 0.0), bevel_width=0.014, bevel_segments=3)
    # 4 patas torneadas saliendo hacia atras (-X)
    for sy in (-0.72, 0.72):
        for sz in (0.14, 0.80):
            b.add_lathe_x(
                (-0.04, sy, sz),
                [(0.0, 0.036), (-0.18, 0.032), (-0.36, 0.040), (-0.68, 0.024), (-0.74, 0.028), (-0.75, 0.0)],
                "Mat_Wood_Dark", segments=20, rot_deg=(0.0, -14.0, 0.0)
            )
    _exp(b, uv_cm=65.0)

    # 2. SM_Story_OldBookshelf: Librero alto destartalado con estantes rotos y tablones clavados (Z: 0..2.15m)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Story_OldBookshelf")
    for sy in (-0.58, 0.58):
        b.add_beveled_box((0.18, sy, 1.06), (0.36, 0.05, 2.12), "Mat_Wood_Dark", bevel_width=0.008)
    b.add_beveled_box((0.02, 0.0, 1.06), (0.03, 1.20, 2.10), "Mat_Wood_Dark", bevel_width=0.006)
    for sz, tilt in ((0.12, 0.0), (0.62, 4.5), (1.14, -7.0), (1.62, 2.0), (2.09, 0.0)):
        b.add_beveled_box((0.19, 0.0, sz), (0.34, 1.14, 0.04), "Mat_Wood_Dark", rot_deg=(tilt, 0.0, 0.0), bevel_width=0.006)
    _exp(b, uv_cm=70.0)

    # --- SALA 2 (ALMACEN EN CRUZ) ---
    # 3. SM_Story_WarehouseRack: Estanteria industrial pesada de acero con cajas y bidones (Z: 0..2.65m, Y=2.2m)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Story_WarehouseRack")
    for sx in (0.06, 0.68):
        for sy in (-1.05, 1.05):
            b.add_beveled_box((sx, sy, 1.32), (0.07, 0.07, 2.64), "Mat_Steel_Dark", bevel_width=0.008)
    for sz in (0.18, 1.25, 2.38):
        b.add_beveled_box((0.37, 0.0, sz), (0.68, 2.18, 0.06), "Mat_Hazard_Yellow" if sz == 1.25 else "Mat_Steel_Worn", bevel_width=0.008)
    # Cajas y bidon oxidado almacenados en los niveles
    b.add_beveled_box((0.37, -0.52, 0.52), (0.54, 0.62, 0.62), "Mat_Wood_Dark", rot_deg=(0.0, 0.0, 8.0), bevel_width=0.012)
    b.add_cylinder_hd((0.37, 0.52, 0.58), 0.24, 0.24, 0.74, "Mat_Barrel_Rust", segments=28, bevel_caps=0.012)
    b.add_beveled_box((0.37, 0.18, 1.56), (0.50, 0.76, 0.56), "Mat_Olive_Drab", rot_deg=(0.0, 0.0, -5.0), bevel_width=0.012)
    _exp(b, uv_cm=75.0)

    # 4. SM_Story_PalletStack: Pila de tarimas industriales de madera + lona militar
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Story_PalletStack")
    for idx_p, (pz, pyaw) in enumerate(((0.07, 0.0), (0.22, 12.0), (0.37, -8.0))):
        b.add_beveled_box((0.0, 0.0, pz), (1.10, 1.20, 0.13), "Mat_Wood_Dark", rot_deg=(0.0, 0.0, pyaw), bevel_width=0.010)
    b.add_beveled_box((0.0, 0.0, 0.68), (0.86, 0.92, 0.48), "Mat_Olive_Drab", rot_deg=(0.0, 0.0, 5.0), bevel_width=0.025, bevel_segments=3)
    _exp(b, uv_cm=65.0)

    # --- SALA 3 (BIOLAB OCTOGONAL) ---
    # 5. SM_Story_BioCryoPod: Capsula Criogenica Bio-Mutante rota con fluido luminiscente esmeralda (Z: 0..2.45m)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Story_BioCryoPod")
    b.add_cylinder_hd((0.0, 0.0, 0.16), 0.62, 0.56, 0.32, "Mat_Steel_Dark", segments=36, bevel_caps=0.02)
    b.add_cylinder_hd((0.0, 0.0, 2.28), 0.56, 0.62, 0.30, "Mat_Steel_Dark", segments=36, bevel_caps=0.02)
    # Columna interior bioluminiscente + anillos de contencion + tuberias traseras
    b.add_cylinder_hd((0.0, 0.0, 1.22), 0.38, 0.38, 1.82, "Mat_BioTank_Glow", segments=32, bevel_caps=0.01)
    for rz in (0.36, 1.22, 2.08):
        b.add_cylinder_hd((0.0, 0.0, rz), 0.50, 0.50, 0.08, "Mat_Plate_White", segments=36, bevel_caps=0.012)
    for ang_d in (-135.0, 135.0, 180.0):
        ar = math.radians(ang_d)
        b.add_cylinder_hd((math.cos(ar) * 0.50, math.sin(ar) * 0.50, 1.22), 0.045, 0.045, 1.95, "Mat_Steel_Worn", segments=20)
    _exp(b, uv_cm=60.0)

    # 6. SM_Story_MedGurney: Camilla quirurgica de laboratorio en acero inoxidable con colchon manchado
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Story_MedGurney")
    b.add_beveled_box((0.0, 0.0, 0.78), (0.78, 1.88, 0.11), "Mat_Plate_White", bevel_width=0.025, bevel_segments=3)
    b.add_sculpted_sphere((0.05, 0.12, 0.84), (0.24, 0.42, 0.018), "Mat_Blood_Dark", subdivisions=2)
    for sx in (-0.32, 0.32):
        for sy in (-0.78, 0.78):
            b.add_cylinder_hd((sx, sy, 0.40), 0.024, 0.024, 0.72, "Mat_Steel_Worn", segments=18)
            b.add_cylinder_hd((sx, sy, 0.05), 0.05, 0.05, 0.04, "Mat_Black_Matte", segments=20, rot_deg=(0.0, 90.0, 0.0))
    _exp(b, uv_cm=55.0)

    # --- SALA 4 (TUNEL DE TURBINAS) ---
    # 7. SM_Story_TurbineGenerator: Generador / Turbina Electromagnetica Industrial con bobinas de cobre/laton
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Story_TurbineGenerator")
    b.add_beveled_box((0.0, 0.0, 0.14), (1.05, 1.95, 0.28), "Mat_Steel_Dark", bevel_width=0.02, bevel_segments=3)
    b.add_cylinder_hd((0.0, 0.0, 0.78), 0.52, 0.52, 1.68, "Mat_Steel_Worn", segments=36, rot_deg=(90.0, 0.0, 0.0), bevel_caps=0.025)
    for sy in (-0.55, -0.18, 0.18, 0.55):
        b.add_cylinder_hd((0.0, sy, 0.78), 0.58, 0.58, 0.11, "Mat_Brass_Aged", segments=36, rot_deg=(90.0, 0.0, 0.0), bevel_caps=0.012)
    b.add_cylinder_hd((0.0, 0.0, 0.78), 0.60, 0.60, 0.14, "Mat_Crate_Glow", segments=32, rot_deg=(90.0, 0.0, 0.0), bevel_caps=0.01)
    _exp(b, uv_cm=70.0)

    # 8. SM_Story_CableSpool: Carrete gigante de bobina electrica industrial
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Story_CableSpool")
    for sz in (0.06, 0.94):
        b.add_cylinder_hd((0.0, 0.0, sz), 0.62, 0.62, 0.10, "Mat_Wood_Dark", segments=32, bevel_caps=0.012)
    b.add_cylinder_hd((0.0, 0.0, 0.50), 0.44, 0.44, 0.78, "Mat_Black_Matte", segments=32, bevel_caps=0.01)
    _exp(b, uv_cm=60.0)

    # --- SALA 5 (REACTOR OMEGA-09) ---
    # 9. SM_Story_ReactorPylon: Pilon Termico de Contencion del Reactor con anillos incandescentes carmesi (Z: 0..3.4m)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Story_ReactorPylon")
    b.add_cylinder_hd((0.0, 0.0, 0.22), 0.68, 0.56, 0.44, "Mat_Boss_Iron", segments=8, bevel_caps=0.025)
    b.add_cylinder_hd((0.0, 0.0, 1.78), 0.34, 0.28, 2.75, "Mat_Boss_Core", segments=28, bevel_caps=0.01)
    for rz in (0.65, 1.35, 2.05, 2.75):
        b.add_cylinder_hd((0.0, 0.0, rz), 0.50, 0.50, 0.16, "Mat_Steel_Dark", segments=8, bevel_caps=0.018)
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        ar = math.radians(ang_d)
        b.add_beveled_box((math.cos(ar) * 0.46, math.sin(ar) * 0.46, 1.75), (0.14, 0.14, 2.85), "Mat_Boss_RustRed", rot_deg=(0.0, 0.0, ang_d), bevel_width=0.015)
    _exp(b, uv_cm=75.0)


def main():
    print("=== GENERANDO TEXTURAS Y MALLAS AAA DE FASE 3 (GAME FEEL + ATMOSFERA + NARRATIVA) ===")
    build_phase3_textures()
    build_reload_mags_decals_and_vfx_meshes()
    build_room_storytelling_props()
    print("=== FASE 3 BLENDER COMPLETADA ===")


if __name__ == "__main__":
    main()
