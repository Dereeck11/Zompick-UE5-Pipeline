# -*- coding: utf-8 -*-
"""
17_apply_aaa_realistic_overhaul.py
Importa e integra en Unreal Engine 5.7 toda la actualizacion AAA realista 2K PBR
ACTUALIZANDO los Blueprints existentes EN EL SITIO (sin eliminarlos, preservando 100% las referencias
de los actores colocados en Lvl_FirstPerson!):
1. Texturas PBR 2K (_D, _N, _ORM) + 7 sets Hero 2K horneados en Cycles GPU + 30 iconos HD RGBA.
2. Materiales Maestros e Instancias PBR (con UVScale=1.0 en los 7 sets Hero Smart-UV).
3. Las 59 mallas StaticMesh de alta definicion con normales suaves y tangentes MikkTSpace.
4. Actualizacion in-place de BP_ZompickCharacter, BP_ZombieSlow, BP_ZombieFat, BP_ZombieDwarf,
   BP_BeastFast, BP_FinalBoss, BP_ExplosionFX y BP_BossProjectile + creacion de BP_BossMortarBomb.
5. Sincronizacion de pools de Orbes (SM_Boss_OrbProjectile) y Bombas de Mortero (SM_Boss_MortarBomb) en Lvl_FirstPerson.
"""
import os
import sys
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
TEX_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
import v2_setup
import v3_setup

importlib.reload(bu)
importlib.reload(v2_setup)
importlib.reload(v3_setup)

eal = unreal.EditorAssetLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


MODEL_BATCHES = {
    "MODELS_1": [
        "SM_PlayerCharacter", "SM_FirstPersonArms",
        "SM_Knife", "SM_Pistol", "SM_HeavyPistol", "SM_SMG", "SM_Shotgun", "SM_Rifle",
        "SM_DoubleBarrel", "SM_LMG", "SM_SniperDMR", "SM_PDW", "SM_GrenadeLauncher",
        "SM_Revolver", "SM_VectorSMG",
    ],
    "MODELS_2": [
        "SM_CombatShotgun", "SM_BurstRifle", "SM_TacticalCarbine",
        "SM_HeavySniper", "SM_Minigun", "SM_Crossbow", "SM_PlasmaRifle", "SM_RocketLauncher",
        "SM_DesertEagle", "SM_MP7", "SM_AA12", "SM_AK47", "SM_SCAR_H",
        "SM_Railgun", "SM_SawedOff", "SM_RayGun", "SM_GaussGatling",
    ],
    "MODELS_3": [
        "SM_ZombieSlow", "SM_Zombie_Body", "SM_Zombie_Head", "SM_Zombie_ArmL", "SM_Zombie_ArmR",
        "SM_ZombieFat_Body", "SM_ZombieFat_Head", "SM_ZombieFat_ArmL", "SM_ZombieFat_ArmR",
        "SM_ZombieDwarf_Body", "SM_ZombieDwarf_Head", "SM_ZombieDwarf_ArmL", "SM_ZombieDwarf_ArmR",
        "SM_BeastFast", "SM_Beast_Body", "SM_Beast_Head",
    ],
    "MODELS_4": [
        "SM_FinalBoss", "SM_Boss_Body", "SM_Boss_Head", "SM_Boss_ArmL", "SM_Boss_ArmR", "SM_Boss_FrenzyAura",
        "SM_Boss_OrbProjectile", "SM_Boss_MortarBomb",
        "SM_FX_Fireball", "SM_FX_ShockwaveRing", "SM_FX_Debris", "SM_FX_WarningRing", "SM_FX_LaserBeam",
    ],
}


def _reimport_hero_2k_textures(zlog):
    hero_prefixes = (
        "T_Hero_Boss", "T_Hero_BossOrb", "T_Hero_BossBomb",
        "T_Hero_Zombie", "T_Hero_ZombieFat", "T_Hero_ZombieDwarf", "T_Hero_Beast",
    )
    tasks = []
    specs = []
    for pref in hero_prefixes:
        for suf, kind in (("_D", "albedo"), ("_N", "normal"), ("_ORM", "orm")):
            tname = f"{pref}{suf}"
            fpath = os.path.join(TEX_DIR, f"{tname}.png").replace("\\", "/")
            if not os.path.exists(fpath):
                continue
            t = unreal.AssetImportTask()
            t.set_editor_property("filename", fpath)
            t.set_editor_property("destination_path", "/Game/Textures")
            t.set_editor_property("destination_name", tname)
            t.set_editor_property("automated", True)
            t.set_editor_property("replace_existing", True)
            t.set_editor_property("save", False)
            tasks.append(t)
            specs.append((tname, kind))
    if tasks:
        asset_tools.import_asset_tasks(tasks)
    for tname, kind in specs:
        tex = eal.load_asset(f"/Game/Textures/{tname}")
        if tex:
            if kind == "normal":
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                tex.set_editor_property("srgb", False)
            elif kind == "orm":
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
                tex.set_editor_property("srgb", False)
            else:
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
                tex.set_editor_property("srgb", True)
            tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
            tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
            eal.save_loaded_asset(tex)
    zlog(f"[Hero 2K Textures] {len(specs)} mapas _D/_N/_ORM actualizados y guardados.")


def _update_blueprints_in_place(zlog):
    """Actualiza Blueprints existentes sin borrarlos para conservar todas las instancias del nivel."""
    def lm(n):
        return eal.load_asset(f"/Game/Models/{n}")

    # 1. BP_ZompickCharacter
    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
    if bp_char:
        for comp_name, sm_name in (
            ("PlayerSuitMesh_BlenderReady", "SM_PlayerCharacter"),
            ("FirstPersonArmsMesh_BlenderReady", "SM_FirstPersonArms"),
            ("WeaponSlot1_KnifeMesh_BlenderReady", "SM_Knife"),
            ("WeaponSlot2_GunMesh_BlenderReady", "SM_Pistol"),
        ):
            _, sub_c = bu.find_subobject_by_name(bp_char, comp_name)
            sm_obj = lm(sm_name)
            if sub_c and sm_obj:
                sub_c.set_editor_property("static_mesh", sm_obj)
        bu.compile_and_save_bp(bp_char)

    # 2. Enemigos articulados y Jefe Final (refrescar referencias StaticMesh in-place)
    bp_mesh_bindings = {
        "/Game/Blueprints/Enemies/BP_ZombieSlow": [
            ("EnemyVisualMesh_BlenderReady", "SM_Zombie_Body"),
            ("ZombieHeadMesh", "SM_Zombie_Head"),
            ("ZombieArmL", "SM_Zombie_ArmL"),
            ("ZombieArmR", "SM_Zombie_ArmR"),
        ],
        "/Game/Blueprints/Enemies/BP_ZombieFat": [
            ("EnemyVisualMesh_BlenderReady", "SM_ZombieFat_Body"),
            ("ZombieHeadMesh", "SM_ZombieFat_Head"),
            ("ZombieArmL", "SM_ZombieFat_ArmL"),
            ("ZombieArmR", "SM_ZombieFat_ArmR"),
        ],
        "/Game/Blueprints/Enemies/BP_ZombieDwarf": [
            ("EnemyVisualMesh_BlenderReady", "SM_ZombieDwarf_Body"),
            ("ZombieHeadMesh", "SM_ZombieDwarf_Head"),
            ("ZombieArmL", "SM_ZombieDwarf_ArmL"),
            ("ZombieArmR", "SM_ZombieDwarf_ArmR"),
        ],
        "/Game/Blueprints/Enemies/BP_BeastFast": [
            ("EnemyVisualMesh_BlenderReady", "SM_Beast_Body"),
            ("BeastHeadMesh", "SM_Beast_Head"),
        ],
        "/Game/Blueprints/Enemies/BP_FinalBoss": [
            ("BossVisualMesh_BlenderReady", "SM_Boss_Body"),
            ("BossHeadMesh", "SM_Boss_Head"),
            ("BossArmL", "SM_Boss_ArmL"),
            ("BossArmR", "SM_Boss_ArmR"),
            ("BossFrenzyAuraMesh", "SM_Boss_FrenzyAura"),
        ],
        "/Game/Blueprints/FX/BP_ExplosionFX": [
            ("FX_CoreMesh", "SM_FX_Fireball"),
            ("FX_RingMesh", "SM_FX_ShockwaveRing"),
            ("FX_DebrisA", "SM_FX_Debris"),
            ("FX_DebrisB", "SM_FX_Debris"),
            ("FX_DebrisC", "SM_FX_Debris"),
            ("FX_DebrisD", "SM_FX_Debris"),
        ],
    }
    for bp_path, bindings in bp_mesh_bindings.items():
        bp_obj = eal.load_asset(bp_path)
        if not bp_obj:
            continue
        for cname, smname in bindings:
            _, comp = bu.find_subobject_by_name(bp_obj, cname)
            sm_asset = lm(smname)
            if comp and sm_asset:
                comp.set_editor_property("static_mesh", sm_asset)
        bu.compile_and_save_bp(bp_obj)

    # 3. Actualizar BP_BossProjectile IN-PLACE con SM_Boss_OrbProjectile (escala 1.0, luz magma calida, sin material rosa!)
    sm_orb = lm("SM_Boss_OrbProjectile")
    mi_hero_orb = eal.load_asset("/Game/Materials/MI_Mat_Hero_BossOrb")
    mi_core = eal.load_asset("/Game/Materials/MI_Mat_Boss_Core")
    bp_orb = bu.get_or_create_blueprint("/Game/Blueprints/Enemies", "BP_BossProjectile", unreal.Actor)
    if bp_orb:
        r_orb = bu.get_root_handle(bp_orb)
        h_sph, c_sph = bu.add_component_to_blueprint(bp_orb, unreal.SphereComponent, "BossProjectileCollision", r_orb)
        if c_sph:
            c_sph.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            c_sph.set_editor_property("sphere_radius", 24.0)
            c_sph.set_collision_profile_name("NoCollision")
        _, c_omesh = bu.add_component_to_blueprint(bp_orb, unreal.StaticMeshComponent, "BossProjectileMesh_BlenderReady", h_sph if h_sph else r_orb)
        if c_omesh:
            c_omesh.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            if sm_orb:
                c_omesh.set_editor_property("static_mesh", sm_orb)
            c_omesh.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
            if mi_hero_orb:
                c_omesh.set_material(0, mi_hero_orb)
            if mi_core:
                c_omesh.set_material(1, mi_core)
            c_omesh.set_collision_profile_name("NoCollision")
            c_omesh.set_editor_property("cast_shadow", False)
        _, c_olight = bu.add_component_to_blueprint(bp_orb, unreal.PointLightComponent, "BossProjectileLight", r_orb)
        if c_olight:
            c_olight.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            c_olight.set_editor_property("intensity", 2800.0)
            c_olight.set_editor_property("attenuation_radius", 360.0)
            c_olight.set_editor_property("light_color", unreal.Color(r=255, g=88, b=28, a=255))
            c_olight.set_editor_property("cast_shadows", False)
        _, c_pmov = bu.find_subobject_by_name(bp_orb, "BossProjectileMovement")
        if c_pmov:
            try:
                c_pmov.set_editor_property("initial_speed", 0.0)
                c_pmov.set_editor_property("max_speed", 0.0)
                c_pmov.set_editor_property("auto_activate", False)
            except Exception:
                pass
        cdo_orb = unreal.get_default_object(bp_orb.generated_class())
        cdo_orb.set_editor_property("initial_life_span", 0.0)
        cdo_orb.set_editor_property("tags", [unreal.Name("ZompickBossProjectile"), unreal.Name("Damage:22")])
        bu.compile_and_save_bp(bp_orb)

    # 4. Crear o actualizar BP_BossMortarBomb con SM_Boss_MortarBomb (ojiva termobarica con aletas)
    sm_bomb = lm("SM_Boss_MortarBomb")
    mi_hero_bomb = eal.load_asset("/Game/Materials/MI_Mat_Hero_BossBomb")
    bp_bmb = bu.get_or_create_blueprint("/Game/Blueprints/Enemies", "BP_BossMortarBomb", unreal.Actor)
    if bp_bmb:
        r_bmb = bu.get_root_handle(bp_bmb)
        _, c_bmesh = bu.add_component_to_blueprint(bp_bmb, unreal.StaticMeshComponent, "BossMortarMesh_BlenderReady", r_bmb)
        if c_bmesh:
            c_bmesh.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            if sm_bomb:
                c_bmesh.set_editor_property("static_mesh", sm_bomb)
            c_bmesh.set_editor_property("relative_scale3d", unreal.Vector(1.30, 1.30, 1.30))
            if mi_hero_bomb:
                c_bmesh.set_material(0, mi_hero_bomb)
            if mi_core:
                c_bmesh.set_material(1, mi_core)
            c_bmesh.set_collision_profile_name("NoCollision")
            c_bmesh.set_editor_property("cast_shadow", False)
        _, c_blight = bu.add_component_to_blueprint(bp_bmb, unreal.PointLightComponent, "BossMortarLight", r_bmb)
        if c_blight:
            c_blight.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            c_blight.set_editor_property("intensity", 3000.0)
            c_blight.set_editor_property("attenuation_radius", 380.0)
            c_blight.set_editor_property("light_color", unreal.Color(r=255, g=64, b=22, a=255))
            c_blight.set_editor_property("cast_shadows", False)
        cdo_bmb = unreal.get_default_object(bp_bmb.generated_class())
        cdo_bmb.set_editor_property("initial_life_span", 0.0)
        cdo_bmb.set_editor_property("tags", [unreal.Name("ZompickBossMortarBomb"), unreal.Name("Damage:32")])
        bu.compile_and_save_bp(bp_bmb)

    zlog("[Blueprints AAA] Jugador, 3 variantes de Zombis, Sabueso, Jefe Final, FX y 2 Proyectiles compilados y guardados.")


def _sync_boss_projectile_pools_in_level(zlog_fn):
    map_path = "/Game/FirstPerson/Lvl_FirstPerson"
    if not eal.does_asset_exist(map_path):
        zlog_fn(f"[WARN] No se encontro el mapa {map_path}")
        return

    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    ew = ues.get_editor_world() if ues else None
    if not ew or "Lvl_FirstPerson" not in ew.get_name():
        unreal.EditorLoadingAndSavingUtils.load_map(map_path)

    bp_orb = eal.load_asset("/Game/Blueprints/Enemies/BP_BossProjectile")
    bp_bomb = eal.load_asset("/Game/Blueprints/Enemies/BP_BossMortarBomb")
    pool_folder = "Zompick_Map/Pools_Runtime"
    zero_rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0)

    removed = 0
    for act in list(actor_sub.get_all_level_actors()):
        if not act:
            continue
        lbl = act.get_actor_label()
        tags = [str(t) for t in act.get_editor_property("tags")]
        if (
            lbl.startswith("Pool_Proj_BossOrb_")
            or lbl.startswith("Pool_Proj_BossBomb_")
            or "ZompickPooledBossOrb" in tags
            or "ZompickPooledBossBomb" in tags
        ):
            actor_sub.destroy_actor(act)
            removed += 1

    spawned_orbs = 0
    if bp_orb:
        for i in range(16):
            park = unreal.Vector(-950.0 + (i % 8) * 120.0, -520.0 - (i // 8) * 120.0, -780.0)
            oa = actor_sub.spawn_actor_from_class(bp_orb.generated_class(), park, zero_rot)
            if oa:
                oa.set_actor_label(f"Pool_Proj_BossOrb_{i+1:02d}")
                oa.set_folder_path(pool_folder)
                oa.set_editor_property("initial_life_span", 0.0)
                oa.set_editor_property("tags", [unreal.Name("ZompickPooledBossOrb")])
                oa.set_actor_hidden_in_game(True)
                oa.set_actor_enable_collision(False)
                spawned_orbs += 1

    spawned_bombs = 0
    if bp_bomb:
        for i in range(8):
            park = unreal.Vector(-950.0 + i * 120.0, -780.0, -780.0)
            ba = actor_sub.spawn_actor_from_class(bp_bomb.generated_class(), park, zero_rot)
            if ba:
                ba.set_actor_label(f"Pool_Proj_BossBomb_{i+1:02d}")
                ba.set_folder_path(pool_folder)
                ba.set_editor_property("initial_life_span", 0.0)
                ba.set_editor_property("tags", [unreal.Name("ZompickPooledBossBomb")])
                ba.set_actor_hidden_in_game(True)
                ba.set_actor_enable_collision(False)
                spawned_bombs += 1

    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    zlog_fn(f"[Lvl_FirstPerson] Pools sincronizados (removidos={removed}, Orbes={spawned_orbs}, BombasMortero={spawned_bombs}).")


def run_step(step_name="ALL", zlog_fn=None):
    zlog = zlog_fn or globals().get("zlog", unreal.log)

    if step_name == "FINISH_SYNC":
        zlog("=== INICIANDO SINCRONIZACION FINAL AAA (MALLAS HERO + BLUEPRINTS + NIVEL) ===")
        hero_and_fx_models = MODEL_BATCHES["MODELS_3"] + MODEL_BATCHES["MODELS_4"]
        v2_setup.step_models(hero_and_fx_models, zlog_fn=zlog)
        _update_blueprints_in_place(zlog)
        _sync_boss_projectile_pools_in_level(zlog)
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        zlog("=== INTEGRACION AAA REALISTA 2K COMPLETADA Y GUARDADA ===")
        return

    if step_name in ("ALL", "TEXTURES"):
        zlog("--- [AAA 1/7] Importando Texturas PBR 2K + 7 Hero Atlases + 30 Iconos HD ---")
        v3_setup.step_v3_textures_and_audio(zlog_fn=zlog)

    if step_name in ("ALL", "MATERIALS"):
        zlog("--- [AAA 2/7] Actualizando M_Zompick_TexturedActor y Material Instances 2K ---")
        v2_setup.step_materials_missing(zlog_fn=zlog)
        v3_setup.step_v3_materials(zlog_fn=zlog)

    for b_idx, b_key in enumerate(("MODELS_1", "MODELS_2", "MODELS_3", "MODELS_4"), start=3):
        if step_name in ("ALL", b_key):
            zlog(f"--- [AAA {b_idx}/7] Importando lote FBX {b_key} ({len(MODEL_BATCHES[b_key])} mallas suaves MikkTSpace) ---")
            v2_setup.step_models(MODEL_BATCHES[b_key], zlog_fn=zlog)

    if step_name in ("ALL", "BLUEPRINTS_AND_LEVEL"):
        zlog("--- [AAA 7/7] Actualizando Blueprints in-place, Proyectiles AAA, Nivel y Runtime ---")
        _update_blueprints_in_place(zlog)
        _sync_boss_projectile_pools_in_level(zlog)
        try:
            import zompick_runtime
            importlib.reload(zompick_runtime)
            zompick_runtime.register_runtime()
        except Exception:
            pass
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        zlog("=== INTEGRACION AAA REALISTA 2K COMPLETADA Y GUARDADA ===")


if __name__ == "__main__":
    target_step = os.environ.get("ZOMPICK_AAA_STEP") or globals().get("AAA_STEP", "ALL")
    run_step(target_step)
