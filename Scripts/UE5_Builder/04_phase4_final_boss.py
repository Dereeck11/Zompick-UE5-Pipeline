# -*- coding: utf-8 -*-
"""
FASE 4: Sala 5 - Jefe Final (BP_FinalBoss y BP_BossProjectile con arquitectura Blender-Ready,
ataques cuerpo a cuerpo y a distancia, barra de vida propia en HUD, oleadas de apoyo de Zombis
y Bestias veloces, y disparo de la Pantalla de Victoria al derrotarlo).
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


def build_phase_4():
    zlog_fn = globals().get("zlog", unreal.log)
    zlog_fn("=================================================================")
    zlog_fn("  INICIANDO FASE 4: SALA 5 - JEFE FINAL (BP_FinalBoss)")
    zlog_fn("=================================================================")

    # 1. Crear Materiales del Jefe Final y Proyectil del Jefe
    mat_boss_body = bu.create_material_instance("/Game/Materials", "MI_FinalBoss_Body", (0.28, 0.04, 0.38, 1.0))
    mat_boss_core = bu.create_material_instance("/Game/Materials", "MI_FinalBoss_CoreGlow", (1.00, 0.08, 0.32, 1.0), glow_strength=8.0)
    mat_boss_proj = bu.create_material_instance("/Game/Materials", "MI_BossProjectile_Orb", (1.00, 0.15, 0.45, 1.0), glow_strength=9.0)
    mat_boss_pillar = bu.create_material_instance("/Game/Materials", "MI_BossArena_Pillar", (0.16, 0.12, 0.22, 1.0))

    sm_cube = eal.load_asset("/Engine/BasicShapes/Cube") or eal.load_asset("/Game/LevelPrototyping/Meshes/SM_Cube")
    sm_cyl = eal.load_asset("/Engine/BasicShapes/Cylinder") or eal.load_asset("/Game/LevelPrototyping/Meshes/SM_Cylinder")
    sm_sphere = eal.load_asset("/Engine/BasicShapes/Sphere") or sm_cyl
    sm_cone = eal.load_asset("/Engine/BasicShapes/Cone") or sm_cyl
    skm_manny = eal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
    abp_unarmed = eal.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed")

    # 2. Construir BP_BossProjectile (/Game/Blueprints/Enemies/BP_BossProjectile)
    bp_bproj = bu.get_or_create_blueprint("/Game/Blueprints/Enemies", "BP_BossProjectile", unreal.Actor)
    bproj_root = bu.get_root_handle(bp_bproj)
    h_bsph, comp_bsph = bu.add_component_to_blueprint(bp_bproj, unreal.SphereComponent, "BossProjectileCollision", bproj_root)
    if comp_bsph:
        comp_bsph.set_editor_property("sphere_radius", 24.0)
    sm_orb_hd = eal.load_asset("/Game/Models/SM_Boss_OrbProjectile")
    _, comp_bvis = bu.add_component_to_blueprint(bp_bproj, unreal.StaticMeshComponent, "BossProjectileMesh_BlenderReady", h_bsph if h_bsph else bproj_root)
    if comp_bvis:
        if sm_orb_hd:
            comp_bvis.set_editor_property("static_mesh", sm_orb_hd)
            comp_bvis.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
        else:
            comp_bvis.set_editor_property("static_mesh", sm_sphere)
            comp_bvis.set_editor_property("relative_scale3d", unreal.Vector(0.45, 0.45, 0.45))
            comp_bvis.set_material(0, mat_boss_proj)
        comp_bvis.set_collision_profile_name("NoCollision")
    _, comp_blight = bu.add_component_to_blueprint(bp_bproj, unreal.PointLightComponent, "BossProjectileLight", bproj_root)
    if comp_blight:
        comp_blight.set_editor_property("intensity", 3000.0)
        comp_blight.set_editor_property("attenuation_radius", 360.0)
        comp_blight.set_editor_property("light_color", unreal.Color(255, 82, 24, 255))
    _, comp_bpmov = bu.add_component_to_blueprint(bp_bproj, unreal.ProjectileMovementComponent, "BossProjectileMovement", bproj_root)
    if comp_bpmov:
        comp_bpmov.set_editor_property("initial_speed", 1450.0)
        comp_bpmov.set_editor_property("max_speed", 1450.0)
        comp_bpmov.set_editor_property("projectile_gravity_scale", 0.0)
    cdo_bproj = unreal.get_default_object(bp_bproj.generated_class())
    cdo_bproj.set_editor_property("initial_life_span", 0.0)
    cdo_bproj.set_editor_property("tags", [unreal.Name("ZompickBossProjectile"), unreal.Name("Damage:20")])
    bu.compile_and_save_bp(bp_bproj)
    zlog_fn("[Jefe Final] Creado proyectil a distancia: /Game/Blueprints/Enemies/BP_BossProjectile")

    # 3. Construir BP_FinalBoss (/Game/Blueprints/Enemies/BP_FinalBoss)
    bp_boss = bu.get_or_create_blueprint("/Game/Blueprints/Enemies", "BP_FinalBoss", unreal.Character)
    boss_root = bu.get_root_handle(bp_boss)

    cdo_boss = unreal.get_default_object(bp_boss.generated_class())
    cdo_boss.set_editor_property("tags", [
        unreal.Name("ZompickEnemy"),
        unreal.Name("ZompickFinalBoss"),
        unreal.Name("Archetype:FinalBoss"),
        unreal.Name("Room:5"),
        unreal.Name("HP:2000"),
        unreal.Name("MaxHP:2000"),
        unreal.Name("MeleeDamage:35"),
        unreal.Name("RangedDamage:20"),
        unreal.Name("Speed:350"),
        unreal.Name("Frozen:True"),
    ])
    cdo_boss.set_editor_property("auto_possess_ai", unreal.AutoPossessAI.PLACED_IN_WORLD_OR_SPAWNED)

    # Ajustar escala de colision y SkeletalMesh gigante del Jefe Final
    cap_comp = cdo_boss.get_editor_property("capsule_component")
    if cap_comp:
        cap_comp.set_editor_property("capsule_half_height", 150.0)
        cap_comp.set_editor_property("capsule_radius", 65.0)

    mesh_comp = cdo_boss.get_editor_property("mesh")
    if mesh_comp and skm_manny:
        mesh_comp.set_editor_property("skeletal_mesh_asset", skm_manny)
        mesh_comp.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -150.0))
        mesh_comp.set_editor_property("relative_rotation", unreal.Rotator(0.0, -90.0, 0.0))
        mesh_comp.set_editor_property("relative_scale3d", unreal.Vector(2.15, 2.15, 2.15))
        mesh_comp.set_material(0, mat_boss_body)
        mesh_comp.set_material(1, mat_boss_core)
        if abp_unarmed:
            mesh_comp.set_editor_property("anim_class", abp_unarmed.generated_class())

    move_comp = cdo_boss.get_editor_property("character_movement")
    if move_comp:
        move_comp.set_editor_property("max_walk_speed", 350.0)

    # Componente Visual Principal separado listo para Blender (.fbx/.glb)
    h_bmesh, comp_bmesh = bu.add_component_to_blueprint(bp_boss, unreal.StaticMeshComponent, "BossVisualMesh_BlenderReady", boss_root)
    if comp_bmesh:
        comp_bmesh.set_editor_property("static_mesh", sm_cube)
        comp_bmesh.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 15.0))
        comp_bmesh.set_editor_property("relative_scale3d", unreal.Vector(0.95, 1.35, 1.45))
        comp_bmesh.set_material(0, mat_boss_body)
        comp_bmesh.set_collision_profile_name("NoCollision")

    # Nucleo Pecho Brillante + Corona/Cuernos del Jefe
    _, comp_bcore = bu.add_component_to_blueprint(bp_boss, unreal.StaticMeshComponent, "BossChestCore_BlenderReady", h_bmesh if h_bmesh else boss_root)
    if comp_bcore:
        comp_bcore.set_editor_property("static_mesh", sm_sphere)
        comp_bcore.set_editor_property("relative_location", unreal.Vector(45.0, 0.0, 20.0))
        comp_bcore.set_editor_property("relative_scale3d", unreal.Vector(0.45, 0.45, 0.45))
        comp_bcore.set_material(0, mat_boss_core)
        comp_bcore.set_collision_profile_name("NoCollision")

    _, comp_bhorns = bu.add_component_to_blueprint(bp_boss, unreal.StaticMeshComponent, "BossCrownHorns_BlenderReady", boss_root)
    if comp_bhorns:
        comp_bhorns.set_editor_property("static_mesh", sm_cone)
        comp_bhorns.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 155.0))
        comp_bhorns.set_editor_property("relative_scale3d", unreal.Vector(0.65, 0.95, 0.75))
        comp_bhorns.set_material(0, mat_boss_core)
        comp_bhorns.set_collision_profile_name("NoCollision")

    # Boquilla de ataque a distancia y esfera de ataque cuerpo a cuerpo
    _, comp_bmuz = bu.add_component_to_blueprint(bp_boss, unreal.ArrowComponent, "BossRangedAttackMuzzle", boss_root)
    if comp_bmuz:
        comp_bmuz.set_editor_property("relative_location", unreal.Vector(95.0, 0.0, 45.0))

    _, comp_batk = bu.add_component_to_blueprint(bp_boss, unreal.SphereComponent, "BossMeleeAttackSphere", boss_root)
    if comp_batk:
        comp_batk.set_editor_property("sphere_radius", 230.0)

    _, comp_baura = bu.add_component_to_blueprint(bp_boss, unreal.PointLightComponent, "BossAuraLight", boss_root)
    if comp_baura:
        comp_baura.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 110.0))
        comp_baura.set_editor_property("intensity", 6000.0)
        comp_baura.set_editor_property("attenuation_radius", 650.0)
        comp_baura.set_editor_property("light_color", unreal.Color(255, 25, 95, 255))

    bu.compile_and_save_bp(bp_boss)
    zlog_fn("[Jefe Final Blender-Ready] Creado y compilado: /Game/Blueprints/Enemies/BP_FinalBoss")

    # 4. Colocar BP_FinalBoss y Pilares de Cobertura en la Sala 5 del nivel
    for act in actor_sub.get_all_level_actors():
        if "Sala5_JefeFinal" in act.get_actor_label() or "Sala5_PilarArena" in act.get_actor_label():
            actor_sub.destroy_actor(act)

    boss_actor = actor_sub.spawn_actor_from_class(
        bp_boss.generated_class(),
        unreal.Vector(9850.0, 0.0, 160.0),
        unreal.Rotator(0.0, 180.0, 0.0)
    )
    if boss_actor:
        boss_actor.set_actor_label("Sala5_JefeFinal_Boss")
        boss_actor.set_folder_path("Zompick_Map/Sala_5")
        boss_actor.set_editor_property("tags", [
            unreal.Name("ZompickEnemy"),
            unreal.Name("ZompickFinalBoss"),
            unreal.Name("Archetype:FinalBoss"),
            unreal.Name("Room:5"),
            unreal.Name("HP:2000"),
            unreal.Name("MaxHP:2000"),
            unreal.Name("Frozen:True"),
        ])

    # 4 Pilares tacticos en la Arena de la Sala 5
    pillar_coords = [
        (8650.0, -580.0),
        (8650.0,  580.0),
        (9450.0, -580.0),
        (9450.0,  580.0),
    ]
    for p_idx, (px, py) in enumerate(pillar_coords, start=1):
        pil = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(px, py, 240.0), unreal.Rotator(0, 0, 0))
        pil.set_actor_label(f"Sala5_PilarArena_{p_idx}")
        pil.set_folder_path("Zompick_Map/Sala_5")
        pil.set_mobility(unreal.ComponentMobility.MOVABLE)
        smc = pil.get_editor_property("static_mesh_component")
        smc.set_editor_property("static_mesh", sm_cyl)
        pil.set_actor_scale3d(unreal.Vector(1.3, 1.3, 4.8))
        smc.set_material(0, mat_boss_pillar)

    unreal.EditorLevelLibrary.save_current_level()
    zlog_fn("=================================================================")
    zlog_fn("  FASE 4 COMPLETADA CON EXITO (BP_FinalBoss EN SALA 5)")
    zlog_fn("=================================================================")


build_phase_4()
