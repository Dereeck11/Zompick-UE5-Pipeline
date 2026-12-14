# -*- coding: utf-8 -*-
"""
gen_09_v4_fx_and_arena.py
Modelos 3D low-poly PBR/Emissive en Blender para:
  - Explosiones animadas multi-capa y telegrafos del Jefe (SM_FX_Fireball, SM_FX_ShockwaveRing,
    SM_FX_Debris, SM_FX_WarningRing, SM_FX_LaserBeam)
  - Sala 5 Arena del Nucleo personalizada (SM_Prop_ReactorCore, SM_Prop_BlastBastion, SM_Prop_WallConduit)
  - Marcos 3D para Carteles del mundo (SM_SignFrame_Locker, SM_SignFrame_Door)
"""
import os
import math
import bmesh
import blender_utils as bu
import gen_14_aaa_boss_and_projectiles as g14

FX_PALETTE = {
    "Mat_FX_FireCore":     {"color": (1.00, 0.72, 0.18, 1.0), "metallic": 0.0,  "roughness": 0.35},
    "Mat_FX_FireOuter":    {"color": (0.95, 0.26, 0.05, 1.0), "metallic": 0.0,  "roughness": 0.55},
    "Mat_FX_Shockwave":    {"color": (1.00, 0.62, 0.16, 1.0), "metallic": 0.0,  "roughness": 0.25},
    "Mat_FX_WarningRed":   {"color": (1.00, 0.14, 0.10, 1.0), "metallic": 0.10, "roughness": 0.28},
    "Mat_FX_LaserBeam":    {"color": (1.00, 0.20, 0.14, 1.0), "metallic": 0.0,  "roughness": 0.20},
    "Mat_Sign_EmblemGold": {"color": (0.95, 0.74, 0.22, 1.0), "metallic": 0.35, "roughness": 0.30},
}
bu.PALETTE.update(FX_PALETTE)


def _add_icosphere(builder, loc, radius, mat_name, subdivisions=1, rot_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    res = bmesh.ops.create_icosphere(builder.bm, subdivisions=subdivisions, radius=radius)
    builder._transform_and_assign(res["verts"], loc, rot_deg, scale, mat_name)


def _add_ring_segments(builder, center_z, inner_r, outer_r, height, segments, mat_name):
    mid_r = 0.5 * (inner_r + outer_r)
    thick = max(0.02, outer_r - inner_r)
    seg_len = 2.0 * math.pi * mid_r / max(6, segments) * 1.06
    for i in range(segments):
        ang = (2.0 * math.pi * i) / segments
        px = math.cos(ang) * mid_r
        py = math.sin(ang) * mid_r
        yaw_deg = math.degrees(ang)
        builder.add_box((px, py, center_z), (thick, seg_len, height), mat_name, rot_deg=(0.0, 0.0, yaw_deg))


_BUILT_FX = set()


def _ensure_hd_fx(output_dir):
    key = os.path.abspath(output_dir)
    if key not in _BUILT_FX:
        g14.build_boss_orb_projectile(output_dir)
        g14.build_boss_mortar_bomb(output_dir)
        g14.build_hd_boss_fx_models(output_dir)
        _BUILT_FX.add(key)


def build_fx_fireball(output_dir):
    _ensure_hd_fx(output_dir)
    return os.path.join(output_dir, "SM_FX_Fireball.fbx")


def build_fx_shockwave_ring(output_dir):
    _ensure_hd_fx(output_dir)
    return os.path.join(output_dir, "SM_FX_ShockwaveRing.fbx")


def build_fx_debris(output_dir):
    _ensure_hd_fx(output_dir)
    return os.path.join(output_dir, "SM_FX_Debris.fbx")


def build_fx_warning_ring(output_dir):
    _ensure_hd_fx(output_dir)
    return os.path.join(output_dir, "SM_FX_WarningRing.fbx")


def build_fx_laser_beam(output_dir):
    _ensure_hd_fx(output_dir)
    return os.path.join(output_dir, "SM_FX_LaserBeam.fbx")


def build_prop_reactor_core(output_dir):
    """Torre reactora acorazada con columna de plasma carmesi para la Sala 5 del Jefe Final (Z: 0..4.6m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_ReactorCore")
    b.add_box((0.0, 0.0, 0.25), (1.70, 1.70, 0.50), "Mat_Boss_Iron")
    b.add_box((0.0, 0.0, 0.56), (1.35, 1.35, 0.16), "Mat_Boss_RustRed")
    b.add_cylinder((0.0, 0.0, 2.35), 0.34, 3.60, "Mat_FX_LaserBeam", segments=10)
    b.add_cylinder((0.0, 0.0, 2.35), 0.20, 3.64, "Mat_FX_FireCore", segments=8)
    for ring_z in (1.15, 2.05, 2.95, 3.85):
        _add_ring_segments(b, ring_z, 0.44, 0.72, 0.16, 12, "Mat_Steel_Dark")
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        fx, fy = math.cos(ang) * 0.62, math.sin(ang) * 0.62
        b.add_box((fx, fy, 2.35), (0.18, 0.24, 3.55), "Mat_Boss_Iron", rot_deg=(0.0, 0.0, math.degrees(ang)))
    b.add_box((0.0, 0.0, 4.35), (1.50, 1.50, 0.42), "Mat_Boss_Iron")
    b.add_box((0.0, 0.0, 4.10), (1.30, 1.30, 0.14), "Mat_FX_WarningRed")
    return b.finish_and_export(output_dir)


def build_prop_blast_bastion(output_dir):
    """Bastion de cobertura pesado estilo nucleo carmesi exclusivo de Sala 5 (ancho 2.4m, alto 1.65m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_BlastBastion")
    b.add_box((0.0, 0.0, 0.14), (0.98, 2.42, 0.28), "Mat_Boss_Iron")
    b.add_box((0.0, 0.0, 0.86), (0.58, 2.15, 1.24), "Mat_Steel_Dark")
    b.add_box((-0.24, 0.0, 0.90), (0.22, 1.98, 1.15), "Mat_Boss_Iron", rot_deg=(0.0, 14.0, 0.0))
    b.add_box((0.24, 0.0, 0.90), (0.22, 1.98, 1.15), "Mat_Boss_Iron", rot_deg=(0.0, -14.0, 0.0))
    b.add_box((0.0, 0.0, 1.54), (0.64, 2.26, 0.16), "Mat_Boss_RustRed")
    b.add_box((0.0, 0.0, 1.65), (0.20, 1.88, 0.07), "Mat_FX_WarningRed")
    for sy in (-0.82, 0.82):
        b.add_box((0.0, sy, 0.88), (0.74, 0.18, 1.35), "Mat_Steel_Worn")
    return b.finish_and_export(output_dir)


def build_prop_wall_conduit(output_dir):
    """Conducto mural energetico de Sala 5 (4.0m de largo)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_WallConduit")
    b.add_box((0.0, 0.0, 0.0), (4.00, 0.16, 0.64), "Mat_Boss_Iron")
    for pz in (-0.18, 0.18):
        b.add_cylinder((0.0, 0.10, pz), 0.065, 3.92, "Mat_Steel_Dark", segments=8, rot_deg=(0.0, 90.0, 0.0))
    b.add_cylinder((0.0, 0.12, 0.0), 0.052, 3.88, "Mat_FX_LaserBeam", segments=8, rot_deg=(0.0, 90.0, 0.0))
    for bx in (-1.6, -0.55, 0.55, 1.6):
        b.add_box((bx, 0.10, 0.0), (0.18, 0.24, 0.72), "Mat_Boss_RustRed")
    return b.finish_and_export(output_dir)


def build_sign_frame_locker(output_dir):
    """Marco 3D industrial dorado/acero amplio para carteles sobre Cajas Militares."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_SignFrame_Locker")
    b.add_box((0.0, 0.0, 0.0), (0.08, 3.10, 0.90), "Mat_Steel_Dark")
    b.add_box((0.03, 0.0, 0.46), (0.12, 3.24, 0.09), "Mat_Sign_EmblemGold")
    b.add_box((0.03, 0.0, -0.46), (0.12, 3.24, 0.07), "Mat_Boss_Iron")
    for sy in (-1.58, 1.58):
        b.add_box((0.03, sy, 0.0), (0.12, 0.10, 1.00), "Mat_Boss_Iron")
        b.add_box((0.06, sy, 0.34), (0.08, 0.14, 0.14), "Mat_Sign_EmblemGold")
    return b.finish_and_export(output_dir)


def build_sign_frame_door(output_dir):
    """Marco 3D acorazado amplio de peligro para carteles sobre Puertas de Sector."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_SignFrame_Door")
    b.add_box((0.0, 0.0, 0.0), (0.10, 4.60, 0.94), "Mat_Boss_Iron")
    b.add_box((0.04, 0.0, 0.48), (0.14, 4.76, 0.10), "Mat_FX_WarningRed")
    b.add_box((0.04, 0.0, -0.48), (0.14, 4.76, 0.08), "Mat_Boss_RustRed")
    for sy in (-2.33, 2.33):
        b.add_box((0.04, sy, 0.0), (0.14, 0.14, 1.06), "Mat_Steel_Dark")
        b.add_box((0.08, sy, 0.34), (0.08, 0.16, 0.18), "Mat_FX_WarningRed")
    return b.finish_and_export(output_dir)
