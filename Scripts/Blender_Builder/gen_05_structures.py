# -*- coding: utf-8 -*-
"""
gen_05_structures.py
Genera los modelos 3D Low-Poly detallados de estructuras e interactuables v2 para Zompick:
- SM_DoorFrame.fbx      (Marco blindado para doble hoja, hueco 3.20m x 4.07m, origen piso centro)
- SM_DoorLeaf.fbx       (Una hoja blindada corrediza, pivote en borde de encuentro inferior Y=0)
- SM_SpawnBreach.fbx    (Brecha/portal de contencion roto para spawns de zombies/perros, back X=0, frente +X)
- SM_BreachGate.fbx     (Reja de hierro abatible dañada, pivote en bisagra inferior Y=0)
- SM_WeaponCrate_Body.fbx (Caja militar del Armero Aleatorio con signo ?, origen base centro)
- SM_WeaponCrate_Lid.fbx  (Tapa articulada de la caja, pivote en bisagra trasera X=0, Z=0)

Tambien incluye exportacion de archivos .blend con keyframes de animacion de referencia:
- RoomDoor_Open_Anim.blend
- WeaponCrate_Lid_Anim.blend
"""
import os
import json
import math
import bpy
import blender_utils as bu

STRUCT_MATERIALS = {
    "Mat_Steel_Worn":   {"color": (0.24, 0.26, 0.28, 1.0), "metallic": 0.75, "roughness": 0.48, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Steel_Dark":   {"color": (0.11, 0.12, 0.14, 1.0), "metallic": 0.80, "roughness": 0.42, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Black_Matte":  {"color": (0.03, 0.03, 0.04, 1.0), "metallic": 0.08, "roughness": 0.88, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Wood_Dark":    {"color": (0.18, 0.11, 0.06, 1.0), "metallic": 0.05, "roughness": 0.78, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Olive_Drab":   {"color": (0.14, 0.18, 0.11, 1.0), "metallic": 0.08, "roughness": 0.76, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Concrete_Stone": {"color": (0.24, 0.25, 0.26, 1.0), "metallic": 0.05, "roughness": 0.88, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Boss_Iron":    {"color": (0.10, 0.10, 0.12, 1.0), "metallic": 0.82, "roughness": 0.46, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Boss_RustRed": {"color": (0.28, 0.09, 0.07, 1.0), "metallic": 0.45, "roughness": 0.62, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Brass_Aged":   {"color": (0.42, 0.33, 0.16, 1.0), "metallic": 0.78, "roughness": 0.46, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    # Nuevos materiales estructurales e indicadores
    "Mat_Hazard_Yellow": {"color": (0.72, 0.54, 0.06, 1.0), "metallic": 0.10, "roughness": 0.52, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Hazard_Black":  {"color": (0.05, 0.05, 0.05, 1.0), "metallic": 0.12, "roughness": 0.72, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Door_Lamp":     {"color": (0.85, 0.14, 0.10, 1.0), "metallic": 0.10, "roughness": 0.25, "emissive": (0.85, 0.14, 0.10), "emissive_strength": 3.5},
    "Mat_Door_Bolt":     {"color": (0.38, 0.40, 0.42, 1.0), "metallic": 0.88, "roughness": 0.32, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Door_Stencil":  {"color": (0.56, 0.52, 0.42, 1.0), "metallic": 0.15, "roughness": 0.65, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Breach_Glow":   {"color": (0.65, 0.16, 0.06, 1.0), "metallic": 0.05, "roughness": 0.35, "emissive": (0.78, 0.20, 0.06), "emissive_strength": 2.4},
    "Mat_Breach_Lamp":   {"color": (0.85, 0.22, 0.08, 1.0), "metallic": 0.10, "roughness": 0.25, "emissive": (0.85, 0.22, 0.08), "emissive_strength": 3.2},
    "Mat_Crate_Emblem":  {"color": (0.82, 0.64, 0.10, 1.0), "metallic": 0.25, "roughness": 0.42, "emissive": (0.82, 0.64, 0.10), "emissive_strength": 1.2},
    "Mat_Crate_Glow":    {"color": (0.95, 0.72, 0.18, 1.0), "metallic": 0.05, "roughness": 0.30, "emissive": (0.95, 0.72, 0.18), "emissive_strength": 3.2},
    "Mat_Crate_Pad":     {"color": (0.08, 0.07, 0.07, 1.0), "metallic": 0.02, "roughness": 0.90, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
}


def register_materials():
    for mname, spec in STRUCT_MATERIALS.items():
        bu.PALETTE[mname] = {
            "color": spec["color"],
            "metallic": spec["metallic"],
            "roughness": spec["roughness"],
        }


register_materials()


def write_materials_manifest(filepath):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    serializable = {}
    for k, v in STRUCT_MATERIALS.items():
        serializable[k] = {
            "color": list(v["color"]),
            "metallic": v["metallic"],
            "roughness": v["roughness"],
            "emissive": list(v["emissive"]),
            "emissive_strength": v["emissive_strength"],
        }
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(serializable, f, indent=2)


def _add_door_frame_geom(b):
    """Puebla el LowPolyBuilder con la geometria del marco blindado (hueco paso Y +-1.60, Z 0.03..4.10)."""
    # Umbral blindado en el suelo (Z: 0.0 a 0.035)
    b.add_box((0.0, 0.0, 0.0175), (0.62, 3.62, 0.035), "Mat_Steel_Dark")
    for sy in (-1.2, -0.6, 0.0, 0.6, 1.2):
        b.add_box((0.0, sy, 0.036), (0.50, 0.06, 0.008), "Mat_Steel_Worn")

    # Jambas principales izquierda (-Y) y derecha (+Y): ocupan |Y| 1.60..1.82
    for side in (-1.0, 1.0):
        jy = side * 1.71
        b.add_box((0.0, jy, 2.15), (0.62, 0.22, 4.30), "Mat_Steel_Dark")
        # Reborde biselado interno y externo
        b.add_box((0.0, side * 1.605, 2.08), (0.48, 0.03, 4.10), "Mat_Steel_Worn")
        b.add_box((0.0, side * 1.80, 2.15), (0.66, 0.06, 4.32), "Mat_Steel_Worn")

        # Franjas de peligro amarillas y negras en la base de las jambas (ambas caras +X/-X)
        for face_x in (-0.315, 0.315):
            for zi, hz in enumerate((0.20, 0.44, 0.68, 0.92)):
                mat_h = "Mat_Hazard_Yellow" if (zi % 2 == 0) else "Mat_Hazard_Black"
                b.add_box((face_x, jy, hz), (0.02, 0.16, 0.22), mat_h)

            # Remaches a lo largo del poste en ambas caras
            for rz in (1.25, 1.85, 2.45, 3.05, 3.65):
                b.add_cylinder((face_x, side * 1.67, rz), 0.018, 0.025, "Mat_Door_Bolt", segments=6, rot_deg=(0.0, 90.0, 0.0))
                b.add_cylinder((face_x, side * 1.76, rz), 0.018, 0.025, "Mat_Door_Bolt", segments=6, rot_deg=(0.0, 90.0, 0.0))

        # Tope amortiguador lateral interno donde descansan las hojas abiertas
        b.add_box((0.0, side * 1.58, 1.15), (0.14, 0.04, 0.35), "Mat_Black_Matte")
        b.add_box((0.0, side * 1.58, 3.05), (0.14, 0.04, 0.35), "Mat_Black_Matte")

    # Dintel superior pesado (Z: 4.10 a 4.36) con caja de rieles corredizos
    b.add_box((0.0, 0.0, 4.23), (0.64, 3.68, 0.26), "Mat_Steel_Dark")
    b.add_box((0.0, 0.0, 4.10), (0.54, 3.30, 0.05), "Mat_Steel_Worn")
    # Riel superior donde corren los carros de las hojas
    b.add_box((0.0, 0.0, 4.075), (0.10, 3.24, 0.04), "Mat_Door_Bolt")
    for rx in (-0.32, 0.32):
        b.add_box((rx, 0.0, 4.32), (0.04, 3.64, 0.09), "Mat_Steel_Worn")
        # Franja horizontal de precaucion en dintel
        for yi in range(-6, 7):
            mat_h = "Mat_Hazard_Yellow" if (yi % 2 == 0) else "Mat_Hazard_Black"
            b.add_box((rx * 1.03, yi * 0.25, 4.17), (0.02, 0.23, 0.06), mat_h)

        # Carcasa de lampara indicadora central (ambas caras +X y -X)
        b.add_box((rx * 1.06, 0.0, 4.28), (0.10, 0.42, 0.14), "Mat_Boss_Iron")
        b.add_box((rx * 1.14, 0.0, 4.28), (0.04, 0.32, 0.08), "Mat_Door_Lamp")


def build_door_frame(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_DoorFrame")
    _add_door_frame_geom(b)
    return b.finish_and_export(output_dir)


def _add_door_leaf_geom(b):
    """
    Una hoja de la puerta doble corrediza.
    Pivote en borde de encuentro inferior (Y=0, Z=0).
    Se extiende en Y: -1.62 .. 0.0, Z: 0.03 .. 4.09, X: +-0.10.
    Detalles simetricos en ambas caras (+X y -X).
    """
    # Nucleo principal de acero oscuro
    b.add_box((0.0, -0.81, 2.06), (0.18, 1.62, 4.06), "Mat_Steel_Dark")

    # Placas de blindaje escalonadas en ambas caras (+X y -X)
    for sx in (-1.0, 1.0):
        px = sx * 0.10
        # Panel superior, medio e inferior
        b.add_box((px, -0.82, 3.25), (0.04, 1.38, 1.32), "Mat_Steel_Worn")
        b.add_box((px, -0.82, 1.98), (0.045, 1.40, 0.92), "Mat_Boss_Iron")
        b.add_box((px, -0.82, 0.72), (0.04, 1.38, 1.24), "Mat_Steel_Worn")

        # Vigas horizontales reforzadas y refuerzo diagonal
        for bz in (0.12, 1.40, 2.52, 3.98):
            b.add_box((sx * 0.11, -0.81, bz), (0.05, 1.56, 0.14), "Mat_Steel_Worn")
        b.add_box((sx * 0.115, -0.82, 0.76), (0.035, 1.45, 0.11), "Mat_Steel_Dark", rot_deg=(42.0, 0.0, 0.0))
        b.add_box((sx * 0.115, -0.82, 3.22), (0.035, 1.45, 0.11), "Mat_Steel_Dark", rot_deg=(-40.0, 0.0, 0.0))

        # Visor blindado pequeño con rejilla (a altura de ojos ~1.75m)
        b.add_box((sx * 0.12, -0.45, 2.02), (0.03, 0.42, 0.28), "Mat_Steel_Dark")
        b.add_box((sx * 0.125, -0.45, 2.02), (0.02, 0.34, 0.20), "Mat_Black_Matte")
        for gy in (-0.54, -0.45, -0.36):
            b.add_box((sx * 0.132, gy, 2.02), (0.015, 0.02, 0.22), "Mat_Door_Bolt")

        # Placa numerada / stencil
        b.add_box((sx * 0.125, -1.08, 2.02), (0.02, 0.34, 0.18), "Mat_Door_Stencil")

        # Franja de peligro vertical junto al borde central de encuentro (Y = -0.09)
        for zi in range(12):
            mat_h = "Mat_Hazard_Yellow" if (zi % 2 == 0) else "Mat_Hazard_Black"
            b.add_box((sx * 0.115, -0.075, 0.25 + zi * 0.32), (0.03, 0.10, 0.30), mat_h)

        # Remaches en los paneles
        for ry in (-1.42, -0.82, -0.22):
            for rz in (0.28, 1.22, 2.72, 3.78):
                b.add_cylinder((sx * 0.128, ry, rz), 0.016, 0.02, "Mat_Door_Bolt", segments=6, rot_deg=(0.0, 90.0, 0.0))

    # Borde de sellado vertical de goma y pernos de cierre en Y = 0.0
    b.add_box((0.0, -0.015, 2.06), (0.21, 0.04, 4.04), "Mat_Black_Matte")
    for bz in (0.95, 2.02, 3.10):
        b.add_cylinder((0.0, 0.01, bz), 0.038, 0.09, "Mat_Door_Bolt", segments=8, rot_deg=(90.0, 0.0, 0.0))

    # Carros deslizantes superiores (Z = 4.08)
    for cy in (-1.30, -0.32):
        b.add_box((0.0, cy, 4.06), (0.16, 0.22, 0.09), "Mat_Door_Bolt")


def build_door_leaf(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_DoorLeaf")
    _add_door_leaf_geom(b)
    return b.finish_and_export(output_dir)


def build_spawn_breach(output_dir):
    """
    SM_SpawnBreach: Portal/brecha de contencion rota en el muro.
    Back en X=0, frente hacia sala +X (hasta X=1.32), ancho total Y +-1.32, alto Z 0..3.05.
    Interior despejado Y +-0.96, Z 0.08..2.52, X 0.12..1.32 para que salgan enemigos caminando.
    """
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_SpawnBreach")

    # Placa trasera oscura y grieta energetica al fondo (X: 0.0 .. 0.12)
    b.add_box((0.05, 0.0, 1.48), (0.10, 2.50, 2.92), "Mat_Black_Matte")
    # Fondo de brecha con panel resplandeciente tenue y nervaduras rotas
    b.add_box((0.11, 0.0, 1.32), (0.04, 1.70, 2.20), "Mat_Breach_Glow")
    for gx, gy, gz, rot_x in ((0.14, -0.45, 1.32, 8.0), (0.14, 0.0, 1.35, -5.0), (0.14, 0.48, 1.28, 11.0)):
        b.add_box((gx, gy, gz), (0.05, 0.22, 2.30), "Mat_Black_Matte", rot_deg=(rot_x, 0.0, 0.0))
    # Rayas horizontales oscuras sobre la grieta trasera
    for hz in (0.55, 1.15, 1.80, 2.25):
        b.add_box((0.135, 0.0, hz), (0.04, 1.82, 0.14), "Mat_Boss_Iron", rot_deg=(3.0 if hz > 1.2 else -4.0, 0.0, 0.0))

    # Piso de rampa/umbral interior oscuro (Z: 0.0 .. 0.08, X: 0.08 .. 1.32)
    b.add_box((0.70, 0.0, 0.04), (1.24, 2.56, 0.08), "Mat_Steel_Dark")
    # Pequeno escalon frontal con rampa de salida suave
    b.add_box((1.33, 0.0, 0.025), (0.14, 2.20, 0.05), "Mat_Steel_Worn", rot_deg=(0.0, 14.0, 0.0))

    # Muros laterales internos del tunel (Y = +-1.14, dejan claro interior +-0.96)
    for side in (-1.0, 1.0):
        # Muro de hormigon lateral
        b.add_box((0.68, side * 1.14, 1.36), (1.26, 0.34, 2.66), "Mat_Concrete_Stone")
        # Forro interior negro oscuro para profundidad
        b.add_box((0.70, side * 0.965, 1.32), (1.20, 0.03, 2.48), "Mat_Black_Matte")
        # Pilastra frontal de acero y marco exterior en X = 1.26
        b.add_box((1.24, side * 1.15, 1.45), (0.18, 0.38, 2.90), "Mat_Steel_Dark")
        b.add_box((1.31, side * 1.12, 1.45), (0.08, 0.30, 2.84), "Mat_Steel_Worn")

        # Franjas de peligro amarillas/negras en la cara frontal +X
        for zi in range(6):
            mat_h = "Mat_Hazard_Yellow" if (zi % 2 == 0) else "Mat_Hazard_Black"
            b.add_box((1.355, side * 1.12, 0.22 + zi * 0.22), (0.02, 0.22, 0.20), mat_h)

        # Vigas dobladas y marcas de garras en los bordes de la cavidad
        b.add_box((1.28, side * 0.94, 1.85), (0.10, 0.06, 0.55), "Mat_Boss_RustRed", rot_deg=(side * 12.0, 6.0, 0.0))
        b.add_box((1.355, side * 1.02, 1.70), (0.015, 0.14, 0.025), "Mat_Steel_Worn", rot_deg=(side * 24.0, 0.0, 0.0))
        b.add_box((1.355, side * 1.02, 1.78), (0.015, 0.16, 0.025), "Mat_Steel_Worn", rot_deg=(side * 22.0, 0.0, 0.0))

    # Techo del tunel y dintel superior roto (Z: 2.54 .. 3.05)
    b.add_box((0.68, 0.0, 2.72), (1.30, 2.66, 0.36), "Mat_Concrete_Stone")
    b.add_box((0.70, 0.0, 2.53), (1.20, 1.98, 0.04), "Mat_Black_Matte")
    # Viga de acero frontal del dintel con trozos de concreto rotos encima
    b.add_box((1.26, 0.0, 2.74), (0.20, 2.68, 0.42), "Mat_Steel_Dark")
    b.add_box((1.34, -0.58, 2.94), (0.22, 0.72, 0.24), "Mat_Concrete_Stone", rot_deg=(5.0, -4.0, 4.0))
    b.add_box((1.32,  0.52, 2.92), (0.24, 0.80, 0.22), "Mat_Concrete_Stone", rot_deg=(-6.0, 3.0, -5.0))
    b.add_box((1.36, -0.15, 2.60), (0.12, 0.65, 0.14), "Mat_Boss_Iron", rot_deg=(8.0, 0.0, 0.0))

    # Luz de alerta en la parte superior central (X=1.38, Z=2.84)
    b.add_box((1.37, 0.0, 2.82), (0.12, 0.36, 0.16), "Mat_Boss_Iron")
    b.add_cylinder((1.43, 0.0, 2.82), 0.065, 0.08, "Mat_Breach_Lamp", segments=8, rot_deg=(0.0, 90.0, 0.0))

    # Tuberia lateral decorativa de ventilacion en un costado del tunel
    b.add_cylinder((0.65, -1.34, 2.15), 0.08, 1.10, "Mat_Boss_RustRed", segments=8, rot_deg=(0.0, 90.0, 0.0))
    b.add_box((0.40, -1.32, 2.15), (0.06, 0.12, 0.22), "Mat_Steel_Dark")
    b.add_box((0.95, -1.32, 2.15), (0.06, 0.12, 0.22), "Mat_Steel_Dark")

    return b.finish_and_export(output_dir)


def build_breach_gate(output_dir):
    """
    SM_BreachGate: Reja metalica dañada que cubre el frente de la brecha.
    Pivote en la bisagra izquierda en el suelo (Y=0, Z=0).
    Se extiende en Y: 0.0 .. 1.90, Z: 0.0 .. 2.44, grosor X +-0.045.
    """
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_BreachGate")

    # Poste vertical de bisagra (Y=0.04) y poste de cierre (Y=1.86)
    b.add_box((0.0, 0.04, 1.22), (0.08, 0.08, 2.44), "Mat_Boss_Iron")
    b.add_box((0.0, 1.86, 1.22), (0.08, 0.08, 2.44), "Mat_Boss_Iron")
    # Bisagras reforzadas en Y=0
    for hz in (0.35, 1.22, 2.08):
        b.add_cylinder((-0.02, 0.0, hz), 0.045, 0.14, "Mat_Steel_Worn", segments=8)

    # Travesaños horizontales (inferior, medio, superior)
    b.add_box((0.0, 0.95, 0.08), (0.07, 1.84, 0.09), "Mat_Steel_Dark")
    b.add_box((0.0, 0.95, 1.22), (0.08, 1.84, 0.10), "Mat_Boss_RustRed")
    b.add_box((0.0, 0.95, 2.38), (0.07, 1.84, 0.09), "Mat_Steel_Dark")

    # Barrotes verticales (algunos doblados/rotos para mostrar brecha forzada)
    bars_spec = [
        (0.28, 1.22, 2.30, (0.0, 0.0, 0.0)),
        (0.54, 1.22, 2.30, (3.0, -5.0, 0.0)),
        (0.80, 0.48, 0.82, (6.0, 12.0, 0.0)),   # Barrote partido abajo
        (0.80, 2.02, 0.72, (-8.0, -14.0, 0.0)), # Barrote partido arriba (hueco en medio)
        (1.06, 1.22, 2.30, (-4.0, 7.0, 0.0)),
        (1.32, 0.56, 0.96, (5.0, 16.0, 0.0)),   # Otro barrote doblado
        (1.58, 1.22, 2.30, (0.0, 0.0, 0.0)),
    ]
    for by, bz, bh, brot in bars_spec:
        b.add_cylinder((0.0, by, bz), 0.024, bh, "Mat_Boss_Iron", segments=6, rot_deg=brot)

    # Placa de cerradura rota y cadena colgante en el borde de cierre (Y=1.82)
    b.add_box((0.03, 1.78, 1.22), (0.06, 0.18, 0.24), "Mat_Steel_Worn")
    b.add_box((0.06, 1.76, 1.12), (0.04, 0.08, 0.12), "Mat_Brass_Aged", rot_deg=(18.0, 0.0, 0.0))

    return b.finish_and_export(output_dir)


def _add_weapon_crate_body_geom(b):
    """Caja militar del Armero Aleatorio, origen centro base (0,0,0), frente +X, altura borde 0.80m."""
    # 4 Patas de acero reforzado (Z: 0.0 .. 0.10)
    for px in (-0.38, 0.38):
        for py in (-0.66, 0.66):
            b.add_box((px, py, 0.05), (0.14, 0.16, 0.10), "Mat_Steel_Dark")

    # Fondo macizo de la caja (Z: 0.10 .. 0.24)
    b.add_box((0.0, 0.0, 0.17), (0.88, 1.48, 0.14), "Mat_Wood_Dark")
    # Forro interior acolchado + placa luminosa dorada en el fondo (Z = 0.25)
    b.add_box((0.0, 0.0, 0.255), (0.70, 1.28, 0.03), "Mat_Crate_Pad")
    b.add_box((0.0, 0.0, 0.272), (0.44, 1.06, 0.015), "Mat_Crate_Glow")

    # 4 Paredes de la cavidad (Z: 0.24 .. 0.80) dejando el centro abierto arriba
    # Pared frontal (+X=0.40) y trasera (-X=-0.40)
    b.add_box(( 0.40, 0.0, 0.52), (0.08, 1.48, 0.56), "Mat_Wood_Dark")
    b.add_box((-0.40, 0.0, 0.52), (0.08, 1.48, 0.56), "Mat_Wood_Dark")
    # Paredes laterales (-Y=-0.70, +Y=0.70)
    b.add_box((0.0, -0.70, 0.52), (0.88, 0.08, 0.56), "Mat_Wood_Dark")
    b.add_box((0.0,  0.70, 0.52), (0.88, 0.08, 0.56), "Mat_Wood_Dark")

    # Borde superior plano de acero para asentar la tapa en Z = 0.80
    b.add_box(( 0.405, 0.0, 0.785), (0.09, 1.50, 0.03), "Mat_Steel_Worn")
    b.add_box((-0.405, 0.0, 0.785), (0.09, 1.50, 0.03), "Mat_Steel_Worn")
    b.add_box((0.0, -0.705, 0.785), (0.90, 0.09, 0.03), "Mat_Steel_Worn")
    b.add_box((0.0,  0.705, 0.785), (0.90, 0.09, 0.03), "Mat_Steel_Worn")

    # Esquineros y flejes metalicos con remaches
    for ex in (-0.42, 0.42):
        for ey in (-0.72, 0.72):
            b.add_box((ex, ey, 0.45), (0.10, 0.10, 0.70), "Mat_Steel_Dark")
    for fy in (-0.45, 0.0, 0.45):
        b.add_box(( 0.450, fy, 0.50), (0.024, 0.06, 0.52), "Mat_Steel_Worn")
        b.add_box((-0.450, fy, 0.50), (0.024, 0.06, 0.52), "Mat_Steel_Worn")

    # Asas laterales de carga (Y = +-0.76)
    for side in (-1.0, 1.0):
        b.add_box((0.0, side * 0.75, 0.54), (0.28, 0.04, 0.10), "Mat_Steel_Dark")
        b.add_cylinder((0.0, side * 0.785, 0.50), 0.02, 0.24, "Mat_Brass_Aged", segments=8, rot_deg=(0.0, 90.0, 0.0))

    # Pestillo frontal de laton (+X=0.45) y placa trasera de bisagras (-X=-0.45)
    b.add_box((0.462, -0.35, 0.72), (0.04, 0.10, 0.12), "Mat_Brass_Aged")
    b.add_box((0.462,  0.35, 0.72), (0.04, 0.10, 0.12), "Mat_Brass_Aged")
    for hy in (-0.48, 0.0, 0.48):
        b.add_cylinder((-0.45, hy, 0.79), 0.025, 0.12, "Mat_Steel_Worn", segments=8, rot_deg=(90.0, 0.0, 0.0))

    # Signo de interrogacion "?" en relieve grande en la cara frontal (+X = 0.468)
    # Arco superior del ?
    b.add_box((0.468,  0.00, 0.66), (0.03, 0.18, 0.055), "Mat_Crate_Emblem")  # Tope
    b.add_box((0.468, -0.08, 0.61), (0.03, 0.055, 0.10), "Mat_Crate_Emblem")  # Curva izq
    b.add_box((0.468,  0.08, 0.58), (0.03, 0.055, 0.15), "Mat_Crate_Emblem")  # Curva der
    b.add_box((0.468,  0.03, 0.51), (0.03, 0.12, 0.055), "Mat_Crate_Emblem")  # Diag centro
    b.add_box((0.468,  0.00, 0.45), (0.03, 0.055, 0.10), "Mat_Crate_Emblem")  # Tallo
    b.add_box((0.468,  0.00, 0.34), (0.03, 0.065, 0.065), "Mat_Crate_Emblem") # Punto inferior

    # Bandas de stencil verde oliva detras de los flejes laterales
    for sy in (-0.54, 0.54):
        b.add_box((0.443, sy, 0.50), (0.016, 0.14, 0.36), "Mat_Olive_Drab")


def build_weapon_crate_body(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_WeaponCrate_Body")
    _add_weapon_crate_body_geom(b)
    return b.finish_and_export(output_dir)


def _add_weapon_crate_lid_geom(b):
    """
    Tapa articulada de la caja de armas.
    Pivote exacto en la bisagra trasera: X=0, Y=0, Z=0.
    Se extiende X: 0.0 .. 0.90, Y: -0.75 .. +0.75, Z: 0.0 .. 0.13.
    """
    # Base de la tapa (madera oscura) y tapa superior elevada
    b.add_box((0.45, 0.0, 0.05), (0.90, 1.50, 0.09), "Mat_Wood_Dark")
    b.add_box((0.45, 0.0, 0.105), (0.80, 1.38, 0.04), "Mat_Olive_Drab")

    # Marco perimetral y nervaduras de acero desgastado
    b.add_box((0.025, 0.0, 0.055), (0.05, 1.52, 0.11), "Mat_Steel_Dark")
    b.add_box((0.875, 0.0, 0.055), (0.05, 1.52, 0.11), "Mat_Steel_Dark")
    b.add_box((0.45, -0.725, 0.055), (0.90, 0.05, 0.11), "Mat_Steel_Dark")
    b.add_box((0.45,  0.725, 0.055), (0.90, 0.05, 0.11), "Mat_Steel_Dark")
    for ry in (-0.45, 0.0, 0.45):
        b.add_box((0.45, ry, 0.115), (0.86, 0.07, 0.04), "Mat_Steel_Worn")

    # Placa emblema superior con "?" sutil y lenguetas frontales de cierre (X=0.90)
    b.add_box((0.45, 0.0, 0.135), (0.28, 0.36, 0.02), "Mat_Steel_Dark")
    b.add_box((0.45, 0.0, 0.145), (0.18, 0.20, 0.015), "Mat_Crate_Emblem")
    for ly in (-0.35, 0.35):
        b.add_box((0.91, ly, 0.02), (0.04, 0.10, 0.09), "Mat_Brass_Aged")

    # Cilindros de bisagra alineados en X=0, Z=0
    for hy in (-0.48, 0.0, 0.48):
        b.add_cylinder((0.0, hy, 0.0), 0.028, 0.14, "Mat_Steel_Worn", segments=8, rot_deg=(90.0, 0.0, 0.0))


def build_weapon_crate_lid(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_WeaponCrate_Lid")
    _add_weapon_crate_lid_geom(b)
    return b.finish_and_export(output_dir)


def _create_blender_obj_from_builder(b, name):
    import bmesh
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
    mesh_data = bpy.data.meshes.new(name)
    b.bm.to_mesh(mesh_data)
    b.bm.free()
    for mname in b.mat_names:
        mesh_data.materials.append(bu.get_or_create_material(mname))
    obj = bpy.data.objects.new(name, mesh_data)
    bpy.context.collection.objects.link(obj)
    return obj


def build_reference_animation_blends(blend_dir):
    """
    Genera archivos .blend de referencia con las animaciones solicitadas en Blender:
    1) RoomDoor_Open_Anim.blend (frame 1..12 cerrada, 13..48 hojas deslizandose afuera)
    2) WeaponCrate_Lid_Anim.blend (frame 1..6 cerrada, 7..30 tapa abriendose 105 grados)
    """
    os.makedirs(blend_dir, exist_ok=True)

    # 1. RoomDoor_Open_Anim.blend
    bu.clear_scene()
    b_frame = bu.LowPolyBuilder("DoorFrame")
    _add_door_frame_geom(b_frame)
    obj_frame = _create_blender_obj_from_builder(b_frame, "DoorFrame")

    b_leaf_l = bu.LowPolyBuilder("DoorLeaf_Left")
    _add_door_leaf_geom(b_leaf_l)
    obj_l = _create_blender_obj_from_builder(b_leaf_l, "DoorLeaf_Left")
    obj_l.location = (0.0, 0.0, 0.0)
    obj_l.rotation_euler = (0.0, 0.0, 0.0)

    b_leaf_r = bu.LowPolyBuilder("DoorLeaf_Right")
    _add_door_leaf_geom(b_leaf_r)
    obj_r = _create_blender_obj_from_builder(b_leaf_r, "DoorLeaf_Right")
    obj_r.location = (0.0, 0.0, 0.0)
    obj_r.rotation_euler = (0.0, 0.0, math.pi)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 60

    for f, offset_y in ((1, 0.0), (12, 0.0), (48, 1.56), (60, 1.56)):
        obj_l.location = (0.0, -offset_y, 0.0)
        obj_l.keyframe_insert(data_path="location", frame=f)
        obj_r.location = (0.0, offset_y, 0.0)
        obj_r.keyframe_insert(data_path="location", frame=f)

    door_blend = os.path.join(blend_dir, "RoomDoor_Open_Anim.blend")
    bpy.ops.wm.save_as_mainfile(filepath=door_blend)
    print(f"[BLEND Anim] {door_blend}")

    # 2. WeaponCrate_Lid_Anim.blend
    bu.clear_scene()
    b_body = bu.LowPolyBuilder("WeaponCrate_Body")
    _add_weapon_crate_body_geom(b_body)
    _create_blender_obj_from_builder(b_body, "WeaponCrate_Body")

    b_lid = bu.LowPolyBuilder("WeaponCrate_Lid")
    _add_weapon_crate_lid_geom(b_lid)
    obj_lid = _create_blender_obj_from_builder(b_lid, "WeaponCrate_Lid")
    obj_lid.location = (-0.45, 0.0, 0.80)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 40

    # Rotacion negativa en Y abre la tapa hacia arriba/atras (0 -> -105 grados)
    for f, deg_y in ((1, 0.0), (6, 0.0), (30, -105.0), (40, -105.0)):
        obj_lid.rotation_euler = (0.0, math.radians(deg_y), 0.0)
        obj_lid.keyframe_insert(data_path="rotation_euler", frame=f)

    crate_blend = os.path.join(blend_dir, "WeaponCrate_Lid_Anim.blend")
    bpy.ops.wm.save_as_mainfile(filepath=crate_blend)
    print(f"[BLEND Anim] {crate_blend}")
