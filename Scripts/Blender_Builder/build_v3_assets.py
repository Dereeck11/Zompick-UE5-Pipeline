# -*- coding: utf-8 -*-
"""
build_v3_assets.py - Exporta los 16 modelos FBX v3 en Content/Models/,
renderiza vistas PNG en previews/ y genera los iconos transparentes de las 5 nuevas armas!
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

import gen_07_v3_weapons_enemies as g7


def render_single_fbx(fbx_name, preview_name, eye, target, res=(480, 480)):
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
    cam_obj.location = Vector(eye)
    cam_obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(PREVIEWS_DIR, f"{preview_name}.png")
    bpy.ops.render.render(write_still=True)


def render_new_weapon_icons():
    os.makedirs(TEX_OUT_DIR, exist_ok=True)
    weapons = [
        ("SM_DoubleBarrel",    "T_Weapon_DoubleBarrel.png",    16.0, 0.5, 130.0),
        ("SM_LMG",             "T_Weapon_LMG.png",             23.0, 1.0, 180.0),
        ("SM_SniperDMR",       "T_Weapon_SniperDMR.png",       26.0, 2.0, 185.0),
        ("SM_PDW",             "T_Weapon_PDW.png",              8.0, 2.0, 102.0),
        ("SM_GrenadeLauncher", "T_Weapon_GrenadeLauncher.png", 12.0, 2.0, 118.0),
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
    builders = [
        g7.build_double_barrel,
        g7.build_lmg,
        g7.build_sniper_dmr,
        g7.build_pdw,
        g7.build_grenade_launcher,
        g7.build_zombie_body,
        g7.build_zombie_head,
        g7.build_zombie_arm_l,
        g7.build_zombie_arm_r,
        g7.build_beast_body,
        g7.build_beast_head,
        g7.build_prop_barricade,
        g7.build_prop_shelf,
        g7.build_prop_biotank,
        g7.build_prop_server_rack,
        g7.build_prop_generator,
    ]
    for fn in builders:
        out_path = fn(OUTPUT_DIR)
        print(f"[EXPORT V3] {os.path.basename(out_path)}")

    render_new_weapon_icons()

    render_single_fbx("SM_Prop_BioTank", "v3_biotank", (280, -240, 175), (0, 0, 140))
    render_single_fbx("SM_Prop_Shelf", "v3_shelf", (340, -280, 155), (0, 0, 125))
    render_single_fbx("SM_Prop_Generator", "v3_generator", (360, -260, 165), (0, 0, 95))
    render_single_fbx("SM_Zombie_Body", "v3_zombie_body", (220, -140, 95), (0, 0, 75))
    render_single_fbx("SM_Zombie_Head", "v3_zombie_head", (55, -45, 22), (2, 0, 15))
    print("[BUILD V3 ASSETS COMPLETE]")


if __name__ == "__main__":
    main()
