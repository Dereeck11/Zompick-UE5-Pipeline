# -*- coding: utf-8 -*-
"""
build_v2_structures.py - Ejecuta la construccion en Blender (--background --python)
de las estructuras v2 (puerta animable, brecha de spawn con reja, caja de armas con tapa),
exporta los FBX a Content/Models/ y renderiza vistas previas PNG para inspeccion.
"""
import os
import sys
import math
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "Content", "Models")
BLEND_DIR = os.path.join(SCRIPT_DIR, "blend")
PREVIEWS_DIR = os.path.join(SCRIPT_DIR, "previews")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import gen_05_structures as g5


def render_fbx_preview(fbx_names, preview_name, cam_locs):
    """Importa temporalmente uno o mas FBX (ya en cm) y renderiza vistas PNG con Workbench."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480

    for fname, loc_cm, rot_deg in fbx_names:
        fpath = os.path.join(OUTPUT_DIR, f"{fname}.fbx")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=fpath)
        added = [o for o in bpy.data.objects if o not in before]
        for o in added:
            o.location = (loc_cm[0], loc_cm[1], loc_cm[2])
            o.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.clip_start = 1.0
    cam_data.clip_end = 50000.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    from mathutils import Vector
    for idx, (eye, target) in enumerate(cam_locs, start=1):
        cam_obj.location = Vector(eye)
        direction = Vector(target) - Vector(eye)
        cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        out_png = os.path.join(PREVIEWS_DIR, f"{preview_name}_v{idx}.png")
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)

    g5.build_door_frame(OUTPUT_DIR)
    g5.build_door_leaf(OUTPUT_DIR)
    g5.build_spawn_breach(OUTPUT_DIR)
    g5.build_breach_gate(OUTPUT_DIR)
    g5.build_weapon_crate_body(OUTPUT_DIR)
    g5.build_weapon_crate_lid(OUTPUT_DIR)
    g5.write_materials_manifest(os.path.join(SCRIPT_DIR, "materials_v2_structures.json"))
    g5.build_reference_animation_blends(BLEND_DIR)

    # Renderizar vistas previas ensambladas para verificacion visual
    render_fbx_preview(
        [
            ("SM_DoorFrame", (0, 0, 0), (0, 0, 0)),
            ("SM_DoorLeaf", (0, -70, 0), (0, 0, 0)),
            ("SM_DoorLeaf", (0, 70, 0), (0, 0, 180)),
        ],
        "struct_door",
        [((750, -350, 260), (0, 0, 220)), ((680, 0, 230), (0, 0, 220))]
    )
    render_fbx_preview(
        [
            ("SM_SpawnBreach", (0, 0, 0), (0, 0, 0)),
            ("SM_BreachGate", (128, -95, 6), (0, 0, -55)),
        ],
        "struct_breach",
        [((560, 240, 200), (60, 0, 150)), ((520, -160, 180), (60, 0, 145))]
    )
    render_fbx_preview(
        [
            ("SM_WeaponCrate_Body", (0, 0, 0), (0, 0, 0)),
            ("SM_WeaponCrate_Lid", (-45, 0, 80), (0, -75, 0)),
        ],
        "struct_crate",
        [((320, 210, 180), (0, 0, 75)), ((300, -40, 130), (0, 0, 70))]
    )
    print("[v2 Structures] Exportacion y previews completados.")


if __name__ == "__main__":
    main()
