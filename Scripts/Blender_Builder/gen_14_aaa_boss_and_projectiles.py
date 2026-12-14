# -*- coding: utf-8 -*-
"""
gen_14_aaa_boss_and_projectiles.py
Construye en Alta Definicion AAA (cero bloques cuadrados) y hornea en GPU Cycles 2K (RTX OptiX):
1. Jefe Final OMEGA-09 articulado:
   - SM_Boss_Body.fbx, SM_Boss_Head.fbx, SM_Boss_ArmL.fbx, SM_Boss_ArmR.fbx
   - SM_FinalBoss.fbx (estatua ensamblada completa)
   - SM_Boss_FrenzyAura.fbx (anillos helicoidales de energia de Fase 3)
   -> Texturas 2048x2048 horneadas en GPU: T_Hero_Boss_D.png, T_Hero_Boss_N.png, T_Hero_Boss_ORM.png
2. Proyectiles Realistas Dedicados del Jefe Final + FX Volumetricos:
   - SM_Boss_OrbProjectile.fbx  (Orbe de escoria/plasma volcanico con anillos giroscopicos -> T_Hero_BossOrb_D/N/ORM 2K)
   - SM_Boss_MortarBomb.fbx     (Ojiva termobarica acorazada de mortero con aletas y nucleo -> T_Hero_BossBomb_D/N/ORM 2K)
   - SM_FX_Fireball.fbx, SM_FX_ShockwaveRing.fbx, SM_FX_Debris.fbx, SM_FX_WarningRing.fbx, SM_FX_LaserBeam.fbx
"""
import os
import sys
import json
import math
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "Content", "Models")
STAGING_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_utils as bu
import hd_aaa_builder as hd


def _register_manifest_entries(entries_dict):
    man_path = os.path.join(TEX_OUT_DIR, "textures_v3_polish_manifest.json")
    data = {}
    if os.path.exists(man_path):
        try:
            with open(man_path, "r", encoding="utf-8") as rf:
                data.update(json.load(rf))
        except Exception:
            pass
    data.update(entries_dict)
    os.makedirs(TEX_OUT_DIR, exist_ok=True)
    with open(man_path, "w", encoding="utf-8") as wf:
        json.dump(data, wf, indent=2)


def _create_emissive_mat(name, color_rgba, strength=4.0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color_rgba
        bsdf.inputs["Roughness"].default_value = 0.18
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = color_rgba
            bsdf.inputs["Emission Strength"].default_value = strength
    return mat


# =============================================================================
# 1. PROYECTILES REALISTAS DEL JEFE FINAL (ORBE DE PLASMA-ESCORIA + BOMBA MORTERO)
# =============================================================================
def build_boss_orb_projectile(output_dir=OUTPUT_DIR):
    """
    SM_Boss_OrbProjectile.fbx:
    Nucleo esferico de magma/plasma rodeado de corteza volcanica fracturada de alta resolucion,
    espinas de estela aerodinamica hacia -X y 2 aros giroscopicos de contencion en hierro forjado.
    Radio ~24cm (diametro ~48cm, pivote exacto en 0,0,0).
    """
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Boss_OrbProjectile")

    # Nucleo interno incandescente visible entre las grietas de escoria
    b.add_sculpted_sphere((0.0, 0.0, 0.0), (0.155, 0.155, 0.155), "Mat_Boss_Core", subdivisions=4, noise_amp=0.012, noise_freq=9.0)

    # 12 placas/lobulos volcanicos organicos de escoria fundida orbitando el nucleo
    golden = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(14):
        z_u = 1.0 - (i / 13.0) * 2.0
        r_xy = math.sqrt(max(0.0, 1.0 - z_u * z_u))
        th = golden * i
        dir_v = Vector((math.cos(th) * r_xy, math.sin(th) * r_xy, z_u))
        pos = dir_v * 0.148
        rot_e = dir_v.to_track_quat('Z', 'X').to_euler()
        rot_deg = (math.degrees(rot_e.x), math.degrees(rot_e.y), math.degrees(rot_e.z))
        b.add_sculpted_sphere(
            pos, (0.082, 0.070, 0.036), "_Src_SlagCrust",
            subdivisions=3, rot_deg=rot_deg, noise_amp=0.014, noise_freq=14.0, seed_offset=i * 3.1
        )

    # 6 espinas de escoria/plasma arrastradas hacia -X (estela balistica realista)
    for k in range(6):
        ang = (2.0 * math.pi * k) / 6.0
        sy = math.cos(ang) * 0.135
        sz = math.sin(ang) * 0.135
        b.add_lofted_tube(
            [
                (( 0.04, sy * 0.85, sz * 0.85), 0.034, 0.028),
                ((-0.10, sy * 1.05, sz * 1.05), 0.022, 0.018),
                ((-0.26, sy * 0.65, sz * 0.65), 0.004, 0.004),
            ],
            "_Src_SlagCrust", segs_u=16, segs_v=12, noise_amp=0.005, noise_freq=18.0, seed_offset=k
        )

    # 2 anillos giroscopicos de contencion magnetica en hierro forjado con remaches
    for tilt_deg, rad in (((28.0, 16.0, 0.0), 0.225), ((-32.0, -18.0, 40.0), 0.205)):
        ring_stations = []
        n_seg = 36
        for s in range(n_seg + 1):
            a = (2.0 * math.pi * s) / n_seg
            p_local = Vector((math.cos(a) * rad, math.sin(a) * rad, 0.0))
            m_r = Euler((math.radians(tilt_deg[0]), math.radians(tilt_deg[1]), math.radians(tilt_deg[2])), 'XYZ').to_matrix()
            ring_stations.append((m_r @ p_local, 0.014, 0.022))
        b.add_lofted_tube(ring_stations, "_Src_OrbIron", segs_u=16, segs_v=40, cap_start=False, cap_end=False)

    # Materiales fuente Cycles para hornear el set 2K T_Hero_BossOrb
    def _loader(mname):
        if mname == "_Src_SlagCrust":
            return hd.build_hybrid_cycles_material(
                "_Src_SlagCrust", "Rock035",
                base_tint=(0.30, 0.12, 0.10),
                edge_wear_color=(0.95, 0.34, 0.10), edge_wear_amount=0.65,
                crevice_color=(0.03, 0.01, 0.01), crevice_amount=0.75,
                roughness_mult=0.95, metallic_override=0.35, box_scale=0.05, bump_strength=0.55,
            )
        if mname == "_Src_OrbIron":
            return hd.build_hybrid_cycles_material(
                "_Src_OrbIron", "Metal032",
                base_tint=(0.45, 0.44, 0.48),
                edge_wear_color=(0.86, 0.82, 0.78), edge_wear_amount=0.55,
                crevice_color=(0.14, 0.04, 0.02), crevice_amount=0.60,
                roughness_mult=0.85, metallic_override=0.90, box_scale=0.05, bump_strength=0.40,
            )
        return _create_emissive_mat(mname, (1.0, 0.24, 0.08, 1.0), strength=6.0)

    obj = b.build_blender_object(uniform_scale=100.0, uv_mode="smart_atlas", sharp_angle_deg=44.0, material_loader=_loader)
    hd.bake_object_pbr_maps(obj, "T_Hero_BossOrb", out_dir=TEX_OUT_DIR, resolution=2048, samples=20)
    _register_manifest_entries({
        "T_Hero_BossOrb_D.png": "tiling_albedo",
        "T_Hero_BossOrb_N.png": "tiling_normal",
        "T_Hero_BossOrb_ORM.png": "tiling_orm",
    })

    # Reasignar los slots no emisivos a un unico slot limpio Mat_Hero_BossOrb para UE5!
    hero_mat = bu.get_or_create_material("Mat_Hero_BossOrb")
    core_mat = bu.get_or_create_material("Mat_Boss_Core")
    mesh = obj.data
    old_names = [m.name if m else "" for m in mesh.materials]
    poly_old_names = [old_names[p.material_index] if p.material_index < len(old_names) else "" for p in mesh.polygons]
    mesh.materials.clear()
    mesh.materials.append(hero_mat)  # idx 0
    mesh.materials.append(core_mat)  # idx 1
    for poly, oname in zip(mesh.polygons, poly_old_names):
        poly.material_index = 1 if oname == "Mat_Boss_Core" else 0

    return hd.export_object_fbx(obj, output_dir, "SM_Boss_OrbProjectile", also_staging_dir=STAGING_DIR)


def build_boss_mortar_bomb(output_dir=OUTPUT_DIR):
    """
    SM_Boss_MortarBomb.fbx:
    Ojiva termobarica pesada de mortero (+X punta de ojiva, -X cola estabilizadora con 6 aletas).
    Largo ~58cm, diametro ~34cm, con camaras ecuatoriales de plasma carmesi incandescente.
    """
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Boss_MortarBomb")

    # Cuerpo aerodinamico torneado de la ojiva termobarica (-0.28m a +0.28m)
    warhead_prof = [
        (-0.28, 0.0),
        (-0.28, 0.082),
        (-0.22, 0.095),
        (-0.14, 0.145),
        (-0.05, 0.165),
        (-0.04, 0.132),  # Canal hundido para las rejillas de magma
        ( 0.04, 0.132),
        ( 0.05, 0.165),
        ( 0.14, 0.152),
        ( 0.22, 0.105),
        ( 0.27, 0.042),
        ( 0.29, 0.0),
    ]
    b.add_lathe_x((0.0, 0.0, 0.0), warhead_prof, "_Src_BombArmor", segments=40)

    # Nucleo de magma incandescente asomando por el canal ecuatorial + espoleta frontal luminosa
    b.add_cylinder_hd((0.0, 0.0, 0.0), 0.146, 0.146, 0.072, "Mat_Boss_Core", segments=36, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.003)
    b.add_sculpted_sphere((0.285, 0.0, 0.0), (0.032, 0.032, 0.032), "Mat_Boss_Core", subdivisions=3)

    # 8 costillas blindadas longitudinales abrazando la camara de plasma + pernos
    for i in range(8):
        ang = (2.0 * math.pi * i) / 8.0
        cy = math.cos(ang) * 0.156
        cz = math.sin(ang) * 0.156
        b.add_beveled_box(
            (0.0, cy, cz), (0.14, 0.026, 0.028), "_Src_BombRust",
            rot_deg=(math.degrees(ang), 0.0, 0.0), bevel_width=0.003, bevel_segments=2
        )

    # 6 aletas estabilizadoras balisticas traseras biseladas + aro protector de cola
    for i in range(6):
        ang = (2.0 * math.pi * i) / 6.0
        fy = math.cos(ang) * 0.135
        fz = math.sin(ang) * 0.135
        b.add_beveled_box(
            (-0.21, fy, fz), (0.14, 0.012, 0.095), "_Src_BombArmor",
            rot_deg=(math.degrees(ang) + 90.0, 0.0, 0.0), bevel_width=0.002, bevel_segments=2, taper_front_z=0.45
        )
    # Aro anular estabilizador alrededor de las aletas
    ring_st = []
    for s in range(37):
        a = (2.0 * math.pi * s) / 36.0
        ring_st.append(((-0.23, math.cos(a) * 0.175, math.sin(a) * 0.175), 0.008, 0.022))
    b.add_lofted_tube(ring_st, "_Src_BombRust", segs_u=14, segs_v=38, cap_start=False, cap_end=False)

    def _loader(mname):
        if mname == "_Src_BombArmor":
            return hd.build_hybrid_cycles_material(
                "_Src_BombArmor", "Metal032",
                base_tint=(0.36, 0.38, 0.42),
                edge_wear_color=(0.82, 0.84, 0.88), edge_wear_amount=0.52,
                crevice_color=(0.05, 0.02, 0.02), crevice_amount=0.65,
                roughness_mult=0.88, metallic_override=0.90, box_scale=0.045, bump_strength=0.38,
            )
        if mname == "_Src_BombRust":
            return hd.build_hybrid_cycles_material(
                "_Src_BombRust", "Rust004",
                base_tint=(0.76, 0.28, 0.20),
                edge_wear_color=(0.75, 0.76, 0.80), edge_wear_amount=0.45,
                crevice_color=(0.06, 0.02, 0.01), crevice_amount=0.60,
                roughness_mult=0.95, metallic_override=0.55, box_scale=0.045, bump_strength=0.45,
            )
        return _create_emissive_mat(mname, (1.0, 0.22, 0.06, 1.0), strength=6.0)

    obj = b.build_blender_object(uniform_scale=100.0, uv_mode="smart_atlas", sharp_angle_deg=42.0, material_loader=_loader)
    hd.bake_object_pbr_maps(obj, "T_Hero_BossBomb", out_dir=TEX_OUT_DIR, resolution=2048, samples=20)
    _register_manifest_entries({
        "T_Hero_BossBomb_D.png": "tiling_albedo",
        "T_Hero_BossBomb_N.png": "tiling_normal",
        "T_Hero_BossBomb_ORM.png": "tiling_orm",
    })

    hero_mat = bu.get_or_create_material("Mat_Hero_BossBomb")
    core_mat = bu.get_or_create_material("Mat_Boss_Core")
    mesh = obj.data
    old_names = [m.name if m else "" for m in mesh.materials]
    poly_old_names = [old_names[p.material_index] if p.material_index < len(old_names) else "" for p in mesh.polygons]
    mesh.materials.clear()
    mesh.materials.append(hero_mat)
    mesh.materials.append(core_mat)
    for poly, oname in zip(mesh.polygons, poly_old_names):
        poly.material_index = 1 if oname == "Mat_Boss_Core" else 0

    return hd.export_object_fbx(obj, output_dir, "SM_Boss_MortarBomb", also_staging_dir=STAGING_DIR)


# =============================================================================
# 2. FX VOLUMETRICOS DE ALTA RESOLUCION (EXPLOSIONES, ONDAS, ESQUIRLAS Y LASER)
# =============================================================================
def build_hd_boss_fx_models(output_dir=OUTPUT_DIR):
    # A) SM_FX_Fireball: Nube piroclastica multi-lobulo esculpida suave (cero icosaedros facetados!)
    hd.clear_scene()
    bf = hd.HDMeshBuilder("SM_FX_Fireball")
    bf.add_sculpted_sphere((0.0, 0.0, 0.0), (0.50, 0.50, 0.48), "Mat_FX_FireCore", subdivisions=4, noise_amp=0.065, noise_freq=4.5, seed_offset=1.0)
    lobes = [
        (( 0.34,  0.14,  0.22), (0.36, 0.34, 0.32), 2.1),
        ((-0.32, -0.18,  0.24), (0.35, 0.33, 0.32), 3.4),
        (( 0.10,  0.36, -0.10), (0.33, 0.35, 0.30), 4.8),
        ((-0.15, -0.34, -0.12), (0.34, 0.32, 0.30), 6.2),
        (( 0.08, -0.08,  0.42), (0.36, 0.36, 0.34), 7.7),
        ((-0.24,  0.26,  0.08), (0.30, 0.31, 0.29), 9.1),
    ]
    for loc, rads, sd in lobes:
        bf.add_sculpted_sphere(loc, rads, "Mat_FX_FireOuter", subdivisions=3, noise_amp=0.055, noise_freq=5.2, seed_offset=sd)
    bf.finish_and_export(output_dir, material_loader=bu.get_or_create_material, also_staging_dir=STAGING_DIR)

    # B) SM_FX_ShockwaveRing: Toroide continuo suave de 64 segmentos con doble onda de presion
    hd.clear_scene()
    bs = hd.HDMeshBuilder("SM_FX_ShockwaveRing")
    for r_maj, rx_t, rz_t, m_n in ((0.89, 0.11, 0.032, "Mat_FX_Shockwave"), (0.58, 0.065, 0.024, "Mat_FX_FireCore")):
        pts = [((math.cos(2 * math.pi * i / 64) * r_maj, math.sin(2 * math.pi * i / 64) * r_maj, 0.03), rx_t, rz_t) for i in range(65)]
        bs.add_lofted_tube(pts, m_n, segs_u=18, segs_v=66, cap_start=False, cap_end=False)
    bs.finish_and_export(output_dir, material_loader=bu.get_or_create_material, also_staging_dir=STAGING_DIR)

    # C) SM_FX_Debris: Fragmento irregular de escoria incandescente y metralla retorcida
    hd.clear_scene()
    bd = hd.HDMeshBuilder("SM_FX_Debris")
    bd.add_sculpted_sphere((0.0, 0.0, 0.0), (0.085, 0.055, 0.065), "Mat_FX_FireCore", subdivisions=3, noise_amp=0.025, noise_freq=14.0, seed_offset=4.2)
    bd.add_sculpted_sphere((0.045, 0.02, 0.025), (0.065, 0.038, 0.042), "Mat_Boss_Iron", subdivisions=3, noise_amp=0.018, noise_freq=16.0, seed_offset=8.5)
    bd.finish_and_export(output_dir, material_loader=bu.get_or_create_material, also_staging_dir=STAGING_DIR)

    # D) SM_FX_WarningRing: Anillo holografico circular de 64 segmentos + reticulo biselado de impacto
    hd.clear_scene()
    bw = hd.HDMeshBuilder("SM_FX_WarningRing")
    for r_maj, rx_t, m_n in ((0.93, 0.065, "Mat_FX_WarningRed"), (0.52, 0.045, "Mat_FX_FireOuter")):
        pts = [((math.cos(2 * math.pi * i / 64) * r_maj, math.sin(2 * math.pi * i / 64) * r_maj, 0.02), rx_t, 0.018) for i in range(65)]
        bw.add_lofted_tube(pts, m_n, segs_u=14, segs_v=66, cap_start=False, cap_end=False)
    for yaw_d in (45.0, -45.0):
        bw.add_beveled_box((0.0, 0.0, 0.022), (0.76, 0.042, 0.018), "Mat_FX_WarningRed", rot_deg=(0.0, 0.0, yaw_d), bevel_width=0.004)
    bw.finish_and_export(output_dir, material_loader=bu.get_or_create_material, also_staging_dir=STAGING_DIR)

    # E) SM_FX_LaserBeam: Haz de plasma unitario [0.0 -> 1.0m en +X] con doble filamento helicoidal magnetico!
    hd.clear_scene()
    bl = hd.HDMeshBuilder("SM_FX_LaserBeam")
    bl.add_cylinder_hd((0.50, 0.0, 0.0), 0.062, 0.062, 1.00, "Mat_FX_FireCore", segments=32, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0)
    bl.add_cylinder_hd((0.50, 0.0, 0.0), 0.115, 0.115, 1.00, "Mat_FX_LaserBeam", segments=36, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0)
    for phase_h in (0.0, math.pi):
        h_pts = []
        for s in range(28):
            fx = s / 27.0
            ang = fx * math.pi * 4.0 + phase_h
            h_pts.append(((fx, math.cos(ang) * 0.125, math.sin(ang) * 0.125), 0.018, 0.018))
        bl.add_lofted_tube(h_pts, "Mat_FX_FireCore", segs_u=12, segs_v=30, cap_start=True, cap_end=True)
    bl.finish_and_export(output_dir, material_loader=bu.get_or_create_material, also_staging_dir=STAGING_DIR)


# =============================================================================
# 3. JEFE FINAL OMEGA-09 AAA (BODY + HEAD + ARML + ARMR + FRENZY AURA + STATUE)
# =============================================================================
def _build_omega09_body_builder():
    """Pivote planta de los pies (0,0,0). Hombros en (0.02, +-0.56, 2.22), cuello en (0.06, 0.0, 2.38)."""
    b = hd.HDMeshBuilder("SM_Boss_Body")

    for side in (-1.0, 1.0):
        y = side * 0.27
        # 1. Botas acorazadas de asedio con garras frontales y pistones de tobillo (Z: 0.0 .. 0.32m)
        b.add_beveled_box((0.06, y, 0.055), (0.46, 0.26, 0.11), "_Src_BossIron", bevel_width=0.018, bevel_segments=3, taper_top_y=0.92)
        b.add_sculpted_sphere((0.10, y, 0.13), (0.20, 0.125, 0.095), "_Src_BossIron", subdivisions=3)
        # 3 espolones frontales de hierro en la puntera
        for ty_off in (-0.075, 0.0, 0.075):
            b.add_lofted_tube(
                [
                    ((0.24, y + ty_off, 0.055), 0.032, 0.028),
                    ((0.33, y + ty_off * 1.08, 0.032), 0.018, 0.015),
                    ((0.38, y + ty_off * 1.12, 0.015), 0.004, 0.004),
                ],
                "_Src_BossSteel", segs_u=14, segs_v=10
            )
        # Talonera blindada + 2 pistones hidraulicos traseros
        b.add_beveled_box((-0.14, y, 0.14), (0.12, 0.22, 0.18), "_Src_BossRust", bevel_width=0.012, bevel_segments=3)
        for py_off in (-0.065, 0.065):
            b.add_cylinder_hd((-0.12, y + py_off, 0.34), 0.024, 0.024, 0.36, "_Src_BossSteel", segments=20, rot_deg=(0.0, 8.0, 0.0))

        # 2. Grebas anatomicas blindadas + paquetes musculares biomecanicos (Z: 0.18 .. 0.76m)
        b.add_lofted_tube(
            [
                (( 0.01, y, 0.18), 0.125, 0.135),
                ((-0.01, y, 0.44), 0.165, 0.175),
                (( 0.01, y, 0.72), 0.148, 0.155),
            ],
            "_Src_BossFlesh", segs_u=28, segs_v=18, lobe_freq=5, lobe_amp=0.08, noise_amp=0.006, seed_offset=side * 2.0
        )
        # Placa frontal curva de la espinillera
        b.add_lofted_tube(
            [
                ((0.09, y, 0.22), 0.065, 0.125),
                ((0.12, y, 0.48), 0.075, 0.145),
                ((0.13, y, 0.70), 0.068, 0.135),
            ],
            "_Src_BossIron", segs_u=24, segs_v=14
        )
        # Rodillera acorazada con cuerno frontal de impacto (Z: 0.74m)
        b.add_sculpted_sphere((0.14, y, 0.75), (0.11, 0.135, 0.13), "_Src_BossRust", subdivisions=3)
        b.add_lofted_tube(
            [
                ((0.18, y, 0.74), 0.048, 0.042),
                ((0.27, y, 0.79), 0.024, 0.020),
                ((0.33, y, 0.85), 0.004, 0.004),
            ],
            "_Src_BossSteel", segs_u=16, segs_v=10
        )

        # 3. Muslos colosales con fibras biomecanicas y quijotes laterales (Z: 0.76 .. 1.34m)
        b.add_lofted_tube(
            [
                ((0.01, y, 0.76), 0.155, 0.165),
                ((0.02, y * 1.03, 1.04), 0.205, 0.215),
                ((0.00, y * 0.96, 1.32), 0.195, 0.205),
            ],
            "_Src_BossFlesh", segs_u=28, segs_v=18, lobe_freq=4, lobe_amp=0.09, noise_amp=0.007, seed_offset=side * 5.0
        )
        b.add_beveled_box((0.03, y * 1.38, 1.06), (0.28, 0.07, 0.42), "_Src_BossIron", rot_deg=(side * 8.0, 0.0, 0.0), bevel_width=0.015, bevel_segments=3)

    # 4. Cintura acorazada, pelvis y faldon desgarrado frontal/trasero (Z: 1.22 .. 1.54m)
    b.add_sculpted_sphere((0.01, 0.0, 1.34), (0.25, 0.42, 0.18), "_Src_BossIron", subdivisions=4)
    b.add_beveled_box((0.22, 0.0, 1.34), (0.10, 0.36, 0.24), "_Src_BossRust", bevel_width=0.016, bevel_segments=3)
    # Faldon de tela pesada/malla rasgada colgando del cinturon
    b.add_torn_drape(
        [
            ((0.02, 0.0, 1.02), 0.24, 0.39),
            ((0.01, 0.0, 1.20), 0.25, 0.41),
            ((0.01, 0.0, 1.36), 0.24, 0.40),
        ],
        "_Src_BossCloth", thickness=0.014, folds=10, fold_amp=0.015, tear_bottom=0.07, segs_u=44, segs_v=18, seed=99
    )

    # 5. Torso Colosal Biomecanico en V + Columna Vertebral Expuesta + Reactor Pectoral (Z: 1.42 .. 2.38m)
    b.add_lofted_tube(
        [
            ((0.00, 0.0, 1.40), 0.24, 0.36),
            ((0.02, 0.0, 1.68), 0.29, 0.43),
            ((0.04, 0.0, 1.98), 0.34, 0.52),
            ((0.04, 0.0, 2.24), 0.31, 0.54),
            ((0.05, 0.0, 2.39), 0.18, 0.24),
        ],
        "_Src_BossFlesh", segs_u=36, segs_v=26, lobe_freq=6, lobe_amp=0.06, noise_amp=0.009, seed_offset=11.0
    )
    # Coraza pectoral forjada envolviendo el torso superior + costillas de acero
    b.add_sculpted_sphere((0.10, 0.0, 2.02), (0.28, 0.48, 0.34), "_Src_BossIron", subdivisions=4, noise_amp=0.006, noise_freq=8.0)
    for rz_i, rz in enumerate((1.62, 1.76, 1.90, 2.14)):
        for side in (-1.0, 1.0):
            r_curve = [
                ((-0.14, side * 0.18, rz + 0.04), 0.028, 0.036),
                (( 0.06, side * (0.38 + rz_i * 0.025), rz), 0.032, 0.042),
                (( 0.27, side * 0.20, rz - 0.02), 0.028, 0.036),
            ]
            b.add_lofted_tube(r_curve, "_Src_BossIron", segs_u=16, segs_v=14)

    # Camara circular del Reactor Pectoral OMEGA-09 en (0.35, 0.0, 1.98) con 8 garras radiales y nucleo emisivo
    b.add_lathe_x(
        (0.0, 0.0, 1.98),
        [
            (0.24, 0.23),
            (0.35, 0.22),
            (0.39, 0.185),
            (0.36, 0.150),
            (0.31, 0.145),
        ],
        "_Src_BossRust", segments=36
    )
    b.add_sculpted_sphere((0.34, 0.0, 1.98), (0.065, 0.148, 0.148), "Mat_Boss_Core", subdivisions=4, noise_amp=0.006, noise_freq=14.0)
    for k in range(8):
        ang = (2.0 * math.pi * k) / 8.0
        cy = math.cos(ang) * 0.175
        cz = 1.98 + math.sin(ang) * 0.175
        b.add_beveled_box((0.375, cy, cz), (0.055, 0.032, 0.065), "_Src_BossSteel", rot_deg=(math.degrees(ang), 0.0, 0.0), bevel_width=0.005)

    # Columna vertebral dorsal biomecanica + 2 chimeneas/reactores dorsales humeantes
    for vz in range(9):
        zz = 1.48 + vz * 0.095
        b.add_sculpted_sphere((-0.26 - 0.02 * math.sin(vz * 0.4), 0.0, zz), (0.065, 0.075, 0.048), "_Src_BossSteel", subdivisions=2)
    for side in (-1.0, 1.0):
        b.add_cylinder_hd((-0.28, side * 0.25, 2.12), 0.088, 0.072, 0.56, "_Src_BossIron", segments=28, rot_deg=(0.0, -16.0, 0.0), bevel_caps=0.008)
        b.add_cylinder_hd((-0.36, side * 0.25, 2.40), 0.062, 0.068, 0.12, "Mat_Boss_Core", segments=24, rot_deg=(0.0, -16.0, 0.0), bevel_caps=0.004)
        # Conducto corrugado del reactor dorsal al hombro (0.02, +-0.56, 2.22)
        b.add_lofted_tube(
            [
                ((-0.24, side * 0.25, 2.26), 0.042, 0.042),
                ((-0.14, side * 0.42, 2.34), 0.045, 0.045),
                (( 0.02, side * 0.52, 2.24), 0.048, 0.048),
            ],
            "_Src_BossRust", segs_u=20, segs_v=18, lobe_freq=8, lobe_amp=0.08
        )
        # Collar esferico de articulacion del hombro exactamente en (0.02, +-0.54, 2.22)
        b.add_sculpted_sphere((0.02, side * 0.53, 2.22), (0.14, 0.12, 0.14), "_Src_BossSteel", subdivisions=3)

    return b


def _build_omega09_head_builder():
    """Pivote base del cuello (0,0,0), montado en (0.06, 0.0, 2.38)."""
    b = hd.HDMeshBuilder("SM_Boss_Head")

    # Cuello biomecanico musculoso + gorguera blindada
    b.add_lofted_tube(
        [
            ((0.00, 0.0, -0.02), 0.145, 0.155),
            ((0.02, 0.0,  0.08), 0.135, 0.145),
            ((0.03, 0.0,  0.18), 0.155, 0.165),
        ],
        "_Src_BossFlesh", segs_u=28, segs_v=12, lobe_freq=6, lobe_amp=0.08
    )
    # Craneo acorazado esculpido con cresta sagital y pomulos de hierro
    b.add_sculpted_sphere((0.04, 0.0, 0.25), (0.21, 0.195, 0.19), "_Src_BossIron", subdivisions=4, noise_amp=0.005, noise_freq=10.0)
    b.add_sculpted_sphere((0.12, 0.0, 0.31), (0.16, 0.175, 0.085), "_Src_BossRust", subdivisions=3)

    # Mandibula inferior pesada con respiradores laterales y colmillos metalicos
    b.add_sculpted_sphere((0.14, 0.0, 0.11), (0.135, 0.155, 0.085), "_Src_BossIron", subdivisions=3)
    for side in (-1.0, 1.0):
        b.add_cylinder_hd((0.13, side * 0.155, 0.11), 0.048, 0.042, 0.11, "_Src_BossRust", segments=24, rot_deg=(side * 32.0, 72.0, 0.0))
        # Colmillos mandibulares inferiores
        for fy_i, fy in enumerate((0.04, 0.085)):
            b.add_lofted_tube(
                [
                    ((0.23 - fy_i * 0.02, side * fy, 0.11), 0.016, 0.014),
                    ((0.25 - fy_i * 0.02, side * fy, 0.165), 0.003, 0.003),
                ],
                "_Src_BossSteel", segs_u=12, segs_v=8
            )

    # Visera ranurada amenazante con brillo ardiente (Mat_Boss_Visor) hundida bajo el ceño blindado
    b.add_sculpted_sphere((0.205, 0.0, 0.225), (0.055, 0.145, 0.042), "Mat_Boss_Visor", subdivisions=3)
    b.add_beveled_box((0.22, 0.0, 0.268), (0.08, 0.30, 0.032), "_Src_BossIron", rot_deg=(0.0, 12.0, 0.0), bevel_width=0.006)

    # 2 Cuernos colosales curvos de hierro forjado hacia afuera, arriba y adelante + 2 cuernos secundarios
    for side in (-1.0, 1.0):
        horn_main = [
            ((0.04, side * 0.15, 0.30), 0.072, 0.068),
            ((0.06, side * 0.27, 0.38), 0.058, 0.054),
            ((0.15, side * 0.35, 0.49), 0.040, 0.038),
            ((0.28, side * 0.31, 0.60), 0.022, 0.020),
            ((0.38, side * 0.22, 0.68), 0.004, 0.004),
        ]
        b.add_lofted_tube(horn_main, "_Src_BossSteel", segs_u=22, segs_v=24, lobe_freq=6, lobe_amp=0.06, noise_amp=0.003, seed_offset=side * 9.0)
        horn_sub = [
            ((-0.05, side * 0.13, 0.34), 0.042, 0.040),
            ((-0.12, side * 0.21, 0.45), 0.024, 0.022),
            ((-0.18, side * 0.24, 0.54), 0.004, 0.004),
        ]
        b.add_lofted_tube(horn_sub, "_Src_BossRust", segs_u=16, segs_v=14)

    return b


def _build_omega09_arm_l_builder():
    """Brazo izquierdo de asedio con hombrera catedralicia y garra trituradora de plasma. Pivote hombro (0,0,0)."""
    b = hd.HDMeshBuilder("SM_Boss_ArmL")

    # Hombrera gigante de 3 placas curvas superpuestas + 3 puas curvas forjadas
    for tier_i, (dz, sc_p, mat_p) in enumerate(((0.04, 1.0, "_Src_BossIron"), (0.12, 0.88, "_Src_BossRust"), (0.19, 0.72, "_Src_BossIron"))):
        b.add_sculpted_sphere((0.0, -0.06 - tier_i * 0.015, dz), (0.23 * sc_p, 0.20 * sc_p, 0.13 * sc_p), mat_p, subdivisions=3, flatten_bottom=0.45)
    for sp_x, sp_z in ((-0.10, 0.20), (0.0, 0.24), (0.10, 0.20)):
        b.add_lofted_tube(
            [
                ((sp_x, -0.09, sp_z), 0.042, 0.038),
                ((sp_x * 1.15, -0.17, sp_z + 0.13), 0.022, 0.020),
                ((sp_x * 1.25, -0.23, sp_z + 0.24), 0.004, 0.004),
            ],
            "_Src_BossSteel", segs_u=16, segs_v=12
        )

    # Biceps biomecanico + antebrazo blindado pesado hacia (+0.48, +0.08, -0.70)
    b.add_lofted_tube(
        [
            ((0.00,  0.00,  0.00), 0.125, 0.125),
            ((0.05, -0.02, -0.22), 0.145, 0.155),
            ((0.12,  0.00, -0.40), 0.130, 0.135),
        ],
        "_Src_BossFlesh", segs_u=26, segs_v=16, lobe_freq=4, lobe_amp=0.09
    )
    b.add_lofted_tube(
        [
            ((0.12, 0.00, -0.40), 0.155, 0.165),
            ((0.28, 0.04, -0.56), 0.175, 0.185),
            ((0.46, 0.08, -0.70), 0.150, 0.165),
        ],
        "_Src_BossIron", segs_u=28, segs_v=18, lobe_freq=4, lobe_amp=0.05
    )
    # Escudo de guantelete biselado exterior + cuchilla termica de plasma
    b.add_beveled_box((0.34, -0.09, -0.56), (0.38, 0.06, 0.24), "_Src_BossRust", rot_deg=(12.0, 38.0, 0.0), bevel_width=0.012, bevel_segments=3)
    b.add_beveled_box((0.54, -0.10, -0.68), (0.32, 0.025, 0.12), "Mat_Boss_Core", rot_deg=(12.0, 38.0, 0.0), bevel_width=0.005, bevel_segments=2)

    # Mano/Garra mecanica articulada gigante de 4 talones curvos afilados + pulgar oponible
    palm_c = Vector((0.50, 0.09, -0.72))
    b.add_sculpted_sphere(palm_c, (0.11, 0.12, 0.095), "_Src_BossIron", subdivisions=3)
    for idx_c, cy_off in enumerate((-0.085, -0.028, 0.028, 0.085)):
        b.add_lofted_tube(
            [
                (palm_c + Vector((0.06, cy_off,  0.01)), 0.030, 0.026),
                (palm_c + Vector((0.16, cy_off * 1.05, -0.04)), 0.022, 0.019),
                (palm_c + Vector((0.24, cy_off * 0.90, -0.13)), 0.004, 0.004),
            ],
            "_Src_BossSteel", segs_u=14, segs_v=12
        )
    # Pulgar interior pesado
    b.add_lofted_tube(
        [
            (palm_c + Vector((0.02, 0.10, -0.03)), 0.034, 0.030),
            (palm_c + Vector((0.12, 0.13, -0.09)), 0.022, 0.020),
            (palm_c + Vector((0.19, 0.09, -0.15)), 0.005, 0.005),
        ],
        "_Src_BossSteel", segs_u=14, segs_v=10
    )
    return b


def _build_omega09_arm_r_builder():
    """Brazo derecho con Canon de Asedio Tri-Tubo de Plasma Pesado apuntando a +X. Pivote hombro (0,0,0)."""
    b = hd.HDMeshBuilder("SM_Boss_ArmR")

    # Hombrera derecha simetrica con 3 placas curvas y puas
    for tier_i, (dz, sc_p, mat_p) in enumerate(((0.04, 1.0, "_Src_BossIron"), (0.12, 0.88, "_Src_BossRust"), (0.19, 0.72, "_Src_BossIron"))):
        b.add_sculpted_sphere((0.0, 0.06 + tier_i * 0.015, dz), (0.23 * sc_p, 0.20 * sc_p, 0.13 * sc_p), mat_p, subdivisions=3, flatten_bottom=0.45)
    for sp_x, sp_z in ((-0.10, 0.20), (0.0, 0.24), (0.10, 0.20)):
        b.add_lofted_tube(
            [
                ((sp_x, 0.09, sp_z), 0.042, 0.038),
                ((sp_x * 1.15, 0.17, sp_z + 0.13), 0.022, 0.020),
                ((sp_x * 1.25, 0.23, sp_z + 0.24), 0.004, 0.004),
            ],
            "_Src_BossSteel", segs_u=16, segs_v=12
        )

    # Brazo superior biomecanico acoplado al chasis del canon en Z = -0.56
    b.add_lofted_tube(
        [
            ((0.00, 0.00,  0.00), 0.125, 0.125),
            ((0.06, 0.02, -0.24), 0.145, 0.155),
            ((0.15, 0.00, -0.46), 0.140, 0.145),
        ],
        "_Src_BossFlesh", segs_u=26, segs_v=16, lobe_freq=4, lobe_amp=0.09
    )

    # Cajon blindado del Canon de Asedio (X: 0.10 .. 0.66, Y: -0.02, Z: -0.56)
    cy = -0.02
    cz = -0.56
    b.add_beveled_box((0.38, cy, cz), (0.56, 0.25, 0.27), "_Src_BossIron", bevel_width=0.020, bevel_segments=3, taper_top_y=0.86)
    b.add_beveled_box((0.38, cy, cz + 0.145), (0.48, 0.18, 0.05), "_Src_BossRust", bevel_width=0.010, bevel_segments=2)
    # Tambor lateral de alimentacion de plasma + manguera de energia
    b.add_cylinder_hd((0.34, cy + 0.16, cz - 0.04), 0.105, 0.105, 0.14, "_Src_BossRust", segments=28, rot_deg=(90.0, 0.0, 0.0), bevel_caps=0.010)
    b.add_cylinder_hd((0.34, cy + 0.235, cz - 0.04), 0.055, 0.055, 0.02, "Mat_Boss_Core", segments=24, rot_deg=(90.0, 0.0, 0.0))

    # 3 Canones pesados torneados con anima hueca + 2 abrazaderas circulares + camara de boca incandescente
    for k in range(3):
        ang = (2.0 * math.pi * k) / 3.0 + math.pi / 6.0
        by = cy + math.cos(ang) * 0.062
        bz = cz + math.sin(ang) * 0.062
        b.add_gun_barrel_with_bore(
            start_x=0.62, length=0.42, y=by, z=bz,
            outer_r=0.038, bore_r=0.024,
            mat_barrel="_Src_BossSteel", mat_bore="Mat_Boss_Core",
            segments=28
        )
    for clamp_x in (0.76, 0.96):
        b.add_cylinder_hd((clamp_x, cy, cz), 0.118, 0.118, 0.036, "_Src_BossIron", segments=32, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.005)
    b.add_cylinder_hd((0.86, cy, cz), 0.095, 0.095, 0.12, "Mat_Boss_Core", segments=28, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.004)

    return b


def build_all_omega09_boss_assets(output_dir=OUTPUT_DIR):
    """
    Construye las 4 piezas articuladas de OMEGA-09, las ensambla en pose mundial para desenvolver UVs
    compartidas sin solapamientos y hornear un unico Atlas 2K PBR en GPU Cycles (con AO real entre piezas!),
    y luego exporta tanto SM_FinalBoss.fbx como las 4 piezas individuales con sus pivotes exactos!
    """
    hd.clear_scene()

    def _boss_src_loader(mname):
        if mname == "_Src_BossIron":
            return hd.build_hybrid_cycles_material(
                "_Src_BossIron", "Metal032",
                base_tint=(0.34, 0.35, 0.40),
                edge_wear_color=(0.82, 0.84, 0.88), edge_wear_amount=0.52,
                crevice_color=(0.04, 0.015, 0.015), crevice_amount=0.68,
                blood_stain_amount=0.18, roughness_mult=0.88, metallic_override=0.88, box_scale=0.022, bump_strength=0.42,
            )
        if mname == "_Src_BossRust":
            return hd.build_hybrid_cycles_material(
                "_Src_BossRust", "Rust004",
                base_tint=(0.72, 0.25, 0.19),
                edge_wear_color=(0.76, 0.78, 0.82), edge_wear_amount=0.46,
                crevice_color=(0.05, 0.015, 0.01), crevice_amount=0.65,
                blood_stain_amount=0.22, roughness_mult=0.95, metallic_override=0.52, box_scale=0.024, bump_strength=0.48,
            )
        if mname == "_Src_BossSteel":
            return hd.build_hybrid_cycles_material(
                "_Src_BossSteel", "Metal049A",
                base_tint=(0.68, 0.70, 0.75),
                edge_wear_color=(0.95, 0.95, 0.98), edge_wear_amount=0.48,
                crevice_color=(0.08, 0.03, 0.02), crevice_amount=0.60,
                roughness_mult=0.82, metallic_override=0.94, box_scale=0.025, bump_strength=0.32,
            )
        if mname == "_Src_BossFlesh":
            return hd.build_hybrid_cycles_material(
                "_Src_BossFlesh", "Leather034D",
                base_tint=(0.24, 0.12, 0.13),
                edge_wear_color=(0.48, 0.16, 0.14), edge_wear_amount=0.35,
                crevice_color=(0.03, 0.008, 0.008), crevice_amount=0.72,
                blood_stain_amount=0.38, roughness_mult=0.65, metallic_override=0.08, box_scale=0.030, bump_strength=0.45,
            )
        if mname == "_Src_BossCloth":
            return hd.build_hybrid_cycles_material(
                "_Src_BossCloth", "Fabric030",
                base_tint=(0.22, 0.20, 0.22),
                edge_wear_color=(0.38, 0.34, 0.32), edge_wear_amount=0.28,
                crevice_color=(0.04, 0.01, 0.01), crevice_amount=0.65,
                blood_stain_amount=0.35, roughness_mult=1.0, metallic_override=0.03, box_scale=0.030, bump_strength=0.42,
            )
        if mname == "Mat_Boss_Visor":
            return _create_emissive_mat("Mat_Boss_Visor", (1.0, 0.30, 0.10, 1.0), strength=5.5)
        return _create_emissive_mat(mname, (1.0, 0.18, 0.08, 1.0), strength=5.5)

    obj_body = _build_omega09_body_builder().build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=42.0, material_loader=_boss_src_loader)
    obj_head = _build_omega09_head_builder().build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=42.0, material_loader=_boss_src_loader)
    obj_arml = _build_omega09_arm_l_builder().build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=42.0, material_loader=_boss_src_loader)
    obj_armr = _build_omega09_arm_r_builder().build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=42.0, material_loader=_boss_src_loader)

    # Colocar en offsets exactos de v3_setup.py (en cm) para hornear AO cruzado real y estatua completa
    offsets = {
        obj_body: Vector((0.0, 0.0, 0.0)),
        obj_head: Vector((6.0, 0.0, 238.0)),
        obj_arml: Vector((2.0, -56.0, 222.0)),
        obj_armr: Vector((2.0,  56.0, 222.0)),
    }
    parts = [obj_body, obj_head, obj_arml, obj_armr]
    for o, loc_v in offsets.items():
        o.location = loc_v
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")

    # Multi-object Smart UV Project conjunto: las 4 piezas quedan empaquetadas sin solaparse en un unico Atlas 2K!
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj_body
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.008, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')

    # Duplicar y unir en SM_FinalBoss para hornear el Atlas 2048x2048 completo de una sola pasada en GPU!
    bpy.ops.object.select_all(action='DESELECT')
    dups = []
    for o in parts:
        d = o.copy()
        d.data = o.data.copy()
        bpy.context.collection.objects.link(d)
        d.select_set(True)
        dups.append(d)
    bpy.context.view_layer.objects.active = dups[0]
    bpy.ops.object.join()
    obj_statue = bpy.context.view_layer.objects.active
    obj_statue.name = "SM_FinalBoss"
    obj_statue.data.name = "SM_FinalBoss"
    # Poner origen de SM_FinalBoss en (0,0,0) (dups[0] era obj_body que ya estaba en 0,0,0)

    # Ocultar temporalmente las piezas sueltas durante el bake para evitar auto-interseccion doble!
    for o in parts:
        o.hide_render = True
        o.hide_viewport = True

    hd.bake_object_pbr_maps(obj_statue, "T_Hero_Boss", out_dir=TEX_OUT_DIR, resolution=2048, samples=24)
    _register_manifest_entries({
        "T_Hero_Boss_D.png": "tiling_albedo",
        "T_Hero_Boss_N.png": "tiling_normal",
        "T_Hero_Boss_ORM.png": "tiling_orm",
    })

    for o in parts:
        o.hide_render = False
        o.hide_viewport = False

    # Consolidar materiales de las 5 mallas a slots limpios de UE5: Mat_Hero_Boss, Mat_Boss_Core, Mat_Boss_Visor
    hero_mat = bu.get_or_create_material("Mat_Hero_Boss")
    core_mat = bu.get_or_create_material("Mat_Boss_Core")
    visor_mat = bu.get_or_create_material("Mat_Boss_Visor")

    for target_obj in parts + [obj_statue]:
        mesh = target_obj.data
        old_names = [m.name if m else "" for m in mesh.materials]
        poly_old_names = [old_names[p.material_index] if p.material_index < len(old_names) else "" for p in mesh.polygons]
        used_emissives = []
        for nm in ("Mat_Boss_Core", "Mat_Boss_Visor"):
            if nm in poly_old_names:
                used_emissives.append(nm)
        mesh.materials.clear()
        mesh.materials.append(hero_mat)
        slot_lookup = {"Mat_Hero_Boss": 0}
        for nm in used_emissives:
            slot_lookup[nm] = len(mesh.materials)
            mesh.materials.append(core_mat if nm == "Mat_Boss_Core" else visor_mat)
        for poly, oname in zip(mesh.polygons, poly_old_names):
            poly.material_index = slot_lookup.get(oname, 0)

    # Exportar estatua completa SM_FinalBoss.fbx y luego cada pieza articulada en su pivote local (0,0,0)
    hd.export_object_fbx(obj_statue, output_dir, "SM_FinalBoss", also_staging_dir=STAGING_DIR)
    for o in parts:
        o.location = Vector((0.0, 0.0, 0.0))
        hd.export_object_fbx(o, output_dir, o.name, also_staging_dir=STAGING_DIR)

    # Exportar SM_Boss_FrenzyAura.fbx: Triple helice energetica fracturada suave de Fase 3
    hd.clear_scene()
    ba = hd.HDMeshBuilder("SM_Boss_FrenzyAura")
    for ring_idx, (tx, ty, rad, m_name) in enumerate((
        ( 20.0,  14.0, 1.16, "Mat_Boss_Core"),
        (-24.0,  18.0, 0.98, "Mat_Boss_Visor"),
        (  8.0, -28.0, 1.06, "Mat_Boss_Core"),
    )):
        m_r = Euler((math.radians(tx), math.radians(ty), ring_idx * 0.9), 'XYZ').to_matrix()
        pts = []
        for s in range(49):
            a = (2.0 * math.pi * s) / 48.0
            wave_z = math.sin(a * 3.0) * 0.12
            p = m_r @ Vector((math.cos(a) * rad, math.sin(a) * rad, wave_z))
            pulse_r = 0.028 + 0.016 * abs(math.sin(a * 6.0))
            pts.append((p, pulse_r, pulse_r * 1.4))
        ba.add_lofted_tube(pts, m_name, segs_u=14, segs_v=50, cap_start=False, cap_end=False)
    ba.finish_and_export(output_dir, material_loader=bu.get_or_create_material, also_staging_dir=STAGING_DIR)


def main():
    print("=== CONSTRUYENDO JEFE FINAL OMEGA-09 AAA + PROYECTILES REALISTAS 2K ===")
    build_boss_orb_projectile(OUTPUT_DIR)
    build_boss_mortar_bomb(OUTPUT_DIR)
    build_hd_boss_fx_models(OUTPUT_DIR)
    build_all_omega09_boss_assets(OUTPUT_DIR)
    print("=== JEFE FINAL Y PROYECTILES COMPLETADOS ===")


if __name__ == "__main__":
    main()
