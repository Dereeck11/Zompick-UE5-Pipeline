# -*- coding: utf-8 -*-
"""
07_critical_fixes_hud_weapons_spawner.py
Correccion integral de los 3 puntos criticos en Unreal Engine 5.7:
1. Materiales PBR reales (M_Zompick_PBR_Master con Metallic=0.85, Roughness=0.28, empunadura mate y miras emisivas)
   y ensamblaje multi-primitiva detallado de todas las armas (Knife, Pistol, HeavyPistol, SMG, Shotgun, Rifle)
   tanto en sus Blueprints como en la vista en 1ra persona de BP_ZompickCharacter.
2. WBP_HUD y Menus integrados mediante WidgetComponents en WidgetSpace.SCREEN sobre BP_ZompickCharacter
   para que Unreal Engine ejecute CreateWidget() nativamente en C++ al iniciar BeginPlay (PIE).
3. Pool completo de Enemigos (BP_ZombieSlow y BP_BeastFast), Drops, BP_RoomKey y Proyectiles pre-instanciados
   en Lvl_FirstPerson + NavMeshBoundsVolume reconstruido para que la Sala 1 spawnee inmediatamente sus 15
   enemigos desde el segundo 0 de Play sin invocar funciones de Editor prohibidas en PIE.
"""
import os
import sys
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
importlib.reload(bu)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def build_multi_part_weapon_bp(bp_name, slide_mat, mat_dark_metal, mat_grip_matte, mat_sight_emissive, spec, sm_cube, sm_cyl, sm_cone):
    bp = bu.get_or_create_blueprint("/Game/Blueprints/Weapons", bp_name, unreal.Actor)
    root_h = bu.get_root_handle(bp)

    # 1. Cuerpo / Corredera Principal (Receiver / Slide) - PBR Metallic=0.85, Roughness=0.28
    h_rec, comp_rec = bu.add_component_to_blueprint(bp, unreal.StaticMeshComponent, "WeaponVisualMesh_BlenderReady", root_h)
    if comp_rec:
        comp_rec.set_editor_property("static_mesh", sm_cone if spec["is_knife"] else sm_cube)
        comp_rec.set_editor_property("relative_location", unreal.Vector(*spec["rec_loc"]))
        comp_rec.set_editor_property("relative_rotation", unreal.Rotator(*spec["rec_rot"]))
        comp_rec.set_editor_property("relative_scale3d", unreal.Vector(*spec["rec_scale"]))
        comp_rec.set_material(0, slide_mat)
        comp_rec.set_collision_profile_name("NoCollision")

    # 2. Empunadura Tactica (Grip) - Polimero negro mate (Roughness=0.82)
    _, comp_grip = bu.add_component_to_blueprint(bp, unreal.StaticMeshComponent, "Part_Grip_BlenderReady", root_h)
    if comp_grip:
        comp_grip.set_editor_property("static_mesh", sm_cube)
        comp_grip.set_editor_property("relative_location", unreal.Vector(*spec["grip_loc"]))
        comp_grip.set_editor_property("relative_rotation", unreal.Rotator(-18.0, 0.0, 0.0))
        comp_grip.set_editor_property("relative_scale3d", unreal.Vector(*spec["grip_scale"]))
        comp_grip.set_material(0, mat_grip_matte)
        comp_grip.set_collision_profile_name("NoCollision")

    # 3. Canon Cilindrico / Guarda (Barrel / Guard) - Metal pavonado oscuro
    _, comp_bar = bu.add_component_to_blueprint(bp, unreal.StaticMeshComponent, "WeaponBarrelMesh_BlenderReady", root_h)
    if comp_bar:
        comp_bar.set_editor_property("static_mesh", sm_cube if spec["is_knife"] else sm_cyl)
        comp_bar.set_editor_property("relative_location", unreal.Vector(*spec["bar_loc"]))
        comp_bar.set_editor_property("relative_rotation", unreal.Rotator(*spec["bar_rot"]))
        comp_bar.set_editor_property("relative_scale3d", unreal.Vector(*spec["bar_scale"]))
        comp_bar.set_material(0, mat_dark_metal)
        comp_bar.set_collision_profile_name("NoCollision")

    # 4. Cargador Extraible (Magazine)
    _, comp_mag = bu.add_component_to_blueprint(bp, unreal.StaticMeshComponent, "Part_Magazine_BlenderReady", root_h)
    if comp_mag:
        comp_mag.set_editor_property("static_mesh", sm_cube)
        comp_mag.set_editor_property("relative_location", unreal.Vector(*spec["mag_loc"]))
        comp_mag.set_editor_property("relative_rotation", unreal.Rotator(-10.0, 0.0, 0.0))
        comp_mag.set_editor_property("relative_scale3d", unreal.Vector(*spec["mag_scale"]))
        comp_mag.set_material(0, mat_dark_metal)
        comp_mag.set_collision_profile_name("NoCollision")
        comp_mag.set_editor_property("visible", not spec["is_knife"])

    # 5. Mira Emisiva de Tritio / Detalle Luminoso (Iron Sight Emissive)
    _, comp_sight = bu.add_component_to_blueprint(bp, unreal.StaticMeshComponent, "Part_SightEmissive_BlenderReady", root_h)
    if comp_sight:
        comp_sight.set_editor_property("static_mesh", sm_cube)
        comp_sight.set_editor_property("relative_location", unreal.Vector(*spec["sight_loc"]))
        comp_sight.set_editor_property("relative_scale3d", unreal.Vector(*spec["sight_scale"]))
        comp_sight.set_material(0, mat_sight_emissive)
        comp_sight.set_collision_profile_name("NoCollision")

    _, comp_muz = bu.add_component_to_blueprint(bp, unreal.ArrowComponent, "MuzzlePoint", root_h)
    if comp_muz:
        comp_muz.set_editor_property("relative_location", unreal.Vector(55.0, 0.0, 8.0))

    bu.compile_and_save_bp(bp)
    return bp


def apply_all_critical_fixes():
    zlog_fn = globals().get("zlog", unreal.log)
    zlog_fn("=================================================================")
    zlog_fn("  APLICANDO CORRECCIONES CRITICAS: ARMAS PBR, WBP_HUD Y SPAWNER")
    zlog_fn("=================================================================")

    # -------------------------------------------------------------------------
    # PARTE 1: MATERIALES PBR REALES (Metallic=0.85, Roughness=0.28 + Emisivos)
    # -------------------------------------------------------------------------
    bu.ensure_pbr_master_material()

    mat_dark_metal = bu.create_material_instance(
        "/Game/Materials", "MI_GunMetal_Dark",
        (0.06, 0.07, 0.09, 1.0), metallic=0.90, roughness=0.24
    )
    mat_grip_matte = bu.create_material_instance(
        "/Game/Materials", "MI_Grip_MatteBlack",
        (0.025, 0.025, 0.03, 1.0), metallic=0.08, roughness=0.85
    )
    mat_sight_cyan = bu.create_material_instance(
        "/Game/Materials", "MI_Sight_EmissiveCyan",
        (0.10, 0.95, 1.00, 1.0), metallic=0.50, roughness=0.20, emissive_color=(0.4, 5.5, 6.0)
    )
    mat_sight_red = bu.create_material_instance(
        "/Game/Materials", "MI_Sight_EmissiveRed",
        (1.00, 0.15, 0.15, 1.0), metallic=0.50, roughness=0.20, emissive_color=(6.0, 0.5, 0.5)
    )

    mat_knife = bu.create_material_instance(
        "/Game/Materials", "MI_Weapon_Knife",
        (0.78, 0.85, 0.94, 1.0), metallic=0.95, roughness=0.16, emissive_color=(0.03, 0.12, 0.25)
    )
    mat_pistol = bu.create_material_instance(
        "/Game/Materials", "MI_Weapon_SmallPistol",
        (0.14, 0.17, 0.22, 1.0), metallic=0.85, roughness=0.28, emissive_color=(0.01, 0.03, 0.06)
    )
    mat_heavy_pistol = bu.create_material_instance(
        "/Game/Materials", "MI_Weapon_HeavyPistol",
        (0.82, 0.56, 0.12, 1.0), metallic=0.88, roughness=0.24, emissive_color=(0.12, 0.06, 0.01)
    )
    mat_smg = bu.create_material_instance(
        "/Game/Materials", "MI_Weapon_SMG",
        (0.08, 0.36, 0.82, 1.0), metallic=0.85, roughness=0.28, emissive_color=(0.02, 0.08, 0.22)
    )
    mat_shotgun = bu.create_material_instance(
        "/Game/Materials", "MI_Weapon_Shotgun",
        (0.75, 0.10, 0.12, 1.0), metallic=0.85, roughness=0.28, emissive_color=(0.18, 0.02, 0.02)
    )
    mat_rifle = bu.create_material_instance(
        "/Game/Materials", "MI_Weapon_AssaultRifle",
        (0.12, 0.52, 0.24, 1.0), metallic=0.85, roughness=0.28, emissive_color=(0.02, 0.12, 0.04)
    )

    # Actualizar tambien materiales de enemigos, drops y salas con PBR real
    bu.create_material_instance("/Game/Materials", "MI_ZombieSlow", (0.14, 0.48, 0.18, 1.0), metallic=0.15, roughness=0.65, emissive_color=(0.02, 0.08, 0.02))
    bu.create_material_instance("/Game/Materials", "MI_ZombieEyes_Glow", (0.35, 1.0, 0.15, 1.0), emissive_color=(2.0, 7.0, 0.8))
    bu.create_material_instance("/Game/Materials", "MI_BeastFast", (0.72, 0.10, 0.06, 1.0), metallic=0.25, roughness=0.45, emissive_color=(0.15, 0.02, 0.01))
    bu.create_material_instance("/Game/Materials", "MI_BeastEyes_Glow", (1.0, 0.45, 0.05, 1.0), emissive_color=(7.0, 2.5, 0.2))
    bu.create_material_instance("/Game/Materials", "MI_FinalBoss_Body", (0.22, 0.03, 0.32, 1.0), metallic=0.80, roughness=0.30, emissive_color=(0.15, 0.01, 0.22))
    bu.create_material_instance("/Game/Materials", "MI_FinalBoss_CoreGlow", (1.0, 0.08, 0.35, 1.0), emissive_color=(8.0, 0.4, 2.5))
    bu.create_material_instance("/Game/Materials", "MI_Drop_Medkit_Green", (0.10, 0.90, 0.25, 1.0), emissive_color=(0.3, 4.0, 0.8))
    bu.create_material_instance("/Game/Materials", "MI_Drop_Shield_Blue", (0.08, 0.55, 1.00, 1.0), emissive_color=(0.3, 2.5, 6.0))
    bu.create_material_instance("/Game/Materials", "MI_Drop_Ammo_Yellow", (1.00, 0.80, 0.10, 1.0), emissive_color=(4.5, 3.2, 0.2))
    bu.create_material_instance("/Game/Materials", "MI_Drop_Points_Gold", (1.00, 0.62, 0.05, 1.0), emissive_color=(5.5, 3.0, 0.1))
    bu.create_material_instance("/Game/Materials", "MI_RoomKey_CyanGold", (0.05, 0.95, 0.95, 1.0), emissive_color=(0.4, 6.5, 6.5))
    bu.create_material_instance("/Game/Materials", "MI_Zompick_Floor", (0.09, 0.11, 0.14, 1.0), metallic=0.35, roughness=0.55)
    bu.create_material_instance("/Game/Materials", "MI_Zompick_Wall", (0.16, 0.19, 0.24, 1.0), metallic=0.25, roughness=0.65)
    bu.create_material_instance("/Game/Materials", "MI_WeaponLocker_Body", (0.18, 0.08, 0.38, 1.0), metallic=0.82, roughness=0.30, emissive_color=(0.08, 0.02, 0.18))
    bu.create_material_instance("/Game/Materials", "MI_WeaponLocker_Glow", (1.0, 0.72, 0.12, 1.0), emissive_color=(4.0, 2.5, 0.2))

    # Usamos primitivas centradas (/Engine/BasicShapes/*) para ensamblaje milimetrico de las armas
    sm_cube = eal.load_asset("/Engine/BasicShapes/Cube")
    sm_cyl = eal.load_asset("/Engine/BasicShapes/Cylinder")
    sm_cone = eal.load_asset("/Engine/BasicShapes/Cone")

    weapon_assemblies = [
        ("BP_Weapon_Knife", mat_knife, mat_sight_cyan, {
            "is_knife": True,
            "rec_loc": (14.0, 0.0, 2.0), "rec_rot": (-90.0, 0.0, 0.0), "rec_scale": (0.025, 0.07, 0.28),
            "grip_loc": (-6.0, 0.0, 2.0), "grip_scale": (0.14, 0.035, 0.055),
            "bar_loc": (2.0, 0.0, 2.0), "bar_rot": (0.0, 0.0, 0.0), "bar_scale": (0.02, 0.05, 0.12),
            "mag_loc": (0.0, 0.0, 0.0), "mag_scale": (0.01, 0.01, 0.01),
            "sight_loc": (14.0, 0.0, 5.2), "sight_scale": (0.22, 0.008, 0.012),
        }),
        ("BP_Weapon_SmallPistol", mat_pistol, mat_sight_cyan, {
            "is_knife": False,
            "rec_loc": (8.0, 0.0, 6.0), "rec_rot": (0.0, 0.0, 0.0), "rec_scale": (0.26, 0.048, 0.065),
            "grip_loc": (-3.0, 0.0, -3.5), "grip_scale": (0.065, 0.042, 0.14),
            "bar_loc": (22.0, 0.0, 6.2), "bar_rot": (90.0, 0.0, 0.0), "bar_scale": (0.028, 0.028, 0.16),
            "mag_loc": (-3.2, 0.0, -4.5), "mag_scale": (0.050, 0.032, 0.13),
            "sight_loc": (-2.0, 0.0, 9.8), "sight_scale": (0.04, 0.03, 0.018),
        }),
        ("BP_Weapon_Pistol", mat_pistol, mat_sight_cyan, {
            "is_knife": False,
            "rec_loc": (8.0, 0.0, 6.0), "rec_rot": (0.0, 0.0, 0.0), "rec_scale": (0.26, 0.048, 0.065),
            "grip_loc": (-3.0, 0.0, -3.5), "grip_scale": (0.065, 0.042, 0.14),
            "bar_loc": (22.0, 0.0, 6.2), "bar_rot": (90.0, 0.0, 0.0), "bar_scale": (0.028, 0.028, 0.16),
            "mag_loc": (-3.2, 0.0, -4.5), "mag_scale": (0.050, 0.032, 0.13),
            "sight_loc": (-2.0, 0.0, 9.8), "sight_scale": (0.04, 0.03, 0.018),
        }),
        ("BP_Weapon_HeavyPistol", mat_heavy_pistol, mat_sight_red, {
            "is_knife": False,
            "rec_loc": (11.0, 0.0, 6.8), "rec_rot": (0.0, 0.0, 0.0), "rec_scale": (0.34, 0.058, 0.082),
            "grip_loc": (-4.0, 0.0, -4.0), "grip_scale": (0.075, 0.048, 0.15),
            "bar_loc": (28.0, 0.0, 7.0), "bar_rot": (90.0, 0.0, 0.0), "bar_scale": (0.038, 0.038, 0.22),
            "mag_loc": (-4.2, 0.0, -5.0), "mag_scale": (0.060, 0.038, 0.14),
            "sight_loc": (-2.0, 0.0, 11.4), "sight_scale": (0.05, 0.035, 0.022),
        }),
        ("BP_Weapon_SMG", mat_smg, mat_sight_cyan, {
            "is_knife": False,
            "rec_loc": (12.0, 0.0, 6.5), "rec_rot": (0.0, 0.0, 0.0), "rec_scale": (0.42, 0.055, 0.085),
            "grip_loc": (-5.0, 0.0, -4.0), "grip_scale": (0.070, 0.045, 0.14),
            "bar_loc": (36.0, 0.0, 6.5), "bar_rot": (90.0, 0.0, 0.0), "bar_scale": (0.032, 0.032, 0.28),
            "mag_loc": (14.0, 0.0, -6.5), "mag_scale": (0.048, 0.035, 0.20),
            "sight_loc": (6.0, 0.0, 11.8), "sight_scale": (0.08, 0.04, 0.025),
        }),
        ("BP_Weapon_Shotgun", mat_shotgun, mat_sight_red, {
            "is_knife": False,
            "rec_loc": (14.0, 0.0, 6.5), "rec_rot": (0.0, 0.0, 0.0), "rec_scale": (0.48, 0.062, 0.078),
            "grip_loc": (-8.0, 0.0, -3.5), "grip_scale": (0.085, 0.048, 0.14),
            "bar_loc": (44.0, 0.0, 7.2), "bar_rot": (90.0, 0.0, 0.0), "bar_scale": (0.048, 0.048, 0.42),
            "mag_loc": (32.0, 0.0, 3.2), "mag_scale": (0.34, 0.042, 0.042),
            "sight_loc": (10.0, 0.0, 11.2), "sight_scale": (0.09, 0.042, 0.024),
        }),
        ("BP_Weapon_AssaultRifle", mat_rifle, mat_sight_cyan, {
            "is_knife": False,
            "rec_loc": (15.0, 0.0, 6.8), "rec_rot": (0.0, 0.0, 0.0), "rec_scale": (0.54, 0.058, 0.088),
            "grip_loc": (-6.0, 0.0, -4.2), "grip_scale": (0.072, 0.045, 0.15),
            "bar_loc": (48.0, 0.0, 7.0), "bar_rot": (90.0, 0.0, 0.0), "bar_scale": (0.036, 0.036, 0.45),
            "mag_loc": (16.0, 0.0, -6.5), "mag_scale": (0.068, 0.038, 0.19),
            "sight_loc": (10.0, 0.0, 12.2), "sight_scale": (0.12, 0.042, 0.030),
        }),
        ("BP_Weapon_Rifle", mat_rifle, mat_sight_cyan, {
            "is_knife": False,
            "rec_loc": (15.0, 0.0, 6.8), "rec_rot": (0.0, 0.0, 0.0), "rec_scale": (0.54, 0.058, 0.088),
            "grip_loc": (-6.0, 0.0, -4.2), "grip_scale": (0.072, 0.045, 0.15),
            "bar_loc": (48.0, 0.0, 7.0), "bar_rot": (90.0, 0.0, 0.0), "bar_scale": (0.036, 0.036, 0.45),
            "mag_loc": (16.0, 0.0, -6.5), "mag_scale": (0.068, 0.038, 0.19),
            "sight_loc": (10.0, 0.0, 12.2), "sight_scale": (0.12, 0.042, 0.030),
        }),
    ]

    for w_name, s_mat, em_mat, spec in weapon_assemblies:
        build_multi_part_weapon_bp(w_name, s_mat, mat_dark_metal, mat_grip_matte, em_mat, spec, sm_cube, sm_cyl, sm_cone)
    zlog_fn("[Armas PBR] 8 Blueprints de Armas ensamblados con 5 piezas PBR (Empunadura, Corredera, Canon, Cargador y Mira Emisiva).")

    # -------------------------------------------------------------------------
    # PARTE 2: ACTUALIZAR BP_ZompickCharacter CON ARMAS MULTI-PIEZA FPS Y WBP_HUD
    # -------------------------------------------------------------------------
    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
    cam_handle, _ = bu.find_subobject_by_name(bp_char, "CameraComponent")
    if cam_handle is None:
        cam_handle = bu.get_root_handle(bp_char)
    root_char_h = bu.get_root_handle(bp_char)

    # Configurar Ranura 1 (Cuchillo Tactico Multi-Pieza en 1ra Persona)
    h_kblade, comp_kblade = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "WeaponSlot1_KnifeMesh_BlenderReady", cam_handle)
    if comp_kblade:
        comp_kblade.set_editor_property("static_mesh", sm_cone)
        comp_kblade.set_editor_property("relative_location", unreal.Vector(38.0, 20.0, -14.0))
        comp_kblade.set_editor_property("relative_rotation", unreal.Rotator(-70.0, -20.0, 15.0))
        comp_kblade.set_editor_property("relative_scale3d", unreal.Vector(0.035, 0.08, 0.28))
        comp_kblade.set_material(0, mat_knife)
        comp_kblade.set_collision_profile_name("NoCollision")
        comp_kblade.set_editor_property("cast_shadow", False)
        comp_kblade.set_editor_property("visible", False)

    _, comp_kgrip = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "FP_Knife_Grip_BlenderReady", h_kblade if h_kblade else cam_handle)
    if comp_kgrip:
        comp_kgrip.set_editor_property("static_mesh", sm_cube)
        comp_kgrip.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -65.0))
        comp_kgrip.set_editor_property("relative_scale3d", unreal.Vector(0.9, 0.55, 0.55))
        comp_kgrip.set_material(0, mat_grip_matte)
        comp_kgrip.set_collision_profile_name("NoCollision")
        comp_kgrip.set_editor_property("cast_shadow", False)

    _, comp_kguard = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "FP_Knife_Guard_BlenderReady", h_kblade if h_kblade else cam_handle)
    if comp_kguard:
        comp_kguard.set_editor_property("static_mesh", sm_cube)
        comp_kguard.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -42.0))
        comp_kguard.set_editor_property("relative_scale3d", unreal.Vector(1.2, 1.8, 0.12))
        comp_kguard.set_material(0, mat_dark_metal)
        comp_kguard.set_collision_profile_name("NoCollision")
        comp_kguard.set_editor_property("cast_shadow", False)

    # Configurar Ranura 2 (Arma de Fuego Multi-Pieza en 1ra Persona: Corredera + Empunadura + Canon + Cargador + Mira Emisiva)
    h_gun, comp_gun = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "WeaponSlot2_GunMesh_BlenderReady", cam_handle)
    if comp_gun:
        comp_gun.set_editor_property("static_mesh", sm_cube)
        comp_gun.set_editor_property("relative_location", unreal.Vector(42.0, 22.0, -18.0))
        comp_gun.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
        comp_gun.set_editor_property("relative_scale3d", unreal.Vector(0.28, 0.052, 0.068))
        comp_gun.set_material(0, mat_pistol)
        comp_gun.set_collision_profile_name("NoCollision")
        comp_gun.set_editor_property("cast_shadow", False)
        comp_gun.set_editor_property("visible", True)

    _, comp_ggrip = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "FP_Gun_Grip_BlenderReady", h_gun if h_gun else cam_handle)
    if comp_ggrip:
        comp_ggrip.set_editor_property("static_mesh", sm_cube)
        comp_ggrip.set_editor_property("relative_location", unreal.Vector(-28.0, 0.0, -95.0))
        comp_ggrip.set_editor_property("relative_rotation", unreal.Rotator(-16.0, 0.0, 0.0))
        comp_ggrip.set_editor_property("relative_scale3d", unreal.Vector(0.28, 0.82, 1.45))
        comp_ggrip.set_material(0, mat_grip_matte)
        comp_ggrip.set_collision_profile_name("NoCollision")
        comp_ggrip.set_editor_property("cast_shadow", False)

    _, comp_gbar = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "FP_Gun_Barrel_BlenderReady", h_gun if h_gun else cam_handle)
    if comp_gbar:
        comp_gbar.set_editor_property("static_mesh", sm_cyl)
        comp_gbar.set_editor_property("relative_location", unreal.Vector(68.0, 0.0, 8.0))
        comp_gbar.set_editor_property("relative_rotation", unreal.Rotator(90.0, 0.0, 0.0))
        comp_gbar.set_editor_property("relative_scale3d", unreal.Vector(0.52, 0.52, 0.65))
        comp_gbar.set_material(0, mat_dark_metal)
        comp_gbar.set_collision_profile_name("NoCollision")
        comp_gbar.set_editor_property("cast_shadow", False)

    _, comp_gmag = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "FP_Gun_Magazine_BlenderReady", h_gun if h_gun else cam_handle)
    if comp_gmag:
        comp_gmag.set_editor_property("static_mesh", sm_cube)
        comp_gmag.set_editor_property("relative_location", unreal.Vector(12.0, 0.0, -85.0))
        comp_gmag.set_editor_property("relative_rotation", unreal.Rotator(-8.0, 0.0, 0.0))
        comp_gmag.set_editor_property("relative_scale3d", unreal.Vector(0.22, 0.68, 1.25))
        comp_gmag.set_material(0, mat_dark_metal)
        comp_gmag.set_collision_profile_name("NoCollision")
        comp_gmag.set_editor_property("cast_shadow", False)

    _, comp_gsight = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "FP_Gun_SightEmissive_BlenderReady", h_gun if h_gun else cam_handle)
    if comp_gsight:
        comp_gsight.set_editor_property("static_mesh", sm_cube)
        comp_gsight.set_editor_property("relative_location", unreal.Vector(-25.0, 0.0, 58.0))
        comp_gsight.set_editor_property("relative_scale3d", unreal.Vector(0.18, 0.55, 0.25))
        comp_gsight.set_material(0, mat_sight_cyan)
        comp_gsight.set_collision_profile_name("NoCollision")
        comp_gsight.set_editor_property("cast_shadow", False)

    # Configurar WidgetComponents en WidgetSpace.SCREEN sobre BP_ZompickCharacter
    ui_specs = [
        ("ZompickHUDWidgetComp", "/Game/UI/WBP_HUD", True),
        ("ZompickMainMenuWidgetComp", "/Game/UI/WBP_MainMenu", False),
        ("ZompickSettingsWidgetComp", "/Game/UI/WBP_SettingsMenu", False),
        ("ZompickPauseWidgetComp", "/Game/UI/WBP_PauseMenu", False),
        ("ZompickGameOverWidgetComp", "/Game/UI/WBP_GameOver", False),
        ("ZompickVictoryWidgetComp", "/Game/UI/WBP_Victory", False),
    ]
    for wc_name, wbp_path, vis_default in ui_specs:
        wbp_asset = eal.load_asset(wbp_path)
        _, wc_obj = bu.add_component_to_blueprint(bp_char, unreal.WidgetComponent, wc_name, root_char_h)
        if wc_obj and wbp_asset:
            wc_obj.set_editor_property("space", unreal.WidgetSpace.SCREEN)
            wc_obj.set_editor_property("widget_class", wbp_asset.generated_class())
            wc_obj.set_editor_property("draw_size", unreal.IntPoint(1920, 1080))
            wc_obj.set_collision_profile_name("NoCollision")
            wc_obj.set_editor_property("visible", vis_default)

    bu.compile_and_save_bp(bp_char)
    zlog_fn("[BP_ZompickCharacter] Armas FPS multi-pieza y WidgetComponents (WBP_HUD en SCREEN) compilados.")

    # Asegurar que el WorldSettings del nivel Lvl_FirstPerson y GameModes usen BP_ZompickGameMode y BP_ZompickCharacter
    bp_gm = eal.load_asset("/Game/Blueprints/Core/BP_ZompickGameMode")
    for gm_path in ["/Game/Blueprints/Core/BP_ZompickGameMode", "/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode"]:
        gm_b = eal.load_asset(gm_path)
        if gm_b:
            cdo_gm = unreal.get_default_object(gm_b.generated_class())
            cdo_gm.set_editor_property("default_pawn_class", bp_char.generated_class())
            bu.compile_and_save_bp(gm_b)

    editor_world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    ws = editor_world.get_world_settings()
    if ws and bp_gm:
        ws.set_editor_property("default_game_mode", bp_gm.generated_class())

    # -------------------------------------------------------------------------
    # PARTE 3: POOL DE ENEMIGOS, DROPS, LLAVES Y NAVMESH EN LVL_FIRSTPERSON
    # -------------------------------------------------------------------------
    # Limpiar pools anteriores si existen
    for act in actor_sub.get_all_level_actors():
        lbl = act.get_actor_label()
        if any(p in lbl for p in ["Pool_Enemy_", "Pool_Drop_", "Pool_Key_", "Pool_Proj_", "Zompick_NavMesh"]):
            actor_sub.destroy_actor(act)

    bp_zslow = eal.load_asset("/Game/Blueprints/Enemies/BP_ZombieSlow")
    bp_bfast = eal.load_asset("/Game/Blueprints/Enemies/BP_BeastFast")
    bp_key = eal.load_asset("/Game/Blueprints/Interactables/BP_RoomKey")
    bp_med = eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Medkit")
    bp_shd = eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Shield")
    bp_amm = eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Ammo")
    bp_pts = eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Points")
    bp_bproj = eal.load_asset("/Game/Blueprints/Enemies/BP_BossProjectile")

    # Pre-spawnear 24 BP_ZombieSlow y 16 BP_BeastFast (40 enemigos reciclables para todas las oleadas)
    pool_folder = "Zompick_Map/RuntimePools"
    for i in range(24):
        e_act = actor_sub.spawn_actor_from_class(
            bp_zslow.generated_class(),
            unreal.Vector(-2500.0 - i * 160.0, -2500.0, -600.0),
            unreal.Rotator(0.0, 0.0, 0.0)
        )
        if e_act:
            e_act.set_actor_label(f"Pool_Enemy_ZombieSlow_{i+1:02d}")
            e_act.set_folder_path(pool_folder)
            e_act.set_editor_property("tags", [
                unreal.Name("ZompickPooledEnemy"),
                unreal.Name("EnemyType:ZombieSlow"),
                unreal.Name(f"PoolIdx:{i}"),
            ])

    for i in range(16):
        e_act = actor_sub.spawn_actor_from_class(
            bp_bfast.generated_class(),
            unreal.Vector(-2500.0 - i * 160.0, -2900.0, -600.0),
            unreal.Rotator(0.0, 0.0, 0.0)
        )
        if e_act:
            e_act.set_actor_label(f"Pool_Enemy_BeastFast_{i+1:02d}")
            e_act.set_folder_path(pool_folder)
            e_act.set_editor_property("tags", [
                unreal.Name("ZompickPooledEnemy"),
                unreal.Name("EnemyType:BeastFast"),
                unreal.Name(f"PoolIdx:{i}"),
            ])

    # Pre-spawnear 4 Llaves de Sala (Salas 1 a 4)
    for r_idx in range(1, 5):
        k_act = actor_sub.spawn_actor_from_class(
            bp_key.generated_class(),
            unreal.Vector(-2500.0 - r_idx * 160.0, -3300.0, -600.0),
            unreal.Rotator(0.0, 0.0, 0.0)
        )
        if k_act:
            k_act.set_actor_label(f"Pool_Key_Room_{r_idx}")
            k_act.set_folder_path(pool_folder)
            k_act.set_editor_property("tags", [
                unreal.Name("ZompickPooledKey"),
                unreal.Name(f"KeyRoom:{r_idx}"),
            ])

    # Pre-spawnear 16 Drops Aleatorios (4 de cada tipo: Medkit, Shield 8s, Ammo, Points)
    drop_types = [
        ("Medkit", bp_med),
        ("Shield", bp_shd),
        ("Ammo", bp_amm),
        ("Points", bp_pts),
    ]
    for d_idx, (d_name, d_bp) in enumerate(drop_types):
        for copy_i in range(4):
            d_act = actor_sub.spawn_actor_from_class(
                d_bp.generated_class(),
                unreal.Vector(-3500.0 - (d_idx * 4 + copy_i) * 140.0, -3300.0, -600.0),
                unreal.Rotator(0.0, 0.0, 0.0)
            )
            if d_act:
                d_act.set_actor_label(f"Pool_Drop_{d_name}_{copy_i+1}")
                d_act.set_folder_path(pool_folder)
                d_act.set_editor_property("tags", [
                    unreal.Name("ZompickPooledDrop"),
                    unreal.Name(f"DropType:{d_name}"),
                ])

    # Pre-spawnear 6 Orbes de Proyectil del Jefe Final
    for i in range(6):
        p_act = actor_sub.spawn_actor_from_class(
            bp_bproj.generated_class(),
            unreal.Vector(-2500.0 - i * 160.0, -3700.0, -600.0),
            unreal.Rotator(0.0, 0.0, 0.0)
        )
        if p_act:
            p_act.set_actor_label(f"Pool_Proj_BossOrb_{i+1}")
            p_act.set_folder_path(pool_folder)
            p_act.set_editor_property("initial_life_span", 0.0)
            p_act.set_editor_property("tags", [
                unreal.Name("ZompickPooledBossProj"),
            ])

    # Crear y reconstruir NavMeshBoundsVolume cubriendo las 5 Salas
    nav_vol = actor_sub.spawn_actor_from_class(
        unreal.NavMeshBoundsVolume,
        unreal.Vector(4800.0, 0.0, 150.0),
        unreal.Rotator(0.0, 0.0, 0.0)
    )
    if nav_vol:
        nav_vol.set_actor_label("Zompick_NavMeshBounds_5Salas")
        nav_vol.set_folder_path("Zompick_Map")
        nav_vol.set_actor_scale3d(unreal.Vector(75.0, 22.0, 6.0))

    try:
        unreal.SystemLibrary.execute_console_command(editor_world, "RebuildNavigation")
    except Exception:
        pass

    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    zlog_fn("[Nivel y Pools] 40 Enemigos, 4 Llaves, 16 Drops, 6 Orbes de Jefe y NavMesh reconstruidos y guardados en Lvl_FirstPerson.")
    zlog_fn("=================================================================")
    zlog_fn("  CORRECCIONES ESTRUCTURALES COMPLETADAS")
    zlog_fn("=================================================================")


apply_all_critical_fixes()
