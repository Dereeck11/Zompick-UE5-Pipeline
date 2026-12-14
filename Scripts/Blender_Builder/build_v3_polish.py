# -*- coding: utf-8 -*-
"""
build_v3_polish.py
Re-exporta TODAS las armas (11) y enemigos articulados (Sabueso y Zombi) con UVs 1:40cm y
materiales texturizados, y renderiza preview del Sabueso + iconos de armas texturizados.
"""
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "Content", "Models")
PREVIEWS_DIR = os.path.join(SCRIPT_DIR, "previews")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_utils as bu
import gen_02_weapons as g2
import gen_07_v3_weapons_enemies as g7
import gen_08_v3_more_weapons as g8
import gen_09_v4_fx_and_arena as g9
import gen_10_v5_more_weapons as g10
import gen_11_v6_variants_and_boss as g11
import gen_12_v7_rooms_shapes as g12
import gen_13_v8_horror_props as g13

STAGING_FBX_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")


def render_assembled_beast_preview():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'TEXTURE'
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480

    bpy.ops.import_scene.fbx(filepath=os.path.join(OUTPUT_DIR, "SM_Beast_Body.fbx"))
    bpy.ops.import_scene.fbx(filepath=os.path.join(OUTPUT_DIR, "SM_Beast_Head.fbx"))
    head = bpy.data.objects.get("SM_Beast_Head")
    if head:
        head.location = Vector((40.0, 0.0, 62.0))

    cam_data = bpy.data.cameras.new("Cam")
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    eye = Vector((125.0, -110.0, 82.0))
    tgt = Vector((12.0, 0.0, 46.0))
    cam_obj.location = eye
    cam_obj.rotation_euler = (tgt - eye).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "v3_beast_preview.png")
    bpy.ops.render.render(write_still=True)


BASE_ICONS = [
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
]

NEW_10_ICONS = [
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
]

NEW_9_V5_ICONS = [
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


def render_weapon_icons(icon_specs):
    os.makedirs(TEX_OUT_DIR, exist_ok=True)
    for fbx_name, png_name, cx, cz, dist in icon_specs:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = 'BLENDER_WORKBENCH'
        scene.display.shading.light = 'STUDIO'
        scene.display.shading.color_type = 'TEXTURE'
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


def render_all_weapon_icons():
    render_weapon_icons(BASE_ICONS + NEW_10_ICONS + NEW_9_V5_ICONS)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    only_new = "--only-new" in sys.argv
    only_v4 = "--only-v4" in sys.argv
    only_v5 = "--only-v5" in sys.argv
    only_v6 = "--only-v6" in sys.argv
    only_v7 = "--only-v7" in sys.argv
    only_v8 = "--only-v8" in sys.argv

    v8_horror_props_builders = [
        g13.build_prop_blood_decal,
        g13.build_prop_wall_chains,
        g13.build_prop_med_stretcher,
        g13.build_prop_old_tv,
        g13.build_prop_horror_cage,
        g13.build_prop_hazard_barrels,
        g13.build_prop_warning_sign_3d,
        g13.build_prop_broken_pipe_steam,
        g13.build_prop_containment_pod,
        g13.build_prop_debris_pile,
    ]

    v7_rooms_shapes_builders = [
        g12.build_prop_sofa_ruined,
        g12.build_prop_dining_table,
        g12.build_prop_bookshelf,
        g12.build_prop_boarded_window,
        g12.build_arch_house_rafter,
        g12.build_arch_overhead_crane,
        g12.build_prop_lab_table,
        g12.build_arch_lab_skylight,
        g12.build_arch_tunnel_rib,
        g12.build_arch_arena_dome_ring,
        g12.build_arch_boss_pedestal,
    ]

    v6_variants_boss_arch_builders = [
        g11.build_zombie_fat_body,
        g11.build_zombie_fat_head,
        g11.build_zombie_fat_arm_l,
        g11.build_zombie_fat_arm_r,
        g11.build_zombie_dwarf_body,
        g11.build_zombie_dwarf_head,
        g11.build_zombie_dwarf_arm_l,
        g11.build_zombie_dwarf_arm_r,
        g11.build_boss_body,
        g11.build_boss_head,
        g11.build_boss_arm_l,
        g11.build_boss_arm_r,
        g11.build_boss_frenzy_aura,
        g11.build_arch_corner_chamfer,
        g11.build_arch_ceiling_beam,
        g11.build_arch_wall_rib,
        g11.build_arch_cover_low,
    ]

    new_9_v5_builders = [
        g10.build_desert_eagle,
        g10.build_mp7,
        g10.build_aa12,
        g10.build_ak47,
        g10.build_scar_h,
        g10.build_railgun,
        g10.build_sawed_off,
        g10.build_raygun,
        g10.build_gauss_gatling,
    ]

    v4_fx_arena_builders = [
        g9.build_fx_fireball,
        g9.build_fx_shockwave_ring,
        g9.build_fx_debris,
        g9.build_fx_warning_ring,
        g9.build_fx_laser_beam,
        g9.build_prop_reactor_core,
        g9.build_prop_blast_bastion,
        g9.build_prop_wall_conduit,
        g9.build_sign_frame_locker,
        g9.build_sign_frame_door,
    ]
    new_10_builders = [
        g8.build_revolver,
        g8.build_vector_smg,
        g8.build_combat_shotgun,
        g8.build_burst_rifle,
        g8.build_tactical_carbine,
        g8.build_heavy_sniper,
        g8.build_minigun,
        g8.build_crossbow,
        g8.build_plasma_rifle,
        g8.build_rocket_launcher,
    ]
    base_builders = [
        g2.build_knife,
        g2.build_pistol,
        g2.build_heavy_pistol,
        g2.build_smg,
        g2.build_shotgun,
        g2.build_rifle,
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
    ]
    builders = (
        v8_horror_props_builders if only_v8
        else (v7_rooms_shapes_builders if only_v7
        else (v6_variants_boss_arch_builders if only_v6
        else (v4_fx_arena_builders if only_v4
        else (new_9_v5_builders if only_v5
        else (new_10_builders if only_new
        else (base_builders + new_10_builders + v4_fx_arena_builders + new_9_v5_builders + v6_variants_boss_arch_builders + v7_rooms_shapes_builders + v8_horror_props_builders))))))
    )
    export_dir = STAGING_FBX_DIR if (only_v6 or only_v7 or only_v8) else OUTPUT_DIR
    os.makedirs(export_dir, exist_ok=True)
    for fn in builders:
        out_path = fn(export_dir)
        print(f"[EXPORT V3 POLISH] {os.path.basename(out_path)}")

    if only_v4 or only_v6 or only_v7 or only_v8:
        return
    if only_v5:
        render_weapon_icons(NEW_9_V5_ICONS)
    elif not only_new:
        render_assembled_beast_preview()
        render_all_weapon_icons()
    else:
        render_weapon_icons(NEW_10_ICONS)


if __name__ == "__main__":
    main()
