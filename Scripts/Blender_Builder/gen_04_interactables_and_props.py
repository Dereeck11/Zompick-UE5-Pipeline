# -*- coding: utf-8 -*-
"""
gen_04_interactables_and_props.py
Genera los 4 Modelos 3D Low-Poly de Interactuables y Entorno:
- SM_WeaponLocker.fbx (Armero metalico en gris industrial apagado con soporte interior)
- SM_RoomKey.fbx (Llave maestra en laton envejecido mate)
- SM_SpawnWindow.fbx (Ventana con marco de piedra y barrotes de hierro oscuro)
- SM_RoomDoor.fbx (Puerta reforzada industrial en acero oscuro)
"""
import blender_utils as bu


def build_weapon_locker(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_WeaponLocker")

    # Base industrial pesada (Z: 0.0 a 0.12m, Ancho Y=1.40m, Fondo X=0.70m, Frente hacia +X)
    b.add_box((0.0, 0.0, 0.06), (0.72, 1.44, 0.12), "Mat_Steel_Dark")
    # Pared trasera, techo y laterales del gabinete (Z: 0.12 a 2.15m)
    b.add_box((-0.31, 0.0, 1.14), (0.08, 1.40, 2.04), "Mat_Steel_Worn")
    b.add_box((0.0, -0.66, 1.14), (0.68, 0.08, 2.04), "Mat_Steel_Worn")
    b.add_box((0.0,  0.66, 1.14), (0.68, 0.08, 2.04), "Mat_Steel_Worn")
    b.add_box((0.0,  0.0,  2.18), (0.74, 1.46, 0.10), "Mat_Steel_Dark")

    # Estantes interiores y bastidor de armas en madera oscura y verde oliva apagado
    b.add_box((-0.05, 0.0, 0.85), (0.52, 1.24, 0.06), "Mat_Wood_Dark")
    b.add_box((-0.05, 0.0, 1.65), (0.52, 1.24, 0.06), "Mat_Wood_Dark")
    b.add_box((-0.24, 0.0, 1.25), (0.05, 1.16, 0.70), "Mat_Olive_Drab")

    # Siluetas de armas almacenadas en el estante interior
    for wy in (-0.36, 0.0, 0.36):
        b.add_box((-0.10, wy, 1.25), (0.12, 0.05, 0.62), "Mat_Black_Matte", rot_deg=(0.0, 6.0, 0.0))

    # Dos puertas metalicas frontales entreabiertas con rejillas y manijas
    b.add_box((0.38, -0.58, 1.14), (0.06, 0.56, 1.96), "Mat_Steel_Dark", rot_deg=(0.0, 0.0, -32.0))
    b.add_box((0.38,  0.58, 1.14), (0.06, 0.56, 1.96), "Mat_Steel_Dark", rot_deg=(0.0, 0.0,  32.0))

    return b.finish_and_export(output_dir)


def build_room_key(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_RoomKey")

    # Anillo superior octogonal en laton envejecido mate (Centrado en Z=0.35m)
    b.add_cylinder((0.0, 0.0, 0.52), 0.14, 0.045, "Mat_Brass_Aged", segments=8, rot_deg=(0.0, 90.0, 0.0))
    b.add_cylinder((0.0, 0.0, 0.52), 0.07, 0.055, "Mat_Steel_Dark", segments=8, rot_deg=(0.0, 90.0, 0.0))
    # Collar decorativo
    b.add_cylinder((0.0, 0.0, 0.37), 0.045, 0.04, "Mat_Brass_Aged", segments=8)
    # Vastago principal vertical
    b.add_cylinder((0.0, 0.0, 0.21), 0.026, 0.32, "Mat_Brass_Aged", segments=8)
    # Dientes de la llave (Paleton)
    b.add_box((0.0, 0.065, 0.14), (0.028, 0.11, 0.045), "Mat_Brass_Aged")
    b.add_box((0.0, 0.050, 0.08), (0.028, 0.08, 0.035), "Mat_Brass_Aged")
    b.add_box((0.0, 0.070, 0.03), (0.028, 0.12, 0.045), "Mat_Brass_Aged")

    return b.finish_and_export(output_dir)


def build_spawn_window(output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_SpawnWindow")

    # Marco perimetral de piedra/hormigon pesado (Ancho Y=1.80m, Alto Z=1.60m, Centrado en 0,0,0)
    b.add_box((0.0,  0.0, -0.76), (0.34, 1.92, 0.14), "Mat_Concrete_Stone")  # Alfeizar inferior
    b.add_box((0.0,  0.0,  0.76), (0.32, 1.90, 0.14), "Mat_Concrete_Stone")  # Dintel superior
    b.add_box((0.0, -0.86, 0.0),  (0.28, 0.16, 1.48), "Mat_Concrete_Stone")  # Jamba izquierda
    b.add_box((0.0,  0.86, 0.0),  (0.28, 0.16, 1.48), "Mat_Concrete_Stone")  # Jamba derecha

    # 4 Barrotes verticales y 1 travesano horizontal en hierro oscuro oxidado
    for by in (-0.52, -0.18, 0.18, 0.52):
        b.add_cylinder((0.0, by, 0.0), 0.026, 1.44, "Mat_Boss_Iron", segments=6)
    b.add_cylinder((0.0, 0.0, 0.15), 0.024, 1.66, "Mat_Boss_Iron", segments=6, rot_deg=(90.0, 0.0, 0.0))

    # Tablones de madera oscura cruzados (barricada semi-rota)
    b.add_box((0.08, 0.0, -0.28), (0.04, 1.72, 0.16), "Mat_Wood_Dark", rot_deg=(7.0, 0.0, 0.0))
    b.add_box((0.09, 0.0,  0.34), (0.04, 1.68, 0.15), "Mat_Wood_Dark", rot_deg=(-9.0, 0.0, 0.0))

    return b.finish_and_export(output_dir)


def build_room_door(output_dir):
    """
    Construye SM_RoomDoor.fbx: Puerta blindada industrial de contencion (Ancho Y=3.60m, Alto Z=4.40m).
    Centrada en (0,0,0) para encajar exactamente en el hueco divisor de las 5 Salas.
    """
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_RoomDoor")

    # Panel principal blindado en acero gris carbon apagado
    b.add_box((0.0, 0.0, 0.0), (0.22, 3.48, 4.28), "Mat_Steel_Dark")

    # Bastidor perimetral pesado en acero desgastado
    b.add_box((0.0, -1.72, 0.0), (0.34, 0.18, 4.40), "Mat_Steel_Worn")
    b.add_box((0.0,  1.72, 0.0), (0.34, 0.18, 4.40), "Mat_Steel_Worn")
    b.add_box((0.0,  0.0,  2.12), (0.34, 3.62, 0.18), "Mat_Steel_Worn")
    b.add_box((0.0,  0.0, -2.12), (0.34, 3.62, 0.18), "Mat_Steel_Worn")

    # Travesanos horizontales y nervaduras verticales de refuerzo
    for rz in (-1.10, 0.0, 1.10):
        b.add_box((0.0, 0.0, rz), (0.28, 3.40, 0.14), "Mat_Steel_Worn")
    b.add_box((0.0, 0.0, 0.0), (0.27, 0.16, 4.20), "Mat_Steel_Worn")

    # Volante / Cerrojo central de seguridad en ambos lados (+X y -X)
    for sx in (-0.16, 0.16):
        b.add_cylinder((sx, 0.0, -0.15), 0.36, 0.06, "Mat_Boss_RustRed", segments=8, rot_deg=(0.0, 90.0, 0.0))
        b.add_cylinder((sx, 0.0, -0.15), 0.12, 0.10, "Mat_Steel_Worn", segments=8, rot_deg=(0.0, 90.0, 0.0))

    return b.finish_and_export(output_dir)
