# -*- coding: utf-8 -*-
"""
FASE 2: Enemigos e IA (BP_EnemyBase, BP_ZombieSlow, BP_BeastFast con dano 25, sin tanques),
Sistema de Drops Aleatorios que brillan y rotan (Botiquin Verde, Escudo Azul 8s, Municion Amarilla,
Orbe de Puntos Dorado) y Drop Garantizado de BP_RoomKey en el ultimo enemigo de cada sala.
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


def build_phase_2():
    # Desactivar throttling en segundo plano del editor para respuesta inmediata
    try:
        perf = unreal.get_default_object(unreal.EditorPerformanceSettings)
        perf.set_editor_property("throttle_cpu_when_not_foreground", False)
    except Exception:
        pass
    zlog_fn = globals().get("zlog", unreal.log)
    zlog_fn("=================================================================")
    zlog_fn("  INICIANDO FASE 2: ENEMIGOS (ZOMBIE LENTO / BESTIA VELOZ) Y DROPS")
    zlog_fn("=================================================================")

    # 1. Crear Materiales estilizados para Enemigos, Drops y Llave de Sala
    mat_zombie_slow = bu.create_material_instance("/Game/Materials", "MI_ZombieSlow", (0.18, 0.58, 0.22, 1.0))
    mat_zombie_eyes = bu.create_material_instance("/Game/Materials", "MI_ZombieEyes_Glow", (0.35, 1.0, 0.15, 1.0), glow_strength=5.0)
    mat_beast_fast = bu.create_material_instance("/Game/Materials", "MI_BeastFast", (0.78, 0.14, 0.08, 1.0))
    mat_beast_eyes = bu.create_material_instance("/Game/Materials", "MI_BeastEyes_Glow", (1.0, 0.45, 0.05, 1.0), glow_strength=6.0)

    mat_drop_medkit = bu.create_material_instance("/Game/Materials", "MI_Drop_Medkit_Green", (0.10, 0.92, 0.28, 1.0), glow_strength=4.0)
    mat_drop_shield = bu.create_material_instance("/Game/Materials", "MI_Drop_Shield_Blue", (0.08, 0.55, 1.00, 1.0), glow_strength=5.0)
    mat_drop_ammo = bu.create_material_instance("/Game/Materials", "MI_Drop_Ammo_Yellow", (1.00, 0.82, 0.10, 1.0), glow_strength=4.0)
    mat_drop_points = bu.create_material_instance("/Game/Materials", "MI_Drop_Points_Gold", (1.00, 0.65, 0.05, 1.0), glow_strength=6.0)
    mat_room_key = bu.create_material_instance("/Game/Materials", "MI_RoomKey_CyanGold", (0.05, 0.95, 0.95, 1.0), glow_strength=7.0)

    # Cargar meshes base y Mannequin para animacion fluida
    sm_cube = eal.load_asset("/Game/LevelPrototyping/Meshes/SM_Cube") or eal.load_asset("/Engine/BasicShapes/Cube")
    sm_cyl = eal.load_asset("/Game/LevelPrototyping/Meshes/SM_Cylinder") or eal.load_asset("/Engine/BasicShapes/Cylinder")
    sm_sphere = eal.load_asset("/Engine/BasicShapes/Sphere") or sm_cyl
    sm_cone = eal.load_asset("/Engine/BasicShapes/Cone") or sm_cyl
    skm_manny = eal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
    skm_quinn = eal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple")
    abp_unarmed = eal.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed")

    # 2. Construir BP_EnemyBase, BP_ZombieSlow y BP_BeastFast (Sin Tanques)
    enemies_spec = [
        {
            "name": "BP_EnemyBase",
            "skm": skm_manny,
            "mat_body": mat_zombie_slow,
            "mat_accent": mat_zombie_eyes,
            "walk_speed": 300.0,
            "scale_mesh": (1.0, 1.0, 1.0),
            "blender_proxy_scale": (0.45, 0.45, 0.85),
            "light_col": (60, 220, 80),
            "tags": ["ZompickEnemy", "Archetype:Base", "HP:100", "Damage:25", "Speed:300"],
        },
        {
            "name": "BP_ZombieSlow",
            "skm": skm_manny,
            "mat_body": mat_zombie_slow,
            "mat_accent": mat_zombie_eyes,
            "walk_speed": 285.0,
            "scale_mesh": (1.0, 1.0, 1.0),
            "blender_proxy_scale": (0.48, 0.48, 0.90),
            "light_col": (50, 235, 75),
            "tags": ["ZompickEnemy", "Archetype:ZombieSlow", "HP:100", "Damage:25", "Speed:285"],
        },
        {
            "name": "BP_BeastFast",
            "skm": skm_quinn or skm_manny,
            "mat_body": mat_beast_fast,
            "mat_accent": mat_beast_eyes,
            "walk_speed": 610.0,
            "scale_mesh": (1.15, 0.95, 0.58),  # Perfil mas bajo y alargado (Perro/Tigre Zombi Veloz)
            "blender_proxy_scale": (0.85, 0.42, 0.45),
            "light_col": (255, 70, 30),
            "tags": ["ZompickEnemy", "Archetype:BeastFast", "HP:75", "Damage:25", "Speed:610"],
        },
    ]

    for e in enemies_spec:
        bp = bu.get_or_create_blueprint("/Game/Blueprints/Enemies", e["name"], unreal.Character)
        root_h = bu.get_root_handle(bp)

        # Configurar SkeletalMesh0 y CharacterMovement en el CDO
        cdo = unreal.get_default_object(bp.generated_class())
        cdo.set_editor_property("tags", [unreal.Name(t) for t in e["tags"]])
        cdo.set_editor_property("auto_possess_ai", unreal.AutoPossessAI.PLACED_IN_WORLD_OR_SPAWNED)

        mesh_comp = cdo.get_editor_property("mesh")
        if mesh_comp and e["skm"]:
            mesh_comp.set_editor_property("skeletal_mesh_asset", e["skm"])
            mesh_comp.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -88.0))
            mesh_comp.set_editor_property("relative_rotation", unreal.Rotator(0.0, -90.0, 0.0))
            mesh_comp.set_editor_property("relative_scale3d", unreal.Vector(*e["scale_mesh"]))
            mesh_comp.set_material(0, e["mat_body"])
            mesh_comp.set_material(1, e["mat_accent"])
            if abp_unarmed:
                mesh_comp.set_editor_property("anim_class", abp_unarmed.generated_class())

        move_comp = cdo.get_editor_property("character_movement")
        if move_comp:
            move_comp.set_editor_property("max_walk_speed", e["walk_speed"])

        # Componente StaticMesh explicito y separado listo para importar modelos desde Blender (.fbx/.glb)
        h_bvis, comp_bvis = bu.add_component_to_blueprint(bp, unreal.StaticMeshComponent, "EnemyVisualMesh_BlenderReady", root_h)
        if comp_bvis:
            comp_bvis.set_editor_property("static_mesh", sm_cube)
            comp_bvis.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -15.0))
            comp_bvis.set_editor_property("relative_scale3d", unreal.Vector(*e["blender_proxy_scale"]))
            comp_bvis.set_material(0, e["mat_body"])
            comp_bvis.set_collision_profile_name("NoCollision")
            # Visible como armadura/distintivo estilizado; al importar FBX de Blender se puede usar como mesh unico
            comp_bvis.set_editor_property("visible", True)

        # Cresta / Ojos brillantes estilizados para distinguir claramente Zombie Lento vs Bestia Veloz
        _, comp_crest = bu.add_component_to_blueprint(bp, unreal.StaticMeshComponent, "EnemyHeadAccent_BlenderReady", root_h)
        if comp_crest:
            comp_crest.set_editor_property("static_mesh", sm_cone if "Beast" in e["name"] else sm_sphere)
            comp_crest.set_editor_property("relative_location", unreal.Vector(18.0, 0.0, 35.0 if "Beast" not in e["name"] else -10.0))
            comp_crest.set_editor_property("relative_scale3d", unreal.Vector(0.28, 0.28, 0.28))
            comp_crest.set_material(0, e["mat_accent"])
            comp_crest.set_collision_profile_name("NoCollision")

        # Esfera de alcance de ataque cuerpo a cuerpo (25 HP de dano)
        _, comp_atk = bu.add_component_to_blueprint(bp, unreal.SphereComponent, "MeleeAttackRangeSphere", root_h)
        if comp_atk:
            comp_atk.set_editor_property("sphere_radius", 115.0)

        # Luz estilizada identificadora del enemigo
        _, comp_light = bu.add_component_to_blueprint(bp, unreal.PointLightComponent, "EnemyAuraLight", root_h)
        if comp_light:
            comp_light.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 40.0))
            comp_light.set_editor_property("intensity", 1200.0)
            comp_light.set_editor_property("attenuation_radius", 260.0)
            r, g, b = e["light_col"]
            comp_light.set_editor_property("light_color", unreal.Color(r, g, b, 255))

        bu.compile_and_save_bp(bp)
        zlog_fn(f"[Enemigo Blender-Ready] Creado y compilado: /Game/Blueprints/Enemies/{e['name']}")

    # 3. Construir Drops Aleatorios (Plus) y BP_RoomKey (con rotacion y brillo en el suelo)
    drops_spec = [
        {
            "name": "BP_DropBase",
            "mat": mat_drop_medkit,
            "mesh": sm_cube,
            "scale": (0.35, 0.35, 0.35),
            "accent_mesh": sm_sphere,
            "accent_scale": (0.20, 0.20, 0.20),
            "light_col": (50, 255, 100),
            "tag": "Drop_Base",
        },
        {
            "name": "BP_Drop_Medkit",
            "mat": mat_drop_medkit,
            "mesh": sm_cube,
            "scale": (0.40, 0.40, 0.25),
            "accent_mesh": sm_cyl,
            "accent_scale": (0.18, 0.18, 0.38),
            "light_col": (40, 255, 90),
            "tag": "Drop_Medkit|HealBase:30|Color:Green",
        },
        {
            "name": "BP_Drop_Shield",
            "mat": mat_drop_shield,
            "mesh": sm_sphere,
            "scale": (0.48, 0.48, 0.48),
            "accent_mesh": sm_cyl,
            "accent_scale": (0.60, 0.60, 0.08),
            "light_col": (30, 150, 255),
            "tag": "Drop_Shield|Duration:8.0|ShieldHP:100|Color:Blue",
        },
        {
            "name": "BP_Drop_Ammo",
            "mat": mat_drop_ammo,
            "mesh": sm_cube,
            "scale": (0.45, 0.28, 0.30),
            "accent_mesh": sm_cone,
            "accent_scale": (0.16, 0.16, 0.35),
            "light_col": (255, 215, 30),
            "tag": "Drop_Ammo|AmmoPercent:0.50|Color:Yellow",
        },
        {
            "name": "BP_Drop_Points",
            "mat": mat_drop_points,
            "mesh": sm_sphere,
            "scale": (0.42, 0.42, 0.42),
            "accent_mesh": sm_cone,
            "accent_scale": (0.28, 0.28, 0.55),
            "light_col": (255, 180, 20),
            "tag": "Drop_Points|BonusPts:150|Color:Gold",
        },
        {
            "name": "BP_RoomKey",
            "mat": mat_room_key,
            "mesh": sm_cyl,
            "scale": (0.18, 0.18, 0.65),
            "accent_mesh": sm_cube,
            "accent_scale": (0.38, 0.12, 0.22),
            "light_col": (20, 255, 255),
            "tag": "Drop_RoomKey|GuaranteedLastEnemy:True|Color:CyanGold",
        },
    ]

    for d in drops_spec:
        bp = bu.get_or_create_blueprint("/Game/Blueprints/Interactables", d["name"], unreal.Actor)
        root_h = bu.get_root_handle(bp)

        # Colision de recogida automatica al pasar cerca
        h_col, comp_col = bu.add_component_to_blueprint(bp, unreal.SphereComponent, "PickupTriggerSphere", root_h)
        if comp_col:
            comp_col.set_editor_property("sphere_radius", 85.0)

        # Componente visual principal listo para reemplazar por modelo 3D de Blender
        h_vis, comp_vis = bu.add_component_to_blueprint(bp, unreal.StaticMeshComponent, "DropVisualMesh_BlenderReady", h_col if h_col else root_h)
        if comp_vis:
            comp_vis.set_editor_property("static_mesh", d["mesh"])
            comp_vis.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 25.0))
            comp_vis.set_editor_property("relative_scale3d", unreal.Vector(*d["scale"]))
            comp_vis.set_material(0, d["mat"])
            comp_vis.set_collision_profile_name("NoCollision")

        # Componente visual de adorno / silueta estilizada
        _, comp_acc = bu.add_component_to_blueprint(bp, unreal.StaticMeshComponent, "DropAccentMesh_BlenderReady", h_vis if h_vis else root_h)
        if comp_acc:
            comp_acc.set_editor_property("static_mesh", d["accent_mesh"])
            comp_acc.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 35.0))
            comp_acc.set_editor_property("relative_scale3d", unreal.Vector(*d["accent_scale"]))
            comp_acc.set_material(0, d["mat"])
            comp_acc.set_collision_profile_name("NoCollision")

        # Luz brillante en el suelo
        _, comp_light = bu.add_component_to_blueprint(bp, unreal.PointLightComponent, "DropGlowLight", root_h)
        if comp_light:
            comp_light.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 45.0))
            comp_light.set_editor_property("intensity", 2800.0 if d["name"] == "BP_RoomKey" else 1800.0)
            comp_light.set_editor_property("attenuation_radius", 320.0)
            r, g, b = d["light_col"]
            comp_light.set_editor_property("light_color", unreal.Color(r, g, b, 255))

        # Rotacion continua estilizada en el suelo
        _, comp_rot = bu.add_component_to_blueprint(bp, unreal.RotatingMovementComponent, "RotatingMovement", root_h)
        if comp_rot:
            comp_rot.set_editor_property("rotation_rate", unreal.Rotator(0.0, 125.0, 0.0))

        cdo = unreal.get_default_object(bp.generated_class())
        cdo.set_editor_property("tags", [unreal.Name("ZompickDrop"), unreal.Name(d["tag"])])
        bu.compile_and_save_bp(bp)
        zlog_fn(f"[Drop / Llave Blender-Ready] Creado y compilado: /Game/Blueprints/Interactables/{d['name']}")

    zlog_fn("=================================================================")
    zlog_fn("  FASE 2 COMPLETADA CON EXITO")
    zlog_fn("=================================================================")


build_phase_2()
