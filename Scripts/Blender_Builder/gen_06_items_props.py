# -*- coding: utf-8 -*-
"""
gen_06_items_props.py
Genera los modelos 3D Low-Poly de Items Pickup y Props Industriales de Decoracion para las 5 Salas:
Pickups (origen en centro visual, ~45-55 cm):
- SM_Drop_Medkit.fbx     (Cruz verde medica 3D limpia e inconfundible sobre respaldo blanco)
- SM_Drop_Shield.fbx     (Escudo tactico azul con marco metalico y emblema)
- SM_Drop_Ammo.fbx       (Caja militar de municion con balas de laton y banda amarilla)
- SM_Drop_Points.fbx     (Medalla/moneda dorada de 12 lados con relieve)
Props de Salas:
- SM_Prop_Crate.fbx, SM_Prop_CrateSmall.fbx, SM_Prop_Barrel.fbx, SM_Prop_Pilaster.fbx,
- SM_Prop_CeilingLamp.fbx, SM_Prop_PipeRun.fbx, SM_Trim_Base.fbx, SM_Trim_Top.fbx,
- SM_Floor_Hazard.fbx, SM_Prop_WallPanelLight.fbx
"""
import os
import json
import blender_utils as bu

ITEMS_PROPS_MATERIALS = {
    "Mat_Steel_Worn":   {"color": (0.24, 0.26, 0.28, 1.0), "metallic": 0.75, "roughness": 0.48, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Steel_Dark":   {"color": (0.11, 0.12, 0.14, 1.0), "metallic": 0.80, "roughness": 0.42, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Black_Matte":  {"color": (0.04, 0.04, 0.05, 1.0), "metallic": 0.08, "roughness": 0.86, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Wood_Dark":    {"color": (0.18, 0.11, 0.06, 1.0), "metallic": 0.05, "roughness": 0.78, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Olive_Drab":   {"color": (0.14, 0.18, 0.11, 1.0), "metallic": 0.08, "roughness": 0.76, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Concrete_Stone": {"color": (0.25, 0.26, 0.27, 1.0), "metallic": 0.05, "roughness": 0.88, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Brass_Aged":   {"color": (0.58, 0.44, 0.16, 1.0), "metallic": 0.82, "roughness": 0.36, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    # Pickups legibles y limpios
    "Mat_Cross_Green":  {"color": (0.12, 0.90, 0.25, 1.0), "metallic": 0.06, "roughness": 0.28, "emissive": (0.12, 0.90, 0.25), "emissive_strength": 2.4},
    "Mat_Plate_White":  {"color": (0.90, 0.94, 0.92, 1.0), "metallic": 0.08, "roughness": 0.38, "emissive": (0.78, 0.85, 0.82), "emissive_strength": 0.55},
    "Mat_Shield_Blue":  {"color": (0.12, 0.56, 0.98, 1.0), "metallic": 0.20, "roughness": 0.28, "emissive": (0.12, 0.56, 0.98), "emissive_strength": 2.4},
    "Mat_Shield_Rim":   {"color": (0.48, 0.52, 0.58, 1.0), "metallic": 0.78, "roughness": 0.32, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Ammo_Label":   {"color": (0.94, 0.76, 0.14, 1.0), "metallic": 0.12, "roughness": 0.38, "emissive": (0.94, 0.76, 0.14), "emissive_strength": 1.8},
    "Mat_Gold_Coin":    {"color": (0.98, 0.78, 0.18, 1.0), "metallic": 0.45, "roughness": 0.28, "emissive": (0.98, 0.76, 0.16), "emissive_strength": 2.2},
    # Props y luces industriales
    "Mat_Barrel_Rust":  {"color": (0.30, 0.12, 0.08, 1.0), "metallic": 0.48, "roughness": 0.62, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Hazard_Yellow": {"color": (0.72, 0.54, 0.06, 1.0), "metallic": 0.10, "roughness": 0.52, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Hazard_Black":  {"color": (0.05, 0.05, 0.05, 1.0), "metallic": 0.12, "roughness": 0.72, "emissive": (0.0, 0.0, 0.0), "emissive_strength": 0.0},
    "Mat_Lamp_Emissive": {"color": (1.00, 0.92, 0.78, 1.0), "metallic": 0.02, "roughness": 0.20, "emissive": (1.00, 0.90, 0.74), "emissive_strength": 4.2},
    "Mat_Lamp_Red":     {"color": (0.92, 0.14, 0.10, 1.0), "metallic": 0.05, "roughness": 0.25, "emissive": (0.92, 0.14, 0.10), "emissive_strength": 3.5},
}


def register_materials():
    for mname, spec in ITEMS_PROPS_MATERIALS.items():
        bu.PALETTE[mname] = {
            "color": spec["color"],
            "metallic": spec["metallic"],
            "roughness": spec["roughness"],
        }


register_materials()


def write_materials_manifest(filepath):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    serializable = {}
    for k, v in ITEMS_PROPS_MATERIALS.items():
        serializable[k] = {
            "color": list(v["color"]),
            "metallic": v["metallic"],
            "roughness": v["roughness"],
            "emissive": list(v["emissive"]),
            "emissive_strength": v["emissive_strength"],
        }
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(serializable, f, indent=2)


# =============================================================================
# A) ITEMS PICKUPS (origen en centro visual)
# =============================================================================
def build_drop_medkit(output_dir):
    """Cruz Verde Medica 3D gruesa e inconfundible (~52cm alto/ancho, doble cara)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Drop_Medkit")

    # Respaldo/borde blanco limpio formando el contorno de la cruz
    b.add_box((0.0, 0.0, 0.0), (0.08, 0.20, 0.54), "Mat_Plate_White")
    b.add_box((0.0, 0.0, 0.0), (0.08, 0.54, 0.20), "Mat_Plate_White")

    # Cruz verde brillante limpia sobresaliendo por ambas caras (+X y -X)
    b.add_box((0.0, 0.0, 0.0), (0.16, 0.15, 0.49), "Mat_Cross_Green")
    b.add_box((0.0, 0.0, 0.0), (0.16, 0.49, 0.15), "Mat_Cross_Green")

    return b.finish_and_export(output_dir)


def build_drop_shield(output_dir):
    """Escudo tactico azul simetrico con marco metalico escalonado y emblema (~52cm alto)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Drop_Shield")

    # Contorno heater-shield simetrico por niveles en Y-Z (sin rotaciones oblicuas)
    tiers_rim = [
        ( 0.12, 0.40, 0.24),  # Parte superior ancha
        (-0.04, 0.34, 0.10),  # Hombro medio
        (-0.13, 0.24, 0.09),  # Estrechamiento inferior
        (-0.21, 0.12, 0.08),  # Punta inferior
    ]
    for z, w, h in tiers_rim:
        b.add_box((0.0, 0.0, z), (0.08, w, h), "Mat_Shield_Rim")

    # Placa interior azul energetica visible en ambas caras (+X y -X)
    tiers_blue = [
        ( 0.12, 0.33, 0.19),
        (-0.03, 0.27, 0.09),
        (-0.11, 0.18, 0.08),
        (-0.18, 0.08, 0.06),
    ]
    for z, w, h in tiers_blue:
        b.add_box((0.0, 0.0, z), (0.115, w, h), "Mat_Shield_Blue")

    # Emblema de refuerzo central metalico en ambas caras
    b.add_box((0.0, 0.0, 0.02), (0.14, 0.055, 0.34), "Mat_Shield_Rim")
    b.add_box((0.0, 0.0, 0.08), (0.14, 0.22, 0.055), "Mat_Shield_Rim")

    return b.finish_and_export(output_dir)


def build_drop_ammo(output_dir):
    """Caja militar de municion con balas de laton arriba y franja amarilla."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Drop_Ammo")

    # Cuerpo principal verde oliva
    b.add_box((0.0, 0.0, -0.01), (0.44, 0.26, 0.22), "Mat_Olive_Drab")
    # Tapa superior con bisagra y cierres metalicos
    b.add_box((0.0, 0.0, 0.115), (0.46, 0.28, 0.045), "Mat_Steel_Dark")
    b.add_box((0.0, -0.145, 0.06), (0.14, 0.025, 0.09), "Mat_Steel_Worn")
    b.add_box((0.0,  0.145, 0.06), (0.14, 0.025, 0.09), "Mat_Steel_Worn")
    # Asa de transporte
    b.add_box((0.0, 0.0, 0.155), (0.18, 0.04, 0.03), "Mat_Steel_Worn")

    # Franja amarilla de identificacion en ambos lados largos
    b.add_box((0.0, -0.132, 0.0), (0.38, 0.012, 0.06), "Mat_Ammo_Label")
    b.add_box((0.0,  0.132, 0.0), (0.38, 0.012, 0.06), "Mat_Ammo_Label")

    # Hilera de 4 cartuchos de laton visibles en la parte superior/frontal
    for bx in (-0.12, -0.04, 0.04, 0.12):
        b.add_cylinder((bx, 0.08, 0.165), 0.022, 0.075, "Mat_Brass_Aged", segments=8)
        b.add_tapered((bx, 0.08, 0.22), 0.021, 0.005, 0.038, "Mat_Ammo_Label", segments=8)

    return b.finish_and_export(output_dir)


def build_drop_points(output_dir):
    """Medalla/Moneda dorada gruesa de 12 segmentos con aro y estrella central."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Drop_Points")

    # Aro exterior en laton y disco interior dorado vivo
    b.add_cylinder((0.0, 0.0, 0.0), 0.23, 0.05, "Mat_Brass_Aged", segments=12, rot_deg=(0.0, 90.0, 0.0))
    b.add_cylinder((0.0, 0.0, 0.0), 0.195, 0.075, "Mat_Gold_Coin", segments=12, rot_deg=(0.0, 90.0, 0.0))
    # Estrella/rombo en relieve en ambas caras
    b.add_box((0.0, 0.0, 0.0), (0.105, 0.14, 0.14), "Mat_Ammo_Label", rot_deg=(45.0, 0.0, 0.0))
    b.add_box((0.0, 0.0, 0.0), (0.115, 0.09, 0.09), "Mat_Plate_White")

    return b.finish_and_export(output_dir)


# =============================================================================
# B) PROPS INDUSTRIALES DE DECORACION DE SALAS
# =============================================================================
def _build_crate_generic(name, size, output_dir):
    bu.clear_scene()
    b = bu.LowPolyBuilder(name)
    s = size
    h = s * 0.5
    # Nucleo de madera
    b.add_box((0.0, 0.0, h), (s * 0.94, s * 0.94, s * 0.94), "Mat_Wood_Dark")
    # Postes esquineros y marco de acero oscuro
    edge = s * 0.46
    t = s * 0.09
    for sx in (-edge, edge):
        for sy in (-edge, edge):
            b.add_box((sx, sy, h), (t, t, s), "Mat_Steel_Dark")
    for sz in (t * 0.5, s - t * 0.5):
        b.add_box((0.0, -edge, sz), (s, t, t), "Mat_Steel_Dark")
        b.add_box((0.0,  edge, sz), (s, t, t), "Mat_Steel_Dark")
        b.add_box((-edge, 0.0, sz), (t, s, t), "Mat_Steel_Dark")
        b.add_box(( edge, 0.0, sz), (t, s, t), "Mat_Steel_Dark")
    # Tirantes diagonales en 4 caras
    for side in (-1.0, 1.0):
        b.add_box((side * (s * 0.475), 0.0, h), (s * 0.03, s * 0.95, t * 0.8), "Mat_Olive_Drab", rot_deg=(45.0, 0.0, 0.0))
        b.add_box((0.0, side * (s * 0.475), h), (s * 0.95, s * 0.03, t * 0.8), "Mat_Olive_Drab", rot_deg=(0.0, 45.0, 0.0))
    return b.finish_and_export(output_dir)


def build_prop_crate(output_dir):
    return _build_crate_generic("SM_Prop_Crate", 1.0, output_dir)


def build_prop_crate_small(output_dir):
    return _build_crate_generic("SM_Prop_CrateSmall", 0.6, output_dir)


def build_prop_barrel(output_dir):
    """Bidon industrial de acero oxidado (0.60m dia x 0.90m alto, origen base)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_Barrel")
    b.add_cylinder((0.0, 0.0, 0.45), 0.285, 0.88, "Mat_Barrel_Rust", segments=12)
    # Aros de refuerzo
    for az in (0.03, 0.30, 0.60, 0.87):
        b.add_cylinder((0.0, 0.0, az), 0.30, 0.045, "Mat_Steel_Dark", segments=12)
    # Tapon superior
    b.add_cylinder((0.14, 0.0, 0.90), 0.045, 0.03, "Mat_Steel_Worn", segments=8)
    b.add_cylinder((-0.12, 0.08, 0.90), 0.028, 0.025, "Mat_Brass_Aged", segments=8)
    return b.finish_and_export(output_dir)


def build_prop_pilaster(output_dir):
    """Columna de muro industrial: back X=0, sobresale +X 0.36m, Y +-0.32m, Z 0..5.20m."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_Pilaster")
    # Zocalo inferior (0..0.42)
    b.add_box((0.20, 0.0, 0.21), (0.40, 0.70, 0.42), "Mat_Steel_Dark")
    # Banda de peligro en la parte baja (Z: 0.42..0.95)
    for zi, hz in enumerate((0.55, 0.80)):
        mat_h = "Mat_Hazard_Yellow" if (zi % 2 == 0) else "Mat_Hazard_Black"
        b.add_box((0.18, 0.0, hz), (0.36, 0.62, 0.24), mat_h)
    # Fuste principal con acanalado lateral
    b.add_box((0.16, 0.0, 2.95), (0.32, 0.60, 4.10), "Mat_Concrete_Stone")
    b.add_box((0.33, -0.20, 2.95), (0.03, 0.10, 3.90), "Mat_Steel_Worn")
    b.add_box((0.33,  0.20, 2.95), (0.03, 0.10, 3.90), "Mat_Steel_Worn")
    # Abrazaderas de acero y capitel superior
    for bz in (1.60, 3.00, 4.30):
        b.add_box((0.18, 0.0, bz), (0.36, 0.64, 0.10), "Mat_Steel_Dark")
    b.add_box((0.21, 0.0, 5.05), (0.42, 0.72, 0.30), "Mat_Steel_Dark")
    return b.finish_and_export(output_dir)


def build_prop_ceiling_lamp(output_dir):
    """Lampara colgante industrial: origen en techo superior (Z=0), cuelga hacia -Z."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_CeilingLamp")
    # Placa de montaje en techo (Z = -0.02) y dos barras colgantes
    b.add_box((0.0, 0.0, -0.02), (0.18, 0.76, 0.04), "Mat_Steel_Dark")
    for sy in (-0.30, 0.30):
        b.add_cylinder((0.0, sy, -0.15), 0.018, 0.24, "Mat_Steel_Worn", segments=6)
    # Campana/carcasa de la luminaria (Z: -0.27..-0.39)
    b.add_box((0.0, 0.0, -0.31), (0.32, 0.94, 0.10), "Mat_Steel_Dark")
    b.add_box((0.0, 0.0, -0.36), (0.28, 0.88, 0.03), "Mat_Steel_Worn")
    # Panel difusor luminoso inferior
    b.add_box((0.0, 0.0, -0.382), (0.22, 0.82, 0.02), "Mat_Lamp_Emissive")
    # Jaula protectora debajo del difusor
    for cy in (-0.28, 0.0, 0.28):
        b.add_box((0.0, cy, -0.398), (0.25, 0.025, 0.02), "Mat_Steel_Dark")
    return b.finish_and_export(output_dir)


def build_prop_pipe_run(output_dir):
    """Tramo de 4m de tuberias dobles pegadas al muro (back X=0, largo Y +-2.0)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_PipeRun")
    # Dos tuberias horizontales a lo largo de Y
    b.add_cylinder((0.18, 0.0, 0.0), 0.09, 4.0, "Mat_Steel_Worn", segments=8, rot_deg=(90.0, 0.0, 0.0))
    b.add_cylinder((0.15, 0.0, 0.22), 0.06, 4.0, "Mat_Barrel_Rust", segments=8, rot_deg=(90.0, 0.0, 0.0))
    # Abrazaderas al muro y bridas cada 1m
    for by in (-1.5, -0.5, 0.5, 1.5):
        b.add_box((0.08, by, 0.11), (0.16, 0.08, 0.36), "Mat_Steel_Dark")
        b.add_cylinder((0.18, by, 0.0), 0.115, 0.05, "Mat_Steel_Dark", segments=8, rot_deg=(90.0, 0.0, 0.0))
        b.add_cylinder((0.15, by, 0.22), 0.082, 0.04, "Mat_Steel_Dark", segments=8, rot_deg=(90.0, 0.0, 0.0))
    # Volante de valvula roja en Y=0
    b.add_cylinder((0.26, 0.0, 0.22), 0.02, 0.10, "Mat_Steel_Worn", segments=6, rot_deg=(0.0, 90.0, 0.0))
    b.add_cylinder((0.31, 0.0, 0.22), 0.11, 0.025, "Mat_Lamp_Red", segments=8, rot_deg=(0.0, 90.0, 0.0))
    return b.finish_and_export(output_dir)


def build_trim_base(output_dir):
    """Zocalo inferior de muro de 4m: back X=0..0.10, Z=0..0.35, Y +-2.0."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Trim_Base")
    b.add_box((0.045, 0.0, 0.15), (0.09, 4.0, 0.30), "Mat_Steel_Dark")
    b.add_box((0.055, 0.0, 0.325), (0.11, 4.0, 0.05), "Mat_Hazard_Yellow")
    for py in (-1.5, -0.5, 0.5, 1.5):
        b.add_box((0.092, py, 0.15), (0.015, 0.04, 0.28), "Mat_Steel_Worn")
    return b.finish_and_export(output_dir)


def build_trim_top(output_dir):
    """Cornisa/viga superior de muro de 4m: back X=0..0.24, Z=0..0.38, Y +-2.0."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Trim_Top")
    b.add_box((0.12, 0.0, 0.19), (0.24, 4.0, 0.38), "Mat_Steel_Dark")
    b.add_box((0.245, 0.0, 0.19), (0.02, 4.0, 0.12), "Mat_Steel_Worn")
    for ry in (-1.6, -0.8, 0.0, 0.8, 1.6):
        b.add_box((0.13, ry, 0.19), (0.26, 0.06, 0.40), "Mat_Black_Matte")
    return b.finish_and_export(output_dir)


def build_floor_hazard(output_dir):
    """Placa de piso con franjas amarillo/negro de peligro (4.0m Y x 0.80m X x 0.025m Z)."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Floor_Hazard")
    b.add_box((0.0, 0.0, 0.008), (0.80, 4.0, 0.016), "Mat_Hazard_Black")
    # Franjas amarillas inclinadas alternadas
    for yi in range(-7, 8):
        b.add_box((0.0, yi * 0.25, 0.018), (0.68, 0.12, 0.012), "Mat_Hazard_Yellow", rot_deg=(0.0, 0.0, 42.0))
    return b.finish_and_export(output_dir)


def build_prop_wall_panel_light(output_dir):
    """Baliza roja de emergencia de muro: back X=0..0.16, ancho 0.30, alto 0.42."""
    bu.clear_scene()
    b = bu.LowPolyBuilder("SM_Prop_WallPanelLight")
    b.add_box((0.05, 0.0, 0.0), (0.10, 0.30, 0.42), "Mat_Steel_Dark")
    b.add_box((0.12, 0.0, 0.05), (0.08, 0.22, 0.22), "Mat_Lamp_Red")
    b.add_box((0.165, 0.0, 0.05), (0.015, 0.24, 0.03), "Mat_Steel_Worn")
    b.add_box((0.11, 0.0, -0.12), (0.04, 0.22, 0.08), "Mat_Hazard_Yellow")
    return b.finish_and_export(output_dir)
