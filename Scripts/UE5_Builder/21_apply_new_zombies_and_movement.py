# -*- coding: utf-8 -*-
"""
21_apply_new_zombies_and_movement.py
Importa en vivo dentro de Unreal Engine 5.7 los 5 nuevos arquetipos expresivos de zombis (31 mallas FBX + 15 texturas 2K PBR),
actualiza materiales mate sin brillo metalico, sincroniza los pivotes anatomicos en BP_ZombieSlow / BP_ZombieFat / BP_ZombieDwarf
y en todas las instancias pooled de Lvl_FirstPerson, guarda todos los paquetes y recarga zompick_runtime en caliente!
"""
import os
import sys
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
import v2_setup
import v3_setup

importlib.reload(bu)
importlib.reload(v2_setup)
importlib.reload(v3_setup)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

ZOMBIE_HERO_PREFIXES = [
    "T_Hero_Zombie",
    "T_Hero_ZombieLab",
    "T_Hero_ZombieGuard",
    "T_Hero_ZombieFat",
    "T_Hero_ZombieDwarf",
]

ZOMBIE_MODELS = [
    "SM_ZombieSlow",
    "SM_Zombie_Body", "SM_Zombie_Head", "SM_Zombie_ArmL", "SM_Zombie_ArmR", "SM_Zombie_LegL", "SM_Zombie_LegR",
    "SM_ZombieLab_Body", "SM_ZombieLab_Head", "SM_ZombieLab_ArmL", "SM_ZombieLab_ArmR", "SM_ZombieLab_LegL", "SM_ZombieLab_LegR",
    "SM_ZombieGuard_Body", "SM_ZombieGuard_Head", "SM_ZombieGuard_ArmL", "SM_ZombieGuard_ArmR", "SM_ZombieGuard_LegL", "SM_ZombieGuard_LegR",
    "SM_ZombieFat_Body", "SM_ZombieFat_Head", "SM_ZombieFat_ArmL", "SM_ZombieFat_ArmR", "SM_ZombieFat_LegL", "SM_ZombieFat_LegR",
    "SM_ZombieDwarf_Body", "SM_ZombieDwarf_Head", "SM_ZombieDwarf_ArmL", "SM_ZombieDwarf_ArmR", "SM_ZombieDwarf_LegL", "SM_ZombieDwarf_LegR",
]


def _import_new_zombie_textures_2k(zlog):
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    tasks = []
    specs = []
    for pref in ZOMBIE_HERO_PREFIXES:
        for suf, kind in (("_D", "albedo"), ("_N", "normal"), ("_ORM", "orm")):
            aname = f"{pref}{suf}"
            fpath = os.path.join(TEX_OUT_DIR, f"{aname}.png")
            if not os.path.exists(fpath):
                continue
            t = unreal.AssetImportTask()
            t.filename = fpath
            t.destination_path = "/Game/Textures"
            t.destination_name = aname
            t.replace_existing = True
            t.automated = True
            t.save = True
            tasks.append(t)
            specs.append((aname, kind))
    if tasks:
        asset_tools.import_asset_tasks(tasks)
    for aname, kind in specs:
        tex = eal.load_asset(f"/Game/Textures/{aname}")
        if not tex:
            continue
        if kind == "normal":
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        elif kind == "orm":
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        else:
            tex.set_editor_property("srgb", True)
        eal.save_loaded_asset(tex)
    zlog(f"[Texturas 2K Zombis] {len(specs)} mapas PBR reimportados y configurados.")


def _update_zombie_blueprints_and_level_pools(zlog):
    def lm(n):
        return eal.load_asset(f"/Game/Models/{n}")

    bp_specs = [
        (
            "/Game/Blueprints/Enemies/BP_ZombieSlow", "SM_Zombie", "MI_Mat_Hero_Zombie",
            {"ZombieHeadMesh": (13.0, 0.0, 140.0), "ZombieArmL": (9.0, -21.0, 133.0), "ZombieArmR": (9.0, 21.0, 133.0), "ZombieLegL": (2.0, -11.0, 86.0), "ZombieLegR": (2.0, 11.0, 86.0)},
        ),
        (
            "/Game/Blueprints/Enemies/BP_ZombieFat", "SM_ZombieFat", "MI_Mat_Hero_ZombieFat",
            {"ZombieHeadMesh": (15.0, 0.0, 145.0), "ZombieArmL": (8.0, -33.0, 136.0), "ZombieArmR": (8.0, 33.0, 136.0), "ZombieLegL": (2.0, -17.5, 78.0), "ZombieLegR": (2.0, 17.5, 78.0)},
        ),
        (
            "/Game/Blueprints/Enemies/BP_ZombieDwarf", "SM_ZombieDwarf", "MI_Mat_Hero_ZombieDwarf",
            {"ZombieHeadMesh": (5.0, 0.0, 82.0), "ZombieArmL": (3.5, -13.5, 78.0), "ZombieArmR": (3.5, 13.5, 78.0), "ZombieLegL": (1.0, -7.5, 48.0), "ZombieLegR": (1.0, 7.5, 48.0)},
        ),
    ]
    mi_eye = eal.load_asset("/Game/Materials/MI_Mat_Zombie_Eye")

    for bp_path, pref, mi_name, jmap in bp_specs:
        bp_z = eal.load_asset(bp_path)
        mi_h = eal.load_asset(f"/Game/Materials/{mi_name}")
        if not bp_z:
            continue
        vis_h, vis_c = bu.find_subobject_by_name(bp_z, "EnemyVisualMesh_BlenderReady")
        if vis_c and lm(f"{pref}_Body"):
            vis_c.set_editor_property("static_mesh", lm(f"{pref}_Body"))
            if mi_h:
                vis_c.set_material(0, mi_h)
            if mi_eye and vis_c.get_num_materials() > 1:
                vis_c.set_material(1, mi_eye)
        p_h = vis_h if vis_h is not None else bu.get_root_handle(bp_z)
        for cname, sm_suf in (
            ("ZombieHeadMesh", "Head"),
            ("ZombieArmL",     "ArmL"),
            ("ZombieArmR",     "ArmR"),
            ("ZombieLegL",     "LegL"),
            ("ZombieLegR",     "LegR"),
        ):
            _, sub_c = bu.find_subobject_by_name(bp_z, cname)
            if not sub_c:
                _, sub_c = bu.add_component_to_blueprint(bp_z, unreal.StaticMeshComponent, cname, p_h)
            if sub_c:
                sub_c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
                sm_obj = lm(f"{pref}_{sm_suf}")
                if sm_obj:
                    sub_c.set_editor_property("static_mesh", sm_obj)
                if mi_h:
                    sub_c.set_material(0, mi_h)
                if mi_eye and sub_c.get_num_materials() > 1:
                    sub_c.set_material(1, mi_eye)
                jx, jy, jz = jmap[cname]
                sub_c.set_editor_property("relative_location", unreal.Vector(jx, jy, jz))
                sub_c.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
                sub_c.set_collision_profile_name("NoCollision")
                sub_c.set_editor_property("cast_shadow", True)
        bu.compile_and_save_bp(bp_z)

    # Sincronizar pivotes y mallas en todas las instancias de Zombis dentro de Lvl_FirstPerson
    synced_actors = 0
    for act in list(actor_sub.get_all_level_actors()):
        if not act:
            continue
        cls_n = act.get_class().get_name()
        if "BP_ZombieFat" in cls_n:
            jmap = bp_specs[1][3]
        elif "BP_ZombieDwarf" in cls_n:
            jmap = bp_specs[2][3]
        elif "BP_ZombieSlow" in cls_n:
            jmap = bp_specs[0][3]
        else:
            continue
        for smc in act.get_components_by_class(unreal.StaticMeshComponent):
            cn = smc.get_name()
            for jk, (jx, jy, jz) in jmap.items():
                if jk in cn:
                    smc.set_relative_location(unreal.Vector(jx, jy, jz), False, False)
                    smc.set_editor_property("override_materials", [])
                    break
            if "EnemyVisualMesh" in cn:
                smc.set_editor_property("override_materials", [])
        synced_actors += 1

    unreal.EditorLevelLibrary.save_current_level()
    zlog(f"[Blueprints y Pools] 3 Blueprints de Zombis compilados y {synced_actors} actores sincronizados en Lvl_FirstPerson.")


def run_all():
    zlog = globals().get("zlog", unreal.log)
    zlog("=== [ZOMBIS NUEVOS 1/4] Importando 15 Texturas 2K PBR de los 5 Arquetipos ===")
    _import_new_zombie_textures_2k(zlog)

    zlog("=== [ZOMBIS NUEVOS 2/4] Actualizando Materiales PBR Mate (Cero Mercurio) ===")
    v3_setup.step_v3_materials(zlog_fn=zlog)

    zlog(f"=== [ZOMBIS NUEVOS 3/4] Importando {len(ZOMBIE_MODELS)} Mallas FBX Esculpidas ===")
    v2_setup.step_models(ZOMBIE_MODELS, zlog_fn=zlog)

    zlog("=== [ZOMBIS NUEVOS 4/4] Actualizando Blueprints, Pivotes y Recargando Motor de Movimiento ===")
    _update_zombie_blueprints_and_level_pools(zlog)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

    import zompick_runtime
    importlib.reload(zompick_runtime)
    zompick_runtime.register_runtime()
    zlog("=== NUEVOS ZOMBIS Y LOCOMOCION ORGANICA ACTIVOS EN VIVO ===")


if __name__ == "__main__":
    run_all()
