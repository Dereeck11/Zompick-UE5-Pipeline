# -*- coding: utf-8 -*-
"""
gen_23_upgrade_machine_mesh.py
Construye en Blender 4.2 LTS la Maquina Mejoradora de Armas 3D (SM_Prop_UpgradeMachine.fbx)
usando LowPolyBuilder (biseles suaves HD + UVs limpios + escala 1:1 Unreal Engine 5.7).
Materiales:
- Mat_Steel_Dark      (Chasis blindado oscuro)
- Mat_BioTank_Glow    (Bobinas laterales y cuna de plasma cian)
- Mat_Sign_EmblemGold (Rieles y acentos dorados de Forja Elite 3000 PTS)
"""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STAGING_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_utils as bu


def build_upgrade_machine():
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_UpgradeMachine")

    # Frente de la maquina en +X (identico a BP_WeaponLocker), ancho Y [-0.88..+0.88], alto Z [0..2.24] m
    # 1. Plataforma base blindada escalonada + borde frontal dorado
    b.add_box((0.0, 0.0, 0.09), (0.92, 1.78, 0.18), "Mat_Steel_Dark")
    b.add_box((0.44, 0.0, 0.095), (0.06, 1.68, 0.08), "Mat_Sign_EmblemGold")

    # 2. Yunque / Cuerpo central de forja (Z = 0.18..0.94)
    b.add_box((-0.04, 0.0, 0.56), (0.74, 1.54, 0.76), "Mat_Steel_Dark")
    b.add_box((0.34, 0.0, 0.56), (0.05, 1.34, 0.52), "Mat_Sign_EmblemGold")
    b.add_box((0.36, 0.0, 0.56), (0.04, 1.18, 0.36), "Mat_BioTank_Glow")

    # 3. Cuna magnetica luminosa donde flota el arma mejorada (Z = 0.96..1.10)
    b.add_box((0.02, 0.0, 0.97), (0.48, 1.16, 0.06), "Mat_BioTank_Glow")
    b.add_box((0.02, -0.44, 1.06), (0.24, 0.10, 0.16), "Mat_Sign_EmblemGold")
    b.add_box((0.02,  0.44, 1.06), (0.24, 0.10, 0.16), "Mat_Sign_EmblemGold")

    # 4. Dos torres laterales con bobinas de plasma cian y anillos dorados (Y = -0.70 y +0.70)
    for sy in (-0.70, 0.70):
        b.add_box((-0.12, sy, 1.52), (0.46, 0.28, 1.16), "Mat_Steel_Dark")
        b.add_cylinder((0.08, sy, 1.48), 0.13, 0.80, "Mat_BioTank_Glow", segments=10)
        for rz in (1.18, 1.38, 1.58, 1.78):
            b.add_cylinder((0.08, sy, rz), 0.16, 0.055, "Mat_Sign_EmblemGold", segments=10)

    # 5. Respaldo blindado compacto (sin sobresalir hacia atras) + Arco superior iluminado
    b.add_box((-0.28, 0.0, 1.52), (0.14, 1.16, 1.14), "Mat_Steel_Dark")
    b.add_box((-0.20, 0.0, 1.52), (0.04, 0.90, 0.80), "Mat_BioTank_Glow")
    b.add_box((-0.06, 0.0, 2.15), (0.62, 1.74, 0.18), "Mat_Steel_Dark")
    b.add_box((0.255, 0.0, 2.15), (0.04, 1.56, 0.10), "Mat_Sign_EmblemGold")
    b.add_box((0.27, 0.0, 2.15), (0.03, 1.38, 0.055), "Mat_BioTank_Glow")

    b.finish_and_export(STAGING_DIR, uniform_scale=100.0)


if __name__ == "__main__":
    build_upgrade_machine()
