# -*- coding: utf-8 -*-
"""
18_apply_phase2_aaa_gameplay_and_rooms.py
Integra en Unreal Engine 5.7 todas las mejoras de Fase 2 (sin borrar ningun Blueprint existente,
preservando el 100% de las instancias de Lvl_FirstPerson):
1. Importa los 21 sets PBR escaneados 2048x2048 de Salas, Llave, Power-Ups, Barras 3D y FX + Texturas UI HD + 2 nuevos Hero Atlases (ZombieLab, ZombieGuard).
2. Recompila M_Zompick_WorldTextured (con ORMTex 2K triplanar), M_Zompick_TexturedActor y las 69 Material Instances (cero materiales planos!).
3. Importa las 58 mallas nuevas/mejoradas de Fase 2 (5 variantes de zombis con piernas articuladas, perro zombi de 4 patas articuladas,
   3 poses exactas de manos FPS, balas/casquillos/fogonazo/impactos 3D, llave, drops, barras 3D y brechas de suelo/techo).
4. Actualiza in-place BP_ZombieSlow, BP_ZombieFat, BP_ZombieDwarf (añade ZombieLegL y ZombieLegR + barras 3D SM_UI_EnemyBar*),
   BP_BeastFast (añade las 4 patas BeastLegFL/FR/BL/BR + barras 3D), BP_ZompickCharacter (añade MuzzleFlashMesh_BlenderReady) y WBP_HUD.
5. Sincroniza en Lvl_FirstPerson los pools 3D de Balas/Trazadoras, Casquillos, Impactos de Sangre/Chispa y los puntos alternativos de spawn
   (Alcantarillas de suelo SM_Spawn_FloorGrate y Ductos de techo SM_Spawn_CeilingVent) en las 5 Salas!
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
import v2_setup
import v3_setup
import v3_ui_menus

importlib.reload(bu)
importlib.reload(v2_setup)
importlib.reload(v3_setup)
importlib.reload(v3_ui_menus)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


CREATURE_RIG_MODELS = [
    "SM_ZombieSlow", "SM_Zombie_Body", "SM_Zombie_Head", "SM_Zombie_ArmL", "SM_Zombie_ArmR", "SM_Zombie_LegL", "SM_Zombie_LegR",
    "SM_ZombieLab_Body", "SM_ZombieLab_Head", "SM_ZombieLab_ArmL", "SM_ZombieLab_ArmR", "SM_ZombieLab_LegL", "SM_ZombieLab_LegR",
    "SM_ZombieGuard_Body", "SM_ZombieGuard_Head", "SM_ZombieGuard_ArmL", "SM_ZombieGuard_ArmR", "SM_ZombieGuard_LegL", "SM_ZombieGuard_LegR",
    "SM_ZombieFat_Body", "SM_ZombieFat_Head", "SM_ZombieFat_ArmL", "SM_ZombieFat_ArmR", "SM_ZombieFat_LegL", "SM_ZombieFat_LegR",
    "SM_ZombieDwarf_Body", "SM_ZombieDwarf_Head", "SM_ZombieDwarf_ArmL", "SM_ZombieDwarf_ArmR", "SM_ZombieDwarf_LegL", "SM_ZombieDwarf_LegR",
    "SM_BeastFast", "SM_Beast_Body", "SM_Beast_Head", "SM_Beast_LegFL", "SM_Beast_LegFR", "SM_Beast_LegBL", "SM_Beast_LegBR",
]

GAMEPLAY_AND_PROPS_MODELS = [
    "SM_FirstPersonArms", "SM_FirstPersonArms_Pistol", "SM_FirstPersonArms_Knife",
    "SM_FX_BulletTracer", "SM_FX_ShellCasing", "SM_FX_MuzzleFlash", "SM_FX_ImpactBlood", "SM_FX_ImpactSpark",
    "SM_RoomKey", "SM_Drop_Points", "SM_Drop_Medkit", "SM_Drop_Shield", "SM_Drop_Ammo",
    "SM_UI_EnemyBarFrame", "SM_UI_EnemyBarFill",
    "SM_Spawn_FloorGrate", "SM_Spawn_CeilingVent", "SM_SpawnBreach", "SM_BreachGate",
    "SM_WeaponCrate_Body", "SM_WeaponCrate_Lid", "SM_Prop_Barrel", "SM_Prop_Crate", "SM_Prop_CrateSmall", "SM_Floor_Hazard",
]


def _upgrade_enemy_hp_bar_in_bp(bp_obj, sm_frame, sm_fill, mi_steel, mi_black, mi_hp):
    _, bg_c = bu.find_subobject_by_name(bp_obj, "EnemyHPBarBg")
    if bg_c and sm_frame:
        bg_c.set_editor_property("static_mesh", sm_frame)
        bg_c.set_editor_property("relative_scale3d", unreal.Vector(0.024, 0.46, 0.056))
        if mi_steel:
            bg_c.set_material(0, mi_steel)
        if mi_black:
            bg_c.set_material(1, mi_black)
    _, fl_c = bu.find_subobject_by_name(bp_obj, "EnemyHPBarFill")
    if fl_c and sm_fill:
        fl_c.set_editor_property("static_mesh", sm_fill)
        fl_c.set_editor_property("relative_location", unreal.Vector(1.3, 0.0, 0.0))
        fl_c.set_editor_property("relative_scale3d", unreal.Vector(0.028, 0.42, 0.036))
        if mi_hp:
            fl_c.set_material(0, mi_hp)


def _attach_or_update_limb(bp_obj, parent_h, comp_name, sm_asset, rel_loc):
    _, comp = bu.find_subobject_by_name(bp_obj, comp_name)
    if not comp:
        _, comp = bu.add_component_to_blueprint(bp_obj, unreal.StaticMeshComponent, comp_name, parent_h)
    if comp:
        comp.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        if sm_asset:
            comp.set_editor_property("static_mesh", sm_asset)
        comp.set_editor_property("relative_location", unreal.Vector(rel_loc[0], rel_loc[1], rel_loc[2]))
        comp.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        comp.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
        comp.set_collision_profile_name("NoCollision")
        comp.set_editor_property("cast_shadow", True)


def _update_all_phase2_blueprints(zlog):
    def lm(n):
        return eal.load_asset(f"/Game/Models/{n}")

    sm_hp_frm = lm("SM_UI_EnemyBarFrame")
    sm_hp_fil = lm("SM_UI_EnemyBarFill")
    mi_steel = eal.load_asset("/Game/Materials/MI_Mat_Steel_Dark")
    mi_black = eal.load_asset("/Game/Materials/MI_Mat_Black_Matte")
    mi_hp = eal.load_asset("/Game/Materials/MI_FX_HealthBar")
    mi_mflash = eal.load_asset("/Game/Materials/MI_Mat_FX_MuzzleFlash")

    # 1. BP_ZompickCharacter: Brazos FPS + MuzzleFlashMesh_BlenderReady 3D en camara!
    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
    if bp_char:
        _, c_arms = bu.find_subobject_by_name(bp_char, "FirstPersonArmsMesh_BlenderReady")
        if c_arms and lm("SM_FirstPersonArms"):
            c_arms.set_editor_property("static_mesh", lm("SM_FirstPersonArms"))
        cam_h, _ = bu.find_subobject_by_name(bp_char, "FirstPersonCamera")
        parent_cam = cam_h if cam_h is not None else bu.get_root_handle(bp_char)
        _, c_muz = bu.find_subobject_by_name(bp_char, "MuzzleFlashMesh_BlenderReady")
        if not c_muz:
            _, c_muz = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "MuzzleFlashMesh_BlenderReady", parent_cam)
        if c_muz:
            c_muz.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            if lm("SM_FX_MuzzleFlash"):
                c_muz.set_editor_property("static_mesh", lm("SM_FX_MuzzleFlash"))
            if mi_mflash:
                c_muz.set_material(0, mi_mflash)
            c_muz.set_editor_property("relative_location", unreal.Vector(66.0, 15.0, -13.0))
            c_muz.set_editor_property("relative_scale3d", unreal.Vector(0.55, 0.55, 0.55))
            c_muz.set_collision_profile_name("NoCollision")
            c_muz.set_editor_property("cast_shadow", False)
            c_muz.set_editor_property("visible", False)
            c_muz.set_editor_property("hidden_in_game", True)
        bu.compile_and_save_bp(bp_char)

    # 2. Tres Blueprints de Zombis: Añadir piernas articuladas ZombieLegL y ZombieLegR + Barra 3D biselada!
    zombie_specs = [
        ("/Game/Blueprints/Enemies/BP_ZombieSlow",  "SM_Zombie",      (2.0, -13.0, 88.0), (2.0, 13.0, 88.0)),
        ("/Game/Blueprints/Enemies/BP_ZombieFat",   "SM_ZombieFat",   (2.0, -19.5, 86.0), (2.0, 19.5, 86.0)),
        ("/Game/Blueprints/Enemies/BP_ZombieDwarf", "SM_ZombieDwarf", (1.5, -10.5, 48.0), (1.5, 10.5, 48.0)),
    ]
    for bp_path, pref, loc_l, loc_r in zombie_specs:
        bp_z = eal.load_asset(bp_path)
        if not bp_z:
            continue
        vis_h, vis_c = bu.find_subobject_by_name(bp_z, "EnemyVisualMesh_BlenderReady")
        if vis_c and lm(f"{pref}_Body"):
            vis_c.set_editor_property("static_mesh", lm(f"{pref}_Body"))
        for cname, sm_suf in (("ZombieHeadMesh", "Head"), ("ZombieArmL", "ArmL"), ("ZombieArmR", "ArmR")):
            _, sub_c = bu.find_subobject_by_name(bp_z, cname)
            if sub_c and lm(f"{pref}_{sm_suf}"):
                sub_c.set_editor_property("static_mesh", lm(f"{pref}_{sm_suf}"))
        p_h = vis_h if vis_h is not None else bu.get_root_handle(bp_z)
        _attach_or_update_limb(bp_z, p_h, "ZombieLegL", lm(f"{pref}_LegL"), loc_l)
        _attach_or_update_limb(bp_z, p_h, "ZombieLegR", lm(f"{pref}_LegR"), loc_r)
        _upgrade_enemy_hp_bar_in_bp(bp_z, sm_hp_frm, sm_hp_fil, mi_steel, mi_black, mi_hp)
        bu.compile_and_save_bp(bp_z)

    # 3. Perro Zombi BP_BeastFast: Añadir las 4 patas digitigradas articuladas BeastLegFL/FR/BL/BR + Barra 3D!
    bp_dog = eal.load_asset("/Game/Blueprints/Enemies/BP_BeastFast")
    if bp_dog:
        vis_h, vis_c = bu.find_subobject_by_name(bp_dog, "EnemyVisualMesh_BlenderReady")
        if vis_c and lm("SM_Beast_Body"):
            vis_c.set_editor_property("static_mesh", lm("SM_Beast_Body"))
        _, hd_c = bu.find_subobject_by_name(bp_dog, "BeastHeadMesh")
        if hd_c and lm("SM_Beast_Head"):
            hd_c.set_editor_property("static_mesh", lm("SM_Beast_Head"))
        p_h = vis_h if vis_h is not None else bu.get_root_handle(bp_dog)
        _attach_or_update_limb(bp_dog, p_h, "BeastLegFL", lm("SM_Beast_LegFL"), ( 26.0, -15.5, 54.0))
        _attach_or_update_limb(bp_dog, p_h, "BeastLegFR", lm("SM_Beast_LegFR"), ( 26.0,  15.5, 54.0))
        _attach_or_update_limb(bp_dog, p_h, "BeastLegBL", lm("SM_Beast_LegBL"), (-28.0, -14.8, 52.0))
        _attach_or_update_limb(bp_dog, p_h, "BeastLegBR", lm("SM_Beast_LegBR"), (-28.0,  14.8, 52.0))
        _upgrade_enemy_hp_bar_in_bp(bp_dog, sm_hp_frm, sm_hp_fil, mi_steel, mi_black, mi_hp)
        bu.compile_and_save_bp(bp_dog)

    # 4. Refrescar in-place Llave, Drops, Brechas y Caja Militar
    for bp_path, pairs in [
        ("/Game/Blueprints/Interactables/BP_RoomKey",      [("KeyVisualMesh_BlenderReady", "SM_RoomKey")]),
        ("/Game/Blueprints/Interactables/BP_SpawnWindow",  [("BreachBodyMesh", "SM_SpawnBreach"), ("BreachGateMesh", "SM_BreachGate")]),
        ("/Game/Blueprints/Interactables/BP_WeaponLocker", [("CrateBodyMesh", "SM_WeaponCrate_Body"), ("CrateLidMesh", "SM_WeaponCrate_Lid")]),
        ("/Game/Blueprints/Pickups/BP_Drop_Medkit",        [("DropVisualMesh", "SM_Drop_Medkit")]),
        ("/Game/Blueprints/Pickups/BP_Drop_Shield",        [("DropVisualMesh", "SM_Drop_Shield")]),
        ("/Game/Blueprints/Pickups/BP_Drop_Ammo",          [("DropVisualMesh", "SM_Drop_Ammo")]),
        ("/Game/Blueprints/Pickups/BP_Drop_Points",        [("DropVisualMesh", "SM_Drop_Points")]),
    ]:
        bpo = eal.load_asset(bp_path)
        if not bpo:
            continue
        for cname, mname in pairs:
            _, sc = bu.find_subobject_by_name(bpo, cname)
            if sc and lm(mname):
                sc.set_editor_property("static_mesh", lm(mname))
        bu.compile_and_save_bp(bpo)

    # 5. Recompilar HUD mejorado (WBP_HUD con rastro de dano y escudo hexagonal HD)
    v3_ui_menus.build_v3_hud(zlog_fn=zlog)
    zlog("[Phase 2 Blueprints & HUD] Todos los Blueprints articulados, drops y WBP_HUD compilados y guardados.")


def _sync_level_ballistics_and_alt_spawners(zlog):
    map_path = "/Game/FirstPerson/Lvl_FirstPerson"
    if not eal.does_asset_exist(map_path):
        zlog(f"[WARN] No existe {map_path}")
        return
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    ew = ues.get_editor_world() if ues else None
    if not ew or "Lvl_FirstPerson" not in ew.get_name():
        unreal.EditorLoadingAndSavingUtils.load_map(map_path)

    # Limpiar pools o spawns alternativos previos para evitar duplicados
    cleanup_prefixes = ("Pool_BulletTracer_", "Pool_ShellCasing_", "Pool_ImpactBlood_", "Pool_ImpactSpark_", "AltSpawn_")
    cleanup_tags = {"ZompickPoolTracer", "ZompickPoolShell", "ZompickPoolImpactBlood", "ZompickPoolImpactSpark", "ZompickAltSpawn"}
    removed = 0
    for act in list(actor_sub.get_all_level_actors()):
        if not act:
            continue
        lbl = str(act.get_actor_label())
        tgs = {str(t) for t in act.get_editor_property("tags")}
        if lbl.startswith(cleanup_prefixes) or (tgs & cleanup_tags):
            actor_sub.destroy_actor(act)
            removed += 1

    def _spawn_sm_pool(prefix, tag_name, sm_name, count, row_y):
        sm = eal.load_asset(f"/Game/Models/{sm_name}")
        if not sm:
            return 0
        created = 0
        for i in range(count):
            loc = unreal.Vector(-950.0 + (i % 10) * 95.0, row_y - (i // 10) * 95.0, -820.0)
            a = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, loc, unreal.Rotator(0.0, 0.0, 0.0))
            if not a:
                continue
            a.set_actor_label(f"{prefix}_{i+1:02d}")
            a.set_folder_path("Zompick_Map/Pools_Runtime")
            smc = a.get_editor_property("static_mesh_component")
            if smc:
                smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
                smc.set_static_mesh(sm)
                smc.set_collision_profile_name("NoCollision")
                smc.set_editor_property("cast_shadow", False)
            a.set_editor_property("tags", [unreal.Name(tag_name)])
            a.set_actor_hidden_in_game(True)
            a.set_actor_enable_collision(False)
            created += 1
        return created

    n_tr = _spawn_sm_pool("Pool_BulletTracer", "ZompickPoolTracer", "SM_FX_BulletTracer", 22, -960.0)
    n_sh = _spawn_sm_pool("Pool_ShellCasing",  "ZompickPoolShell",  "SM_FX_ShellCasing",  18, -1180.0)
    n_bl = _spawn_sm_pool("Pool_ImpactBlood",  "ZompickPoolImpactBlood", "SM_FX_ImpactBlood", 16, -1400.0)
    n_sp = _spawn_sm_pool("Pool_ImpactSpark",  "ZompickPoolImpactSpark", "SM_FX_ImpactSpark", 16, -1620.0)

    # Colocar Alcantarillas de Suelo (FLOOR_GRATE) y Ductos de Techo (CEILING_VENT) en las 5 Salas!
    sm_grate = eal.load_asset("/Game/Models/SM_Spawn_FloorGrate")
    sm_vent = eal.load_asset("/Game/Models/SM_Spawn_CeilingVent")
    alt_specs = [
        # (room_idx, kind, x, y, z, yaw)
        (1, "FLOOR_GRATE",   140.0, -340.0,   1.0,  35.0),
        (1, "FLOOR_GRATE",   420.0,  340.0,   1.0, -50.0),
        (1, "CEILING_VENT", -150.0,  240.0, 518.0,   0.0),
        (2, "FLOOR_GRATE",  1780.0, -420.0,   1.0,  20.0),
        (2, "FLOOR_GRATE",  2620.0,  420.0,   1.0, -40.0),
        (2, "CEILING_VENT", 2200.0, -260.0, 518.0,  90.0),
        (3, "FLOOR_GRATE",  4060.0,  430.0,   1.0, -30.0),
        (3, "FLOOR_GRATE",  4940.0, -430.0,   1.0,  45.0),
        (3, "CEILING_VENT", 4500.0,  300.0, 518.0,   0.0),
        (4, "FLOOR_GRATE",  6280.0, -370.0,   1.0,  15.0),
        (4, "FLOOR_GRATE",  7120.0,  370.0,   1.0, -25.0),
        (4, "CEILING_VENT", 6700.0, -240.0, 518.0,  90.0),
        (5, "FLOOR_GRATE",  8560.0, -560.0,   1.0,  30.0),
        (5, "FLOOR_GRATE",  8560.0,  560.0,   1.0, -30.0),
    ]
    n_alt = 0
    for idx_a, (r_idx, skind, ax, ay, az, ayaw) in enumerate(alt_specs, start=1):
        sm_use = sm_grate if skind == "FLOOR_GRATE" else sm_vent
        if not sm_use:
            continue
        act = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(ax, ay, az), unreal.Rotator(0.0, 0.0, ayaw))
        if not act:
            continue
        act.set_actor_label(f"AltSpawn_R{r_idx}_{skind}_{idx_a:02d}")
        act.set_folder_path(f"Zompick_Map/Room_{r_idx}_Spawns")
        smc = act.get_editor_property("static_mesh_component")
        if smc:
            smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            smc.set_static_mesh(sm_use)
            smc.set_collision_profile_name("NoCollision")
            smc.set_editor_property("cast_shadow", False)
        act.set_editor_property("tags", [
            unreal.Name("ZompickAltSpawn"),
            unreal.Name(f"Room:{r_idx}"),
            unreal.Name(f"SpawnKind:{skind}"),
        ])
        n_alt += 1

    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    zlog(f"[Lvl_FirstPerson] Pools 3D sincronizados (Tracers={n_tr}, Shells={n_sh}, Blood={n_bl}, Sparks={n_sp}, AltSpawns={n_alt}, limpios={removed}).")


def run_all():
    zlog = unreal.log
    zlog("=== [FASE 2 AAA 1/5] Importando Texturas PBR 2K de Salas, Objetos y UI HD ===")
    v3_setup.step_v3_textures_and_audio(zlog_fn=zlog)

    zlog("=== [FASE 2 AAA 2/5] Compilando Shaders PBR 2K de Salas (ORMTex) y 69 Material Instances ===")
    v2_setup.step_materials(zlog_fn=zlog)
    v2_setup.step_materials_missing(zlog_fn=zlog)
    v3_setup.step_v3_materials(zlog_fn=zlog)

    zlog(f"=== [FASE 2 AAA 3/5] Importando {len(CREATURE_RIG_MODELS)} Mallas de Variantes de Zombis y Perros Articulados ===")
    v2_setup.step_models(CREATURE_RIG_MODELS, zlog_fn=zlog)

    zlog(f"=== [FASE 2 AAA 4/5] Importando {len(GAMEPLAY_AND_PROPS_MODELS)} Mallas FPS, Balas 3D, Llave, Drops y Brechas ===")
    v2_setup.step_models(GAMEPLAY_AND_PROPS_MODELS, zlog_fn=zlog)

    zlog("=== [FASE 2 AAA 5/5] Actualizando Blueprints Articulados, WBP_HUD y Pools/Spawns Variados en Lvl_FirstPerson ===")
    _update_all_phase2_blueprints(zlog)
    _sync_level_ballistics_and_alt_spawners(zlog)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    zlog("=== INTEGRACION FASE 2 AAA COMPLETADA Y GUARDADA EXITOSAMENTE ===")


if __name__ == "__main__":
    run_all()
