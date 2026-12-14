# -*- coding: utf-8 -*-
"""
gen_11_v6_variants_and_boss.py
Modelos 3D Low-Poly PBR para:
  - Variantes de Zombis articulados:
      * Gordo (SM_ZombieFat_Body, SM_ZombieFat_Head, SM_ZombieFat_ArmL, SM_ZombieFat_ArmR)
      * Enano (SM_ZombieDwarf_Body, SM_ZombieDwarf_Head, SM_ZombieDwarf_ArmL, SM_ZombieDwarf_ArmR)
  - Jefe Final OMEGA-09 articulado en 4 piezas + Aura de Fase 3:
      * SM_Boss_Body, SM_Boss_Head, SM_Boss_ArmL, SM_Boss_ArmR, SM_Boss_FrenzyAura
  - Modulos arquitectonicos para romper la geometria cuadrada de las 5 salas:
      * SM_Arch_CornerChamfer, SM_Arch_CeilingBeam, SM_Arch_WallRib, SM_Arch_CoverLow
"""
import os
import math
import blender_utils as bu
import gen_14_aaa_boss_and_projectiles as g14
import gen_15_aaa_zombies_and_dogs as g15

V6_PALETTE = {
    "Mat_Boss_Core":  {"color": (1.00, 0.16, 0.08, 1.0), "metallic": 0.08, "roughness": 0.22},
    "Mat_Boss_Visor": {"color": (1.00, 0.28, 0.10, 1.0), "metallic": 0.12, "roughness": 0.18},
    "Mat_Zombie_Eye": {"color": (0.85, 0.96, 0.26, 1.0), "metallic": 0.04, "roughness": 0.22},
}
bu.PALETTE.update(V6_PALETTE)


_BUILT_V6 = set()


def _ensure_fat(output_dir):
    key = ("fat", os.path.abspath(output_dir))
    if key not in _BUILT_V6:
        g15.build_fat_zombie_family(output_dir)
        _BUILT_V6.add(key)


def _ensure_dwarf(output_dir):
    key = ("dwarf", os.path.abspath(output_dir))
    if key not in _BUILT_V6:
        g15.build_dwarf_zombie_family(output_dir)
        _BUILT_V6.add(key)


def _ensure_boss(output_dir):
    key = ("boss", os.path.abspath(output_dir))
    if key not in _BUILT_V6:
        g14.build_boss_orb_projectile(output_dir)
        g14.build_boss_mortar_bomb(output_dir)
        g14.build_all_omega09_boss_assets(output_dir)
        _BUILT_V6.add(key)


def build_zombie_fat_body(output_dir):
    _ensure_fat(output_dir)
    return os.path.join(output_dir, "SM_ZombieFat_Body.fbx")


def build_zombie_fat_head(output_dir):
    _ensure_fat(output_dir)
    return os.path.join(output_dir, "SM_ZombieFat_Head.fbx")


def build_zombie_fat_arm_l(output_dir):
    _ensure_fat(output_dir)
    return os.path.join(output_dir, "SM_ZombieFat_ArmL.fbx")


def build_zombie_fat_arm_r(output_dir):
    _ensure_fat(output_dir)
    return os.path.join(output_dir, "SM_ZombieFat_ArmR.fbx")


def build_zombie_dwarf_body(output_dir):
    _ensure_dwarf(output_dir)
    return os.path.join(output_dir, "SM_ZombieDwarf_Body.fbx")


def build_zombie_dwarf_head(output_dir):
    _ensure_dwarf(output_dir)
    return os.path.join(output_dir, "SM_ZombieDwarf_Head.fbx")


def build_zombie_dwarf_arm_l(output_dir):
    _ensure_dwarf(output_dir)
    return os.path.join(output_dir, "SM_ZombieDwarf_ArmL.fbx")


def build_zombie_dwarf_arm_r(output_dir):
    _ensure_dwarf(output_dir)
    return os.path.join(output_dir, "SM_ZombieDwarf_ArmR.fbx")


def build_boss_body(output_dir):
    _ensure_boss(output_dir)
    return os.path.join(output_dir, "SM_Boss_Body.fbx")


def build_boss_head(output_dir):
    _ensure_boss(output_dir)
    return os.path.join(output_dir, "SM_Boss_Head.fbx")


def build_boss_arm_l(output_dir):
    _ensure_boss(output_dir)
    return os.path.join(output_dir, "SM_Boss_ArmL.fbx")


def build_boss_arm_r(output_dir):
    _ensure_boss(output_dir)
    return os.path.join(output_dir, "SM_Boss_ArmR.fbx")


def build_boss_frenzy_aura(output_dir):
    _ensure_boss(output_dir)
    return os.path.join(output_dir, "SM_Boss_FrenzyAura.fbx")


# =============================================================================
# D) MODULOS ARQUITECTONICOS (Romper cajas cuadradas en las 5 salas)
# =============================================================================
def build_arch_corner_chamfer(output_dir):
    """Esquina recortada estructural (pivote base centro Z=0, ancho cara Y=+-0.95m, alto 5.20m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Arch_CornerChamfer")
    # Cuerpo diagonal principal + refuerzos de acero superior/medio/base
    b.add_box((0.0, 0.0, 2.60), (0.62, 1.84, 5.20), "Mat_Concrete_Stone")
    for rz in (0.28, 2.55, 4.92):
        b.add_box((0.04, 0.0, rz), (0.68, 1.92, 0.24), "Mat_Steel_Dark")
    for sy in (-0.82, 0.82):
        b.add_box((0.08, sy, 2.60), (0.66, 0.16, 5.16), "Mat_Steel_Worn")
    # Franja hazard sutil en zocalo inferior
    for yi in (-3, -1, 1, 3):
        b.add_box((0.325, yi * 0.19, 0.62), (0.03, 0.17, 0.18), "Mat_Hazard_Yellow")
    return b.finish_and_export(output_dir)


def build_arch_ceiling_beam(output_dir):
    """Viga industrial transversal de techo (span Y +-7.0m = 14m escalable, top en Z=0, NoCollision)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Arch_CeilingBeam")
    # Alma central + alas inferior y superior tipo viga I
    b.add_box((0.0, 0.0, -0.18), (0.14, 14.0, 0.36), "Mat_Steel_Dark")
    b.add_box((0.0, 0.0, -0.37), (0.42, 14.0, 0.07), "Mat_Steel_Worn")
    b.add_box((0.0, 0.0, -0.03), (0.44, 14.0, 0.06), "Mat_Boss_Iron")
    # Cartelas / nervaduras de refuerzo a lo largo de la viga
    for ky in (-5.6, -2.8, 0.0, 2.8, 5.6):
        b.add_box((0.0, ky, -0.20), (0.38, 0.12, 0.34), "Mat_Steel_Worn")
    # Cartelas diagonales en los extremos
    for side in (-1.0, 1.0):
        b.add_box((0.0, side * 6.45, -0.58), (0.30, 1.05, 0.18), "Mat_Steel_Dark", rot_deg=(side * 32.0, 0.0, 0.0))
    return b.finish_and_export(output_dir)


def build_arch_wall_rib(output_dir):
    """Contrafuerte / marco con relieve mural (sale hacia +X 0..0.34m, ancho Y +-0.58m, alto 5.20m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Arch_WallRib")
    b.add_box((0.12, 0.0, 2.60), (0.24, 1.12, 5.20), "Mat_Steel_Dark")
    for sy in (-0.48, 0.48):
        b.add_box((0.20, sy, 2.60), (0.22, 0.16, 5.16), "Mat_Steel_Worn")
    for rz in (0.32, 1.65, 3.25, 4.88):
        b.add_box((0.22, 0.0, rz), (0.20, 1.08, 0.16), "Mat_Boss_Iron")
    # Panel interior biselado con rebaje
    b.add_box((0.25, 0.0, 2.45), (0.06, 0.72, 1.35), "Mat_Black_Matte")
    return b.finish_and_export(output_dir)


def build_arch_cover_low(output_dir):
    """Cobertura tactica baja biselada (ancho Y 1.90m, fondo X 0.64m, alto Z 1.08m)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Arch_CoverLow")
    b.add_box((0.0, 0.0, 0.14), (0.64, 1.92, 0.28), "Mat_Steel_Dark")
    b.add_box((0.0, 0.0, 0.56), (0.48, 1.82, 0.58), "Mat_Concrete_Stone")
    b.add_box((0.0, 0.0, 0.94), (0.38, 1.76, 0.24), "Mat_Steel_Worn")
    for sy in (-0.72, 0.0, 0.72):
        b.add_box((0.0, sy, 0.58), (0.56, 0.14, 0.78), "Mat_Boss_Iron")
    b.add_box((0.0, 0.0, 1.07), (0.22, 1.60, 0.04), "Mat_Hazard_Yellow")
    return b.finish_and_export(output_dir)
