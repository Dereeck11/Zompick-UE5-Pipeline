# -*- coding: utf-8 -*-
"""
gen_16_aaa_all_weapons_and_arms.py
Reconstruye las 30 Armas de Zompick + Brazos Tacticos FPS (SM_FirstPersonArms) + Personaje (SM_PlayerCharacter)
en Alta Definicion AAA:
- Cero cubos planos: biseles mecanicos multi-segmento, canones torneados con anima hueca real,
  rieles Picatinny MIL-STD-1913 diente por diente, empunaduras ergonomicas, cargadores curvos con nervaduras,
  opticas con lentes hundidos, tambores de 6 recamaras, cintas de balas y manos anatomicas de 5 dedos.
- Materiales conectados a los sets PBR escaneados 2048x2048 (_D, _N, _ORM).
- Re-renderiza los 30 iconos transparentes HD (512x256 RGBA) con iluminacion Studio de 3 puntos para el HUD/Caja!
"""
import os
import sys
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "Content", "Models")
STAGING_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_utils as bu
import hd_aaa_builder as hd

# Asegurar materiales especiales de armas v3/v4/v6 en PALETTE
EXTRA_WPN_PALETTE = {
    "Mat_Scope_Lens":     {"color": (0.12, 0.58, 0.78, 1.0), "metallic": 0.35, "roughness": 0.08},
    "Mat_BioTank_Glow":   {"color": (0.14, 0.78, 0.62, 1.0), "metallic": 0.10, "roughness": 0.14},
    "Mat_Ammo_Label":     {"color": (0.78, 0.62, 0.14, 1.0), "metallic": 0.45, "roughness": 0.38},
    "Mat_Lamp_Red":       {"color": (0.92, 0.14, 0.10, 1.0), "metallic": 0.10, "roughness": 0.20},
    "Mat_FX_LaserBeam":   {"color": (1.00, 0.20, 0.14, 1.0), "metallic": 0.05, "roughness": 0.18},
    "Mat_FX_WarningRed":  {"color": (1.00, 0.16, 0.10, 1.0), "metallic": 0.10, "roughness": 0.22},
    "Mat_Sign_EmblemGold":{"color": (0.95, 0.74, 0.22, 1.0), "metallic": 0.85, "roughness": 0.26},
}
bu.PALETTE.update(EXTRA_WPN_PALETTE)


def _exp(b, output_dir, uv_cm=22.0):
    return b.finish_and_export(
        output_dir,
        uniform_scale=100.0,
        uv_mode="box",
        uv_box_cm=uv_cm,
        sharp_angle_deg=40.0,
        material_loader=bu.get_or_create_material,
        also_staging_dir=STAGING_DIR,
    )


def _add_buttstock(b, x_rear, x_front, z_top, height_rear=0.112, width=0.038, mat_stock="Mat_Black_Matte", mat_pad="Mat_Black_Matte", drop_deg=-4.0):
    """Culata ergonomica suave con lomo redondeado, rebaje tactico y cantonera de goma acanalada."""
    cx = 0.5 * (x_rear + x_front)
    length = abs(x_front - x_rear)
    stations = [
        ((x_rear + 0.018, 0.0, z_top - height_rear * 0.44), width * 0.52, height_rear * 0.50, 0.0),
        ((cx,             0.0, z_top - height_rear * 0.32), width * 0.48, height_rear * 0.38, 0.0),
        ((x_front,        0.0, z_top - height_rear * 0.20), width * 0.44, height_rear * 0.26, 0.0),
    ]
    b.add_lofted_tube(stations, mat_stock, segs_u=24, segs_v=16, lobe_freq=2, lobe_amp=0.06)
    # Tubo amortiguador / carrillera superior
    b.add_cylinder_hd((cx + 0.01, 0.0, z_top + 0.004), 0.017, 0.017, length * 0.92, mat_stock, segments=24, rot_deg=(0.0, 90.0 + drop_deg * 0.3, 0.0))
    # Cantonera trasera de goma absorbe-impactos
    b.add_beveled_box((x_rear + 0.008, 0.0, z_top - height_rear * 0.44), (0.022, width * 1.12, height_rear * 1.04), mat_pad, bevel_width=0.004, bevel_segments=3)


# =============================================================================
# 0. BRAZOS FPS ANATOMICOS CON GUANTES TACTICOS + PERSONAJE TACTICO COMPLETO
# =============================================================================
def build_first_person_arms(output_dir=OUTPUT_DIR):
    """Manos con guantes tacticos de 5 dedos envolviendo la empunadura (0,0,0) y guardamanos delantero."""
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FirstPersonArms")

    # Mano derecha sujetando la empunadura principal en (0, 0, -0.04)
    b.add_anatomical_hand(
        wrist_loc=(-0.055, 0.022, -0.048),
        rot_deg=(-12.0, -8.0, 14.0),
        scale=0.96,
        side=1.0,
        mat_skin="Mat_Black_Matte",
        mat_claw="Mat_Charcoal_Cloth",
        curl=0.78,
        claw_len=0.0,
    )
    # Protector de nudillos de carbono + reloj tactico en muneca derecha + manga oliva con pliegues
    b.add_beveled_box((-0.008, 0.028, -0.024), (0.026, 0.016, 0.068), "Mat_Steel_Dark", rot_deg=(-12.0, -10.0, 14.0), bevel_width=0.003)
    b.add_cylinder_hd((-0.072, 0.032, -0.055), 0.040, 0.042, 0.028, "Mat_Steel_Dark", segments=24, rot_deg=(0.0, 74.0, -18.0))
    b.add_lofted_tube(
        [
            ((-0.065, 0.028, -0.052), 0.040, 0.044),
            ((-0.165, 0.065, -0.085), 0.052, 0.056),
            ((-0.310, 0.115, -0.135), 0.062, 0.066),
        ],
        "Mat_Olive_Drab", segs_u=26, segs_v=18, lobe_freq=5, lobe_amp=0.05
    )

    # Mano izquierda adelantada acunando el guardamanos en (+0.11, -0.02, -0.035)
    b.add_anatomical_hand(
        wrist_loc=(0.055, -0.052, -0.048),
        rot_deg=(68.0, -10.0, 26.0),
        scale=0.95,
        side=-1.0,
        mat_skin="Mat_Black_Matte",
        mat_claw="Mat_Charcoal_Cloth",
        curl=0.68,
        claw_len=0.0,
    )
    b.add_lofted_tube(
        [
            (( 0.045, -0.058, -0.052), 0.039, 0.043),
            ((-0.065, -0.118, -0.088), 0.050, 0.055),
            ((-0.220, -0.195, -0.138), 0.060, 0.064),
        ],
        "Mat_Olive_Drab", segs_u=26, segs_v=18, lobe_freq=5, lobe_amp=0.05
    )
    return _exp(b, output_dir, uv_cm=26.0)


def build_player_character(output_dir=OUTPUT_DIR):
    """Operador tactico de alta resolucion con casco Ops-Core, chaleco portaplacas MOLLE y manos de 5 dedos."""
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_PlayerCharacter")

    for side in (-1.0, 1.0):
        y = side * 0.12
        # Botas tacticas esculpidas
        b.add_beveled_box((0.03, y, 0.03), (0.25, 0.108, 0.06), "Mat_Black_Matte", bevel_width=0.012, bevel_segments=3)
        b.add_sculpted_sphere((0.055, y, 0.075), (0.11, 0.054, 0.050), "Mat_Leather_Brown", subdivisions=3, flatten_bottom=0.5)
        # Piernas con pantalones cargo plisados + rodilleras moldeadas
        b.add_lofted_tube(
            [
                ((0.00, y, 0.09), 0.056, 0.058),
                ((0.00, y, 0.36), 0.072, 0.070),
                ((0.01, y, 0.52), 0.074, 0.072),
                ((0.00, y, 0.76), 0.092, 0.090),
                ((0.00, y * 0.92, 0.92), 0.096, 0.095),
            ],
            "Mat_Charcoal_Cloth", segs_u=24, segs_v=20, lobe_freq=4, lobe_amp=0.05
        )
        b.add_sculpted_sphere((0.068, y, 0.50), (0.038, 0.054, 0.068), "Mat_Black_Matte", subdivisions=3)
        b.add_beveled_box((0.00, side * 0.20, 0.70), (0.13, 0.042, 0.16), "Mat_Olive_Drab", bevel_width=0.008)

    # Cinturon tactico con cartucheras + Torso con chaqueta oliva y portaplacas balistico
    b.add_sculpted_sphere((0.0, 0.0, 0.93), (0.12, 0.185, 0.09), "Mat_Charcoal_Cloth", subdivisions=3)
    b.add_beveled_box((0.0, 0.0, 0.97), (0.24, 0.38, 0.055), "Mat_Leather_Brown", bevel_width=0.008)
    for py in (-0.17, 0.0, 0.17):
        b.add_beveled_box((0.125, py, 0.97), (0.055, 0.075, 0.095), "Mat_Leather_Brown", bevel_width=0.008)

    b.add_lofted_tube(
        [
            ((0.0, 0.0, 0.98), 0.125, 0.175),
            ((0.0, 0.0, 1.22), 0.155, 0.215),
            ((0.0, 0.0, 1.44), 0.135, 0.225),
            ((0.0, 0.0, 1.52), 0.075, 0.085),
        ],
        "Mat_Olive_Drab", segs_u=30, segs_v=20, lobe_freq=4, lobe_amp=0.04
    )
    # Placa balistica frontal y dorsal biseladas + portacargadores
    b.add_beveled_box((0.025, 0.0, 1.25), (0.26, 0.33, 0.34), "Mat_Charcoal_Cloth", bevel_width=0.022, bevel_segments=3)
    for py in (-0.085, 0.0, 0.085):
        b.add_beveled_box((0.155, py, 1.20), (0.042, 0.068, 0.125), "Mat_Olive_Drab", bevel_width=0.006)

    # Brazos articulados suaves + manos con guantes de 5 dedos
    for side in (-1.0, 1.0):
        b.add_lofted_tube(
            [
                ((0.00, side * 0.23, 1.41), 0.068, 0.068),
                ((0.03, side * 0.27, 1.22), 0.060, 0.062),
                ((0.14, side * 0.23, 1.06), 0.050, 0.052),
            ],
            "Mat_Olive_Drab", segs_u=22, segs_v=16, lobe_freq=4, lobe_amp=0.05
        )
        b.add_anatomical_hand((0.16, side * 0.21, 1.04), (0.0, 32.0, -side * 12.0), 0.88, side, "Mat_Black_Matte", curl=0.55, claw_len=0.0)

    # Cabeza con pasamontañas, casco balistico curvo Ops-Core y gafas panoramicas
    b.add_sculpted_sphere((0.01, 0.0, 1.63), (0.105, 0.092, 0.115), "Mat_Charcoal_Cloth", subdivisions=4)
    b.add_sculpted_sphere((0.00, 0.0, 1.69), (0.128, 0.115, 0.095), "Mat_Olive_Drab", subdivisions=4, flatten_bottom=0.55)
    b.add_beveled_box((0.098, 0.0, 1.645), (0.065, 0.175, 0.055), "Mat_Steel_Dark", bevel_width=0.012, bevel_segments=3)
    b.add_beveled_box((0.125, 0.0, 1.645), (0.018, 0.155, 0.042), "Mat_Scope_Lens", bevel_width=0.005, bevel_segments=2)
    return _exp(b, output_dir, uv_cm=32.0)


# =============================================================================
# GRUPO A: 6 ARMAS BASE (SM_Knife, SM_Pistol, SM_HeavyPistol, SM_SMG, SM_Shotgun, SM_Rifle)
# =============================================================================
def build_knife(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Knife")
    # Pomo octogonal biselado trasero
    b.add_cylinder_hd((-0.068, 0.0, 0.0), 0.019, 0.016, 0.022, "Mat_Steel_Dark", segments=24, rot_deg=(0.0, 90.0, 0.0), scale_xy=(1.25, 0.85), bevel_caps=0.003)
    # Empunadura ergonomica Ka-Bar con anillos antideslizantes
    b.add_lofted_tube(
        [
            ((-0.056, 0.0, 0.0), 0.013, 0.018, 0.0),
            ((-0.020, 0.0, 0.0), 0.015, 0.021, 0.0),
            (( 0.020, 0.0, 0.0), 0.015, 0.020, 0.0),
            (( 0.056, 0.0, 0.0), 0.013, 0.018, 0.0),
        ],
        "Mat_Black_Matte", segs_u=24, segs_v=18
    )
    for rx in (-0.036, -0.018, 0.0, 0.018, 0.036):
        b.add_cylinder_hd((rx, 0.0, 0.0), 0.0158, 0.0158, 0.005, "Mat_Charcoal_Cloth", segments=24, rot_deg=(0.0, 90.0, 0.0), scale_xy=(1.35, 1.0), bevel_caps=0.001)
    # Guarda cruzada curvada
    b.add_beveled_box((0.064, 0.0, 0.004), (0.014, 0.030, 0.092), "Mat_Steel_Dark", bevel_width=0.0035, bevel_segments=3)
    # Hoja Bowie forjada con lomo grueso, vaceo afilado, canal sangrador (fuller) y punta clip-point
    blade_stations = [
        ((0.070, 0.0, 0.005), 0.0042, 0.021, 0.0),
        ((0.145, 0.0, 0.005), 0.0040, 0.022, 0.0),
        ((0.215, 0.0, 0.006), 0.0035, 0.020, 0.0),
        ((0.268, 0.0, 0.008), 0.0022, 0.011, 0.0),
        ((0.302, 0.0, 0.010), 0.0006, 0.0015, 0.0),
    ]
    b.add_lofted_tube(blade_stations, "Mat_Steel_Worn", segs_u=20, segs_v=22)
    b.add_beveled_box((0.155, 0.0, 0.012), (0.12, 0.0092, 0.006), "Mat_Steel_Dark", bevel_width=0.0012, bevel_segments=2)
    return _exp(b, output_dir, uv_cm=16.0)


def build_pistol(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Pistol")
    b.add_ergonomic_pistol_grip((0.005, 0.0, 0.022), height=0.106, chord=0.048, width=0.032, rake_deg=-16.0, mat_grip="Mat_Black_Matte", mat_baseplate="Mat_Steel_Dark")
    b.add_trigger_and_guard(0.018, 0.0, 0.016, length=0.046, height=0.028)
    # Armazon inferior de polimero con riel Picatinny delantero bajo el canon
    b.add_beveled_box((0.068, 0.0, 0.024), (0.172, 0.032, 0.024), "Mat_Black_Matte", bevel_width=0.0035, bevel_segments=3)
    b.add_picatinny_rail(0.118, 0.056, 0.0, 0.006, width=0.022, mat_name="Mat_Black_Matte")
    # Corredera mecanizada superior con bisel trapezoidal + estrias de acerrojado + ventana de expulsion
    b.add_beveled_box((0.068, 0.0, 0.049), (0.194, 0.035, 0.034), "Mat_Steel_Worn", bevel_width=0.0045, bevel_segments=3, taper_top_y=0.84)
    b.add_beveled_box((0.068, 0.005, 0.053), (0.044, 0.028, 0.018), "Mat_Steel_Dark", bevel_width=0.0015, bevel_segments=2)
    for sx in (-0.012, -0.004, 0.004, 0.012, 0.132, 0.140, 0.148):
        b.add_beveled_box((sx, 0.0, 0.047), (0.003, 0.0365, 0.022), "Mat_Steel_Dark", bevel_width=0.0005, bevel_segments=1)
    # Canon 9mm torneado con anima hueca + guia de resorte recuperador
    b.add_gun_barrel_with_bore(0.145, 0.036, 0.0, 0.049, outer_r=0.0095, bore_r=0.0058, mat_barrel="Mat_Steel_Dark")
    b.add_cylinder_hd((0.158, 0.0, 0.035), 0.0045, 0.0045, 0.022, "Mat_Steel_Worn", segments=18, rot_deg=(0.0, 90.0, 0.0))
    # Miras Novak de tritio
    for sy in (-0.008, 0.008):
        b.add_beveled_box((-0.016, sy, 0.070), (0.016, 0.006, 0.009), "Mat_Black_Matte", bevel_width=0.0012)
    b.add_beveled_box((0.152, 0.0, 0.070), (0.012, 0.005, 0.009), "Mat_Black_Matte", bevel_width=0.001)
    b.add_sculpted_sphere((0.146, 0.0, 0.071), (0.002, 0.002, 0.002), "Mat_BioTank_Glow", subdivisions=2)
    return _exp(b, output_dir, uv_cm=18.0)


def build_heavy_pistol(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_HeavyPistol")
    # Empunadura pesada con cachas de nogal aceitado y medallon de laton
    b.add_ergonomic_pistol_grip((0.005, 0.0, 0.024), height=0.118, chord=0.056, width=0.036, rake_deg=-15.0, mat_grip="Mat_Steel_Dark", mat_baseplate="Mat_Brass_Aged")
    for sy in (-0.017, 0.017):
        b.add_beveled_box((-0.008, sy, -0.032), (0.044, 0.008, 0.088), "Mat_Wood_Dark", rot_deg=(0.0, -15.0, 0.0), bevel_width=0.003, bevel_segments=3)
    b.add_trigger_and_guard(0.022, 0.0, 0.018, length=0.052, height=0.032, mat_trig="Mat_Brass_Aged")
    b.add_beveled_box((0.098, 0.0, 0.026), (0.238, 0.038, 0.028), "Mat_Steel_Dark", bevel_width=0.004, bevel_segments=3)
    b.add_picatinny_rail(0.155, 0.095, 0.0, 0.007, width=0.024, mat_name="Mat_Steel_Dark")
    # Corredera pesada ventilada + costilla superior de laton envejecido + martillo percutor
    b.add_beveled_box((0.102, 0.0, 0.056), (0.256, 0.042, 0.040), "Mat_Steel_Worn", bevel_width=0.0055, bevel_segments=3, taper_top_y=0.78)
    b.add_beveled_box((0.125, 0.0, 0.078), (0.185, 0.022, 0.009), "Mat_Brass_Aged", bevel_width=0.002, bevel_segments=2)
    b.add_beveled_box((-0.028, 0.0, 0.058), (0.022, 0.012, 0.024), "Mat_Steel_Dark", rot_deg=(0.0, -28.0, 0.0), bevel_width=0.002)
    # Canon pesado .44 con compensador integrado y anima hueca
    b.add_gun_barrel_with_bore(0.215, 0.055, 0.0, 0.056, outer_r=0.0135, bore_r=0.0085, mat_barrel="Mat_Steel_Dark", muzzle_brake_len=0.028, muzzle_brake_r=0.0165)
    for sy in (-0.009, 0.009):
        b.add_beveled_box((-0.012, sy, 0.084), (0.018, 0.006, 0.010), "Mat_Black_Matte", bevel_width=0.0012)
    b.add_beveled_box((0.215, 0.0, 0.085), (0.014, 0.006, 0.011), "Mat_Lamp_Red", bevel_width=0.001)
    return _exp(b, output_dir, uv_cm=20.0)


def build_smg(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_SMG")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.020), height=0.110, chord=0.050, width=0.034, rake_deg=-14.0, mat_grip="Mat_Black_Matte")
    b.add_trigger_and_guard(0.018, 0.0, 0.016, length=0.048, height=0.030)
    # Receptor estampado MP5 cilindrico-superior + cajon inferior + riel Picatinny superior
    b.add_beveled_box((0.085, 0.0, 0.036), (0.28, 0.044, 0.046), "Mat_Charcoal_Cloth", bevel_width=0.005, bevel_segments=3)
    b.add_cylinder_hd((0.125, 0.0, 0.066), 0.021, 0.021, 0.34, "Mat_Steel_Dark", segments=28, rot_deg=(0.0, 90.0, 0.0))
    b.add_picatinny_rail(0.085, 0.145, 0.0, 0.086, width=0.022, mat_name="Mat_Steel_Worn")
    b.add_tactical_optic((0.080, 0.0, 0.106), kind="reflex", length=0.062)
    # Cargador curvo MP5 9mm + brocal (magwell)
    b.add_beveled_box((0.155, 0.0, 0.008), (0.052, 0.036, 0.036), "Mat_Steel_Dark", bevel_width=0.003)
    b.add_curved_magazine((0.155, 0.0, -0.006), length=0.165, chord=0.038, width=0.024, curve_deg=16.0, mat_body="Mat_Steel_Dark", ribs=3)
    # Guardamanos ancho ergonomico + empunadura vertical delantera + palanca de carga
    b.add_lofted_tube(
        [((0.18, 0.0, 0.042), 0.026, 0.028), ((0.24, 0.0, 0.042), 0.028, 0.030), ((0.29, 0.0, 0.044), 0.024, 0.026)],
        "Mat_Black_Matte", segs_u=24, segs_v=12
    )
    b.add_ergonomic_pistol_grip((0.245, 0.0, 0.020), height=0.082, chord=0.034, width=0.030, rake_deg=-3.0, mat_grip="Mat_Black_Matte", finger_grooves=2)
    b.add_cylinder_hd((0.245, -0.026, 0.068), 0.007, 0.005, 0.032, "Mat_Black_Matte", segments=16, rot_deg=(65.0, 0.0, 0.0))
    # Canon tri-lug + supresor tactico con anima hueca + culata retractil de doble varilla
    b.add_gun_barrel_with_bore(0.285, 0.145, 0.0, 0.048, outer_r=0.0185, bore_r=0.0065, mat_barrel="Mat_Steel_Dark")
    for sy in (-0.023, 0.023):
        b.add_cylinder_hd((-0.125, sy, 0.048), 0.0055, 0.0055, 0.165, "Mat_Steel_Worn", segments=16, rot_deg=(0.0, 90.0, 0.0))
    b.add_beveled_box((-0.208, 0.0, 0.030), (0.024, 0.040, 0.108), "Mat_Black_Matte", bevel_width=0.004, bevel_segments=3)
    return _exp(b, output_dir, uv_cm=22.0)


def build_shotgun(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Shotgun")
    # Culata clasica y cuello curvado en nogal aceitado + cantonera negra
    _add_buttstock(b, -0.265, -0.045, 0.042, height_rear=0.115, width=0.040, mat_stock="Mat_Wood_Dark", mat_pad="Mat_Black_Matte")
    b.add_lofted_tube(
        [((-0.055, 0.0, 0.015), 0.020, 0.026), ((0.00, 0.0, -0.012), 0.019, 0.024), ((0.035, 0.0, 0.025), 0.021, 0.026)],
        "Mat_Wood_Dark", segs_u=22, segs_v=14
    )
    b.add_trigger_and_guard(0.015, 0.0, 0.012, length=0.048, height=0.028)
    # Cajon de mecanismos (Receiver) en acero forjado con ventana expulsora y cerrojo cromado
    b.add_beveled_box((0.120, 0.0, 0.042), (0.215, 0.044, 0.068), "Mat_Steel_Worn", bevel_width=0.006, bevel_segments=3, taper_top_y=0.86)
    b.add_beveled_box((0.135, 0.012, 0.048), (0.072, 0.026, 0.022), "Mat_Brass_Aged", bevel_width=0.002)
    # Canon largo calibre 12 con anima hueca + banda ventilada superior + tubo almacen inferior
    b.add_gun_barrel_with_bore(0.220, 0.430, 0.0, 0.062, outer_r=0.0145, bore_r=0.0095, mat_barrel="Mat_Steel_Dark")
    b.add_cylinder_hd((0.400, 0.0, 0.028), 0.0135, 0.0135, 0.365, "Mat_Steel_Worn", segments=28, rot_deg=(0.0, 90.0, 0.0))
    b.add_cylinder_hd((0.588, 0.0, 0.028), 0.0150, 0.0150, 0.022, "Mat_Steel_Dark", segments=24, rot_deg=(0.0, 90.0, 0.0))
    # Abrazadera en 8 entre canon y tubo + banda ventilada + punto de mira de laton
    b.add_beveled_box((0.545, 0.0, 0.045), (0.018, 0.032, 0.048), "Mat_Steel_Dark", bevel_width=0.002)
    b.add_beveled_box((0.435, 0.0, 0.078), (0.415, 0.010, 0.005), "Mat_Steel_Dark", bevel_width=0.001)
    b.add_sculpted_sphere((0.638, 0.0, 0.083), (0.003, 0.003, 0.003), "Mat_Brass_Aged", subdivisions=2)
    # Corredera (Pump) acanalada "corncob" en nogal oscuro con anillos reales
    b.add_lofted_tube(
        [((0.285, 0.0, 0.028), 0.023, 0.025), ((0.375, 0.0, 0.028), 0.026, 0.028), ((0.465, 0.0, 0.028), 0.023, 0.025)],
        "Mat_Wood_Dark", segs_u=28, segs_v=22
    )
    for rx in range(7):
        px = 0.305 + rx * 0.023
        b.add_cylinder_hd((px, 0.0, 0.028), 0.0268, 0.0268, 0.008, "Mat_Wood_Dark", segments=28, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0015)
    return _exp(b, output_dir, uv_cm=24.0)


def build_rifle(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Rifle")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.018), height=0.108, chord=0.050, width=0.034, rake_deg=-18.0, mat_grip="Mat_Black_Matte")
    _add_buttstock(b, -0.265, -0.035, 0.068, height_rear=0.115, width=0.042, mat_stock="Mat_Olive_Drab", mat_pad="Mat_Black_Matte")
    b.add_trigger_and_guard(0.018, 0.0, 0.014, length=0.048, height=0.028)
    # Upper & Lower Receiver M4/HK416 con deflector de vainas, empujador y ventana expulsora
    b.add_beveled_box((0.095, 0.0, 0.032), (0.245, 0.044, 0.042), "Mat_Steel_Dark", bevel_width=0.0045, bevel_segments=3)
    b.add_beveled_box((0.100, 0.0, 0.066), (0.240, 0.046, 0.040), "Mat_Steel_Dark", bevel_width=0.005, bevel_segments=3, taper_top_y=0.84)
    b.add_beveled_box((0.115, 0.012, 0.066), (0.072, 0.026, 0.018), "Mat_Steel_Worn", bevel_width=0.0015)
    b.add_curved_magazine((0.155, 0.0, 0.008), length=0.165, chord=0.062, width=0.026, curve_deg=16.0, mat_body="Mat_Steel_Worn", ribs=4)
    # Guardamanos tactico octogonal M-LOK verde oliva + riel Picatinny corrido completo + optica ACOG
    b.add_cylinder_hd((0.330, 0.0, 0.056), 0.031, 0.031, 0.225, "Mat_Olive_Drab", segments=8, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.004)
    b.add_picatinny_rail(0.220, 0.440, 0.0, 0.086, width=0.022, mat_name="Mat_Steel_Dark")
    b.add_tactical_optic((0.100, 0.0, 0.120), kind="sniper", length=0.135, radius=0.018, mat_body="Mat_Black_Matte", mat_mount="Mat_Steel_Worn")
    # Canon flotante 5.56mm con freno de boca birdcage y anima hueca
    b.add_gun_barrel_with_bore(0.440, 0.165, 0.0, 0.056, outer_r=0.0115, bore_r=0.0055, mat_barrel="Mat_Steel_Dark", muzzle_brake_len=0.042, muzzle_brake_r=0.0155)
    return _exp(b, output_dir, uv_cm=24.0)


# =============================================================================
# GRUPO B: 5 ARMAS V3 (DoubleBarrel, LMG, SniperDMR, PDW, GrenadeLauncher)
# =============================================================================
def build_double_barrel(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_DoubleBarrel")
    _add_buttstock(b, -0.245, -0.035, 0.028, height_rear=0.110, width=0.042, mat_stock="Mat_Wood_Dark", mat_pad="Mat_Black_Matte")
    b.add_lofted_tube([((-0.045, 0.0, 0.008), 0.020, 0.025), ((0.015, 0.0, -0.008), 0.020, 0.024), ((0.055, 0.0, 0.028), 0.022, 0.028)], "Mat_Wood_Dark", segs_u=22, segs_v=14)
    b.add_trigger_and_guard(0.018, 0.0, 0.012, length=0.052, height=0.028)
    # Bascula basculante grabada con doble percutor y llave superior
    b.add_beveled_box((0.082, 0.0, 0.040), (0.135, 0.058, 0.062), "Mat_Steel_Worn", bevel_width=0.006, bevel_segments=3)
    b.add_beveled_box((0.055, 0.0, 0.075), (0.048, 0.014, 0.010), "Mat_Steel_Dark", bevel_width=0.002)
    # Dos canones paralelos calibre 12 con animas huecas + culotes de laton visibles
    for sy in (-0.0175, 0.0175):
        b.add_gun_barrel_with_bore(0.145, 0.395, sy, 0.056, outer_r=0.0155, bore_r=0.0100, mat_barrel="Mat_Steel_Dark")
        b.add_cylinder_hd((0.150, sy, 0.056), 0.0168, 0.0168, 0.016, "Mat_Brass_Aged", segments=28, rot_deg=(0.0, 90.0, 0.0))
    b.add_beveled_box((0.340, 0.0, 0.070), (0.385, 0.014, 0.007), "Mat_Steel_Worn", bevel_width=0.0015)
    b.add_lofted_tube([((0.155, 0.0, 0.034), 0.028, 0.020), ((0.245, 0.0, 0.034), 0.029, 0.022), ((0.325, 0.0, 0.036), 0.024, 0.018)], "Mat_Wood_Dark", segs_u=24, segs_v=14)
    b.add_sculpted_sphere((0.528, 0.0, 0.077), (0.0035, 0.0035, 0.0035), "Mat_Brass_Aged", subdivisions=2)
    return _exp(b, output_dir, uv_cm=22.0)


def build_lmg(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_LMG")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.016), height=0.114, chord=0.052, width=0.036, rake_deg=-16.0, mat_grip="Mat_Black_Matte")
    _add_buttstock(b, -0.255, -0.025, 0.068, height_rear=0.118, width=0.044, mat_stock="Mat_Steel_Dark", mat_pad="Mat_Black_Matte")
    b.add_trigger_and_guard(0.020, 0.0, 0.012, length=0.050, height=0.028)
    # Cajon pesado M249 + tapa de alimentacion abatible con Picatinny
    b.add_beveled_box((0.135, 0.0, 0.052), (0.295, 0.066, 0.088), "Mat_Steel_Dark", bevel_width=0.006, bevel_segments=3)
    b.add_beveled_box((0.135, 0.0, 0.104), (0.235, 0.060, 0.020), "Mat_Steel_Worn", bevel_width=0.004, bevel_segments=3, taper_top_y=0.85)
    b.add_picatinny_rail(0.130, 0.195, 0.0, 0.114, width=0.022, mat_name="Mat_Steel_Dark")
    # Caja lateral de municion verde oliva + cinta de cartuchos individuales de laton 5.56mm!
    b.add_beveled_box((0.140, -0.056, -0.058), (0.145, 0.105, 0.138), "Mat_Olive_Drab", bevel_width=0.008, bevel_segments=3)
    for bi in range(6):
        bz = -0.005 + bi * 0.015
        by = -0.072 + bi * 0.007
        b.add_cylinder_hd((0.145, by, bz), 0.0055, 0.0055, 0.048, "Mat_Brass_Aged", segments=16, rot_deg=(0.0, 90.0, 82.0))
    # Asa de transporte plegada + guardamanos perforado + canon pesado + bipode
    b.add_cylinder_hd((0.225, 0.042, 0.128), 0.010, 0.010, 0.110, "Mat_Black_Matte", segments=20, rot_deg=(0.0, 90.0, 0.0))
    b.add_beveled_box((0.365, 0.0, 0.046), (0.205, 0.062, 0.062), "Mat_Olive_Drab", bevel_width=0.006, bevel_segments=3)
    b.add_gun_barrel_with_bore(0.455, 0.255, 0.0, 0.060, outer_r=0.0145, bore_r=0.0065, mat_barrel="Mat_Steel_Dark", muzzle_brake_len=0.048, muzzle_brake_r=0.0195)
    for sy in (-0.038, 0.038):
        b.add_cylinder_hd((0.465, sy, 0.008), 0.008, 0.007, 0.195, "Mat_Steel_Worn", segments=18, rot_deg=(0.0, 84.0, 0.0))
    return _exp(b, output_dir, uv_cm=26.0)


def build_sniper_dmr(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_SniperDMR")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.018), height=0.115, chord=0.052, width=0.035, rake_deg=-18.0, mat_grip="Mat_Black_Matte")
    _add_buttstock(b, -0.315, -0.025, 0.068, height_rear=0.118, width=0.040, mat_stock="Mat_Black_Matte", mat_pad="Mat_Charcoal_Cloth")
    b.add_beveled_box((-0.165, 0.0, 0.082), (0.145, 0.044, 0.022), "Mat_Olive_Drab", bevel_width=0.004)
    b.add_trigger_and_guard(0.018, 0.0, 0.014, length=0.050, height=0.028)
    b.add_beveled_box((0.125, 0.0, 0.052), (0.285, 0.046, 0.072), "Mat_Steel_Dark", bevel_width=0.005, bevel_segments=3, taper_top_y=0.85)
    b.add_curved_magazine((0.155, 0.0, 0.010), length=0.115, chord=0.068, width=0.028, curve_deg=5.0, mat_body="Mat_Steel_Worn", ribs=3)
    b.add_cylinder_hd((0.365, 0.0, 0.052), 0.029, 0.029, 0.265, "Mat_Olive_Drab", segments=8, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.004)
    b.add_picatinny_rail(0.245, 0.480, 0.0, 0.086, width=0.022, mat_name="Mat_Steel_Dark")
    b.add_tactical_optic((0.145, 0.0, 0.132), kind="sniper", length=0.265, radius=0.022, mat_body="Mat_Steel_Dark", mat_mount="Mat_Steel_Worn")
    b.add_gun_barrel_with_bore(0.495, 0.345, 0.0, 0.056, outer_r=0.0125, bore_r=0.0062, mat_barrel="Mat_Steel_Dark", muzzle_brake_len=0.058, muzzle_brake_r=0.0185)
    return _exp(b, output_dir, uv_cm=26.0)


def build_pdw(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_PDW")
    # Monocasco bullpup P90 esculpido con curvas ergonomicas y doble agarre
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.025), height=0.105, chord=0.048, width=0.036, rake_deg=-14.0, mat_grip="Mat_Black_Matte")
    b.add_ergonomic_pistol_grip((0.122, 0.0, 0.025), height=0.098, chord=0.042, width=0.034, rake_deg=12.0, mat_grip="Mat_Black_Matte", finger_grooves=2)
    b.add_beveled_box((-0.115, 0.0, 0.026), (0.245, 0.046, 0.098), "Mat_Charcoal_Cloth", bevel_width=0.009, bevel_segments=3)
    b.add_beveled_box((-0.235, 0.0, 0.024), (0.022, 0.048, 0.105), "Mat_Black_Matte", bevel_width=0.004)
    b.add_beveled_box((0.095, 0.0, 0.046), (0.265, 0.046, 0.062), "Mat_Black_Matte", bevel_width=0.007, bevel_segments=3)
    # Cargador superior horizontal P90 con cartuchos de laton visibles + puente optico reflex
    b.add_beveled_box((0.085, 0.0, 0.086), (0.265, 0.042, 0.022), "Mat_Ammo_Label", bevel_width=0.004, bevel_segments=2)
    b.add_picatinny_rail(0.205, 0.095, 0.0, 0.098, width=0.022, mat_name="Mat_Steel_Dark")
    b.add_tactical_optic((0.210, 0.0, 0.122), kind="reflex", length=0.065)
    b.add_gun_barrel_with_bore(0.225, 0.155, 0.0, 0.048, outer_r=0.0205, bore_r=0.0060, mat_barrel="Mat_Steel_Dark")
    return _exp(b, output_dir, uv_cm=20.0)


def build_grenade_launcher(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_GrenadeLauncher")
    _add_buttstock(b, -0.245, -0.030, 0.032, height_rear=0.112, width=0.044, mat_stock="Mat_Wood_Dark", mat_pad="Mat_Black_Matte")
    b.add_lofted_tube([((-0.040, 0.0, 0.008), 0.022, 0.026), ((0.010, 0.0, -0.012), 0.021, 0.025), ((0.055, 0.0, 0.028), 0.024, 0.028)], "Mat_Wood_Dark", segs_u=22, segs_v=14)
    b.add_trigger_and_guard(0.015, 0.0, 0.010, length=0.052, height=0.030)
    b.add_beveled_box((0.082, 0.0, 0.042), (0.135, 0.066, 0.076), "Mat_Steel_Dark", bevel_width=0.006, bevel_segments=3)
    # Enorme tubo de 40mm torneado con anima hueca ancha + culote dorado de granada 40mm + mira escalera
    b.add_gun_barrel_with_bore(0.120, 0.340, 0.0, 0.058, outer_r=0.035, bore_r=0.022, mat_barrel="Mat_Olive_Drab", muzzle_brake_len=0.022, muzzle_brake_r=0.038)
    b.add_cylinder_hd((0.125, 0.0, 0.058), 0.0365, 0.0365, 0.022, "Mat_Brass_Aged", segments=32, rot_deg=(0.0, 90.0, 0.0))
    b.add_lofted_tube([((0.165, 0.0, 0.016), 0.028, 0.020), ((0.245, 0.0, 0.016), 0.029, 0.022), ((0.315, 0.0, 0.020), 0.024, 0.018)], "Mat_Wood_Dark", segs_u=24, segs_v=14)
    b.add_beveled_box((0.200, 0.0, 0.120), (0.012, 0.030, 0.058), "Mat_Steel_Worn", bevel_width=0.002)
    b.add_beveled_box((0.435, 0.0, 0.106), (0.014, 0.012, 0.022), "Mat_Black_Matte", bevel_width=0.0015)
    return _exp(b, output_dir, uv_cm=22.0)


# =============================================================================
# GRUPO C: 10 ARMAS V4 (Revolver, Vector, SPAS-12, FAMAS, Carbine, HeavySniper, Minigun, Crossbow, Plasma, Rocket)
# =============================================================================
def build_revolver(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Revolver")
    b.add_ergonomic_pistol_grip((-0.002, 0.0, 0.018), height=0.106, chord=0.046, width=0.032, rake_deg=-24.0, mat_grip="Mat_Wood_Dark", mat_baseplate="Mat_Brass_Aged")
    b.add_trigger_and_guard(0.016, 0.0, 0.012, length=0.050, height=0.026)
    # Armazon de acero inoxidable cepillado + martillo percutor
    b.add_beveled_box((0.058, 0.0, 0.034), (0.145, 0.028, 0.058), "Mat_Steel_Worn", bevel_width=0.004, bevel_segments=3)
    b.add_beveled_box((-0.002, 0.0, 0.064), (0.024, 0.010, 0.020), "Mat_Steel_Dark", rot_deg=(0.0, -32.0, 0.0), bevel_width=0.0015)
    # Tambor giratorio de 6 recamaras acanalado con 6 culotes de laton y huecos frontales!
    b.add_cylinder_hd((0.072, 0.0, 0.038), 0.029, 0.029, 0.054, "Mat_Steel_Dark", segments=32, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0025)
    for i in range(6):
        ang = i * (math.pi / 3.0)
        cy = math.sin(ang) * 0.0165
        cz = 0.038 + math.cos(ang) * 0.0165
        b.add_cylinder_hd((0.043, cy, cz), 0.0058, 0.0058, 0.006, "Mat_Brass_Aged", segments=16, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0005)
        b.add_cylinder_hd((0.098, cy, cz), 0.0052, 0.0052, 0.005, "Mat_Black_Matte", segments=16, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0)
    # Canon Colt Python con contrapeso completo, banda ventilada y anima hueca .44
    b.add_gun_barrel_with_bore(0.115, 0.215, 0.0, 0.050, outer_r=0.0125, bore_r=0.0075, mat_barrel="Mat_Steel_Worn")
    b.add_beveled_box((0.220, 0.0, 0.036), (0.205, 0.022, 0.022), "Mat_Steel_Worn", bevel_width=0.003, bevel_segments=2)
    b.add_beveled_box((0.220, 0.0, 0.066), (0.205, 0.013, 0.008), "Mat_Steel_Dark", bevel_width=0.0015)
    b.add_beveled_box((0.315, 0.0, 0.073), (0.014, 0.006, 0.012), "Mat_Lamp_Red", bevel_width=0.001)
    return _exp(b, output_dir, uv_cm=18.0)


def build_vector_smg(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_VectorSMG")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.016), height=0.108, chord=0.046, width=0.034, rake_deg=-14.0, mat_grip="Mat_Black_Matte")
    # Culata esqueletizada plegable KRISS
    b.add_cylinder_hd((-0.125, 0.0, 0.040), 0.011, 0.011, 0.245, "Mat_Charcoal_Cloth", segments=20, rot_deg=(0.0, 94.0, 0.0))
    b.add_cylinder_hd((-0.140, 0.0, 0.008), 0.008, 0.008, 0.210, "Mat_Steel_Dark", segments=18, rot_deg=(0.0, 81.0, 0.0))
    b.add_beveled_box((-0.245, 0.0, 0.022), (0.022, 0.038, 0.098), "Mat_Black_Matte", bevel_width=0.004)
    # Chasis Super-V angulado distintivo + cargador largo inclinado
    b.add_beveled_box((0.095, 0.0, 0.046), (0.245, 0.044, 0.064), "Mat_Charcoal_Cloth", bevel_width=0.006, bevel_segments=3)
    b.add_beveled_box((0.155, 0.0, -0.002), (0.115, 0.046, 0.084), "Mat_Black_Matte", rot_deg=(0.0, 18.0, 0.0), bevel_width=0.006, bevel_segments=3)
    b.add_curved_magazine((0.162, 0.0, -0.036), length=0.135, chord=0.036, width=0.026, curve_deg=-18.0, mat_body="Mat_Steel_Dark", mat_plate="Mat_Ammo_Label", ribs=2)
    b.add_ergonomic_pistol_grip((0.248, 0.0, 0.022), height=0.075, chord=0.030, width=0.028, rake_deg=-2.0, mat_grip="Mat_Black_Matte", finger_grooves=2)
    b.add_picatinny_rail(0.105, 0.215, 0.0, 0.080, width=0.022, mat_name="Mat_Steel_Worn")
    b.add_tactical_optic((0.090, 0.0, 0.108), kind="reflex", length=0.058)
    b.add_gun_barrel_with_bore(0.215, 0.115, 0.0, 0.046, outer_r=0.0155, bore_r=0.0065, mat_barrel="Mat_Steel_Dark")
    return _exp(b, output_dir, uv_cm=20.0)


def build_combat_shotgun(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_CombatShotgun")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.014), height=0.110, chord=0.050, width=0.036, rake_deg=-20.0, mat_grip="Mat_Black_Matte")
    _add_buttstock(b, -0.245, -0.020, 0.054, height_rear=0.106, width=0.038, mat_stock="Mat_Steel_Dark", mat_pad="Mat_Black_Matte")
    b.add_trigger_and_guard(0.018, 0.0, 0.010, length=0.050, height=0.028)
    b.add_beveled_box((0.120, 0.0, 0.042), (0.240, 0.048, 0.070), "Mat_Steel_Dark", bevel_width=0.0055, bevel_segments=3)
    # Barra plegada superior caracteristica SPAS-12 + escudo termico perforado
    b.add_beveled_box((0.025, 0.0, 0.090), (0.225, 0.038, 0.014), "Mat_Charcoal_Cloth", bevel_width=0.003)
    b.add_beveled_box((0.355, 0.0, 0.054), (0.275, 0.046, 0.048), "Mat_Steel_Worn", bevel_width=0.005, bevel_segments=3)
    b.add_gun_barrel_with_bore(0.240, 0.345, 0.0, 0.058, outer_r=0.0150, bore_r=0.0098, mat_barrel="Mat_Steel_Dark", muzzle_brake_len=0.025, muzzle_brake_r=0.018)
    b.add_cylinder_hd((0.385, 0.0, 0.024), 0.0138, 0.0138, 0.310, "Mat_Steel_Worn", segments=28, rot_deg=(0.0, 90.0, 0.0))
    b.add_beveled_box((0.340, 0.0, 0.016), (0.175, 0.052, 0.042), "Mat_Black_Matte", bevel_width=0.005, bevel_segments=3)
    # Porta-cartuchos tactico lateral con 4 cartuchos calibre 12 (rojo + culote de laton)
    for sx in (0.070, 0.098, 0.126, 0.154):
        b.add_cylinder_hd((sx, -0.030, 0.042), 0.0085, 0.0085, 0.042, "Mat_Lamp_Red", segments=20)
        b.add_cylinder_hd((sx, -0.030, 0.020), 0.0092, 0.0092, 0.012, "Mat_Brass_Aged", segments=20)
    return _exp(b, output_dir, uv_cm=24.0)


def build_burst_rifle(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_BurstRifle")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.016), height=0.110, chord=0.048, width=0.035, rake_deg=-16.0, mat_grip="Mat_Black_Matte")
    b.add_trigger_and_guard(0.016, 0.0, 0.012, length=0.048, height=0.028)
    # Cuerpo bullpup FAMAS verde oliva + cantonera trasera + cargador trasero
    b.add_beveled_box((-0.020, 0.0, 0.042), (0.445, 0.050, 0.074), "Mat_Olive_Drab", bevel_width=0.006, bevel_segments=3)
    b.add_beveled_box((-0.242, 0.0, 0.034), (0.024, 0.052, 0.104), "Mat_Black_Matte", bevel_width=0.004)
    b.add_curved_magazine((-0.132, 0.0, 0.008), length=0.135, chord=0.058, width=0.026, curve_deg=8.0, mat_body="Mat_Steel_Dark", ribs=3)
    # Gran arco/asa de transporte FAMAS elevado con riel Picatinny y mira reflex
    for px in (-0.145, 0.165):
        b.add_beveled_box((px, 0.0, 0.095), (0.028, 0.036, 0.046), "Mat_Black_Matte", bevel_width=0.003)
    b.add_beveled_box((0.010, 0.0, 0.118), (0.345, 0.038, 0.022), "Mat_Black_Matte", bevel_width=0.004, bevel_segments=3)
    b.add_picatinny_rail(0.015, 0.240, 0.0, 0.129, width=0.021, mat_name="Mat_Steel_Dark")
    b.add_tactical_optic((0.020, 0.0, 0.150), kind="reflex", length=0.068)
    b.add_beveled_box((0.235, 0.0, 0.038), (0.140, 0.046, 0.046), "Mat_Charcoal_Cloth", bevel_width=0.005)
    b.add_gun_barrel_with_bore(0.245, 0.215, 0.0, 0.048, outer_r=0.0115, bore_r=0.0055, mat_barrel="Mat_Steel_Dark", muzzle_brake_len=0.042, muzzle_brake_r=0.0165)
    return _exp(b, output_dir, uv_cm=22.0)


def build_tactical_carbine(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_TacticalCarbine")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.018), height=0.108, chord=0.048, width=0.034, rake_deg=-18.0, mat_grip="Mat_Black_Matte")
    _add_buttstock(b, -0.242, -0.025, 0.065, height_rear=0.108, width=0.038, mat_stock="Mat_Charcoal_Cloth", mat_pad="Mat_Black_Matte")
    b.add_trigger_and_guard(0.016, 0.0, 0.014, length=0.046, height=0.026)
    b.add_beveled_box((0.082, 0.0, 0.048), (0.215, 0.045, 0.068), "Mat_Olive_Drab", bevel_width=0.005, bevel_segments=3, taper_top_y=0.85)
    b.add_curved_magazine((0.122, 0.0, 0.012), length=0.145, chord=0.058, width=0.026, curve_deg=14.0, mat_body="Mat_Black_Matte", ribs=4)
    # Guardamanos octogonal Honey Badger + silenciador integral grueso + EOTech + modulo laser PEQ
    b.add_cylinder_hd((0.265, 0.0, 0.050), 0.028, 0.028, 0.165, "Mat_Olive_Drab", segments=8, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.004)
    b.add_beveled_box((0.268, 0.0, 0.010), (0.075, 0.028, 0.028), "Mat_Charcoal_Cloth", rot_deg=(0.0, 22.0, 0.0), bevel_width=0.003)
    b.add_picatinny_rail(0.180, 0.320, 0.0, 0.080, width=0.021, mat_name="Mat_Steel_Dark")
    b.add_tactical_optic((0.100, 0.0, 0.106), kind="reflex", length=0.074)
    b.add_beveled_box((0.285, -0.032, 0.054), (0.072, 0.022, 0.022), "Mat_Black_Matte", bevel_width=0.0025)
    b.add_sculpted_sphere((0.322, -0.032, 0.054), (0.005, 0.005, 0.005), "Mat_Lamp_Red", subdivisions=2)
    b.add_gun_barrel_with_bore(0.335, 0.220, 0.0, 0.050, outer_r=0.0225, bore_r=0.0065, mat_barrel="Mat_Steel_Dark")
    return _exp(b, output_dir, uv_cm=22.0)


def build_heavy_sniper(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_HeavySniper")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.016), height=0.118, chord=0.054, width=0.038, rake_deg=-18.0, mat_grip="Mat_Black_Matte")
    _add_buttstock(b, -0.345, -0.025, 0.074, height_rear=0.126, width=0.048, mat_stock="Mat_Steel_Dark", mat_pad="Mat_Black_Matte")
    b.add_trigger_and_guard(0.020, 0.0, 0.012, length=0.052, height=0.030)
    # Cajon pesado Barrett M82 .50 BMG + enorme cargador con municion .50 de laton
    b.add_beveled_box((0.145, 0.0, 0.054), (0.365, 0.056, 0.086), "Mat_Steel_Worn", bevel_width=0.006, bevel_segments=3, taper_top_y=0.84)
    b.add_curved_magazine((0.185, 0.0, 0.010), length=0.135, chord=0.112, width=0.034, curve_deg=5.0, mat_body="Mat_Steel_Dark", ribs=3)
    b.add_beveled_box((0.405, 0.0, 0.054), (0.205, 0.054, 0.064), "Mat_Black_Matte", bevel_width=0.005, bevel_segments=3)
    b.add_picatinny_rail(0.240, 0.460, 0.0, 0.096, width=0.024, mat_name="Mat_Steel_Dark")
    b.add_tactical_optic((0.175, 0.0, 0.146), kind="sniper", length=0.310, radius=0.025, mat_body="Mat_Steel_Dark", mat_mount="Mat_Black_Matte")
    # Canon pesado largo + iconico freno de boca en flecha en V del Barrett M82!
    b.add_gun_barrel_with_bore(0.495, 0.455, 0.0, 0.056, outer_r=0.0175, bore_r=0.0095, mat_barrel="Mat_Steel_Dark")
    for sy_ang in (-26.0, 26.0):
        b.add_beveled_box((0.985, 0.0, 0.056), (0.092, 0.074, 0.042), "Mat_Steel_Worn", rot_deg=(0.0, 0.0, sy_ang), bevel_width=0.004, bevel_segments=2)
    for sy in (-0.042, 0.042):
        b.add_cylinder_hd((0.485, sy, 0.006), 0.0085, 0.0075, 0.195, "Mat_Steel_Worn", segments=18, rot_deg=(0.0, 84.0, 0.0))
    return _exp(b, output_dir, uv_cm=28.0)


def build_minigun(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Minigun")
    # Motor rotativo cilindrico M134 con aletas disipadoras + agarre trasero y asa superior estilo motosierra
    b.add_ergonomic_pistol_grip((-0.025, 0.0, 0.065), height=0.115, chord=0.048, width=0.038, rake_deg=-6.0, mat_grip="Mat_Black_Matte")
    b.add_cylinder_hd((0.085, 0.0, 0.045), 0.078, 0.078, 0.245, "Mat_Steel_Dark", segments=36, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.006)
    for rx in (0.01, 0.05, 0.09, 0.13, 0.17):
        b.add_cylinder_hd((rx, 0.0, 0.045), 0.083, 0.083, 0.012, "Mat_Steel_Worn", segments=36, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.002)
    b.add_cylinder_hd((0.065, 0.0, 0.142), 0.013, 0.013, 0.205, "Mat_Black_Matte", segments=24, rot_deg=(0.0, 90.0, 0.0))
    for px in (-0.028, 0.155):
        b.add_beveled_box((px, 0.0, 0.106), (0.022, 0.030, 0.076), "Mat_Steel_Worn", bevel_width=0.003)
    # Tambor lateral de municion + conducto flexible de laton
    b.add_cylinder_hd((0.120, -0.098, -0.055), 0.086, 0.086, 0.125, "Mat_Olive_Drab", segments=32, rot_deg=(90.0, 0.0, 0.0), bevel_caps=0.006)
    b.add_lofted_tube([((0.120, -0.095, -0.01), 0.038, 0.022), ((0.120, -0.065, 0.025), 0.038, 0.022), ((0.120, -0.035, 0.045), 0.038, 0.022)], "Mat_Brass_Aged", segs_u=18, segs_v=12, lobe_freq=8, lobe_amp=0.08)
    # 6 canones rotativos torneados con anima hueca + 3 discos separadores
    for i in range(6):
        ang = i * (math.pi / 3.0)
        by = math.cos(ang) * 0.038
        bz = 0.045 + math.sin(ang) * 0.038
        b.add_gun_barrel_with_bore(0.195, 0.545, by, bz, outer_r=0.0098, bore_r=0.0052, mat_barrel="Mat_Steel_Worn", segments=24)
    for cx, m_cl in ((0.28, "Mat_Steel_Dark"), (0.48, "Mat_Steel_Dark"), (0.69, "Mat_Black_Matte")):
        b.add_cylinder_hd((cx, 0.0, 0.045), 0.056, 0.056, 0.028, m_cl, segments=36, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.003)
    return _exp(b, output_dir, uv_cm=26.0)


def build_crossbow(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Crossbow")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.016), height=0.108, chord=0.048, width=0.034, rake_deg=-18.0, mat_grip="Mat_Black_Matte")
    _add_buttstock(b, -0.255, -0.025, 0.056, height_rear=0.108, width=0.040, mat_stock="Mat_Wood_Dark", mat_pad="Mat_Black_Matte")
    b.add_trigger_and_guard(0.016, 0.0, 0.012, length=0.046, height=0.026)
    # Riel de vuelo CNC + mira reflex
    b.add_beveled_box((0.205, 0.0, 0.042), (0.485, 0.042, 0.042), "Mat_Steel_Dark", bevel_width=0.0045, bevel_segments=3)
    b.add_picatinny_rail(0.105, 0.145, 0.0, 0.063, width=0.021, mat_name="Mat_Steel_Worn")
    b.add_tactical_optic((0.105, 0.0, 0.092), kind="reflex", length=0.072)
    # Palas compuestas curvadas suaves + poleas CNC dobles + cuerdas tensadas
    for side in (-1.0, 1.0):
        limb_pts = [
            ((0.42, side * 0.03, 0.046), 0.012, 0.018),
            ((0.37, side * 0.15, 0.046), 0.010, 0.016),
            ((0.29, side * 0.26, 0.046), 0.008, 0.014),
        ]
        b.add_lofted_tube(limb_pts, "Mat_Charcoal_Cloth", segs_u=18, segs_v=16)
        b.add_cylinder_hd((0.29, side * 0.265, 0.046), 0.032, 0.032, 0.016, "Mat_Steel_Worn", segments=28, bevel_caps=0.002)
        b.add_lofted_tube([((0.29, side * 0.26, 0.052), 0.0025, 0.0025), ((0.14, 0.0, 0.062), 0.0025, 0.0025)], "Mat_Brass_Aged", segs_u=10, segs_v=8)
    # Virote de carbono con aletas estabilizadoras y ojiva explosiva incandescente
    b.add_cylinder_hd((0.325, 0.0, 0.068), 0.0055, 0.0055, 0.425, "Mat_Steel_Worn", segments=20, rot_deg=(0.0, 90.0, 0.0))
    b.add_lathe_x((0.0, 0.0, 0.068), [(0.525, 0.006), (0.540, 0.016), (0.585, 0.009), (0.610, 0.0)], "Mat_Lamp_Red", segments=24)
    return _exp(b, output_dir, uv_cm=24.0)


def build_plasma_rifle(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_PlasmaRifle")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.016), height=0.110, chord=0.050, width=0.036, rake_deg=-16.0, mat_grip="Mat_Black_Matte")
    _add_buttstock(b, -0.262, -0.025, 0.066, height_rear=0.115, width=0.044, mat_stock="Mat_Charcoal_Cloth", mat_pad="Mat_Steel_Worn")
    b.add_beveled_box((0.135, 0.0, 0.048), (0.335, 0.062, 0.088), "Mat_Steel_Worn", bevel_width=0.007, bevel_segments=3, taper_top_y=0.82)
    # Celda criogenica inferior + 5 bobinas toroidales emisivas cian + rieles aceleradores dobles
    b.add_cylinder_hd((0.155, 0.0, -0.028), 0.028, 0.026, 0.128, "Mat_BioTank_Glow", segments=28, rot_deg=(0.0, 12.0, 0.0), bevel_caps=0.004)
    for rx in (0.24, 0.30, 0.36, 0.42, 0.48):
        b.add_cylinder_hd((rx, 0.0, 0.052), 0.036, 0.036, 0.022, "Mat_BioTank_Glow", segments=28, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.003)
    for rz in (0.080, 0.024):
        b.add_beveled_box((0.395, 0.0, rz), (0.355, 0.044, 0.020), "Mat_Steel_Dark", bevel_width=0.0035, bevel_segments=3)
    b.add_cylinder_hd((0.565, 0.0, 0.052), 0.026, 0.030, 0.028, "Mat_Scope_Lens", segments=28, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.003)
    b.add_picatinny_rail(0.115, 0.165, 0.0, 0.092, width=0.022, mat_name="Mat_Steel_Dark")
    b.add_tactical_optic((0.120, 0.0, 0.118), kind="reflex", length=0.078)
    return _exp(b, output_dir, uv_cm=24.0)


def build_rocket_launcher(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_RocketLauncher")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.012), height=0.115, chord=0.052, width=0.038, rake_deg=-14.0, mat_grip="Mat_Black_Matte")
    b.add_ergonomic_pistol_grip((0.205, 0.0, 0.016), height=0.102, chord=0.042, width=0.034, rake_deg=-4.0, mat_grip="Mat_Black_Matte", finger_grooves=2)
    # Contenedor cuadruple M202 biselado verde militar + collares de acero
    b.add_beveled_box((0.140, 0.0, 0.074), (0.640, 0.136, 0.136), "Mat_Olive_Drab", bevel_width=0.012, bevel_segments=3)
    for cx in (-0.182, 0.462):
        b.add_beveled_box((cx, 0.0, 0.074), (0.028, 0.146, 0.146), "Mat_Steel_Dark", bevel_width=0.005, bevel_segments=3)
    # 4 tubos profundos con ojivas rojas de cohete 66mm visibles dentro!
    for ty in (-0.035, 0.035):
        for tz in (0.040, 0.108):
            b.add_gun_barrel_with_bore(0.160, 0.318, ty, tz, outer_r=0.028, bore_r=0.023, mat_barrel="Mat_Black_Matte")
            b.add_lathe_x((0.0, ty, tz), [(0.420, 0.019), (0.455, 0.015), (0.478, 0.0)], "Mat_Lamp_Red", segments=24)
    # Asa de transporte + mira lateral optica
    b.add_cylinder_hd((0.140, 0.0, 0.168), 0.011, 0.011, 0.205, "Mat_Black_Matte", segments=20, rot_deg=(0.0, 90.0, 0.0))
    for px in (0.048, 0.232):
        b.add_beveled_box((px, 0.0, 0.150), (0.022, 0.024, 0.032), "Mat_Steel_Worn", bevel_width=0.0025)
    b.add_tactical_optic((0.280, -0.082, 0.095), kind="reflex", length=0.068)
    return _exp(b, output_dir, uv_cm=28.0)


# =============================================================================
# GRUPO D: 9 ARMAS V5 (DesertEagle, MP7, AA12, AK47, SCAR_H, Railgun, SawedOff, RayGun, GaussGatling)
# =============================================================================
def build_desert_eagle(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_DesertEagle")
    b.add_ergonomic_pistol_grip((-0.005, 0.0, 0.020), height=0.114, chord=0.052, width=0.036, rake_deg=-18.0, mat_grip="Mat_Black_Matte", mat_baseplate="Mat_Steel_Dark")
    b.add_trigger_and_guard(0.018, 0.0, 0.014, length=0.052, height=0.028)
    b.add_beveled_box((0.115, 0.0, 0.022), (0.205, 0.034, 0.024), "Mat_Steel_Dark", bevel_width=0.0035, bevel_segments=3)
    # Perfil triangular iconico Desert Eagle .50 AE (`taper_top_y=0.62`!) + riel Weaver superior
    b.add_beveled_box((0.095, 0.0, 0.052), (0.248, 0.038, 0.044), "Mat_Steel_Worn", bevel_width=0.005, bevel_segments=3, taper_top_y=0.62)
    b.add_picatinny_rail(0.155, 0.105, 0.0, 0.074, width=0.018, mat_name="Mat_Brass_Aged")
    b.add_gun_barrel_with_bore(0.195, 0.035, 0.0, 0.052, outer_r=0.0125, bore_r=0.0082, mat_barrel="Mat_Steel_Dark")
    b.add_beveled_box((-0.022, 0.0, 0.056), (0.020, 0.010, 0.020), "Mat_Steel_Dark", rot_deg=(0.0, -26.0, 0.0), bevel_width=0.0015)
    b.add_beveled_box((0.208, 0.0, 0.080), (0.014, 0.006, 0.010), "Mat_Lamp_Red", bevel_width=0.001)
    for sy in (-0.008, 0.008):
        b.add_beveled_box((-0.016, sy, 0.078), (0.016, 0.006, 0.010), "Mat_Sign_EmblemGold", bevel_width=0.001)
    return _exp(b, output_dir, uv_cm=18.0)


def build_mp7(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_MP7")
    b.add_ergonomic_pistol_grip((0.012, 0.0, 0.020), height=0.112, chord=0.046, width=0.034, rake_deg=-8.0, mat_grip="Mat_Charcoal_Cloth", mat_baseplate="Mat_Steel_Dark")
    b.add_curved_magazine((0.004, 0.0, -0.092), length=0.055, chord=0.034, width=0.024, curve_deg=6.0, mat_body="Mat_Steel_Dark", mat_plate="Mat_Brass_Aged", ribs=1)
    b.add_trigger_and_guard(0.028, 0.0, 0.016, length=0.044, height=0.026)
    b.add_beveled_box((0.085, 0.0, 0.046), (0.255, 0.042, 0.068), "Mat_Charcoal_Cloth", bevel_width=0.0055, bevel_segments=3, taper_top_y=0.86)
    b.add_ergonomic_pistol_grip((0.182, 0.0, 0.018), height=0.072, chord=0.028, width=0.026, rake_deg=-2.0, mat_grip="Mat_Black_Matte", finger_grooves=2)
    b.add_picatinny_rail(0.090, 0.225, 0.0, 0.080, width=0.021, mat_name="Mat_Steel_Worn")
    b.add_tactical_optic((0.085, 0.0, 0.106), kind="reflex", length=0.056)
    for sy in (-0.022, 0.022):
        b.add_cylinder_hd((-0.115, sy, 0.042), 0.005, 0.005, 0.185, "Mat_Steel_Dark", segments=16, rot_deg=(0.0, 90.0, 0.0))
    b.add_beveled_box((-0.205, 0.0, 0.022), (0.022, 0.038, 0.092), "Mat_Black_Matte", bevel_width=0.0035)
    b.add_gun_barrel_with_bore(0.205, 0.115, 0.0, 0.044, outer_r=0.0150, bore_r=0.0052, mat_barrel="Mat_Steel_Dark")
    return _exp(b, output_dir, uv_cm=20.0)


def build_aa12(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_AA12")
    b.add_ergonomic_pistol_grip((0.020, 0.0, 0.012), height=0.106, chord=0.048, width=0.035, rake_deg=-14.0, mat_grip="Mat_Black_Matte")
    _add_buttstock(b, -0.265, -0.015, 0.068, height_rear=0.118, width=0.048, mat_stock="Mat_Charcoal_Cloth", mat_pad="Mat_Black_Matte")
    b.add_trigger_and_guard(0.038, 0.0, 0.008, length=0.048, height=0.028)
    # Carcasa monolitica AA-12 + tambor cilindrico de 20 cartuchos calibre 12!
    b.add_beveled_box((0.118, 0.0, 0.044), (0.365, 0.052, 0.084), "Mat_Steel_Worn", bevel_width=0.007, bevel_segments=3, taper_top_y=0.86)
    b.add_cylinder_hd((0.148, 0.0, -0.058), 0.074, 0.074, 0.070, "Mat_Black_Matte", segments=36, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.005)
    b.add_cylinder_hd((0.148, 0.0, -0.058), 0.044, 0.044, 0.074, "Mat_Ammo_Label", segments=28, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.003)
    b.add_beveled_box((0.265, 0.0, 0.026), (0.165, 0.046, 0.048), "Mat_Black_Matte", bevel_width=0.005, bevel_segments=3)
    b.add_gun_barrel_with_bore(0.295, 0.145, 0.0, 0.050, outer_r=0.0175, bore_r=0.0102, mat_barrel="Mat_Steel_Dark", muzzle_brake_len=0.026, muzzle_brake_r=0.020)
    for px in (0.035, 0.225):
        b.add_beveled_box((px, 0.0, 0.096), (0.024, 0.024, 0.024), "Mat_Steel_Dark", bevel_width=0.002)
    return _exp(b, output_dir, uv_cm=24.0)


def build_ak47(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_AK47")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.012), height=0.104, chord=0.044, width=0.032, rake_deg=-18.0, mat_grip="Mat_Wood_Dark", mat_baseplate="Mat_Steel_Dark")
    _add_buttstock(b, -0.275, -0.035, 0.048, height_rear=0.108, width=0.038, mat_stock="Mat_Wood_Dark", mat_pad="Mat_Steel_Dark", drop_deg=-8.0)
    b.add_trigger_and_guard(0.016, 0.0, 0.008, length=0.048, height=0.028)
    # Cajon estampado AKM con tapa guardapolvo curva acanalada y palanca selectora
    b.add_beveled_box((0.085, 0.0, 0.034), (0.235, 0.040, 0.052), "Mat_Steel_Dark", bevel_width=0.0045, bevel_segments=3)
    b.add_cylinder_hd((0.082, 0.0, 0.060), 0.0195, 0.0195, 0.225, "Mat_Steel_Worn", segments=24, rot_deg=(0.0, 90.0, 0.0))
    # Iconico cargador banana 7.62x39 muy curvado (curve_deg=28!)
    b.add_curved_magazine((0.125, 0.0, 0.006), length=0.185, chord=0.064, width=0.026, curve_deg=28.0, mat_body="Mat_Steel_Dark", ribs=4)
    # Guardamanos superior e inferior de nogal + tubo de gases + alza en A y freno biselado
    b.add_lofted_tube([((0.205, 0.0, 0.034), 0.022, 0.026), ((0.275, 0.0, 0.034), 0.024, 0.028), ((0.345, 0.0, 0.036), 0.020, 0.022)], "Mat_Wood_Dark", segs_u=22, segs_v=12)
    b.add_cylinder_hd((0.275, 0.0, 0.068), 0.013, 0.013, 0.135, "Mat_Wood_Dark", segments=20, rot_deg=(0.0, 90.0, 0.0))
    b.add_cylinder_hd((0.358, 0.0, 0.060), 0.012, 0.010, 0.042, "Mat_Steel_Worn", segments=20, rot_deg=(0.0, 62.0, 0.0))
    b.add_gun_barrel_with_bore(0.335, 0.165, 0.0, 0.048, outer_r=0.0105, bore_r=0.0058, mat_barrel="Mat_Steel_Dark", muzzle_brake_len=0.024, muzzle_brake_r=0.0125)
    b.add_beveled_box((0.468, 0.0, 0.072), (0.018, 0.008, 0.032), "Mat_Steel_Dark", bevel_width=0.0015)
    return _exp(b, output_dir, uv_cm=24.0)


def build_scar_h(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_SCAR_H")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.016), height=0.108, chord=0.048, width=0.034, rake_deg=-16.0, mat_grip="Mat_Black_Matte")
    _add_buttstock(b, -0.258, -0.025, 0.072, height_rear=0.118, width=0.044, mat_stock="Mat_Olive_Drab", mat_pad="Mat_Black_Matte")
    b.add_trigger_and_guard(0.018, 0.0, 0.012, length=0.048, height=0.028)
    # Receptor monolitico extruido FN SCAR-H + cargador recto 7.62mm en laton/FDE
    b.add_beveled_box((0.145, 0.0, 0.048), (0.365, 0.046, 0.074), "Mat_Olive_Drab", bevel_width=0.0055, bevel_segments=3, taper_top_y=0.86)
    b.add_curved_magazine((0.128, 0.0, 0.008), length=0.135, chord=0.072, width=0.028, curve_deg=4.0, mat_body="Mat_Brass_Aged", ribs=3)
    b.add_picatinny_rail(0.145, 0.355, 0.0, 0.085, width=0.022, mat_name="Mat_Steel_Worn")
    b.add_tactical_optic((0.115, 0.0, 0.114), kind="reflex", length=0.088)
    b.add_gun_barrel_with_bore(0.325, 0.165, 0.0, 0.048, outer_r=0.0120, bore_r=0.0062, mat_barrel="Mat_Steel_Dark", muzzle_brake_len=0.040, muzzle_brake_r=0.0160)
    return _exp(b, output_dir, uv_cm=24.0)


def build_railgun(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Railgun")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.014), height=0.112, chord=0.050, width=0.036, rake_deg=-14.0, mat_grip="Mat_Black_Matte")
    _add_buttstock(b, -0.268, -0.025, 0.068, height_rear=0.118, width=0.046, mat_stock="Mat_Steel_Dark", mat_pad="Mat_Black_Matte")
    b.add_beveled_box((0.115, 0.0, 0.046), (0.245, 0.058, 0.092), "Mat_Charcoal_Cloth", bevel_width=0.007, bevel_segments=3)
    # Doble riel electromagnetico paralelo biselado + nucleo de plasma continuo + 5 yugos de cobre/laton
    for rz in (0.070, 0.024):
        b.add_beveled_box((0.395, 0.0, rz), (0.375, 0.036, 0.020), "Mat_Steel_Worn", bevel_width=0.0035, bevel_segments=3)
    b.add_cylinder_hd((0.385, 0.0, 0.047), 0.010, 0.010, 0.345, "Mat_Scope_Lens", segments=24, rot_deg=(0.0, 90.0, 0.0))
    for rx in (0.25, 0.32, 0.39, 0.46, 0.53):
        b.add_beveled_box((rx, 0.0, 0.047), (0.022, 0.054, 0.074), "Mat_Brass_Aged", bevel_width=0.003, bevel_segments=2)
    b.add_picatinny_rail(0.105, 0.165, 0.0, 0.092, width=0.022, mat_name="Mat_Steel_Dark")
    b.add_tactical_optic((0.105, 0.0, 0.118), kind="reflex", length=0.085)
    return _exp(b, output_dir, uv_cm=26.0)


def build_sawed_off(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_SawedOff")
    # Empunadura curva "cabeza de pajaro" Lupara en nogal oscuro
    b.add_lofted_tube(
        [((-0.095, 0.0, -0.058), 0.018, 0.022), ((-0.045, 0.0, -0.025), 0.019, 0.024), ((0.015, 0.0, 0.018), 0.021, 0.026)],
        "Mat_Wood_Dark", segs_u=24, segs_v=16
    )
    b.add_sculpted_sphere((-0.098, 0.0, -0.060), (0.022, 0.020, 0.022), "Mat_Brass_Aged", subdivisions=3)
    b.add_trigger_and_guard(0.015, 0.0, 0.010, length=0.048, height=0.026)
    b.add_beveled_box((0.058, 0.0, 0.036), (0.115, 0.048, 0.054), "Mat_Brass_Aged", bevel_width=0.005, bevel_segments=3)
    for sy in (-0.0165, 0.0165):
        b.add_gun_barrel_with_bore(0.105, 0.225, sy, 0.052, outer_r=0.0152, bore_r=0.0102, mat_barrel="Mat_Steel_Dark")
    b.add_lofted_tube([((0.125, 0.0, 0.028), 0.026, 0.018), ((0.195, 0.0, 0.028), 0.027, 0.020), ((0.255, 0.0, 0.030), 0.022, 0.016)], "Mat_Wood_Dark", segs_u=22, segs_v=12)
    return _exp(b, output_dir, uv_cm=18.0)


def build_raygun(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_RayGun")
    b.add_ergonomic_pistol_grip((0.0, 0.0, 0.016), height=0.108, chord=0.046, width=0.034, rake_deg=-20.0, mat_grip="Mat_Steel_Dark", mat_baseplate="Mat_Sign_EmblemGold")
    b.add_trigger_and_guard(0.016, 0.0, 0.012, length=0.046, height=0.026, mat_trig="Mat_Sign_EmblemGold")
    # Carcasa atomica curva retro-futurista + camara de vacio luminosa cian + 4 aros dorados
    b.add_sculpted_sphere((0.095, 0.0, 0.048), (0.125, 0.034, 0.042), "Mat_Boss_RustRed", subdivisions=4)
    b.add_cylinder_hd((0.095, 0.0, 0.088), 0.022, 0.022, 0.092, "Mat_Scope_Lens", segments=28, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.004)
    b.add_gun_barrel_with_bore(0.185, 0.175, 0.0, 0.048, outer_r=0.020, bore_r=0.011, mat_barrel="Mat_Steel_Worn", mat_bore="Mat_FX_LaserBeam")
    for rx in (0.215, 0.255, 0.295, 0.335):
        b.add_cylinder_hd((rx, 0.0, 0.048), 0.038, 0.038, 0.012, "Mat_Sign_EmblemGold", segments=32, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0025)
    b.add_cylinder_hd((0.362, 0.0, 0.048), 0.026, 0.020, 0.018, "Mat_FX_LaserBeam", segments=28, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.002)
    return _exp(b, output_dir, uv_cm=18.0)


def build_gauss_gatling(output_dir=OUTPUT_DIR):
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_GaussGatling")
    b.add_ergonomic_pistol_grip((0.015, 0.0, 0.005), height=0.108, chord=0.048, width=0.038, rake_deg=-10.0, mat_grip="Mat_Black_Matte")
    b.add_beveled_box((-0.095, 0.0, 0.038), (0.245, 0.088, 0.124), "Mat_Charcoal_Cloth", bevel_width=0.010, bevel_segments=3)
    b.add_cylinder_hd((-0.065, 0.0, 0.128), 0.012, 0.012, 0.145, "Mat_Steel_Worn", segments=20, rot_deg=(0.0, 90.0, 0.0))
    b.add_beveled_box((-0.095, -0.052, 0.038), (0.155, 0.024, 0.074), "Mat_Sign_EmblemGold", bevel_width=0.004, bevel_segments=2)
    # 3 canones Gauss pesados con anima hueca + 4 aros magneticos incandescentes
    for i in range(3):
        ang = i * (2.0 * math.pi / 3.0)
        by = math.sin(ang) * 0.027
        bz = 0.042 + math.cos(ang) * 0.027
        b.add_gun_barrel_with_bore(0.045, 0.445, by, bz, outer_r=0.0135, bore_r=0.0072, mat_barrel="Mat_Steel_Dark", segments=28)
    for rx in (0.14, 0.25, 0.36, 0.46):
        b.add_cylinder_hd((rx, 0.0, 0.042), 0.050, 0.050, 0.024, "Mat_FX_WarningRed", segments=36, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.003)
    return _exp(b, output_dir, uv_cm=26.0)


# =============================================================================
# RENDERIZADO DE LOS 30 ICONOS HD TRANSPARENTES (512x256 RGBA) EN CYCLES GPU
# =============================================================================
ALL_30_WEAPON_ICONS = [
    ("SM_Knife",           "T_Weapon_Knife.png",           12.0, 0.5,  72.0),
    ("SM_Pistol",          "T_Weapon_SmallPistol.png",      8.0, 1.0,  62.0),
    ("SM_HeavyPistol",     "T_Weapon_HeavyPistol.png",     11.0, 1.5,  74.0),
    ("SM_SMG",             "T_Weapon_SMG.png",             10.0, 1.5, 118.0),
    ("SM_Shotgun",         "T_Weapon_Shotgun.png",         18.0, 2.0, 148.0),
    ("SM_Rifle",           "T_Weapon_AssaultRifle.png",    18.0, 2.0, 148.0),
    ("SM_DoubleBarrel",    "T_Weapon_DoubleBarrel.png",    16.0, 0.5, 130.0),
    ("SM_LMG",             "T_Weapon_LMG.png",             23.0, 1.0, 180.0),
    ("SM_SniperDMR",       "T_Weapon_SniperDMR.png",       26.0, 2.0, 185.0),
    ("SM_PDW",             "T_Weapon_PDW.png",              8.0, 2.0, 102.0),
    ("SM_GrenadeLauncher", "T_Weapon_GrenadeLauncher.png", 12.0, 2.0, 118.0),
    ("SM_Revolver",        "T_Weapon_Revolver.png",        12.0, 1.5,  88.0),
    ("SM_VectorSMG",       "T_Weapon_VectorSMG.png",        6.0, 0.5, 112.0),
    ("SM_CombatShotgun",   "T_Weapon_CombatShotgun.png",   16.0, 2.5, 148.0),
    ("SM_BurstRifle",      "T_Weapon_BurstRifle.png",       8.0, 3.0, 138.0),
    ("SM_TacticalCarbine", "T_Weapon_TacticalCarbine.png", 14.0, 2.0, 142.0),
    ("SM_HeavySniper",     "T_Weapon_HeavySniper.png",     32.0, 2.5, 225.0),
    ("SM_Minigun",         "T_Weapon_Minigun.png",         32.0, 2.5, 195.0),
    ("SM_Crossbow",        "T_Weapon_Crossbow.png",        18.0, 3.0, 162.0),
    ("SM_PlasmaRifle",     "T_Weapon_PlasmaRifle.png",     16.0, 3.0, 152.0),
    ("SM_RocketLauncher",  "T_Weapon_RocketLauncher.png",  16.0, 5.5, 165.0),
    ("SM_DesertEagle",     "T_Weapon_DesertEagle.png",     10.0, 1.5,  86.0),
    ("SM_MP7",             "T_Weapon_MP7.png",              8.0, 2.0, 118.0),
    ("SM_AA12",            "T_Weapon_AA12.png",            14.0, 1.0, 148.0),
    ("SM_AK47",            "T_Weapon_AK47.png",            16.0, 1.5, 156.0),
    ("SM_SCAR_H",          "T_Weapon_SCAR_H.png",          14.0, 2.5, 152.0),
    ("SM_Railgun",         "T_Weapon_Railgun.png",         22.0, 2.5, 185.0),
    ("SM_SawedOff",        "T_Weapon_SawedOff.png",        12.0, 1.0, 112.0),
    ("SM_RayGun",          "T_Weapon_RayGun.png",          16.0, 2.0, 118.0),
    ("SM_GaussGatling",    "T_Weapon_GaussGatling.png",    20.0, 3.0, 178.0),
]


def render_hd_weapon_icons(output_dir=OUTPUT_DIR):
    os.makedirs(TEX_OUT_DIR, exist_ok=True)
    for fbx_name, png_name, cx, cz, dist in ALL_30_WEAPON_ICONS:
        fpath = os.path.join(output_dir, f"{fbx_name}.fbx")
        if not os.path.exists(fpath):
            continue
        hd.clear_scene()
        hd.setup_cycles_gpu(samples=24)
        scene = bpy.context.scene
        scene.render.resolution_x = 512
        scene.render.resolution_y = 256
        scene.render.film_transparent = True
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGBA'

        bpy.ops.import_scene.fbx(filepath=fpath)
        # Re-vincular materiales PBR 2K completos tras importar el FBX
        for obj in bpy.context.scene.objects:
            if obj.type == 'MESH':
                for idx, slot in enumerate(obj.material_slots):
                    if slot.material:
                        base_m = slot.material.name.split(".")[0]
                        obj.material_slots[idx].material = bu.get_or_create_material(base_m)

        # Entorno HDR Studio suave (con film_transparent=True ilumina metales sin opacar el canal alfa)
        world = scene.world
        if world and world.use_nodes:
            wn = world.node_tree.nodes
            wl = world.node_tree.links
            wn.clear()
            w_out = wn.new("ShaderNodeOutputWorld")
            w_bg = wn.new("ShaderNodeBackground")
            w_tex = wn.new("ShaderNodeTexCoord")
            w_sep = wn.new("ShaderNodeSeparateXYZ")
            w_ramp = wn.new("ShaderNodeValToRGB")
            w_ramp.color_ramp.elements[0].position = 0.0
            w_ramp.color_ramp.elements[0].color = (0.32, 0.34, 0.38, 1.0)
            w_ramp.color_ramp.elements[1].position = 1.0
            w_ramp.color_ramp.elements[1].color = (0.92, 0.95, 1.00, 1.0)
            w_bg.inputs["Strength"].default_value = 1.45
            wl.new(w_tex.outputs["Generated"], w_sep.inputs["Vector"])
            wl.new(w_sep.outputs["Z"], w_ramp.inputs["Fac"])
            wl.new(w_ramp.outputs["Color"], w_bg.inputs["Color"])
            wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

        # Iluminacion Studio de 3 puntos (Key + Fill + Rim) para resaltar biseles metalicos, madera y laton!
        for l_name, l_loc, l_energy, l_col in (
            ("KeyLight",  (cx - 45.0, -dist * 1.05, cz + 85.0), 85000.0, (1.0, 0.97, 0.92)),
            ("FillLight", (cx + 75.0, -dist * 0.85, cz - 25.0), 48000.0, (0.82, 0.90, 1.0)),
            ("RimLight",  (cx + 15.0,  dist * 0.85, cz + 80.0), 65000.0, (1.0, 0.88, 0.74)),
        ):
            ld = bpy.data.lights.new(name=l_name, type='POINT')
            ld.energy = l_energy
            ld.shadow_soft_size = 34.0
            ld.color = l_col
            lo = bpy.data.objects.new(name=l_name, object_data=ld)
            scene.collection.objects.link(lo)
            lo.location = Vector(l_loc)

        cam_data = bpy.data.cameras.new("Cam")
        cam_data.lens = 50.0
        cam_data.clip_start = 1.0
        cam_data.clip_end = 10000.0
        cam_obj = bpy.data.objects.new("Cam", cam_data)
        scene.collection.objects.link(cam_obj)
        scene.camera = cam_obj

        eye = Vector((cx + dist * 0.14, -dist, cz + dist * 0.10))
        target = Vector((cx, 0.0, cz))
        cam_obj.location = eye
        cam_obj.rotation_euler = (target - eye).to_track_quat('-Z', 'Y').to_euler()

        scene.render.filepath = os.path.join(TEX_OUT_DIR, png_name)
        bpy.ops.render.render(write_still=True)
    print(f"[HD Weapon Icons] 30 iconos 512x256 RGBA renderizados en {TEX_OUT_DIR}")


def main():
    print("=== CONSTRUYENDO 30 ARMAS AAA + BRAZOS FPS + PERSONAJE ===")
    builders = [
        build_first_person_arms,
        build_player_character,
        # Grupo A (6)
        build_knife, build_pistol, build_heavy_pistol, build_smg, build_shotgun, build_rifle,
        # Grupo B (5)
        build_double_barrel, build_lmg, build_sniper_dmr, build_pdw, build_grenade_launcher,
        # Grupo C (10)
        build_revolver, build_vector_smg, build_combat_shotgun, build_burst_rifle, build_tactical_carbine,
        build_heavy_sniper, build_minigun, build_crossbow, build_plasma_rifle, build_rocket_launcher,
        # Grupo D (9)
        build_desert_eagle, build_mp7, build_aa12, build_ak47, build_scar_h,
        build_railgun, build_sawed_off, build_raygun, build_gauss_gatling,
    ]
    for fn in builders:
        fn(OUTPUT_DIR)
    render_hd_weapon_icons(OUTPUT_DIR)
    print("=== 30 ARMAS + ICONOS HD COMPLETADOS ===")


if __name__ == "__main__":
    main()
