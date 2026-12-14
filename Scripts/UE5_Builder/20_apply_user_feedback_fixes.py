# -*- coding: utf-8 -*-
"""
20_apply_user_feedback_fixes.py
Aplica en Unreal Engine 5.7 las 4 correcciones visuales y de jugabilidad solicitadas por el usuario:
1. Recompila todas las Material Instances 2K PBR (lentes de mira oscuras ahumadas en lugar de hexagono azul opaco;
   guantes FPS, sangre, madera y zombis con Metallic=0.0 mate para eliminar por completo el aspecto cromo/mercurio!).
2. Reimporta la Caja Militar Clasica con Signos de Interrogacion '? ? ?' (SM_WeaponCrate_Body + SM_WeaponCrate_Lid)
   y reasigna materiales exactos en TODAS las StaticMeshes de /Game/Models/ (corrigiendo los slots que habian caido
   en fallback de acero brillante MI_Mat_Steel_Worn!).
3. Limpia MuzzleFlashMesh_BlenderReady en BP_ZompickCharacter (static_mesh=None, oculto) eliminando para siempre la
   estrella amarilla que aparecia frente al cuchillo, y actualiza BP_WeaponLocker y WBP_HUD (nueva tarjeta visual de 4 barras).
4. Limpia los pools de impactos/humo/decals solidos innecesarios en Lvl_FirstPerson y guarda todo!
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


def _rebind_all_static_mesh_materials(zlog):
    """Recorre todas las StaticMeshes en /Game/Models y enlaza cada slot a su MI_ exacta (cero fallback a metal cromo!)."""
    ue_mats = {}
    for asset_p in eal.list_assets("/Game/Materials", recursive=False, include_folder=False):
        pkg_name = str(asset_p).split(".")[0]
        short_n = pkg_name.rsplit("/", 1)[-1]
        if short_n.startswith("MI_"):
            mi_obj = eal.load_asset(pkg_name)
            if mi_obj:
                ue_mats[short_n[3:]] = mi_obj
    mats_sorted = sorted(ue_mats.items(), key=lambda kv: -len(kv[0]))

    fixed_count = 0
    for sm_asset_p in eal.list_assets("/Game/Models", recursive=False, include_folder=False):
        pkg = str(sm_asset_p).split(".")[0]
        sm = eal.load_asset(pkg)
        if not sm or not isinstance(sm, unreal.StaticMesh):
            continue
        static_mats = list(sm.get_editor_property("static_materials"))
        changed = False
        for s_idx, smat in enumerate(static_mats):
            imp_str = str(smat.get_editor_property("imported_material_slot_name"))
            slot_str = imp_str if (imp_str and imp_str != "None") else str(smat.get_editor_property("material_slot_name"))
            matched = None
            for k, mi in mats_sorted:
                if slot_str == k or slot_str.startswith(k):
                    matched = mi
                    break
            if matched and smat.get_editor_property("material_interface") != matched:
                smat.set_editor_property("material_interface", matched)
                sm.set_material(s_idx, matched)
                changed = True
        if changed:
            sm.set_editor_property("static_materials", static_mats)
            eal.save_loaded_asset(sm)
            fixed_count += 1
    zlog(f"[_rebind_all_static_mesh_materials] {fixed_count} StaticMeshes actualizadas con sus materiales exactos (cero mercurio!).")


def run_all():
    zlog = unreal.log
    zlog("=== [CORRECCION FEEDBACK 1/4] Recompilando Materiales PBR Mate (Lentes oscuras, Guantes/Sangre sin cromo) ===")
    v3_setup.step_v3_materials(zlog_fn=zlog)

    zlog("=== [CORRECCION FEEDBACK 2/4] Importando Caja Militar Clasica '? ? ?' y Corrigiendo Materiales en todas las Mallas ===")
    v2_setup.step_models([
        "SM_WeaponCrate_Body", "SM_WeaponCrate_Lid",
        "SM_FirstPersonArms", "SM_FirstPersonArms_Pistol", "SM_FirstPersonArms_Knife",
    ], zlog_fn=zlog)
    _rebind_all_static_mesh_materials(zlog)

    zlog("=== [CORRECCION FEEDBACK 3/4] Limpiando Punto Amarillo en BP_ZompickCharacter, Actualizando Caja y WBP_HUD ===")
    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
    if bp_char:
        _, c_muz = bu.find_subobject_by_name(bp_char, "MuzzleFlashMesh_BlenderReady")
        if c_muz:
            c_muz.set_editor_property("static_mesh", None)
            c_muz.set_editor_property("visible", False)
            c_muz.set_editor_property("hidden_in_game", True)
        bu.compile_and_save_bp(bp_char)

    bp_loc = eal.load_asset("/Game/Blueprints/Interactables/BP_WeaponLocker")
    if bp_loc:
        _, c_body = bu.find_subobject_by_name(bp_loc, "CrateBodyMesh")
        if c_body:
            c_body.set_editor_property("static_mesh", eal.load_asset("/Game/Models/SM_WeaponCrate_Body"))
        _, c_lid = bu.find_subobject_by_name(bp_loc, "CrateLidMesh")
        if c_lid:
            c_lid.set_editor_property("static_mesh", eal.load_asset("/Game/Models/SM_WeaponCrate_Lid"))
            c_lid.set_editor_property("relative_location", unreal.Vector(-45.0, 0.0, 80.0))
        bu.compile_and_save_bp(bp_loc)

    v3_ui_menus.build_v3_hud(zlog_fn=zlog)

    zlog("=== [CORRECCION FEEDBACK 4/4] Limpiando Efectos de Impacto/Humo Solidos en Lvl_FirstPerson y Guardando ===")
    map_path = "/Game/FirstPerson/Lvl_FirstPerson"
    if eal.does_asset_exist(map_path):
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        ew = ues.get_editor_world() if ues else None
        if not ew or "Lvl_FirstPerson" not in ew.get_name():
            unreal.EditorLoadingAndSavingUtils.load_map(map_path)

        rm_prefixes = (
            "Pool_ImpactBlood_", "Pool_ImpactSpark_", "Pool_BulletHole_",
            "Pool_BloodPool_", "Pool_ScorchMark_", "Pool_SmokePuff_", "Pool_GoreChunk_",
        )
        rm_tags = {
            "ZompickPoolImpactBlood", "ZompickPoolImpactSpark", "ZompickPoolBulletHole",
            "ZompickPoolBloodPool", "ZompickPoolScorchMark", "ZompickPoolSmokePuff", "ZompickPoolGoreChunk",
        }
        removed = 0
        for act in list(actor_sub.get_all_level_actors()):
            if not act:
                continue
            lbl = str(act.get_actor_label())
            tgs = {str(t) for t in act.get_editor_property("tags")}
            if lbl.startswith(rm_prefixes) or (tgs & rm_tags):
                actor_sub.destroy_actor(act)
                removed += 1
        unreal.EditorLevelLibrary.save_current_level()
        zlog(f"[Lvl_FirstPerson] {removed} pools de impactos/humo solidos eliminados limpiamente.")

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    try:
        import zompick_runtime
        importlib.reload(zompick_runtime)
        zompick_runtime.register_runtime()
        zlog("[Runtime Hot-Reload] zompick_runtime recargado en vivo correctamente.")
    except Exception as exc:
        zlog(f"[Runtime Hot-Reload Info] {exc}")
    zlog("=== TODAS LAS CORRECCIONES DE FEEDBACK APLICADAS Y GUARDADAS EXITOSAMENTE ===")


if __name__ == "__main__":
    run_all()
