# -*- coding: utf-8 -*-
"""
FASE 1: Base, Carpetas, Materiales Base, Sistema de 2 Armas (Cuchillo + Pistola + Pool Armero)
y Jugador FPS (100 HP, Escudo Temporal de 8s, 100 Puntos, Arquitectura Lista para Blender).
"""
import os
import sys
import unreal

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

# 0. Activar init_unreal.py para dejar listo el File Bridge y Runtime Hook
init_py = os.path.join(PROJECT_DIR, "Content", "Python", "init_unreal.py")
if os.path.exists(init_py):
    with open(init_py, "r", encoding="utf-8") as f:
        exec(compile(f.read(), init_py, "exec"), globals())

import importlib
import ue_blueprint_utils as bu
importlib.reload(bu)

eal = unreal.EditorAssetLibrary


def build_phase_1():
    unreal.log("=================================================================")
    unreal.log("  INICIANDO FASE 1: BASE, JUGADOR FPS, ESCUDO 8s Y 2 RANURAS")
    unreal.log("=================================================================")

    # 1. Crear estructura de carpetas solicitada en el GDD
    folders = [
        "/Game/Blueprints",
        "/Game/Blueprints/Core",
        "/Game/Blueprints/Enemies",
        "/Game/Blueprints/Weapons",
        "/Game/Blueprints/Interactables",
        "/Game/UI",
        "/Game/Materials",
        "/Game/Maps",
    ]
    for folder in folders:
        bu.ensure_directory(folder)
        unreal.log(f"[Carpeta] Verificada: {folder}")

    # 2. Crear Materiales estilizados de Armas, Escudo 8s y Proyectiles
    mat_knife = bu.create_material_instance("/Game/Materials", "MI_Weapon_Knife", (0.75, 0.82, 0.92, 1.0))
    mat_pistol = bu.create_material_instance("/Game/Materials", "MI_Weapon_SmallPistol", (0.22, 0.25, 0.30, 1.0))
    mat_heavy_pistol = bu.create_material_instance("/Game/Materials", "MI_Weapon_HeavyPistol", (0.85, 0.62, 0.15, 1.0))
    mat_smg = bu.create_material_instance("/Game/Materials", "MI_Weapon_SMG", (0.12, 0.45, 0.88, 1.0))
    mat_shotgun = bu.create_material_instance("/Game/Materials", "MI_Weapon_Shotgun", (0.82, 0.16, 0.16, 1.0))
    mat_rifle = bu.create_material_instance("/Game/Materials", "MI_Weapon_AssaultRifle", (0.18, 0.65, 0.32, 1.0))
    mat_shield_aura = bu.create_material_instance("/Game/Materials", "MI_Shield_Aura_Blue", (0.05, 0.55, 1.0, 1.0), glow_strength=4.5)
    mat_projectile = bu.create_material_instance("/Game/Materials", "MI_Projectile_Tracer", (1.0, 0.85, 0.15, 1.0), glow_strength=6.0)

    # Meshes primitivos base para prototipado modular (intercambiables por Blender .fbx/.glb)
    sm_cube = eal.load_asset("/Game/LevelPrototyping/Meshes/SM_Cube") or eal.load_asset("/Engine/BasicShapes/Cube")
    sm_cyl = eal.load_asset("/Game/LevelPrototyping/Meshes/SM_Cylinder") or eal.load_asset("/Engine/BasicShapes/Cylinder")
    sm_sphere = eal.load_asset("/Engine/BasicShapes/Sphere") or sm_cyl
    sm_cone = eal.load_asset("/Engine/BasicShapes/Cone") or sm_cyl

    # 3. Construir Blueprints de Armas (Arquitectura Lista para Blender)
    weapons_spec = [
        {
            "name": "BP_WeaponBase",
            "slot": 2,
            "mat": mat_pistol,
            "mesh_body": sm_cube,
            "body_scale": (0.25, 0.06, 0.12),
            "barrel_scale": (0.30, 0.04, 0.04),
            "tag": "Weapon_Base",
        },
        {
            "name": "BP_Weapon_Knife",
            "slot": 1,
            "mat": mat_knife,
            "mesh_body": sm_cone,
            "body_scale": (0.32, 0.04, 0.08),
            "barrel_scale": (0.12, 0.05, 0.05),
            "tag": "Weapon_Knife|Slot:1|Dmg:45|Range:250|Rate:0.35|Ammo:INF",
        },
        {
            "name": "BP_Weapon_SmallPistol",
            "slot": 2,
            "mat": mat_pistol,
            "mesh_body": sm_cube,
            "body_scale": (0.24, 0.05, 0.14),
            "barrel_scale": (0.28, 0.035, 0.035),
            "tag": "Weapon_SmallPistol|Slot:2|Dmg:32|Mag:12|Reserve:60|Rate:0.24|Reload:1.2|Spread:1.2",
        },
        {
            "name": "BP_Weapon_HeavyPistol",
            "slot": 2,
            "mat": mat_heavy_pistol,
            "mesh_body": sm_cube,
            "body_scale": (0.30, 0.065, 0.16),
            "barrel_scale": (0.36, 0.048, 0.048),
            "tag": "Weapon_HeavyPistol|Slot:2|Dmg:68|Mag:8|Reserve:48|Rate:0.42|Reload:1.5|Spread:0.8",
        },
        {
            "name": "BP_Weapon_SMG",
            "slot": 2,
            "mat": mat_smg,
            "mesh_body": sm_cube,
            "body_scale": (0.38, 0.06, 0.18),
            "barrel_scale": (0.42, 0.04, 0.04),
            "tag": "Weapon_SMG|Slot:2|Dmg:24|Mag:32|Reserve:160|Rate:0.09|Reload:1.4|Spread:3.0",
        },
        {
            "name": "BP_Weapon_Shotgun",
            "slot": 2,
            "mat": mat_shotgun,
            "mesh_body": sm_cube,
            "body_scale": (0.52, 0.07, 0.14),
            "barrel_scale": (0.60, 0.055, 0.055),
            "tag": "Weapon_Shotgun|Slot:2|Dmg:22|Pellets:7|Mag:6|Reserve:36|Rate:0.75|Reload:1.8|Spread:6.5",
        },
        {
            "name": "BP_Weapon_AssaultRifle",
            "slot": 2,
            "mat": mat_rifle,
            "mesh_body": sm_cube,
            "body_scale": (0.56, 0.06, 0.16),
            "barrel_scale": (0.65, 0.042, 0.042),
            "tag": "Weapon_AssaultRifle|Slot:2|Dmg:40|Mag:28|Reserve:140|Rate:0.12|Reload:1.6|Spread:1.6",
        },
    ]

    for w in weapons_spec:
        bp = bu.get_or_create_blueprint("/Game/Blueprints/Weapons", w["name"], unreal.Actor)
        root_h = bu.get_root_handle(bp)
        # Componente visual principal separado para reemplazo directo desde Blender (.fbx/.glb)
        h_vis, comp_vis = bu.add_component_to_blueprint(bp, unreal.StaticMeshComponent, "WeaponVisualMesh_BlenderReady", root_h)
        if comp_vis:
            comp_vis.set_editor_property("static_mesh", w["mesh_body"])
            comp_vis.set_editor_property("relative_scale3d", unreal.Vector(*w["body_scale"]))
            comp_vis.set_material(0, w["mat"])
            comp_vis.set_collision_Profile_name("NoCollision") if hasattr(comp_vis, "set_collision_Profile_name") else comp_vis.set_collision_profile_name("NoCollision")

        # Componente visual secundario (canon / hoja)
        h_bar, comp_bar = bu.add_component_to_blueprint(bp, unreal.StaticMeshComponent, "WeaponBarrelMesh_BlenderReady", h_vis if h_vis else root_h)
        if comp_bar:
            comp_bar.set_editor_property("static_mesh", sm_cyl)
            comp_bar.set_editor_property("relative_location", unreal.Vector(25.0, 0.0, 6.0))
            comp_bar.set_editor_property("relative_rotation", unreal.Rotator(0.0, 90.0, 0.0))
            comp_bar.set_editor_property("relative_scale3d", unreal.Vector(*w["barrel_scale"]))
            comp_bar.set_material(0, w["mat"])
            comp_bar.set_collision_profile_name("NoCollision")

        # Punto de boquilla / MuzzlePoint
        _, comp_muz = bu.add_component_to_blueprint(bp, unreal.ArrowComponent, "MuzzlePoint", root_h)
        if comp_muz:
            comp_muz.set_editor_property("relative_location", unreal.Vector(45.0, 0.0, 6.0))

        cdo = unreal.get_default_object(bp.generated_class())
        cdo.set_editor_property("tags", [unreal.Name("ZompickWeapon"), unreal.Name(w["tag"])])
        bu.compile_and_save_bp(bp)
        unreal.log(f"[Arma Blender-Ready] Creada y compilada: /Game/Blueprints/Weapons/{w['name']}")

    # 4. Crear BP_BulletProjectile
    bp_proj = bu.get_or_create_blueprint("/Game/Blueprints/Weapons", "BP_BulletProjectile", unreal.Actor)
    proj_root = bu.get_root_handle(bp_proj)
    h_sph, comp_sph = bu.add_component_to_blueprint(bp_proj, unreal.SphereComponent, "ProjectileCollisionSphere", proj_root)
    if comp_sph:
        comp_sph.set_editor_property("sphere_radius", 8.0)
    _, comp_pvis = bu.add_component_to_blueprint(bp_proj, unreal.StaticMeshComponent, "ProjectileVisualMesh_BlenderReady", h_sph if h_sph else proj_root)
    if comp_pvis:
        comp_pvis.set_editor_property("static_mesh", sm_sphere)
        comp_pvis.set_editor_property("relative_scale3d", unreal.Vector(0.14, 0.14, 0.14))
        comp_pvis.set_material(0, mat_projectile)
        comp_pvis.set_collision_profile_name("NoCollision")
    _, comp_pmov = bu.add_component_to_blueprint(bp_proj, unreal.ProjectileMovementComponent, "ProjectileMovement", proj_root)
    if comp_pmov:
        comp_pmov.set_editor_property("initial_speed", 3600.0)
        comp_pmov.set_editor_property("max_speed", 3600.0)
        comp_pmov.set_editor_property("projectile_gravity_scale", 0.02)
    cdo_proj = unreal.get_default_object(bp_proj.generated_class())
    cdo_proj.set_editor_property("initial_life_span", 2.5)
    bu.compile_and_save_bp(bp_proj)
    unreal.log("[Proyectil] Creado y compilado: /Game/Blueprints/Weapons/BP_BulletProjectile")

    # 5. Crear Jugador FPS: BP_ZompickCharacter en /Game/Blueprints/Core
    char_dest = "/Game/Blueprints/Core/BP_ZompickCharacter"
    if not eal.does_asset_exist(char_dest):
        eal.duplicate_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter", char_dest)
    bp_char = eal.load_asset(char_dest)

    # Encontrar el componente de camara en BP_ZompickCharacter para adjuntar las armas FPS en vista 1ra persona
    cam_handle, _ = bu.find_subobject_by_name(bp_char, "CameraComponent")
    if cam_handle is None:
        cam_handle = bu.get_root_handle(bp_char)

    # Ranura 1 Visual (Cuchillo Tactico FPS - Blender Ready)
    _, comp_knife_fp = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "WeaponSlot1_KnifeMesh_BlenderReady", cam_handle)
    if comp_knife_fp:
        comp_knife_fp.set_editor_property("static_mesh", sm_cone)
        comp_knife_fp.set_editor_property("relative_location", unreal.Vector(42.0, 22.0, -18.0))
        comp_knife_fp.set_editor_property("relative_rotation", unreal.Rotator(65.0, -15.0, 10.0))
        comp_knife_fp.set_editor_property("relative_scale3d", unreal.Vector(0.10, 0.04, 0.28))
        comp_knife_fp.set_material(0, mat_knife)
        comp_knife_fp.set_collision_profile_name("NoCollision")
        comp_knife_fp.set_editor_property("cast_shadow", False)
        comp_knife_fp.set_editor_property("visible", False)  # Inicia con Ranura 2 o Ranura 1 activa

    # Ranura 2 Visual (Arma de Fuego Equipada FPS - Blender Ready)
    _, comp_gun_fp = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "WeaponSlot2_GunMesh_BlenderReady", cam_handle)
    if comp_gun_fp:
        comp_gun_fp.set_editor_property("static_mesh", sm_cube)
        comp_gun_fp.set_editor_property("relative_location", unreal.Vector(48.0, 24.0, -20.0))
        comp_gun_fp.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
        comp_gun_fp.set_editor_property("relative_scale3d", unreal.Vector(0.32, 0.07, 0.14))
        comp_gun_fp.set_material(0, mat_pistol)
        comp_gun_fp.set_collision_profile_name("NoCollision")
        comp_gun_fp.set_editor_property("cast_shadow", False)
        comp_gun_fp.set_editor_property("visible", True)

    #Luz de fogonazo (MuzzleFlashLight)
    _, comp_muzzle_light = bu.add_component_to_blueprint(bp_char, unreal.PointLightComponent, "MuzzleFlashLight", cam_handle)
    if comp_muzzle_light:
        comp_muzzle_light.set_editor_property("relative_location", unreal.Vector(70.0, 24.0, -15.0))
        comp_muzzle_light.set_editor_property("intensity", 0.0)
        comp_muzzle_light.set_editor_property("attenuation_radius", 450.0)
        comp_muzzle_light.set_editor_property("light_color", unreal.Color(255, 210, 90, 255))

    # Escudo Temporal de 8 Segundos (Aura Azul Visual + Luz Azul)
    root_char_h = bu.get_root_handle(bp_char)
    _, comp_shield_aura = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "ShieldAuraMesh_BlenderReady", root_char_h)
    if comp_shield_aura:
        comp_shield_aura.set_editor_property("static_mesh", sm_cyl)
        comp_shield_aura.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -40.0))
        comp_shield_aura.set_editor_property("relative_scale3d", unreal.Vector(1.1, 1.1, 0.15))
        comp_shield_aura.set_material(0, mat_shield_aura)
        comp_shield_aura.set_collision_profile_name("NoCollision")
        comp_shield_aura.set_editor_property("visible", False)

    _, comp_shield_light = bu.add_component_to_blueprint(bp_char, unreal.PointLightComponent, "ShieldAuraLight", root_char_h)
    if comp_shield_light:
        comp_shield_light.set_editor_property("intensity", 0.0)
        comp_shield_light.set_editor_property("attenuation_radius", 350.0)
        comp_shield_light.set_editor_property("light_color", unreal.Color(30, 160, 255, 255))

    # Configurar etiquetas de estadísticas iniciales en el CDO del jugador
    cdo_char = unreal.get_default_object(bp_char.generated_class())
    cdo_char.set_editor_property("tags", [
        unreal.Name("ZompickPlayer"),
        unreal.Name("HP:100/100"),
        unreal.Name("ShieldDuration:8.0"),
        unreal.Name("Points:100"),
        unreal.Name("Slot1:BP_Weapon_Knife"),
        unreal.Name("Slot2:BP_Weapon_SmallPistol"),
    ])
    bu.compile_and_save_bp(bp_char)
    unreal.log("[Jugador FPS] Creado y compilado: /Game/Blueprints/Core/BP_ZompickCharacter")

    # 6. Crear BP_ZompickPlayerController y BP_ZompickGameMode
    pc_dest = "/Game/Blueprints/Core/BP_ZompickPlayerController"
    if not eal.does_asset_exist(pc_dest):
        eal.duplicate_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonPlayerController", pc_dest)
    bp_pc = eal.load_asset(pc_dest)
    bu.compile_and_save_bp(bp_pc)

    gm_dest = "/Game/Blueprints/Core/BP_ZompickGameMode"
    if not eal.does_asset_exist(gm_dest):
        eal.duplicate_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode", gm_dest)
    bp_gm = eal.load_asset(gm_dest)
    for gm_asset in [bp_gm, eal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode")]:
        if gm_asset:
            cdo_gm = unreal.get_default_object(gm_asset.generated_class())
            cdo_gm.set_editor_property("default_pawn_class", bp_char.generated_class())
            cdo_gm.set_editor_property("player_controller_class", bp_pc.generated_class())
            bu.compile_and_save_bp(gm_asset)

    unreal.log("[Core] BP_ZompickGameMode y BP_ZompickPlayerController configurados con BP_ZompickCharacter.")
    unreal.log("=================================================================")
    unreal.log("  FASE 1 COMPLETADA CON EXITO")
    unreal.log("=================================================================")


build_phase_1()
