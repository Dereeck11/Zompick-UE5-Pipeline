# -*- coding: utf-8 -*-
"""
gen_07_v3_weapons_enemies.py
Activos 3D v3 Low-Poly en Blender:
- 5 Nuevas Armas (SM_DoubleBarrel, SM_LMG, SM_SniperDMR, SM_PDW, SM_GrenadeLauncher)
- Piezas Articuladas de Enemigos (SM_Zombie_Body, SM_Zombie_Head, SM_Zombie_ArmL, SM_Zombie_ArmR,
  SM_Beast_Body, SM_Beast_Head) para animacion organica no robotica
- 5 Props Tematicos de Salas (SM_Prop_Barricade, SM_Prop_Shelf, SM_Prop_BioTank,
  SM_Prop_ServerRack, SM_Prop_Generator)
"""
import os
import blender_utils as bu
import gen_15_aaa_zombies_and_dogs as g15
import gen_16_aaa_all_weapons_and_arms as g16

V3_PALETTE = {
    "Mat_Scope_Lens":     {"color": (0.12, 0.55, 0.72, 1.0), "metallic": 0.35, "roughness": 0.12},
    "Mat_Zombie_Eye":     {"color": (0.75, 0.82, 0.32, 1.0), "metallic": 0.05, "roughness": 0.35},
    "Mat_Beast_Flesh":    {"color": (0.38, 0.06, 0.06, 1.0), "metallic": 0.08, "roughness": 0.32},
    "Mat_Bone_Fangs":     {"color": (0.76, 0.70, 0.54, 1.0), "metallic": 0.04, "roughness": 0.56},
    "Mat_BioTank_Glow":   {"color": (0.14, 0.68, 0.52, 1.0), "metallic": 0.10, "roughness": 0.18},
    "Mat_Generator_Glow": {"color": (0.85, 0.34, 0.08, 1.0), "metallic": 0.25, "roughness": 0.30},
    "Mat_Plate_White":    {"color": (0.80, 0.83, 0.84, 1.0), "metallic": 0.12, "roughness": 0.46},
    "Mat_Hazard_Yellow":  {"color": (0.78, 0.60, 0.06, 1.0), "metallic": 0.10, "roughness": 0.62},
    "Mat_Hazard_Black":   {"color": (0.04, 0.04, 0.05, 1.0), "metallic": 0.12, "roughness": 0.82},
    "Mat_Ammo_Label":     {"color": (0.72, 0.58, 0.12, 1.0), "metallic": 0.15, "roughness": 0.62},
    "Mat_Lamp_Red":       {"color": (0.88, 0.14, 0.10, 1.0), "metallic": 0.10, "roughness": 0.25},
}
bu.PALETTE.update(V3_PALETTE)


# =============================================================================
# A) 5 NUEVAS ARMAS (Delegadas al motor AAA gen_16)
# =============================================================================
def build_double_barrel(output_dir):
    return g16.build_double_barrel(output_dir)


def build_lmg(output_dir):
    return g16.build_lmg(output_dir)


def build_sniper_dmr(output_dir):
    return g16.build_sniper_dmr(output_dir)


def build_pdw(output_dir):
    return g16.build_pdw(output_dir)


def build_grenade_launcher(output_dir):
    return g16.build_grenade_launcher(output_dir)


# =============================================================================
# B) PIEZAS ARTICULADAS DE ZOMBI Y BESTIA (Delegadas al motor AAA 2K PBR gen_15)
# =============================================================================
_BUILT_FAMILIES = set()


def _ensure_std_zombie(output_dir):
    key = ("zombie", os.path.abspath(output_dir))
    if key not in _BUILT_FAMILIES:
        g15.build_standard_zombie_family(output_dir)
        _BUILT_FAMILIES.add(key)


def _ensure_beast(output_dir):
    key = ("beast", os.path.abspath(output_dir))
    if key not in _BUILT_FAMILIES:
        g15.build_zombie_dog_family(output_dir)
        _BUILT_FAMILIES.add(key)


def build_zombie_body(output_dir):
    _ensure_std_zombie(output_dir)
    return os.path.join(output_dir, "SM_Zombie_Body.fbx")


def build_zombie_head(output_dir):
    _ensure_std_zombie(output_dir)
    return os.path.join(output_dir, "SM_Zombie_Head.fbx")


def build_zombie_arm_l(output_dir):
    _ensure_std_zombie(output_dir)
    return os.path.join(output_dir, "SM_Zombie_ArmL.fbx")


def build_zombie_arm_r(output_dir):
    _ensure_std_zombie(output_dir)
    return os.path.join(output_dir, "SM_Zombie_ArmR.fbx")


def build_beast_body(output_dir):
    _ensure_beast(output_dir)
    return os.path.join(output_dir, "SM_Beast_Body.fbx")


def build_beast_head(output_dir):
    _ensure_beast(output_dir)
    return os.path.join(output_dir, "SM_Beast_Head.fbx")


# =============================================================================
# C) 5 PROPS TEMATICOS PARA DIFERENCIAR LAS 5 SALAS (Pivote suelo Z=0)
# =============================================================================
def build_prop_barricade(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_Barricade")
    b.add_box((0.0, 0.0, 0.16), (0.56, 2.20, 0.32), "Mat_Concrete_Stone")
    b.add_box((0.0, 0.0, 0.56), (0.40, 2.16, 0.56), "Mat_Concrete_Stone")
    b.add_box((0.0, 0.0, 0.98), (0.30, 2.16, 0.28), "Mat_Concrete_Stone")
    b.add_box((0.0, 0.0, 1.13), (0.32, 2.18, 0.05), "Mat_Steel_Dark")
    for sy in (-0.82, -0.28, 0.28, 0.82):
        b.add_box((0.0, sy, 0.90), (0.32, 0.24, 0.10), "Mat_Hazard_Yellow")
    return b.finish_and_export(output_dir)


def build_prop_shelf(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_Shelf")
    for px in (-0.36, 0.36):
        for py in (-1.34, 0.0, 1.34):
            b.add_box((px, py, 1.30), (0.08, 0.08, 2.60), "Mat_Steel_Dark")
    for pz in (0.12, 0.98, 1.84, 2.54):
        b.add_box((0.0, 0.0, pz), (0.80, 2.76, 0.07), "Mat_Steel_Worn")
    # Cajas almacenadas en estantes
    b.add_box((0.0, -0.75, 0.48), (0.62, 0.85, 0.64), "Mat_Wood_Dark")
    b.add_box((0.0,  0.55, 0.42), (0.56, 0.72, 0.52), "Mat_Olive_Drab")
    b.add_box((0.0, -0.35, 1.32), (0.58, 0.90, 0.58), "Mat_Olive_Drab")
    b.add_box((0.0,  0.80, 1.28), (0.54, 0.62, 0.50), "Mat_Wood_Dark")
    b.add_box((0.0,  0.10, 2.16), (0.52, 0.82, 0.54), "Mat_Wood_Dark")
    return b.finish_and_export(output_dir)


def build_prop_biotank(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_BioTank")
    b.add_cylinder((0.0, 0.0, 0.22), 0.78, 0.44, "Mat_Plate_White", segments=10)
    b.add_cylinder((0.0, 0.0, 0.46), 0.72, 0.08, "Mat_Steel_Dark", segments=10)
    # Capsula central luminosa verde-cian biologica
    b.add_cylinder((0.0, 0.0, 1.48), 0.54, 1.96, "Mat_BioTank_Glow", segments=12)
    b.add_cylinder((0.0, 0.0, 2.52), 0.76, 0.24, "Mat_Plate_White", segments=10)
    b.add_cylinder((0.0, 0.0, 2.76), 0.52, 0.26, "Mat_Steel_Dark", segments=10)
    for ang_y in (-0.64, 0.64):
        b.add_box((0.0, ang_y, 1.48), (0.10, 0.08, 2.08), "Mat_Steel_Worn")
    for ang_x in (-0.64, 0.64):
        b.add_box((ang_x, 0.0, 1.48), (0.08, 0.10, 2.08), "Mat_Steel_Worn")
    return b.finish_and_export(output_dir)


def build_prop_server_rack(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_ServerRack")
    b.add_box((0.0, 0.0, 1.10), (0.72, 1.15, 2.20), "Mat_Steel_Dark")
    b.add_box((0.02, 0.0, 1.10), (0.76, 1.02, 2.04), "Mat_Black_Matte")
    for bz in (0.35, 0.70, 1.05, 1.40, 1.75):
        b.add_box((0.38, 0.0, bz), (0.04, 0.92, 0.22), "Mat_Steel_Worn")
        b.add_box((0.40, -0.32, bz), (0.02, 0.14, 0.04), "Mat_Scope_Lens")
        b.add_box((0.40,  0.30, bz), (0.02, 0.06, 0.04), "Mat_Lamp_Red" if bz > 1.2 else "Mat_BioTank_Glow")
    return b.finish_and_export(output_dir)


def build_prop_generator(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_Generator")
    b.add_box((0.0, 0.0, 0.16), (2.40, 1.32, 0.32), "Mat_Steel_Dark")
    b.add_box((0.0, 0.0, 0.34), (2.30, 1.24, 0.06), "Mat_Hazard_Yellow")
    b.add_cylinder((0.0, 0.0, 1.02), 0.56, 1.90, "Mat_Steel_Worn", segments=12, rot_deg=(0.0, 90.0, 0.0))
    for rx in (-0.75, -0.38, 0.0, 0.38, 0.75):
        b.add_cylinder((rx, 0.0, 1.02), 0.62, 0.10, "Mat_Steel_Dark", segments=12, rot_deg=(0.0, 90.0, 0.0))
    # Nucleo de bobina naranja caliente en ambos lados
    for sy in (-0.54, 0.54):
        b.add_box((0.0, sy, 1.02), (1.35, 0.08, 0.28), "Mat_Generator_Glow")
    # Chimeneas de escape arriba
    for cx in (-0.50, 0.50):
        b.add_cylinder((cx, 0.0, 1.82), 0.18, 0.65, "Mat_Steel_Dark", segments=8)
    return b.finish_and_export(output_dir)
