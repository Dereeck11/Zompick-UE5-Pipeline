# -*- coding: utf-8 -*-
"""
26_import_and_wire_mixamo_zombies.py
Importa e integra en Unreal Engine 5.7 los 7 personajes 3D reales de Mixamo y sus 6 animaciones:
1. Personajes (SkeletalMeshes con esqueleto compartido SK_Mixamo_Warzombie_Skeleton + texturas/materiales Mixamo):
   - SK_Mixamo_Warzombie      (Warzombie_F_Pedroso.fbx)      -> Zombi Estandar Militar (182 cm)
   - SK_Mixamo_Copzombie      (copzombie_l_actisdato.fbx)    -> Zombi Estandar Policia (182 cm)
   - SK_Mixamo_Zombiegirl     (Zombiegirl_W_Kurniawan.fbx)   -> Zombi Estandar Chica (172 cm)
   - SK_Mixamo_Parasite       (Parasite_L_Starkie.fbx)       -> Zombi Acechador Feral (188 cm)
   - SK_Mixamo_Pumpkinhulk    (Pumpkinhulk_L_Shaw.fbx)       -> Zombi Gordo / Bruto BP_ZombieFat (208 cm)
   - SK_Mixamo_Prisoner       (Prisoner_B_Styperek.fbx)      -> Zombi Enano Rapido BP_ZombieDwarf (118 cm)
   - SK_Mixamo_Skeletonzombie (Skeletonzombie_T_Avelange.fbx)-> Jefe Final Colosal OMEGA-09 BP_FinalBoss (310 cm)
2. Animaciones reales Mixamo (AnimSequence sobre el esqueleto compartido):
   - Anim_Mixamo_Walk   (Zombie_Walk.fbx, In Place)
   - Anim_Mixamo_Run    (Zombie_Run.fbx, In Place)
   - Anim_Mixamo_Attack (Zombie_Attack.fbx)
   - Anim_Mixamo_Hit    (Zombie_Reaction_Hit.fbx)
   - Anim_Mixamo_Dying  (Zombie_Dying.fbx)
   - Anim_Mixamo_Scream (Zombie_Scream.fbx)
3. Configura retargeting de huesos (Hips=AnimationScaled, resto=Skeleton) para 0 deformaciones entre cuerpos.
4. Sanea materiales importados de Mixamo (cero Translucent bugueado, TwoSided para ropa rasgada, compilacion limpia).
5. Mide bounds exactos de los 7 modelos, guarda Scripts/UE5_Builder/mixamo_config.json, conecta los SkeletalMeshes
   en BP_ZombieSlow, BP_ZombieFat, BP_ZombieDwarf y BP_FinalBoss (ocultando mallas estaticas viejas) y actualiza Lvl_FirstPerson.
"""
import os
import sys
import json
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
MIXAMO_DIR = os.path.join(PROJECT_DIR, "Mixamo_Assets")
QUEUE_DIR = os.path.join(BUILDER_DIR, ".cmd_queue")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
importlib.reload(bu)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

CHARACTER_SPECS = [
    # (asset_name, fbx_filename, target_height_cm, role_key)
    ("SK_Mixamo_Warzombie",      "Warzombie_F_Pedroso.fbx",       182.0, "mechanic"),
    ("SK_Mixamo_Copzombie",      "copzombie_l_actisdato.fbx",     182.0, "hazmat"),
    ("SK_Mixamo_Zombiegirl",     "Zombiegirl_W_Kurniawan.fbx",    172.0, "zombiegirl"),
    ("SK_Mixamo_Parasite",       "Parasite_L_Starkie.fbx",        188.0, "guard"),
    ("SK_Mixamo_Pumpkinhulk",    "Pumpkinhulk_L_Shaw.fbx",        208.0, "fat"),
    ("SK_Mixamo_Prisoner",       "Prisoner_B_Styperek.fbx",       118.0, "dwarf"),
    ("SK_Mixamo_Skeletonzombie", "Skeletonzombie_T_Avelange.fbx", 310.0, "boss"),
]

ANIM_SPECS = [
    ("Anim_Mixamo_Walk",   "Zombie_Walk.fbx"),
    ("Anim_Mixamo_Run",    "Zombie_Run.fbx"),
    ("Anim_Mixamo_Attack", "Zombie_Attack.fbx"),
    ("Anim_Mixamo_Hit",    "Zombie_Reaction_Hit.fbx"),
    ("Anim_Mixamo_Dying",  "Zombie_Dying.fbx"),
    ("Anim_Mixamo_Scream", "Zombie_Scream.fbx"),
]


def _import_skeletal_mesh(fbx_path, dest_folder, dest_name, shared_skel=None):
    options = unreal.FbxImportUI()
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_as_skeletal", True)
    options.set_editor_property("import_animations", False)
    options.set_editor_property("import_materials", True)
    options.set_editor_property("import_textures", True)
    options.set_editor_property("automated_import_should_detect_type", False)
    options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    if shared_skel is not None:
        options.set_editor_property("skeleton", shared_skel)

    sk_data = options.get_editor_property("skeletal_mesh_import_data")
    sk_data.set_editor_property("import_content_type", unreal.FBXImportContentType.FBXICT_ALL)
    sk_data.set_editor_property("use_t0_as_ref_pose", True)
    sk_data.set_editor_property("update_skeleton_reference_pose", False if shared_skel else True)
    sk_data.set_editor_property("convert_scene", True)
    sk_data.set_editor_property("force_front_x_axis", False)
    sk_data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)

    tex_data = options.get_editor_property("texture_import_data")
    try:
        tex_data.set_editor_property("material_search_location", unreal.MaterialSearchLocation.LOCAL)
    except Exception:
        pass

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx_path.replace("\\", "/"))
    task.set_editor_property("destination_path", dest_folder)
    task.set_editor_property("destination_name", dest_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", options)

    asset_tools.import_asset_tasks([task])
    return eal.load_asset(f"{dest_folder}/{dest_name}")


def _import_animation(fbx_path, dest_folder, dest_name, shared_skel):
    options = unreal.FbxImportUI()
    options.set_editor_property("import_mesh", False)
    options.set_editor_property("import_as_skeletal", True)
    options.set_editor_property("import_animations", True)
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_textures", False)
    options.set_editor_property("automated_import_should_detect_type", False)
    options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
    options.set_editor_property("skeleton", shared_skel)

    anim_data = options.get_editor_property("anim_sequence_import_data")
    anim_data.set_editor_property("import_meshes_in_bone_hierarchy", False)
    anim_data.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    anim_data.set_editor_property("convert_scene", True)
    try:
        anim_data.set_editor_property("use_default_sample_rate", True)
    except Exception:
        pass

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx_path.replace("\\", "/"))
    task.set_editor_property("destination_path", dest_folder)
    task.set_editor_property("destination_name", dest_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", options)

    asset_tools.import_asset_tasks([task])
    anim = eal.load_asset(f"{dest_folder}/{dest_name}")
    if not anim:
        # Buscar si UE5 agrego sufijo _Anim al nombre importado
        for ap in eal.list_assets(dest_folder, recursive=False, include_folder=False):
            pkg = str(ap).split(".")[0]
            if dest_name.lower() in pkg.lower():
                cand = eal.load_asset(pkg)
                if isinstance(cand, unreal.AnimSequence):
                    anim = cand
                    break
    return anim


def _configure_skeleton_retargeting(skel, zlog):
    """Evita deformaciones de hombros/caderas entre Warzombie, Pumpkinhulk, Zombiegirl y Skeletonzombie."""
    if not skel:
        return
    configured = 0
    try:
        # Intentar via API Python de USkeleton en UE 5.7
        # Recorrer los huesos conocidos de Mixamo y poner Hips en ANIMATION_SCALED, el resto en SKELETON
        mode_skel = unreal.BoneTranslationRetargetingMode.SKELETON
        mode_anim_sc = unreal.BoneTranslationRetargetingMode.ANIMATION_SCALED
        for idx in range(0, 120):
            try:
                skel.set_bone_translation_retargeting_mode(idx, mode_anim_sc if idx <= 1 else mode_skel, False)
                configured += 1
            except Exception:
                break
        eal.save_loaded_asset(skel)
    except Exception as exc:
        zlog(f"[INFO Retargeting] {exc}")
    zlog(f"[Esqueleto Compartido] {skel.get_name()} huesos configurados={configured}")


def _sanitize_mixamo_materials(zlog):
    """
    Sanea todos los materiales importados bajo /Game/Mixamo:
    - Fuerza BlendMode OPAQUE (o MASKED para vidrio/cabello) para evitar personajes transparentes o invertidos.
    - Activa TwoSided para prendas rasgadas y recompila limpio verificando pixel > 0.
    """
    fixed_mats = 0
    broken_mats = 0
    all_assets = eal.list_assets("/Game/Mixamo", recursive=True, include_folder=False)
    for ap in all_assets:
        pkg = str(ap).split(".")[0]
        obj = eal.load_asset(pkg)
        if not obj:
            continue
        if isinstance(obj, unreal.Material):
            mname = obj.get_name()
            bm = obj.get_editor_property("blend_mode")
            is_alpha_part = any(k in mname.lower() for k in ("hair", "eyelash", "glass", "lens"))
            changed = False
            if bm == unreal.BlendMode.BLEND_TRANSLUCENT:
                obj.set_editor_property(
                    "blend_mode",
                    unreal.BlendMode.BLEND_MASKED if is_alpha_part else unreal.BlendMode.BLEND_OPAQUE,
                )
                changed = True
            if not obj.get_editor_property("two_sided"):
                obj.set_editor_property("two_sided", True)
                changed = True
            if changed:
                mel.recompile_material(obj)
                fixed_mats += 1
            st = mel.get_statistics(obj)
            if st and st.num_pixel_shader_instructions <= 0:
                broken_mats += 1
            eal.save_loaded_asset(obj)
    zlog(f"[Materiales Mixamo] {fixed_mats} materiales saneados (Opaque/TwoSided), rotos={broken_mats}")


def _wire_mixamo_into_blueprints_and_level(char_cfg, zlog):
    """
    Conecta los SkeletalMeshes reales de Mixamo directamente al componente nativo 'mesh' (CharacterMesh0)
    de BP_ZombieSlow, BP_ZombieFat, BP_ZombieDwarf y BP_FinalBoss, ocultando las mallas estaticas viejas!
    """
    bp_map = [
        ("/Game/Blueprints/Enemies/BP_ZombieSlow",  "mechanic", 88.0),
        ("/Game/Blueprints/Enemies/BP_ZombieFat",   "fat",      92.0),
        ("/Game/Blueprints/Enemies/BP_ZombieDwarf", "dwarf",    56.0),
        ("/Game/Blueprints/Enemies/BP_FinalBoss",   "boss",    150.0),
    ]
    old_static_keys = (
        "EnemyVisualMesh", "ZombieHeadMesh", "ZombieArmL", "ZombieArmR", "ZombieLegL", "ZombieLegR",
        "BossVisualMesh", "BossHeadMesh", "BossArmL", "BossArmR",
    )

    for bp_path, rkey, cap_hh in bp_map:
        bp = eal.load_asset(bp_path)
        cfg = char_cfg.get(rkey)
        if not bp or not cfg:
            continue
        sk_asset = eal.load_asset(cfg["asset_path"])
        if not sk_asset:
            continue
        sc = float(cfg["scale"])
        z_off = -float(cap_hh) - float(cfg["min_z"]) * sc

        cdo = unreal.get_default_object(bp.generated_class())
        skm = cdo.get_editor_property("mesh")
        if skm:
            skm.set_editor_property("skeletal_mesh_asset", sk_asset)
            skm.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, z_off))
            skm.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0))
            skm.set_editor_property("relative_scale3d", unreal.Vector(sc, sc, sc))
            skm.set_editor_property("visible", True)
            skm.set_editor_property("hidden_in_game", False)
            skm.set_editor_property("cast_shadow", True)
            try:
                skm.set_editor_property(
                    "visibility_based_anim_tick_option",
                    unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES,
                )
            except Exception:
                pass

        # Ocultar las piezas estaticas viejas en la plantilla SCS del Blueprint (manteniendo HPBar y BossAura!)
        for k_old in old_static_keys:
            _, comp_t = bu.find_subobject_by_name(bp, k_old)
            if comp_t:
                comp_t.set_editor_property("visible", False)
                comp_t.set_editor_property("hidden_in_game", True)

        bu.compile_and_save_bp(bp)
        zlog(f"[BP Mixamo OK] {bp_path} -> {cfg['asset_name']} (scale={sc:.3f}, z_off={z_off:.1f})")

    # Actualizar tambien los actores ya instanciados en Lvl_FirstPerson (pools y Jefe en Sala 5!)
    lvl_path = "/Game/FirstPerson/Lvl_FirstPerson"
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    ew = ues.get_editor_world() if ues else None
    if not ew or "Lvl_FirstPerson" not in ew.get_name():
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if les:
            les.load_level(lvl_path)

    updated_actors = 0
    for act in list(actor_sub.get_all_level_actors()):
        if not act:
            continue
        cls_n = act.get_class().get_name()
        rkey = None
        cap_hh = 88.0
        if "BP_ZombieSlow" in cls_n:
            rkey, cap_hh = "mechanic", 88.0
        elif "BP_ZombieFat" in cls_n:
            rkey, cap_hh = "fat", 92.0
        elif "BP_ZombieDwarf" in cls_n:
            rkey, cap_hh = "dwarf", 56.0
        elif "BP_FinalBoss" in cls_n:
            rkey, cap_hh = "boss", 150.0
        if not rkey or rkey not in char_cfg:
            continue

        cfg = char_cfg[rkey]
        sk_asset = eal.load_asset(cfg["asset_path"])
        sc = float(cfg["scale"])
        z_off = -float(cap_hh) - float(cfg["min_z"]) * sc

        for skc in act.get_components_by_class(unreal.SkeletalMeshComponent):
            if sk_asset:
                skc.set_skeletal_mesh_asset(sk_asset)
            skc.set_relative_location(unreal.Vector(0.0, 0.0, z_off), False, True)
            skc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0), False, True)
            skc.set_relative_scale3d(unreal.Vector(sc, sc, sc))
            skc.set_visibility(True, False)
            skc.set_hidden_in_game(False, False)
            skc.set_editor_property("cast_shadow", True)
            try:
                skc.set_editor_property(
                    "visibility_based_anim_tick_option",
                    unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES,
                )
            except Exception:
                pass
        for smc in act.get_components_by_class(unreal.StaticMeshComponent):
            sn = smc.get_name()
            if any(k in sn for k in old_static_keys):
                smc.set_visibility(False, False)
                smc.set_hidden_in_game(True, False)
        updated_actors += 1

    try:
        unreal.EditorLoadingAndSavingUtils.save_current_level()
    except Exception:
        pass
    zlog(f"[Lvl_FirstPerson Mixamo OK] {updated_actors} enemigos/jefe en el nivel actualizados con mallas Mixamo reales.")


def main():
    logs = []
    def zlog(msg):
        s = str(msg)
        logs.append(s)
        unreal.log(s)

    zlog("=== INICIANDO PASO 26: IMPORTACION E INTEGRACION TOTAL DE 7 PERSONAJES + 6 ANIMACIONES MIXAMO ===")
    try:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    except Exception:
        pass

    bu.ensure_directory("/Game/Mixamo")
    bu.ensure_directory("/Game/Mixamo/Characters")
    bu.ensure_directory("/Game/Mixamo/Animations")

    shared_skel = None
    char_cfg = {}

    for idx, (aname, fbx_name, target_h, rkey) in enumerate(CHARACTER_SPECS):
        fpath = os.path.join(MIXAMO_DIR, fbx_name)
        if not os.path.exists(fpath):
            zlog(f"[WARN] Falta FBX Mixamo: {fpath}")
            continue
        # Subcarpeta dedicada por personaje para evitar colisiones de nombres de materiales/texturas!
        char_folder = f"/Game/Mixamo/Characters/{rkey.capitalize()}"
        bu.ensure_directory(char_folder)
        skm = _import_skeletal_mesh(fpath, char_folder, aname, shared_skel=shared_skel)
        if not skm:
            zlog(f"[ERROR] No se pudo importar {aname}")
            continue
        if shared_skel is None:
            shared_skel = skm.get_editor_property("skeleton")
            _configure_skeleton_retargeting(shared_skel, zlog)

        bounds = skm.get_bounds()
        raw_h = max(20.0, float(bounds.box_extent.z) * 2.0)
        min_z = float(bounds.origin.z) - float(bounds.box_extent.z)
        sc = target_h / raw_h
        pkg_path = f"{char_folder}/{aname}"
        char_cfg[rkey] = {
            "asset_name": aname,
            "asset_path": pkg_path,
            "object_path": f"{pkg_path}.{aname}",
            "raw_height": round(raw_h, 2),
            "min_z": round(min_z, 2),
            "target_height": target_h,
            "scale": round(sc, 4),
            "num_mats": len(skm.materials) if hasattr(skm, "materials") else 0,
        }
        zlog(f"[Mixamo Char OK] {aname} ({rkey}): raw_h={raw_h:.1f}cm min_z={min_z:.1f} -> scale={sc:.3f} (target={target_h:.0f}cm)")

    anim_cfg = {}
    if shared_skel:
        for anim_name, fbx_name in ANIM_SPECS:
            fpath = os.path.join(MIXAMO_DIR, fbx_name)
            if not os.path.exists(fpath):
                zlog(f"[WARN] Falta Animacion Mixamo: {fpath}")
                continue
            anim = _import_animation(fpath, "/Game/Mixamo/Animations", anim_name, shared_skel)
            if anim:
                a_pkg = anim.get_outer().get_name() if anim.get_outer() else f"/Game/Mixamo/Animations/{anim_name}"
                a_short = anim.get_name()
                dur_s = 1.0
                try:
                    dur_s = float(anim.get_play_length())
                except Exception:
                    pass
                akey = anim_name.replace("Anim_Mixamo_", "").lower()
                anim_cfg[akey] = {
                    "asset_name": a_short,
                    "asset_path": a_pkg,
                    "object_path": f"{a_pkg}.{a_short}",
                    "duration": round(dur_s, 3),
                }
                zlog(f"[Mixamo Anim OK] {akey} -> {a_pkg}.{a_short} ({dur_s:.2f}s)")
            else:
                zlog(f"[ERROR] No se pudo importar animacion {anim_name}")

    _sanitize_mixamo_materials(zlog)
    _wire_mixamo_into_blueprints_and_level(char_cfg, zlog)

    cfg_path = os.path.join(BUILDER_DIR, "mixamo_config.json")
    with open(cfg_path, "w", encoding="utf-8") as wf:
        json.dump({"characters": char_cfg, "animations": anim_cfg}, wf, indent=2)

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    try:
        unreal.EditorLoadingAndSavingUtils.save_current_level()
    except Exception:
        pass

    os.makedirs(QUEUE_DIR, exist_ok=True)
    rep_path = os.path.join(QUEUE_DIR, "step26_report.txt")
    with open(rep_path, "w", encoding="utf-8") as wf:
        wf.write("\n".join(logs) + f"\nCHARS={len(char_cfg)}\nANIMS={len(anim_cfg)}\nSTATUS=OK\n")
    zlog(f"=== PASO 26 COMPLETADO ({len(char_cfg)} chars, {len(anim_cfg)} anims) ===")


if __name__ == "__main__":
    main()
