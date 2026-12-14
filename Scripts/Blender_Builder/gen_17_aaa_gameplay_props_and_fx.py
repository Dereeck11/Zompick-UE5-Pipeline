# -*- coding: utf-8 -*-
"""
gen_17_aaa_gameplay_props_and_fx.py
Modelado AAA de Alta Definicion (cero cubos planos / cero esferas sin textura) para Fase 2:
1. 3 Poses Anatomicas FPS de Manos con Guantes de 5 Dedos calibradas al milimetro alrededor de (0,0,0):
   - SM_FirstPersonArms        (Rifles, Escopetas, SMGs, Snipers, LMGs: mano derecha en gatillo + izquierda C-Clamp en guardamanos)
   - SM_FirstPersonArms_Pistol (Pistolas y Revolveres: agarre tactico a dos manos Thumbs-Forward envolviendo la cacha)
   - SM_FirstPersonArms_Knife  (Cuchillo: puno cerrado tras la guarda + mano izquierda en guardia CQC)
2. 5 Mallas 3D Balisticas y de Impacto (Reemplazo total de draw_debug_line y draw_debug_sphere!):
   - SM_FX_BulletTracer, SM_FX_ShellCasing, SM_FX_MuzzleFlash, SM_FX_ImpactBlood, SM_FX_ImpactSpark
3. Llave Maestra y Power-Ups Rehechos en Alta Definicion con Materiales PBR 2K:
   - SM_RoomKey, SM_Drop_Points, SM_Drop_Medkit, SM_Drop_Shield, SM_Drop_Ammo
4. Barras 3D Flotantes Biseladas para Zombis y Perros (Adios BasicShapes/Cube!):
   - SM_UI_EnemyBarFrame, SM_UI_EnemyBarFill
5. Brechas Variadas, Puertas, Caja Militar y Props de Sala Biselados:
   - SM_SpawnBreach, SM_BreachGate, SM_Spawn_FloorGrate (alcantarilla/rejilla de suelo rota!),
     SM_Spawn_CeilingVent (ducto de techo reventado!), SM_WeaponCrate_Body, SM_WeaponCrate_Lid,
     SM_DoorFrame, SM_DoorLeaf, SM_Prop_Barrel, SM_Prop_Crate, SM_Prop_CrateSmall, SM_Floor_Hazard
"""
import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
STAGING_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_utils as bu
import hd_aaa_builder as hd

EXTRA_MATS = {
    "Mat_Skin_Tactical":   {"color": (0.14, 0.14, 0.16, 1.0), "metallic": 0.05, "roughness": 0.68},
    "Mat_Gold_Coin":       {"color": (0.98, 0.78, 0.18, 1.0), "metallic": 0.92, "roughness": 0.22},
    "Mat_Cross_Green":     {"color": (0.12, 0.90, 0.28, 1.0), "metallic": 0.08, "roughness": 0.24},
    "Mat_Plate_White":     {"color": (0.90, 0.94, 0.92, 1.0), "metallic": 0.08, "roughness": 0.34},
    "Mat_Shield_Blue":     {"color": (0.14, 0.68, 0.98, 1.0), "metallic": 0.55, "roughness": 0.22},
    "Mat_Shield_Rim":      {"color": (0.48, 0.52, 0.58, 1.0), "metallic": 0.85, "roughness": 0.28},
    "Mat_Ammo_Label":      {"color": (0.94, 0.76, 0.14, 1.0), "metallic": 0.25, "roughness": 0.35},
    "Mat_BioTank_Glow":    {"color": (0.18, 0.96, 0.68, 1.0), "metallic": 0.10, "roughness": 0.14},
    "Mat_Scope_Lens":      {"color": (0.16, 0.72, 0.95, 1.0), "metallic": 0.35, "roughness": 0.08},
    "Mat_Hazard_Yellow":   {"color": (0.86, 0.64, 0.08, 1.0), "metallic": 0.15, "roughness": 0.45},
    "Mat_Hazard_Black":    {"color": (0.06, 0.06, 0.07, 1.0), "metallic": 0.15, "roughness": 0.68},
    "Mat_Barrel_Rust":     {"color": (0.38, 0.16, 0.11, 1.0), "metallic": 0.48, "roughness": 0.62},
    "Mat_Concrete_Stone":  {"color": (0.36, 0.35, 0.34, 1.0), "metallic": 0.04, "roughness": 0.86},
    "Mat_Breach_Glow":     {"color": (0.85, 0.22, 0.08, 1.0), "metallic": 0.05, "roughness": 0.30},
    "Mat_Breach_Lamp":     {"color": (0.95, 0.24, 0.08, 1.0), "metallic": 0.10, "roughness": 0.22},
    "Mat_Door_Lamp":       {"color": (0.92, 0.16, 0.10, 1.0), "metallic": 0.10, "roughness": 0.22},
    "Mat_Door_Bolt":       {"color": (0.44, 0.46, 0.50, 1.0), "metallic": 0.88, "roughness": 0.30},
    "Mat_Door_Stencil":    {"color": (0.62, 0.58, 0.48, 1.0), "metallic": 0.18, "roughness": 0.58},
    "Mat_Crate_Emblem":    {"color": (0.94, 0.76, 0.14, 1.0), "metallic": 0.65, "roughness": 0.28},
    "Mat_Crate_Glow":      {"color": (0.98, 0.78, 0.20, 1.0), "metallic": 0.10, "roughness": 0.24},
    "Mat_Crate_Pad":       {"color": (0.09, 0.08, 0.09, 1.0), "metallic": 0.04, "roughness": 0.86},
    "Mat_FX_BulletTracer": {"color": (1.00, 0.82, 0.36, 1.0), "metallic": 0.35, "roughness": 0.16},
    "Mat_FX_MuzzleFlash":  {"color": (1.00, 0.68, 0.22, 1.0), "metallic": 0.05, "roughness": 0.15},
    "Mat_Blood_Dark":      {"color": (0.48, 0.03, 0.03, 1.0), "metallic": 0.08, "roughness": 0.14},
    "Mat_FX_ImpactSpark":  {"color": (1.00, 0.78, 0.28, 1.0), "metallic": 0.45, "roughness": 0.14},
    "Mat_FX_HealthBar":    {"color": (0.18, 0.96, 0.42, 1.0), "metallic": 0.18, "roughness": 0.20},
}
bu.PALETTE.update(EXTRA_MATS)


def _exp(b, uv_cm=22.0, sharp_deg=42.0):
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
# 1. TRES POSES EXACTAS DE MANOS FPS CON GUANTES DE 5 DEDOS POR CLASE DE ARMA
# =============================================================================
def _add_finger_chain(b, pts, radii, mat_glove="Mat_Skin_Tactical", mat_tip="Mat_Black_Matte"):
    st = [(p, r, r * 1.06) for p, r in zip(pts, radii)]
    b.add_lofted_tube(st, mat_glove, segs_u=16, segs_v=14)
    # Almohadilla tactil reforzada en la yema
    p_end = Vector(pts[-1])
    b.add_sculpted_sphere(p_end, (radii[-1] * 0.95, radii[-1] * 0.90, radii[-1] * 0.85), mat_tip, subdivisions=2)


def _add_right_trigger_hand_and_sleeve(b, grip_rake_deg=-16.0, trigger_finger_extended=True):
    """
    Mano derecha tactica calibrada exactamente sobre la empunadura estandar de las armas Zompick:
    - Empunadura del arma pasa por (0.0, 0.0, +0.018) hasta (-0.022, 0.0, -0.088), ancho Y = +-0.017.
    - Gatillo esta en (+0.036, 0.0, -0.002).
    """
    # Palma derecha abrazando el costado derecho (+Y) y lomo trasero (-X) de la cacha
    b.add_lofted_tube(
        [
            ((-0.056, 0.030, -0.046), 0.028, 0.038),
            ((-0.024, 0.024, -0.042), 0.022, 0.042),
            (( 0.008, 0.021, -0.040), 0.018, 0.042),
        ],
        "Mat_Skin_Tactical", segs_u=22, segs_v=12, lobe_freq=4, lobe_amp=0.04
    )
    # Placa rigida de nudillos en polimero negro + reloj cronografo militar en muneca
    b.add_beveled_box((0.006, 0.031, -0.042), (0.026, 0.010, 0.074), "Mat_Steel_Dark", rot_deg=(8.0, grip_rake_deg, 0.0), bevel_width=0.003, bevel_segments=3)
    b.add_cylinder_hd((-0.064, 0.034, -0.050), 0.038, 0.040, 0.024, "Mat_Black_Matte", segments=26, rot_deg=(12.0, 74.0, -18.0))
    b.add_cylinder_hd((-0.058, 0.058, -0.026), 0.018, 0.018, 0.009, "Mat_Steel_Worn", segments=24, rot_deg=(65.0, -14.0, 10.0))
    b.add_cylinder_hd((-0.057, 0.062, -0.024), 0.014, 0.014, 0.004, "Mat_Scope_Lens", segments=22, rot_deg=(65.0, -14.0, 10.0), bevel_caps=0.0)

    # Dedo indice sobre el gatillo (+0.036, 0.0, -0.002) o cerrado en cuchillo
    if trigger_finger_extended:
        _add_finger_chain(
            b,
            [(0.010, 0.024, -0.010), (0.032, 0.020, -0.005), (0.046, 0.012, -0.004), (0.038, 0.002, -0.006)],
            [0.0105, 0.0095, 0.0085, 0.0072],
        )
    else:
        _add_finger_chain(
            b,
            [(0.012, 0.024, -0.008), (0.032, 0.016, -0.006), (0.028, -0.006, -0.008), (0.006, -0.018, -0.010)],
            [0.0108, 0.0098, 0.0088, 0.0075],
        )

    # Dedos medio, anular y menique envolviendo el frente (+X) hacia el lado izquierdo (-Y) de la empunadura!
    grip_fingers = [
        (-0.030, 0.0112, 0.028),
        (-0.050, 0.0106, 0.024),
        (-0.068, 0.0095, 0.019),
    ]
    for fz, fr, fx_front in grip_fingers:
        _add_finger_chain(
            b,
            [
                (0.008,  0.024, fz),
                (fx_front,  0.016, fz - 0.002),
                (fx_front + 0.004, -0.006, fz - 0.003),
                (0.004, -0.020, fz - 0.002),
            ],
            [fr, fr * 0.92, fr * 0.82, fr * 0.72],
        )

    # Pulgar derecho cruzando por arriba del lomo hacia el costado izquierdo (-Y) de la cacha!
    _add_finger_chain(
        b,
        [(-0.022, 0.022, -0.014), (-0.016, 0.004, -0.002), (0.006, -0.018, 0.004), (0.024, -0.021, 0.006)],
        [0.0135, 0.0118, 0.0100, 0.0084],
    )

    # Antebrazo y manga militar verde oliva con pliegues hacia la esquina inferior derecha de camara
    b.add_lofted_tube(
        [
            ((-0.062, 0.034, -0.050), 0.039, 0.043),
            ((-0.175, 0.088, -0.102), 0.052, 0.056),
            ((-0.340, 0.165, -0.178), 0.064, 0.068),
        ],
        "Mat_Olive_Drab", segs_u=26, segs_v=18, lobe_freq=5, lobe_amp=0.05
    )


def build_fp_arms_rifle():
    """SM_FirstPersonArms: Mano derecha en gatillo + Mano izquierda adelantada acunando guardamanos/corredera (X=+0.23)."""
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FirstPersonArms")
    _add_right_trigger_hand_and_sleeve(b, grip_rake_deg=-16.0, trigger_finger_extended=True)

    # Mano izquierda adelantada en X = +0.225 sosteniendo firmemente el guardamanos desde abajo/izquierda (C-Clamp!)
    b.add_lofted_tube(
        [
            ((0.175, -0.048, -0.008), 0.026, 0.036),
            ((0.212, -0.028,  0.008), 0.022, 0.040),
            ((0.246, -0.014,  0.014), 0.018, 0.040),
        ],
        "Mat_Skin_Tactical", segs_u=22, segs_v=12, lobe_freq=4, lobe_amp=0.04
    )
    b.add_beveled_box((0.216, -0.034, 0.002), (0.068, 0.010, 0.026), "Mat_Steel_Dark", rot_deg=(24.0, -12.0, 18.0), bevel_width=0.003)
    # 4 dedos izquierdos rodeando por debajo del guardamanos y subiendo por el lado derecho (+Y)!
    for fi, fx in enumerate((0.262, 0.242, 0.222, 0.204)):
        fr = 0.0105 - fi * 0.0005
        _add_finger_chain(
            b,
            [
                (fx, -0.018, 0.008),
                (fx + 0.004,  0.004, 0.006),
                (fx + 0.004,  0.026, 0.018),
                (fx,          0.028, 0.038),
            ],
            [fr, fr * 0.92, fr * 0.84, fr * 0.74],
        )
    # Pulgar izquierdo apoyado a lo largo del costado izquierdo superior del guardamanos (+X)
    _add_finger_chain(
        b,
        [(0.205, -0.030, 0.022), (0.228, -0.028, 0.042), (0.256, -0.022, 0.052), (0.278, -0.016, 0.054)],
        [0.013, 0.0115, 0.0098, 0.0082],
    )
    # Manga izquierda oliva bajando hacia la esquina inferior izquierda de camara
    b.add_lofted_tube(
        [
            (( 0.172, -0.052, -0.012), 0.038, 0.042),
            (( 0.025, -0.135, -0.088), 0.051, 0.055),
            ((-0.185, -0.235, -0.185), 0.062, 0.066),
        ],
        "Mat_Olive_Drab", segs_u=26, segs_v=18, lobe_freq=5, lobe_amp=0.05
    )
    return _exp(b, uv_cm=24.0)


def build_fp_arms_pistol():
    """SM_FirstPersonArms_Pistol: Agarre tactico a DOS MANOS (Thumbs-Forward) envolviendo la pistola en (0,0,-0.04)!"""
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FirstPersonArms_Pistol")
    _add_right_trigger_hand_and_sleeve(b, grip_rake_deg=-15.0, trigger_finger_extended=True)

    # Mano izquierda de apoyo envolviendo directamente los dedos de la mano derecha sobre la empunadura!
    b.add_lofted_tube(
        [
            ((-0.048, -0.042, -0.052), 0.026, 0.036),
            ((-0.014, -0.030, -0.046), 0.021, 0.040),
            (( 0.018, -0.024, -0.044), 0.018, 0.040),
        ],
        "Mat_Skin_Tactical", segs_u=22, segs_v=12, lobe_freq=4, lobe_amp=0.04
    )
    b.add_beveled_box((-0.002, -0.034, -0.046), (0.026, 0.010, 0.070), "Mat_Steel_Dark", rot_deg=(-10.0, -15.0, 0.0), bevel_width=0.003)
    for fi, fz in enumerate((-0.028, -0.046, -0.064, -0.080)):
        fr = 0.0106 - fi * 0.0005
        _add_finger_chain(
            b,
            [
                (0.014, -0.026, fz),
                (0.036, -0.012, fz - 0.002),
                (0.038,  0.014, fz - 0.002),
                (0.022,  0.028, fz),
            ],
            [fr, fr * 0.92, fr * 0.84, fr * 0.74],
        )
    # Pulgar izquierdo apuntando hacia adelante sobre el armazon (Thumbs-Forward!)
    _add_finger_chain(
        b,
        [(0.002, -0.028, -0.012), (0.028, -0.024, 0.008), (0.058, -0.020, 0.018), (0.084, -0.018, 0.020)],
        [0.0132, 0.0115, 0.0098, 0.0082],
    )
    b.add_lofted_tube(
        [
            ((-0.052, -0.046, -0.055), 0.038, 0.042),
            ((-0.165, -0.125, -0.115), 0.050, 0.055),
            ((-0.320, -0.215, -0.190), 0.062, 0.066),
        ],
        "Mat_Olive_Drab", segs_u=26, segs_v=18, lobe_freq=5, lobe_amp=0.05
    )
    return _exp(b, uv_cm=24.0)


def build_fp_arms_knife():
    """SM_FirstPersonArms_Knife: Mano derecha cerrando el puno sobre el mango Ka-Bar (0,0,0) + Mano izquierda CQC."""
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FirstPersonArms_Knife")
    # Palma y 5 dedos cerrados firmemente sobre el mango horizontal del cuchillo (X: -0.055..+0.055, Z=0)
    b.add_lofted_tube(
        [
            ((-0.068, 0.032, -0.028), 0.026, 0.036),
            ((-0.022, 0.024, -0.012), 0.022, 0.042),
            (( 0.028, 0.022, -0.006), 0.019, 0.042),
        ],
        "Mat_Skin_Tactical", segs_u=22, segs_v=12
    )
    for fi, fx in enumerate((0.038, 0.016, -0.006, -0.028)):
        fr = 0.0108 - fi * 0.0005
        _add_finger_chain(
            b,
            [(fx, 0.022, 0.014), (fx + 0.004, 0.002, 0.022), (fx + 0.002, -0.018, 0.006), (fx - 0.002, -0.012, -0.016)],
            [fr, fr * 0.92, fr * 0.84, fr * 0.74],
        )
    _add_finger_chain(
        b,
        [(0.018, 0.022, -0.014), (0.038, 0.018, 0.004), (0.052, 0.008, 0.018), (0.056, -0.004, 0.022)],
        [0.013, 0.0115, 0.0098, 0.0082],
    )
    b.add_lofted_tube(
        [((-0.072, 0.036, -0.032), 0.039, 0.043), ((-0.185, 0.092, -0.092), 0.052, 0.056), ((-0.335, 0.165, -0.168), 0.064, 0.068)],
        "Mat_Olive_Drab", segs_u=26, segs_v=18, lobe_freq=5, lobe_amp=0.05
    )
    # Mano izquierda adelantada en guardia tactica abierta
    b.add_anatomical_hand(
        wrist_loc=(0.015, -0.155, -0.052),
        rot_deg=(42.0, -18.0, 28.0),
        scale=0.92,
        side=-1.0,
        mat_skin="Mat_Skin_Tactical",
        mat_claw="Mat_Black_Matte",
        curl=0.52,
        claw_len=0.0,
    )
    b.add_lofted_tube(
        [((0.005, -0.162, -0.056), 0.038, 0.042), ((-0.115, -0.215, -0.118), 0.050, 0.054), ((-0.255, -0.275, -0.185), 0.060, 0.064)],
        "Mat_Olive_Drab", segs_u=24, segs_v=16, lobe_freq=5, lobe_amp=0.05
    )
    return _exp(b, uv_cm=24.0)


# =============================================================================
# 2. CINCO MALLAS 3D BALISTICAS Y DE IMPACTO (CERO ESFERAS DE DEBUG!)
# =============================================================================
def build_ballistic_fx_meshes():
    # A. SM_FX_BulletTracer: Ojiva aerodinamica de cobre en +X + estela supersonica conica (1.0m largo X, pivote centro)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FX_BulletTracer")
    # Estela luminosa de plasma/trazadora (-0.50 .. +0.36m) + ojiva solida encamisada (+0.36 .. +0.50m)
    b.add_lathe_x(
        (0.0, 0.0, 0.0),
        [(-0.50, 0.001), (-0.15, 0.011), (0.28, 0.016), (0.38, 0.014), (0.42, 0.0)],
        "Mat_FX_BulletTracer", segments=20
    )
    b.add_lathe_x(
        (0.0, 0.0, 0.0),
        [(0.34, 0.0), (0.35, 0.018), (0.42, 0.017), (0.47, 0.009), (0.50, 0.0)],
        "Mat_Brass_Aged", segments=24
    )
    _exp(b, uv_cm=18.0)

    # B. SM_FX_ShellCasing: Casquillo de laton torneado hueco con reborde extractor y fulminante (5.5cm largo)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FX_ShellCasing")
    b.add_lathe_x(
        (0.0, 0.0, 0.0),
        [
            (-0.028, 0.0), (-0.028, 0.0068), (-0.025, 0.0068), (-0.024, 0.0056), (-0.022, 0.0066),
            ( 0.012, 0.0064), ( 0.018, 0.0052), ( 0.028, 0.0050), ( 0.028, 0.0042), ( 0.008, 0.0042), (0.008, 0.0),
        ],
        "Mat_Brass_Aged", segments=24
    )
    b.add_cylinder_hd((-0.0282, 0.0, 0.0), 0.0026, 0.0026, 0.001, "Mat_Steel_Worn", segments=16, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0)
    _exp(b, uv_cm=8.0)

    # C. SM_FX_MuzzleFlash: Fogonazo volumetrico 3D organico multicapa (nucleo de plasma + petalos de llama esculpidos)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FX_MuzzleFlash")
    b.add_sculpted_sphere((0.09, 0.0, 0.0), (0.11, 0.048, 0.048), "Mat_FX_MuzzleFlash", subdivisions=3, noise_amp=0.008, seed_offset=2.0)
    b.add_lathe_x((0.0, 0.0, 0.0), [(0.0, 0.018), (0.07, 0.055), (0.19, 0.032), (0.29, 0.0)], "Mat_FX_MuzzleFlash", segments=24)
    for i in range(5):
        ang = i * 72.0 + 18.0
        rad = math.radians(ang)
        dy, dz = math.cos(rad), math.sin(rad)
        reach = 0.115 if (i % 2 == 0) else 0.088
        b.add_lofted_tube(
            [((0.015, 0.0, 0.0), 0.028, 0.018), ((0.065, dy * reach * 0.65, dz * reach * 0.65), 0.024, 0.014), ((0.105, dy * reach, dz * reach), 0.006, 0.005)],
            "Mat_FX_MuzzleFlash", segs_u=14, segs_v=8, noise_amp=0.004, seed_offset=i * 1.9
        )
    _exp(b, uv_cm=16.0)

    # D. SM_FX_ImpactBlood: Estallido visceral asimetrico de salpicaduras organicas (cero esferas!)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FX_ImpactBlood")
    splash_dirs = [
        (-0.14,  0.11,  0.09), (-0.12, -0.13,  0.07), (-0.15,  0.03, -0.11),
        (-0.10, -0.08, -0.12), (-0.16,  0.15, -0.03), (-0.11, -0.02,  0.15), (-0.18, 0.0, 0.02),
    ]
    for idx_s, (dx, dy, dz) in enumerate(splash_dirs):
        b.add_lofted_tube(
            [
                ((0.0, 0.0, 0.0), 0.028, 0.022),
                ((dx * 0.55, dy * 0.55, dz * 0.55), 0.018, 0.012),
                ((dx, dy, dz), 0.003, 0.003),
            ],
            "Mat_Blood_Dark", segs_u=12, segs_v=8, noise_amp=0.004, seed_offset=idx_s * 3.1
        )
    _exp(b, uv_cm=18.0)

    # E. SM_FX_ImpactSpark: Rafaga de esquirlas y chispas metalicas afiladas para impactos en muros/acero
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FX_ImpactSpark")
    spark_dirs = [
        (-0.16,  0.12,  0.08), (-0.14, -0.14,  0.06), (-0.15,  0.04, -0.13),
        (-0.12, -0.09, -0.11), (-0.18,  0.08,  0.14), (-0.17, -0.11, -0.04),
    ]
    for dx, dy, dz in spark_dirs:
        b.add_lofted_tube(
            [((0.0, 0.0, 0.0), 0.014, 0.008), ((dx * 0.6, dy * 0.6, dz * 0.6), 0.008, 0.005), ((dx, dy, dz), 0.0015, 0.0015)],
            "Mat_FX_ImpactSpark", segs_u=8, segs_v=6
        )
    _exp(b, uv_cm=14.0)


# =============================================================================
# 3. LLAVE MAESTRA Y POWER-UPS AAA DE ALTA DEFINICION CON TEXTURAS PBR 2K
# =============================================================================
def build_aaa_key_and_drops():
    # A. SM_RoomKey: Llave Maestra Biohazard forjada en oro/laton 2K + nucleo cifrado luminoso (Z: 0..0.66m)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_RoomKey")
    # Aro superior ornamentado (toroide suave de 36 segmentos + engaste de acero + capsula de tritio esmeralda)
    for i in range(28):
        a0 = (math.tau * i) / 28
        a1 = (math.tau * (i + 1)) / 28
        cz0, cy0 = 0.52 + math.cos(a0) * 0.125, math.sin(a0) * 0.125
        cz1, cy1 = 0.52 + math.cos(a1) * 0.125, math.sin(a1) * 0.125
        mid_y, mid_z = 0.5 * (cy0 + cy1), 0.5 * (cz0 + cz1)
        b.add_sculpted_sphere((0.0, mid_y, mid_z), (0.024, 0.026, 0.026), "Mat_Gold_Coin", subdivisions=2)
    b.add_cylinder_hd((0.0, 0.0, 0.52), 0.068, 0.068, 0.044, "Mat_Steel_Dark", segments=32, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.006)
    b.add_cylinder_hd((0.0, 0.0, 0.52), 0.042, 0.042, 0.052, "Mat_BioTank_Glow", segments=28, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.005)
    # Collar torneado y vastago acanalado
    b.add_lathe_x(
        (0.0, 0.0, 0.21),
        [(-0.20, 0.0), (-0.19, 0.022), (-0.15, 0.026), (0.12, 0.026), (0.15, 0.046), (0.18, 0.048), (0.19, 0.032)],
        "Mat_Gold_Coin", segments=32, rot_deg=(0.0, -90.0, 0.0)
    )
    # Paleton mecanizado de alta seguridad con dientes biselados y ranuras
    for zt, yt, wy, wz in ((0.145, 0.068, 0.115, 0.042), (0.090, 0.052, 0.084, 0.032), (0.038, 0.072, 0.125, 0.044)):
        b.add_beveled_box((0.0, yt, zt), (0.026, wy, wz), "Mat_Gold_Coin", bevel_width=0.004, bevel_segments=3)
    b.add_beveled_box((0.0, 0.065, 0.092), (0.030, 0.022, 0.145), "Mat_Brass_Aged", bevel_width=0.003, bevel_segments=2)
    _exp(b, uv_cm=18.0)

    # B. SM_Drop_Points: Lingote y Medallon Imperial Dorado 24K con relieve en estrella biselada (~48cm)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Drop_Points")
    b.add_cylinder_hd((0.0, 0.0, 0.0), 0.235, 0.235, 0.056, "Mat_Brass_Aged", segments=48, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.008)
    b.add_cylinder_hd((0.0, 0.0, 0.0), 0.195, 0.195, 0.074, "Mat_Gold_Coin", segments=48, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.008)
    # Corona dentada perimetral + estrella octogonal en relieve en ambas caras
    for r_ang in (0.0, 45.0):
        b.add_beveled_box((0.0, 0.0, 0.0), (0.096, 0.155, 0.155), "Mat_Gold_Coin", rot_deg=(r_ang, 0.0, 0.0), bevel_width=0.008, bevel_segments=3)
    b.add_cylinder_hd((0.0, 0.0, 0.0), 0.055, 0.055, 0.108, "Mat_Plate_White", segments=32, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.006)
    _exp(b, uv_cm=20.0)

    # C. SM_Drop_Medkit: Maletin Medico Tactico de Trauma con cierres de acero y Cruz 3D Esmeralda biselada (~52cm)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Drop_Medkit")
    b.add_beveled_box((0.0, 0.0, -0.01), (0.14, 0.50, 0.40), "Mat_Plate_White", bevel_width=0.022, bevel_segments=4)
    # Refuerzos esquineros oscuros + cierres superiores + asa ergonomica
    for sy in (-0.21, 0.21):
        b.add_beveled_box((0.0, sy, 0.195), (0.15, 0.055, 0.035), "Mat_Steel_Dark", bevel_width=0.005, bevel_segments=2)
    b.add_lofted_tube(
        [((0.0, -0.10, 0.19), 0.014, 0.018), ((0.0, -0.08, 0.25), 0.015, 0.020), ((0.0, 0.08, 0.25), 0.015, 0.020), ((0.0, 0.10, 0.19), 0.014, 0.018)],
        "Mat_Steel_Dark", segs_u=18, segs_v=14
    )
    # Cruz medica 3D biselada sobresaliendo nitidamente por ambas caras (+X y -X)
    b.add_beveled_box((0.0, 0.0, -0.01), (0.178, 0.115, 0.30), "Mat_Cross_Green", bevel_width=0.012, bevel_segments=3)
    b.add_beveled_box((0.0, 0.0, -0.01), (0.178, 0.30, 0.115), "Mat_Cross_Green", bevel_width=0.012, bevel_segments=3)
    _exp(b, uv_cm=22.0)

    # D. SM_Drop_Shield: Escudo Balistico Reactivo Hexagonal Curvo con nucleo energetico cian (~54cm)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Drop_Shield")
    # Marco exterior blindado hexagonal de titanio + placa reactiva hexagonal curva
    b.add_cylinder_hd((0.0, 0.0, 0.02), 0.265, 0.265, 0.075, "Mat_Shield_Rim", segments=6, rot_deg=(30.0, 90.0, 0.0), scale_xy=(1.12, 0.92), bevel_caps=0.012)
    b.add_cylinder_hd((0.0, 0.0, 0.02), 0.220, 0.220, 0.108, "Mat_Shield_Blue", segments=6, rot_deg=(30.0, 90.0, 0.0), scale_xy=(1.12, 0.92), bevel_caps=0.014)
    # Nucleo generador central y nervaduras radiales
    b.add_cylinder_hd((0.0, 0.0, 0.02), 0.072, 0.072, 0.132, "Mat_Shield_Rim", segments=24, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.008)
    b.add_cylinder_hd((0.0, 0.0, 0.02), 0.044, 0.044, 0.142, "Mat_BioTank_Glow", segments=24, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.006)
    _exp(b, uv_cm=22.0)

    # E. SM_Drop_Ammo: Caja Militar Pesada de Municion con cinta de 7 cartuchos torneados de laton/cobre
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Drop_Ammo")
    b.add_beveled_box((0.0, 0.0, -0.02), (0.44, 0.25, 0.23), "Mat_Olive_Drab", bevel_width=0.014, bevel_segments=3)
    for rx in (-0.14, 0.0, 0.14):
        b.add_beveled_box((rx, 0.0, -0.02), (0.032, 0.262, 0.19), "Mat_Olive_Drab", bevel_width=0.005, bevel_segments=2)
    b.add_beveled_box((0.0, 0.0, 0.112), (0.46, 0.27, 0.048), "Mat_Steel_Dark", bevel_width=0.008, bevel_segments=3)
    for sy in (-0.142, 0.142):
        b.add_beveled_box((0.0, sy, 0.06), (0.12, 0.026, 0.095), "Mat_Steel_Worn", bevel_width=0.004)
        b.add_beveled_box((0.0, sy * 0.92, -0.01), (0.34, 0.012, 0.062), "Mat_Ammo_Label", bevel_width=0.002)
    # Cinta de 7 cartuchos calibre 7.62mm torneados saliendo por arriba!
    for bi in range(7):
        bx = -0.15 + bi * 0.050
        bz = 0.155 + math.sin(bi * 0.55) * 0.014
        b.add_lathe_x(
            (bx, 0.055, bz),
            [(-0.045, 0.0), (-0.044, 0.014), (0.010, 0.0135), (0.018, 0.010), (0.038, 0.0095), (0.058, 0.0)],
            "Mat_Brass_Aged", segments=20, rot_deg=(0.0, -78.0, 12.0)
        )
        b.add_beveled_box((bx, 0.055, bz), (0.022, 0.032, 0.022), "Mat_Steel_Dark", bevel_width=0.003)
    _exp(b, uv_cm=22.0)


# =============================================================================
# 4. BARRAS DE VIDA 3D BISELADAS Y SEGMENTADAS PARA ZOMBIS Y PERROS (100x100x100 ref)
# =============================================================================
def build_enemy_3d_hp_bar_meshes():
    """
    Construidas en caja de referencia 1.0m x 1.0m x 1.0m (100cm en UE5) con UVs (Y, Z) en [0, 1]
    para reemplazar limpiamente /Engine/BasicShapes/Cube en EnemyHPBarBg y EnemyHPBarFill!
    """
    # Marco 3D biselado oscuro con reborde metalico
    hd.clear_scene()
    b_frm = hd.HDMeshBuilder("SM_UI_EnemyBarFrame")
    b_frm.add_beveled_box((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), "Mat_Steel_Dark", bevel_width=0.14, bevel_segments=3)
    b_frm.add_beveled_box((0.18, 0.0, 0.0), (0.76, 0.94, 0.78), "Mat_Black_Matte", bevel_width=0.08, bevel_segments=2)
    _exp(b_frm, uv_cm=100.0)

    # Barra interior 3D biselada con UVs exactas [0..1] a lo largo de Y y Z para mostrar los 10 segmentos de T_UI_EnemyBar!
    hd.clear_scene()
    b_fill = hd.HDMeshBuilder("SM_UI_EnemyBarFill")
    b_fill.add_beveled_box((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), "Mat_FX_HealthBar", bevel_width=0.16, bevel_segments=3)
    bmesh.ops.scale(b_fill.bm, vec=Vector((100.0, 100.0, 100.0)), verts=b_fill.bm.verts)
    uv_lay = b_fill.bm.loops.layers.uv.verify()
    for f in b_fill.bm.faces:
        for loop in f.loops:
            u = (loop.vert.co.y + 50.0) / 100.0
            v = (loop.vert.co.z + 50.0) / 100.0
            loop[uv_lay].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))
    obj = b_fill.build_blender_object(uniform_scale=1.0, uv_mode="none", sharp_angle_deg=45.0, material_loader=bu.get_or_create_material)
    hd.export_object_fbx(obj, STAGING_DIR, "SM_UI_EnemyBarFill")


# =============================================================================
# 5. BRECHAS VARIADAS (PARED + ALCANTARILLA DE SUELO + DUCTO DE TECHO) Y PROPS SUAVES
# =============================================================================
def build_varied_spawners_and_room_props():
    # A. SM_Spawn_FloorGrate: Alcantarilla / escotilla subterranea reventada en el piso (radio ~1.05m, origen suelo Z=0)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Spawn_FloorGrate")
    # Anillo exterior de concreto fracturado + foso abisal oscuro + varillas de acero dobladas hacia arriba!
    b.add_cylinder_hd((0.0, 0.0, 0.045), 1.08, 0.96, 0.09, "Mat_Concrete_Stone", segments=32, bevel_caps=0.02)
    b.add_cylinder_hd((0.0, 0.0, 0.055), 0.86, 0.84, 0.08, "Mat_Steel_Dark", segments=32, bevel_caps=0.015)
    b.add_cylinder_hd((0.0, 0.0, 0.015), 0.76, 0.76, 0.03, "Mat_Breach_Glow", segments=28, bevel_caps=0.0)
    # Rejilla metalica partida y levantada a un lado + varillas retorcidas
    b.add_beveled_box((-0.58, 0.0, 0.34), (0.58, 1.18, 0.05), "Mat_Steel_Worn", rot_deg=(0.0, -58.0, 0.0), bevel_width=0.008)
    for ang_deg in (25.0, 80.0, 145.0, 225.0, 305.0):
        ar = math.radians(ang_deg)
        rx, ry = math.cos(ar) * 0.78, math.sin(ar) * 0.78
        b.add_lofted_tube(
            [((rx, ry, 0.04), 0.018, 0.018), ((rx * 0.88, ry * 0.88, 0.22), 0.014, 0.014), ((rx * 0.95, ry * 0.95, 0.36), 0.006, 0.006)],
            "Mat_Boss_RustRed", segs_u=12, segs_v=8
        )
    # Escombros de concreto biselados alrededor del borde
    for ex, ey, ez_r in ((0.88, 0.42, 18.0), (0.65, -0.68, -24.0), (-0.25, 0.92, 35.0), (-0.32, -0.88, -15.0)):
        b.add_sculpted_sphere((ex, ey, 0.07), (0.18, 0.14, 0.09), "Mat_Concrete_Stone", subdivisions=2, rot_deg=(8.0, -6.0, ez_r), noise_amp=0.015)
    _exp(b, uv_cm=60.0)

    # B. SM_Spawn_CeilingVent: Conducto de ventilacion industrial roto en el techo (cuelga hacia -Z desde Z=0)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Spawn_CeilingVent")
    b.add_beveled_box((0.0, 0.0, -0.14), (1.45, 1.45, 0.28), "Mat_Steel_Dark", bevel_width=0.025, bevel_segments=3)
    b.add_beveled_box((0.0, 0.0, -0.26), (1.18, 1.18, 0.06), "Mat_Breach_Glow", bevel_width=0.01)
    # Lamas de ventilacion dobladas colgando hacia abajo
    b.add_beveled_box((0.52, 0.0, -0.56), (0.68, 1.16, 0.04), "Mat_Steel_Worn", rot_deg=(0.0, 68.0, 0.0), bevel_width=0.008)
    _exp(b, uv_cm=60.0)

    # C. SM_SpawnBreach y SM_BreachGate mejorados con bordes suaves, concreto esculpido y barrotes cilindricos de 24 segs
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_SpawnBreach")
    b.add_beveled_box((0.05, 0.0, 1.48), (0.10, 2.50, 2.92), "Mat_Black_Matte", bevel_width=0.015)
    b.add_beveled_box((0.11, 0.0, 1.32), (0.04, 1.70, 2.20), "Mat_Breach_Glow", bevel_width=0.01)
    b.add_beveled_box((0.70, 0.0, 0.04), (1.24, 2.56, 0.08), "Mat_Steel_Dark", bevel_width=0.015, bevel_segments=3)
    b.add_beveled_box((1.33, 0.0, 0.025), (0.16, 2.24, 0.05), "Mat_Hazard_Yellow", rot_deg=(0.0, 14.0, 0.0), bevel_width=0.008)
    for side in (-1.0, 1.0):
        b.add_beveled_box((0.68, side * 1.14, 1.36), (1.26, 0.34, 2.66), "Mat_Concrete_Stone", bevel_width=0.035, bevel_segments=3)
        b.add_beveled_box((1.24, side * 1.15, 1.45), (0.18, 0.38, 2.90), "Mat_Steel_Dark", bevel_width=0.02, bevel_segments=3)
        b.add_beveled_box((1.34, side * 1.12, 0.75), (0.03, 0.24, 1.20), "Mat_Hazard_Yellow", bevel_width=0.006)
        # Escombros organicos esculpidos en la boca de la brecha
        b.add_sculpted_sphere((1.28, side * 0.96, 0.22), (0.18, 0.16, 0.18), "Mat_Concrete_Stone", subdivisions=3, noise_amp=0.02, seed_offset=side * 4.0)
    b.add_beveled_box((0.68, 0.0, 2.74), (1.32, 2.68, 0.38), "Mat_Concrete_Stone", bevel_width=0.035, bevel_segments=3)
    b.add_beveled_box((1.28, 0.0, 2.74), (0.20, 2.70, 0.42), "Mat_Steel_Dark", bevel_width=0.022, bevel_segments=3)
    b.add_cylinder_hd((1.42, 0.0, 2.82), 0.075, 0.075, 0.09, "Mat_Breach_Lamp", segments=24, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.01)
    _exp(b, uv_cm=80.0)

    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_BreachGate")
    b.add_cylinder_hd((0.0, 0.03, 1.22), 0.042, 0.042, 2.44, "Mat_Steel_Dark", segments=24)
    b.add_cylinder_hd((0.0, 1.86, 1.22), 0.038, 0.038, 2.40, "Mat_Steel_Dark", segments=24)
    for hz in (0.16, 1.22, 2.34):
        b.add_beveled_box((0.0, 0.95, hz), (0.07, 1.88, 0.08), "Mat_Steel_Worn", bevel_width=0.01, bevel_segments=2)
    for by in (0.34, 0.66, 0.98, 1.30, 1.60):
        bend = 5.0 if by == 0.98 else (-3.0 if by == 1.30 else 0.0)
        b.add_cylinder_hd((0.0, by, 1.22), 0.024, 0.024, 2.28, "Mat_Boss_Iron", segments=20, rot_deg=(bend, 0.0, 0.0))
    _exp(b, uv_cm=60.0)

    # D. SM_WeaponCrate_Body y SM_WeaponCrate_Lid (Caja Militar AAA biselada con cierres torneados, sin cantos cuadrados!)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_WeaponCrate_Body")
    b.add_beveled_box((0.0, 0.0, 0.28), (0.76, 1.56, 0.56), "Mat_Olive_Drab", bevel_width=0.025, bevel_segments=3)
    for sy in (-0.74, 0.74):
        b.add_beveled_box((0.0, sy, 0.28), (0.80, 0.09, 0.58), "Mat_Steel_Dark", bevel_width=0.014, bevel_segments=3)
    for rx in (-0.22, 0.22):
        b.add_beveled_box((rx, 0.0, 0.28), (0.08, 1.60, 0.58), "Mat_Steel_Dark", bevel_width=0.012, bevel_segments=2)
    b.add_beveled_box((0.0, 0.0, 0.54), (0.64, 1.40, 0.06), "Mat_Crate_Pad", bevel_width=0.01)
    b.add_beveled_box((0.0, 0.0, 0.565), (0.42, 1.18, 0.025), "Mat_Crate_Glow", bevel_width=0.006)
    b.add_beveled_box((0.39, 0.0, 0.28), (0.03, 0.42, 0.24), "Mat_Crate_Emblem", bevel_width=0.006)
    _exp(b, uv_cm=55.0)

    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_WeaponCrate_Lid")
    # Pivote exacto en bisagra trasera X=0, Z=0 -> extiende hacia +X (0..0.76m)
    b.add_beveled_box((0.38, 0.0, 0.06), (0.76, 1.58, 0.12), "Mat_Olive_Drab", bevel_width=0.022, bevel_segments=3)
    for sy in (-0.74, 0.0, 0.74):
        b.add_beveled_box((0.38, sy, 0.065), (0.79, 0.09, 0.135), "Mat_Steel_Dark", bevel_width=0.012, bevel_segments=2)
    b.add_cylinder_hd((0.0, 0.0, 0.0), 0.036, 0.036, 1.52, "Mat_Steel_Worn", segments=24, rot_deg=(90.0, 0.0, 0.0))
    _exp(b, uv_cm=55.0)

    # E. SM_Prop_Barrel, SM_Prop_Crate, SM_Prop_CrateSmall y SM_Floor_Hazard suaves en alta resolucion
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Prop_Barrel")
    b.add_cylinder_hd((0.0, 0.0, 0.45), 0.288, 0.288, 0.89, "Mat_Barrel_Rust", segments=36, bevel_caps=0.018)
    for az in (0.035, 0.30, 0.60, 0.865):
        b.add_cylinder_hd((0.0, 0.0, az), 0.302, 0.302, 0.038, "Mat_Steel_Dark", segments=36, bevel_caps=0.008)
    b.add_cylinder_hd((0.14, 0.0, 0.905), 0.044, 0.044, 0.028, "Mat_Steel_Worn", segments=24, bevel_caps=0.004)
    _exp(b, uv_cm=50.0)

    for cname, csz in (("SM_Prop_Crate", 1.0), ("SM_Prop_CrateSmall", 0.6)):
        hd.clear_scene()
        b = hd.HDMeshBuilder(cname)
        h = csz * 0.5
        b.add_beveled_box((0.0, 0.0, h), (csz * 0.94, csz * 0.94, csz * 0.94), "Mat_Wood_Dark", bevel_width=0.018 * csz, bevel_segments=3)
        edge = csz * 0.46
        t = csz * 0.09
        for sx in (-edge, edge):
            for sy in (-edge, edge):
                b.add_beveled_box((sx, sy, h), (t, t, csz), "Mat_Steel_Dark", bevel_width=0.012 * csz, bevel_segments=2)
        for sz in (t * 0.5, csz - t * 0.5):
            b.add_beveled_box((0.0, -edge, sz), (csz, t, t), "Mat_Steel_Dark", bevel_width=0.010 * csz, bevel_segments=2)
            b.add_beveled_box((0.0,  edge, sz), (csz, t, t), "Mat_Steel_Dark", bevel_width=0.010 * csz, bevel_segments=2)
            b.add_beveled_box((-edge, 0.0, sz), (t, csz, t), "Mat_Steel_Dark", bevel_width=0.010 * csz, bevel_segments=2)
            b.add_beveled_box(( edge, 0.0, sz), (t, csz, t), "Mat_Steel_Dark", bevel_width=0.010 * csz, bevel_segments=2)
        _exp(b, uv_cm=55.0)

    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Floor_Hazard")
    b.add_beveled_box((0.0, 0.0, 0.012), (0.80, 4.0, 0.024), "Mat_Hazard_Yellow", bevel_width=0.006, bevel_segments=2)
    _exp(b, uv_cm=100.0)


def main():
    print("=== CONSTRUYENDO POSES FPS, BALAS 3D, LLAVE, POWER-UPS, BARRAS 3D Y BRECHAS AAA ===")
    build_fp_arms_rifle()
    build_fp_arms_pistol()
    build_fp_arms_knife()
    build_ballistic_fx_meshes()
    build_aaa_key_and_drops()
    build_enemy_3d_hp_bar_meshes()
    build_varied_spawners_and_room_props()
    print("=== TODOS LOS MODELOS DE FASE 2 EXPORTADOS EN STAGING_DIR ===")


if __name__ == "__main__":
    main()
