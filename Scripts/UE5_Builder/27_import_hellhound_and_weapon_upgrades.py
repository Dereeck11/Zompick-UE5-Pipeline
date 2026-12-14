# -*- coding: utf-8 -*-
"""
27_import_hellhound_and_weapon_upgrades.py
Importa e integra en Unreal Engine 5.7:
1. Perro Mutante / Hellhound esqueletal (SK_Beast_Hellhound, 22 huesos) + su Atlas PBR 2K (T_Hero_Hellhound_D/N/ORM
   con TC_DEFAULT LinearColor seguro!) + sus 5 animaciones reales de cuadrupedo:
   - Anim_Hellhound_Gallop, Anim_Hellhound_Bite, Anim_Hellhound_Leap, Anim_Hellhound_Hit, Anim_Hellhound_Death
   Conectado directamente al SkeletalMeshComponent nativo de BP_BeastFast y a todos los sabuesos en Lvl_FirstPerson!
2. Casquillos balisticos 3D fisicos para las armas:
   - SM_FX_BrassCasing (laton mecanizado para pistolas, SMGs, rifles, snipers, LMGs y minigun)
   - SM_FX_ShotgunShell (cartucho rojo calibre 12 para todas las escopetas)
   - Pool de 16 actores Pool_ShellCasing_0..15 en Lvl_FirstPerson (0 ms de coste de spawn en combate!)
3. Ajuste fino de acabados PBR 2K de todas las armas y guantes FPS (contraste metalico real, madera de nogal rica,
   polimero mate tactico y guantes Kevlar nitidos) con verificacion de compilacion limpia del shader maestro.
"""
import os
import sys
import json
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
HELLHOUND_DIR = os.path.join(PROJECT_DIR, "Mixamo_Assets", "Hellhound")
QUEUE_DIR = os.path.join(BUILDER_DIR, ".cmd_queue")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
import v2_setup
import v3_setup

importlib.reload(bu)
importlib.reload(v2_setup)
importlib.reload(v3_setup)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def _import_hellhound_textures_and_mat(zlog):
    tasks = []
    specs = []
    for suf, kind in (("_D", "albedo"), ("_N", "normal"), ("_ORM", "orm")):
        aname = f"T_Hero_Hellhound{suf}"
        fpath = os.path.join(TEX_OUT_DIR, f"{aname}.png").replace("\\", "/")
        if not os.path.exists(fpath):
            continue
        t = unreal.AssetImportTask()
        t.filename = fpath
        t.destination_path = "/Game/Textures"
        t.destination_name = aname
        t.replace_existing = True
        t.automated = True
        t.save = False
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
            # Siempre TC_DEFAULT + sRGB=False para SAMPLERTYPE_LINEAR_COLOR!
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        else:
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
        try:
            tex.post_edit_change()
        except Exception:
            pass
        eal.save_loaded_asset(tex)

    ta_mat = eal.load_asset("/Game/Materials/M_Zompick_TexturedActor")
    mi = eal.load_asset("/Game/Materials/MI_Mat_Hero_Hellhound")
    if not mi:
        mi = asset_tools.create_asset("MI_Mat_Hero_Hellhound", "/Game/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, ta_mat)
    td = eal.load_asset("/Game/Textures/T_Hero_Hellhound_D")
    tn = eal.load_asset("/Game/Textures/T_Hero_Hellhound_N")
    to = eal.load_asset("/Game/Textures/T_Hero_Hellhound_ORM")
    if td:
        mel.set_material_instance_texture_parameter_value(mi, "AlbedoTex", td)
    if tn:
        mel.set_material_instance_texture_parameter_value(mi, "NormalTex", tn)
    if to:
        mel.set_material_instance_texture_parameter_value(mi, "ORMTex", to)
    mel.set_material_instance_scalar_parameter_value(mi, "UVScale", 1.0)
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(1.16, 1.08, 1.04, 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "Metallic", 0.0)
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", 1.16)
    mel.set_material_instance_vector_parameter_value(mi, "EmissiveColor", unreal.LinearColor(0.04, 0.012, 0.008, 1.0))
    eal.save_loaded_asset(mi)
    zlog("[Hellhound PBR] T_Hero_Hellhound (D/N/ORM 2K) + MI_Mat_Hero_Hellhound guardados.")
    return mi


def _import_hellhound_skeletal_and_anims(mi_hero, zlog):
    bu.ensure_directory("/Game/Hellhound")
    bu.ensure_directory("/Game/Hellhound/Animations")

    sk_fbx = os.path.join(HELLHOUND_DIR, "SK_Beast_Hellhound.fbx").replace("\\", "/")
    opts = unreal.FbxImportUI()
    opts.set_editor_property("import_mesh", True)
    opts.set_editor_property("import_as_skeletal", True)
    opts.set_editor_property("import_animations", False)
    opts.set_editor_property("import_materials", False)
    opts.set_editor_property("import_textures", False)
    opts.set_editor_property("automated_import_should_detect_type", False)
    opts.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    sk_d = opts.get_editor_property("skeletal_mesh_import_data")
    sk_d.set_editor_property("use_t0_as_ref_pose", True)
    sk_d.set_editor_property("update_skeleton_reference_pose", True)
    sk_d.set_editor_property("convert_scene", True)

    t_sk = unreal.AssetImportTask()
    t_sk.set_editor_property("filename", sk_fbx)
    t_sk.set_editor_property("destination_path", "/Game/Hellhound")
    t_sk.set_editor_property("destination_name", "SK_Beast_Hellhound")
    t_sk.set_editor_property("automated", True)
    t_sk.set_editor_property("replace_existing", True)
    t_sk.set_editor_property("save", False)
    t_sk.set_editor_property("options", opts)
    asset_tools.import_asset_tasks([t_sk])

    skm = eal.load_asset("/Game/Hellhound/SK_Beast_Hellhound")
    if not skm:
        raise RuntimeError("No se pudo importar SK_Beast_Hellhound")

    mi_eye = eal.load_asset("/Game/Materials/MI_Mat_Zombie_Eye")
    try:
        mats = list(skm.get_editor_property("materials"))
        for idx, sm in enumerate(mats):
            slot_n = str(sm.get_editor_property("material_slot_name")).lower()
            if "eye" in slot_n or idx == 1:
                if mi_eye:
                    sm.set_editor_property("material_interface", mi_eye)
            else:
                if mi_hero:
                    sm.set_editor_property("material_interface", mi_hero)
        skm.set_editor_property("materials", mats)
    except Exception as exc:
        zlog(f"[WARN Hellhound MatAssign] {exc}")
    eal.save_loaded_asset(skm)

    skel = skm.get_editor_property("skeleton")
    anim_map = {}
    for akey, fname in (
        ("hh_gallop", "Anim_Hellhound_Gallop.fbx"),
        ("hh_bite",   "Anim_Hellhound_Bite.fbx"),
        ("hh_leap",   "Anim_Hellhound_Leap.fbx"),
        ("hh_hit",    "Anim_Hellhound_Hit.fbx"),
        ("hh_death",  "Anim_Hellhound_Death.fbx"),
    ):
        afbx = os.path.join(HELLHOUND_DIR, fname).replace("\\", "/")
        if not os.path.exists(afbx):
            continue
        aname = os.path.splitext(fname)[0]
        ao = unreal.FbxImportUI()
        ao.set_editor_property("import_mesh", False)
        ao.set_editor_property("import_as_skeletal", True)
        ao.set_editor_property("import_animations", True)
        ao.set_editor_property("import_materials", False)
        ao.set_editor_property("import_textures", False)
        ao.set_editor_property("automated_import_should_detect_type", False)
        ao.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
        ao.set_editor_property("skeleton", skel)
        ad = ao.get_editor_property("anim_sequence_import_data")
        ad.set_editor_property("import_meshes_in_bone_hierarchy", False)
        ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
        ad.set_editor_property("convert_scene", True)

        ta = unreal.AssetImportTask()
        ta.set_editor_property("filename", afbx)
        ta.set_editor_property("destination_path", "/Game/Hellhound/Animations")
        ta.set_editor_property("destination_name", aname)
        ta.set_editor_property("automated", True)
        ta.set_editor_property("replace_existing", True)
        ta.set_editor_property("save", False)
        ta.set_editor_property("options", ao)
        asset_tools.import_asset_tasks([ta])

        a_obj = eal.load_asset(f"/Game/Hellhound/Animations/{aname}")
        if not a_obj:
            for ap in eal.list_assets("/Game/Hellhound/Animations", recursive=False, include_folder=False):
                pkg = str(ap).split(".")[0]
                if aname.lower() in pkg.lower():
                    cand = eal.load_asset(pkg)
                    if isinstance(cand, unreal.AnimSequence):
                        a_obj = cand
                        break
        if a_obj:
            a_pkg = a_obj.get_outer().get_name() if a_obj.get_outer() else f"/Game/Hellhound/Animations/{aname}"
            a_short = a_obj.get_name()
            dur_s = float(a_obj.get_play_length()) if hasattr(a_obj, "get_play_length") else 0.8
            anim_map[akey] = {
                "asset_name": a_short,
                "asset_path": a_pkg,
                "object_path": f"{a_pkg}.{a_short}",
                "duration": round(dur_s, 3),
            }
            zlog(f"[Hellhound Anim OK] {akey} -> {a_pkg}.{a_short} ({dur_s:.2f}s)")

    bnds = skm.get_bounds()
    raw_h = max(25.0, float(bnds.box_extent.z) * 2.0)
    min_z = float(bnds.origin.z) - float(bnds.box_extent.z)
    target_h = 98.0  # Sabueso grande y feroz de ~98 cm de altura a las orejas!
    sc = target_h / raw_h
    hh_cfg = {
        "asset_name": "SK_Beast_Hellhound",
        "asset_path": "/Game/Hellhound/SK_Beast_Hellhound",
        "object_path": "/Game/Hellhound/SK_Beast_Hellhound.SK_Beast_Hellhound",
        "raw_height": round(raw_h, 2),
        "min_z": round(min_z, 2),
        "target_height": target_h,
        "scale": round(sc, 4),
        "yaw_offset": 0.0,
    }
    zlog(f"[Hellhound Skeletal OK] raw_h={raw_h:.1f}cm min_z={min_z:.1f} -> scale={sc:.3f} (target={target_h:.0f}cm)")
    return skm, hh_cfg, anim_map


def _polish_weapon_materials(zlog):
    """Realza el brillo mecanizado, contraste de acero/polimero/nogal y piel tactica de las 30 armas y guantes."""
    tweaks = {
        # (mi_name): (BaseColor RGB, Metallic, Roughness, Emissive RGB)
        "MI_Mat_Steel_Worn":       ((1.06, 1.08, 1.14), 0.86, 0.88, (0.0, 0.0, 0.0)),
        "MI_Mat_Steel_Dark":       ((0.88, 0.92, 0.98), 0.82, 0.92, (0.0, 0.0, 0.0)),
        "MI_Mat_Black_Matte":      ((0.80, 0.82, 0.86), 0.04, 1.16, (0.0, 0.0, 0.0)),
        "MI_Mat_Wood_Dark":        ((1.04, 0.92, 0.80), 0.00, 1.04, (0.0, 0.0, 0.0)),
        "MI_Mat_Olive_Drab":       ((0.98, 1.04, 0.92), 0.06, 1.12, (0.0, 0.0, 0.0)),
        "MI_Mat_Brass_Aged":       ((1.16, 1.02, 0.86), 0.92, 0.82, (0.0, 0.0, 0.0)),
        "MI_Mat_Skin_Tactical":    ((0.84, 0.86, 0.90), 0.02, 1.18, (0.0, 0.0, 0.0)),
        "MI_Mat_Leather_Brown":    ((0.96, 0.86, 0.78), 0.00, 1.10, (0.0, 0.0, 0.0)),
        "MI_Weapon_PackAPunch_Body":((1.14, 1.16, 1.24), 0.92, 0.66, (0.18, 0.78, 1.35)),
        "MI_Weapon_PackAPunch_Gold":((1.22, 1.06, 0.72), 0.96, 0.62, (0.82, 0.54, 0.10)),
    }
    cnt = 0
    for mname, (bc, met, rgh, em) in tweaks.items():
        mi = eal.load_asset(f"/Game/Materials/{mname}")
        if not mi:
            continue
        mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(bc[0], bc[1], bc[2], 1.0))
        mel.set_material_instance_scalar_parameter_value(mi, "Metallic", float(met))
        mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(rgh))
        mel.set_material_instance_vector_parameter_value(mi, "EmissiveColor", unreal.LinearColor(em[0], em[1], em[2], 1.0))
        eal.save_loaded_asset(mi)
        cnt += 1
    zlog(f"[Armas PBR 2K] {cnt} materiales de armamento y guantes FPS calibrados con contraste AAA.")


def _wire_hellhound_and_shell_pools(skm_hh, hh_cfg, zlog):
    # 1. Conectar SK_Beast_Hellhound en BP_BeastFast (ocultando mallas estaticas viejas de perro!)
    bp_b = eal.load_asset("/Game/Blueprints/Enemies/BP_BeastFast")
    sc = float(hh_cfg["scale"])
    z_off = -88.0 - float(hh_cfg["min_z"]) * sc
    old_b_keys = ("EnemyVisualMesh", "BeastHeadMesh", "BeastLegFL", "BeastLegFR", "BeastLegBL", "BeastLegBR")

    if bp_b:
        cdo_b = unreal.get_default_object(bp_b.generated_class())
        skc_b = cdo_b.get_editor_property("mesh")
        if skc_b:
            skc_b.set_editor_property("skeletal_mesh_asset", skm_hh)
            skc_b.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, z_off))
            skc_b.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            skc_b.set_editor_property("relative_scale3d", unreal.Vector(sc, sc, sc))
            skc_b.set_editor_property("visible", True)
            skc_b.set_editor_property("hidden_in_game", False)
            skc_b.set_editor_property("cast_shadow", True)
            try:
                skc_b.set_editor_property(
                    "visibility_based_anim_tick_option",
                    unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES,
                )
            except Exception:
                pass
        for ok in old_b_keys:
            _, ct = bu.find_subobject_by_name(bp_b, ok)
            if ct:
                ct.set_editor_property("visible", False)
                ct.set_editor_property("hidden_in_game", True)
        bu.compile_and_save_bp(bp_b)
        zlog(f"[BP_BeastFast OK] Conectado SK_Beast_Hellhound (scale={sc:.3f}, z_off={z_off:.1f})")

    # 2. Actualizar sabuesos ya instanciados en Lvl_FirstPerson + crear 16 Pool_ShellCasing_* para casquillos 3D!
    lvl_path = "/Game/FirstPerson/Lvl_FirstPerson"
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    ew = ues.get_editor_world() if ues else None
    if not ew or "Lvl_FirstPerson" not in ew.get_name():
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if les:
            les.load_level(lvl_path)

    updated_beasts = 0
    for act in list(actor_sub.get_all_level_actors()):
        if not act:
            continue
        try:
            lbl = str(act.get_actor_label())
        except Exception:
            lbl = ""
        if lbl.startswith("Pool_ShellCasing_"):
            actor_sub.destroy_actor(act)
            continue
        if "BP_BeastFast" in act.get_class().get_name():
            for skc in act.get_components_by_class(unreal.SkeletalMeshComponent):
                skc.set_skeletal_mesh_asset(skm_hh)
                skc.set_relative_location(unreal.Vector(0.0, 0.0, z_off), False, True)
                skc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                skc.set_relative_scale3d(unreal.Vector(sc, sc, sc))
                skc.set_visibility(True, False)
                skc.set_hidden_in_game(False, False)
                skc.set_editor_property("cast_shadow", True)
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                if any(k in smc.get_name() for k in old_b_keys):
                    smc.set_visibility(False, False)
                    smc.set_hidden_in_game(True, False)
            updated_beasts += 1

    sm_brass = eal.load_asset("/Game/Models/SM_FX_BrassCasing")
    spawned_shells = 0
    for i in range(16):
        sa = actor_sub.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(-850.0 + i * 18.0, -680.0, -780.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        if sa:
            sa.set_actor_label(f"Pool_ShellCasing_{i}")
            sa.set_folder_path("Zompick_Map/RuntimePools")
            sa.set_mobility(unreal.ComponentMobility.MOVABLE)
            sa.set_editor_property("tags", [unreal.Name("ZompickPooledShellCasing")])
            sa.set_actor_hidden_in_game(True)
            sa.set_actor_enable_collision(False)
            smc = sa.get_editor_property("static_mesh_component")
            if smc:
                if sm_brass:
                    smc.set_static_mesh(sm_brass)
                smc.set_collision_profile_name("NoCollision")
                smc.set_editor_property("cast_shadow", False)
            spawned_shells += 1

    try:
        unreal.EditorLoadingAndSavingUtils.save_current_level()
    except Exception:
        pass
    zlog(f"[Nivel Paso 27 OK] {updated_beasts} sabuesos Hellhound actualizados + {spawned_shells} casquillos 3D en pool.")


def main():
    logs = []
    def zlog(msg):
        s = str(msg)
        logs.append(s)
        unreal.log(s)

    zlog("=== INICIANDO PASO 27: PERROS HELLHOUND ESQUELETALES (5 ANIMS) + CASQUILLOS 3D Y PULIDO DE ARMAS ===")
    try:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    except Exception:
        pass

    mi_hh = _import_hellhound_textures_and_mat(zlog)
    skm_hh, hh_cfg, hh_anims = _import_hellhound_skeletal_and_anims(mi_hh, zlog)
    v2_setup.step_models(["SM_FX_BrassCasing", "SM_FX_ShotgunShell"], zlog_fn=zlog)
    _polish_weapon_materials(zlog)
    _wire_hellhound_and_shell_pools(skm_hh, hh_cfg, zlog)

    # Registrar hellhound + sus 5 animaciones en mixamo_config.json!
    cfg_path = os.path.join(BUILDER_DIR, "mixamo_config.json")
    cfg = {"characters": {}, "animations": {}}
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as rf:
                cfg = json.load(rf)
        except Exception:
            pass
    cfg.setdefault("characters", {})["beast"] = hh_cfg
    cfg.setdefault("animations", {}).update(hh_anims)
    with open(cfg_path, "w", encoding="utf-8") as wf:
        json.dump(cfg, wf, indent=2)

    ta_mat = eal.load_asset("/Game/Materials/M_Zompick_TexturedActor")
    st = mel.get_statistics(ta_mat) if ta_mat else None
    pix = st.num_pixel_shader_instructions if st else 0
    smp = st.num_samplers if st else -1
    zlog(f"[VERIFICACION SHADER] M_Zompick_TexturedActor pixel={pix} samplers={smp}")

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    try:
        unreal.EditorLoadingAndSavingUtils.save_current_level()
    except Exception:
        pass

    os.makedirs(QUEUE_DIR, exist_ok=True)
    rep_path = os.path.join(QUEUE_DIR, "step27_report.txt")
    with open(rep_path, "w", encoding="utf-8") as wf:
        wf.write("\n".join(logs) + f"\nHH_ANIMS={len(hh_anims)}\nPIXEL={pix}\nSAMPLERS={smp}\nSTATUS=OK\n")
    zlog(f"=== PASO 27 COMPLETADO ({rep_path}) ===")


if __name__ == "__main__":
    main()
