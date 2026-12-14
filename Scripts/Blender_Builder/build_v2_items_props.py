# -*- coding: utf-8 -*-
"""
build_v2_items_props.py - Exporta los 14 modelos FBX de Items Pickup y Props Industriales
en Content/Models/ y renderiza vistas PNG en previews/ para inspeccion visual.
Tambien renderiza iconos PNG limpios de las 6 armas del juego sobre fondo transparente!
"""
import os
import sys
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "Content", "Models")
PREVIEWS_DIR = os.path.join(SCRIPT_DIR, "previews")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import gen_06_items_props as g6


def render_single_fbx(fbx_name, preview_prefix, cam_locs, res=(480, 480)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]

    fpath = os.path.join(OUTPUT_DIR, f"{fbx_name}.fbx")
    bpy.ops.import_scene.fbx(filepath=fpath)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.clip_start = 1.0
    cam_data.clip_end = 50000.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    for idx, (eye, target) in enumerate(cam_locs, start=1):
        cam_obj.location = Vector(eye)
        cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(PREVIEWS_DIR, f"{preview_prefix}_v{idx}.png")
        bpy.ops.render.render(write_still=True)


def render_weapon_icons_transparent():
    """
    Renderiza los 6 modelos reales de armas (SM_Knife..SM_Rifle) de perfil lateral limpio
    sobre fondo transparente (512x256 RGBA) para mostrarlos en la Caja del Armero y HUD!
    """
    os.makedirs(TEX_OUT_DIR, exist_ok=True)
    weapons = [
        ("SM_Knife",       "T_Weapon_Knife.png",        11.0,  0.5,  62.0),
        ("SM_Pistol",      "T_Weapon_SmallPistol.png",   8.0, -1.0,  48.0),
        ("SM_HeavyPistol", "T_Weapon_HeavyPistol.png",  11.0, -0.5,  58.0),
        ("SM_SMG",         "T_Weapon_SMG.png",           9.0, -2.0,  96.0),
        ("SM_Shotgun",     "T_Weapon_Shotgun.png",      18.0,  0.5, 145.0),
        ("SM_Rifle",       "T_Weapon_AssaultRifle.png", 18.0,  0.5, 142.0),
    ]
    for fbx_name, png_name, cx, cz, dist in weapons:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = 'BLENDER_WORKBENCH'
        scene.display.shading.light = 'STUDIO'
        scene.display.shading.color_type = 'MATERIAL'
        scene.render.resolution_x = 512
        scene.render.resolution_y = 256
        scene.render.film_transparent = True
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGBA'

        fpath = os.path.join(OUTPUT_DIR, f"{fbx_name}.fbx")
        if not os.path.exists(fpath):
            continue
        bpy.ops.import_scene.fbx(filepath=fpath)

        cam_data = bpy.data.cameras.new("Cam")
        cam_data.lens = 50.0
        cam_obj = bpy.data.objects.new("Cam", cam_data)
        scene.collection.objects.link(cam_obj)
        scene.camera = cam_obj

        eye = Vector((cx + dist * 0.14, -dist, cz + dist * 0.10))
        target = Vector((cx, 0.0, cz))
        cam_obj.location = eye
        cam_obj.rotation_euler = (target - eye).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(TEX_OUT_DIR, png_name)
        bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)

    # Items Pickup
    g6.build_drop_medkit(OUTPUT_DIR)
    g6.build_drop_shield(OUTPUT_DIR)
    g6.build_drop_ammo(OUTPUT_DIR)
    g6.build_drop_points(OUTPUT_DIR)

    # Props de Sala
    g6.build_prop_crate(OUTPUT_DIR)
    g6.build_prop_crate_small(OUTPUT_DIR)
    g6.build_prop_barrel(OUTPUT_DIR)
    g6.build_prop_pilaster(OUTPUT_DIR)
    g6.build_prop_ceiling_lamp(OUTPUT_DIR)
    g6.build_prop_pipe_run(OUTPUT_DIR)
    g6.build_trim_base(OUTPUT_DIR)
    g6.build_trim_top(OUTPUT_DIR)
    g6.build_floor_hazard(OUTPUT_DIR)
    g6.build_prop_wall_panel_light(OUTPUT_DIR)

    g6.write_materials_manifest(os.path.join(SCRIPT_DIR, "materials_v2_items_props.json"))

    # Vistas previas de los 4 items (3 angulos c/u) y props clave
    render_single_fbx("SM_Drop_Medkit", "item_medkit", [((110, 0, 15), (0, 0, 0)), ((80, 75, 25), (0, 0, 0)), ((15, 110, 10), (0, 0, 0))])
    render_single_fbx("SM_Drop_Shield", "item_shield", [((115, 0, 10), (0, 0, 0)), ((85, 75, 20), (0, 0, 0)), ((15, 110, 10), (0, 0, 0))])
    render_single_fbx("SM_Drop_Ammo",   "item_ammo",   [((95, 75, 50), (0, 0, 5)), ((95, -75, 50), (0, 0, 5)), ((10, 105, 35), (0, 0, 5))])
    render_single_fbx("SM_Drop_Points", "item_points", [((95, 0, 10), (0, 0, 0)), ((75, 65, 20), (0, 0, 0)), ((10, 95, 10), (0, 0, 0))])

    render_single_fbx("SM_Prop_Barrel",      "prop_barrel",  [((180, 140, 100), (0, 0, 45))])
    render_single_fbx("SM_Prop_Crate",       "prop_crate",   [((210, 170, 130), (0, 0, 50))])
    render_single_fbx("SM_Prop_CeilingLamp", "prop_lamp",    [((150, 120, -60), (0, 0, -25))])
    render_single_fbx("SM_Prop_Pilaster",    "prop_pilaster", [((480, 320, 260), (18, 0, 250))])

    # Iconos de armas en PNG transparente
    render_weapon_icons_transparent()
    print("[v2 Items & Props + Weapon Icons] Exportacion completada.")


if __name__ == "__main__":
    main()
