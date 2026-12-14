# -*- coding: utf-8 -*-
"""
fix_mystery_box_question_marks.py
Restaura el diseno clasico e iconico de la Caja Militar de Armas (SM_WeaponCrate_Body y SM_WeaponCrate_Lid)
con sus dimensiones originales exactas (0.90m fondo x 1.50m ancho x 0.80m alto; bisagra de tapa en X=-0.45, Z=0.80),
cuerpo de madera oscura militar + refuerzos de acero mate + interior dorado luminoso + los iconicos Signos de
Interrogacion '?' dorados en relieve 3D suave en el frente y en la tapa!
"""
import os
import sys
import math
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STAGING_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_utils as bu
import hd_aaa_builder as hd

CRATE_MATS = {
    "Mat_Wood_Dark":    {"color": (0.20, 0.12, 0.07, 1.0), "metallic": 0.02, "roughness": 0.82},
    "Mat_Olive_Drab":   {"color": (0.16, 0.20, 0.13, 1.0), "metallic": 0.03, "roughness": 0.78},
    "Mat_Steel_Dark":   {"color": (0.12, 0.13, 0.15, 1.0), "metallic": 0.65, "roughness": 0.46},
    "Mat_Steel_Worn":   {"color": (0.26, 0.28, 0.31, 1.0), "metallic": 0.70, "roughness": 0.44},
    "Mat_Brass_Aged":   {"color": (0.72, 0.54, 0.20, 1.0), "metallic": 0.82, "roughness": 0.34},
    "Mat_Crate_Pad":    {"color": (0.07, 0.07, 0.08, 1.0), "metallic": 0.02, "roughness": 0.90},
    "Mat_Crate_Glow":   {"color": (1.00, 0.78, 0.22, 1.0), "metallic": 0.05, "roughness": 0.22},
    "Mat_Crate_Emblem": {"color": (1.00, 0.80, 0.16, 1.0), "metallic": 0.65, "roughness": 0.24},
}
bu.PALETTE.update(CRATE_MATS)


def _add_question_mark_3d(b, x_pos, y_center, z_center, scale=1.0, mat="Mat_Crate_Emblem", on_lid=False):
    """Dibuja un signo de interrogacion '?' 3D esculpido y biselado limpio (sin cubos toscos)."""
    # Arco superior curvo del '?' (de izquierda arriba -> tope -> derecha -> centro) + tallo vertical + punto!
    arc_angles_deg = [155, 120, 85, 50, 15, -20, -52]
    pts = []
    r_y = 0.095 * scale
    r_z = 0.088 * scale
    cz_arc = z_center + 0.078 * scale
    for ad in arc_angles_deg:
        ar = math.radians(ad)
        py = y_center - math.cos(ar) * r_y
        pz = cz_arc + math.sin(ar) * r_z
        pts.append((py, pz))
    # Curva hacia el tallo central y bajada vertical
    pts.append((y_center + 0.018 * scale, z_center - 0.005 * scale))
    pts.append((y_center, z_center - 0.048 * scale))
    pts.append((y_center, z_center - 0.092 * scale))

    thick = 0.021 * scale
    depth = 0.018 * scale
    if not on_lid:
        stations = [((x_pos, py, pz), depth, thick) for (py, pz) in pts]
        b.add_lofted_tube(stations, mat, segs_u=16, segs_v=18)
        b.add_cylinder_hd(
            (x_pos, y_center, z_center - 0.162 * scale),
            0.028 * scale, 0.028 * scale, depth * 1.8,
            mat, segments=24, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.005 * scale
        )
    else:
        # En la tapa superior (plano X-Y, mirando hacia +Z): x_pos es centro X, z_center es Z de tapa
        stations = [((x_pos + (pz - z_center) * 0.95, py, z_center), thick, depth) for (py, pz) in pts]
        b.add_lofted_tube(stations, mat, segs_u=16, segs_v=18)
        b.add_cylinder_hd(
            (x_pos - 0.155 * scale, y_center, z_center),
            0.028 * scale, 0.028 * scale, depth * 1.8,
            mat, segments=24, bevel_caps=0.005 * scale
        )


def build_classic_mystery_box():
    os.makedirs(STAGING_DIR, exist_ok=True)

    # =========================================================================
    # 1. SM_WeaponCrate_Body (0.90m X x 1.50m Y x 0.80m Z — encaja 1:1 con tapa en Z=80cm!)
    # =========================================================================
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_WeaponCrate_Body")

    # 4 Patas reforzadas de acero oscuro (Z: 0.0 .. 0.10)
    for px in (-0.38, 0.38):
        for py in (-0.66, 0.66):
            b.add_beveled_box((px, py, 0.05), (0.14, 0.16, 0.10), "Mat_Steel_Dark", bevel_width=0.012, bevel_segments=2)

    # Fondo macizo de madera oscura militar (Z: 0.10 .. 0.24) + acolchado oscuro + luz dorada interior!
    b.add_beveled_box((0.0, 0.0, 0.17), (0.88, 1.48, 0.14), "Mat_Wood_Dark", bevel_width=0.014, bevel_segments=3)
    b.add_beveled_box((0.0, 0.0, 0.255), (0.72, 1.30, 0.03), "Mat_Crate_Pad", bevel_width=0.006)
    b.add_beveled_box((0.0, 0.0, 0.275), (0.48, 1.12, 0.02), "Mat_Crate_Glow", bevel_width=0.005)

    # 4 Paredes de tablones de madera oscura envejecida (Z: 0.24 .. 0.79, dejando cavidad central abierta!)
    b.add_beveled_box(( 0.40, 0.0, 0.515), (0.08, 1.48, 0.55), "Mat_Wood_Dark", bevel_width=0.012, bevel_segments=3)
    b.add_beveled_box((-0.40, 0.0, 0.515), (0.08, 1.48, 0.55), "Mat_Wood_Dark", bevel_width=0.012, bevel_segments=3)
    b.add_beveled_box((0.0, -0.70, 0.515), (0.88, 0.08, 0.55), "Mat_Wood_Dark", bevel_width=0.012, bevel_segments=3)
    b.add_beveled_box((0.0,  0.70, 0.515), (0.88, 0.08, 0.55), "Mat_Wood_Dark", bevel_width=0.012, bevel_segments=3)

    # Labio superior de acero oscuro en Z = 0.79..0.80 donde apoya exactamente SM_WeaponCrate_Lid
    b.add_beveled_box(( 0.405, 0.0, 0.788), (0.095, 1.50, 0.026), "Mat_Steel_Dark", bevel_width=0.005)
    b.add_beveled_box((-0.405, 0.0, 0.788), (0.095, 1.50, 0.026), "Mat_Steel_Dark", bevel_width=0.005)
    b.add_beveled_box((0.0, -0.705, 0.788), (0.90, 0.095, 0.026), "Mat_Steel_Dark", bevel_width=0.005)
    b.add_beveled_box((0.0,  0.705, 0.788), (0.90, 0.095, 0.026), "Mat_Steel_Dark", bevel_width=0.005)

    # Esquineros verticales y flejes metalicos + cierres de laton y asas laterales
    for ex in (-0.425, 0.425):
        for ey in (-0.725, 0.725):
            b.add_beveled_box((ex, ey, 0.45), (0.09, 0.09, 0.70), "Mat_Steel_Dark", bevel_width=0.010, bevel_segments=2)
    for fy in (-0.46, 0.46):
        b.add_beveled_box(( 0.446, fy, 0.50), (0.022, 0.055, 0.54), "Mat_Steel_Dark", bevel_width=0.005)
        b.add_beveled_box((-0.446, fy, 0.50), (0.022, 0.055, 0.54), "Mat_Steel_Dark", bevel_width=0.005)

    for side in (-1.0, 1.0):
        b.add_beveled_box((0.0, side * 0.755, 0.54), (0.28, 0.04, 0.10), "Mat_Steel_Dark", bevel_width=0.006)
        b.add_cylinder_hd((0.0, side * 0.79, 0.50), 0.020, 0.020, 0.24, "Mat_Brass_Aged", segments=18, rot_deg=(0.0, 90.0, 0.0))

    for ly in (-0.46, 0.46):
        b.add_beveled_box((0.460, ly, 0.72), (0.036, 0.095, 0.11), "Mat_Brass_Aged", bevel_width=0.005)

    # Placa central verde oliva + TRES SIGNOS DE INTERROGACION DORADOS '?  ?  ?' EN EL FRENTE!
    b.add_beveled_box((0.444, 0.0, 0.51), (0.016, 0.82, 0.42), "Mat_Olive_Drab", bevel_width=0.005)
    _add_question_mark_3d(b, 0.462,  0.00, 0.52, scale=1.08, mat="Mat_Crate_Emblem", on_lid=False)
    _add_question_mark_3d(b, 0.458, -0.27, 0.51, scale=0.76, mat="Mat_Crate_Emblem", on_lid=False)
    _add_question_mark_3d(b, 0.458,  0.27, 0.51, scale=0.76, mat="Mat_Crate_Emblem", on_lid=False)

    b.finish_and_export(STAGING_DIR, uniform_scale=100.0, uv_mode="box", uv_box_cm=55.0, sharp_angle_deg=42.0, material_loader=bu.get_or_create_material)

    # =========================================================================
    # 2. SM_WeaponCrate_Lid (Pivote exacto en bisagra trasera X=0, Y=0, Z=0 -> extiende X: 0..0.90m!)
    # =========================================================================
    hd.clear_scene()
    b_lid = hd.HDMeshBuilder("SM_WeaponCrate_Lid")

    b_lid.add_beveled_box((0.45, 0.0, 0.05), (0.90, 1.50, 0.09), "Mat_Wood_Dark", bevel_width=0.014, bevel_segments=3)
    b_lid.add_beveled_box((0.45, 0.0, 0.102), (0.78, 1.36, 0.036), "Mat_Olive_Drab", bevel_width=0.008, bevel_segments=2)

    # Marco perimetral y costillas de acero oscuro
    b_lid.add_beveled_box((0.028, 0.0, 0.055), (0.056, 1.52, 0.11), "Mat_Steel_Dark", bevel_width=0.008)
    b_lid.add_beveled_box((0.872, 0.0, 0.055), (0.056, 1.52, 0.11), "Mat_Steel_Dark", bevel_width=0.008)
    b_lid.add_beveled_box((0.45, -0.725, 0.055), (0.90, 0.056, 0.11), "Mat_Steel_Dark", bevel_width=0.008)
    b_lid.add_beveled_box((0.45,  0.725, 0.055), (0.90, 0.056, 0.11), "Mat_Steel_Dark", bevel_width=0.008)
    for ry in (-0.46, 0.46):
        b_lid.add_beveled_box((0.45, ry, 0.112), (0.86, 0.06, 0.036), "Mat_Steel_Dark", bevel_width=0.006)
        b_lid.add_beveled_box((0.906, ry, 0.02), (0.038, 0.095, 0.088), "Mat_Brass_Aged", bevel_width=0.005)

    # Signos '?' dorados tambien sobre la tapa superior!
    _add_question_mark_3d(b_lid, 0.47,  0.00, 0.132, scale=0.95, mat="Mat_Crate_Emblem", on_lid=True)
    _add_question_mark_3d(b_lid, 0.47, -0.27, 0.130, scale=0.68, mat="Mat_Crate_Emblem", on_lid=True)
    _add_question_mark_3d(b_lid, 0.47,  0.27, 0.130, scale=0.68, mat="Mat_Crate_Emblem", on_lid=True)

    for hy in (-0.48, 0.0, 0.48):
        b_lid.add_cylinder_hd((0.0, hy, 0.0), 0.030, 0.030, 0.14, "Mat_Steel_Worn", segments=20, rot_deg=(90.0, 0.0, 0.0))

    b_lid.finish_and_export(STAGING_DIR, uniform_scale=100.0, uv_mode="box", uv_box_cm=55.0, sharp_angle_deg=42.0, material_loader=bu.get_or_create_material)
    print("[Mystery Box Clasica '?' Exportada] SM_WeaponCrate_Body + SM_WeaponCrate_Lid listos.")


if __name__ == "__main__":
    build_classic_mystery_box()
