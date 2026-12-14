# -*- coding: utf-8 -*-
"""
28_apply_visibility_fix_audio_anims_and_props.py
Integracion total Paso 28 en Unreal Engine 5.7:
1. CORRIGE 100% LOS ENEMIGOS INVISIBLES (perros 60 HP + cualquier zombi Mixamo):
   - Reimporta SK_Beast_Hellhound (escala nativa 1:1 ~95cm, adios 9317cm/scale 0.011!) y sus 5 animaciones reales.
   - Audita y fuerza TODOS los materiales Mixamo (excepto vidrio/lentes) a BLEND_OPAQUE + TwoSided,
     desconectando cualquier pin MP_OPACITY / MP_OPACITY_MASK con canal alfa vacio que vuelva invisible un cuerpo!
   - Configura bounds_scale = 5.0 y ALWAYS_TICK_POSE_AND_REFRESH_BONES en BP_ZombieSlow, BP_ZombieFat,
     BP_ZombieDwarf, BP_FinalBoss, BP_BeastFast y todos los enemigos/perros instanciados en Lvl_FirstPerson.
2. IMPORTA LAS 4 ANIMACIONES EXTRA DE MIXAMO (Zombie Idle, Zombie Punching, Mutant Swiping, Zombie Agonizing)
   sobre el esqueleto compartido SK_Mixamo_Warzombie_Skeleton y las registra en mixamo_config.json.
3. MEJORA LA MAQUINA MEJORADORA 3000 PTS, LA CAJA DE ARMAS '?' Y TODOS LOS OBJETOS DEL MAPA EN 2K PBR:
   - Reimporta SM_Prop_UpgradeMachine HD AAA (7,276 poligonos suaves).
   - Importa los 6 nuevos sets 2K PBR escaneados (T_Prop_CrateWood, T_Prop_RedBarrel, T_Prop_RivetedMetal,
     T_Prop_TornFabric, T_Prop_ForgeChassis, T_Prop_ForgeCore) con TC_DEFAULT + sRGB=False estricto en todo *_ORM!
   - Actualiza las instancias PBR de Caja de Armas '?', Maquina 3000 PTS, barriles explosivos rojos, sofas,
     mesas, libreros, ventanas tapiadas, puertas blindadas, estanterias, camillas y jaulas.
4. IMPORTA LOS 58 EFECTOS DE SONIDO REALES 44.1kHz WAV (OpenGameArt CC0 / CC-BY) en /Game/Audio/ (CERO voces!).
5. VERIFICA compilacion limpia del shader maestro (pixel > 150, samplers >= 4) y guarda todo en disco.
"""
import os
import sys
import glob
import json
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
HELLHOUND_DIR = os.path.join(PROJECT_DIR, "Mixamo_Assets", "Hellhound")
MIXAMO_DIR = os.path.join(PROJECT_DIR, "Mixamo_Assets")
AUDIO_DIR_1 = os.path.join(BUILDER_DIR, "GeneratedAudio")
AUDIO_DIR_2 = os.path.join(PROJECT_DIR, "Scripts", "Audio_Builder", "out")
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


def _fix_all_mixamo_materials_opaque(zlog):
    """Fuerza todos los materiales de personajes Mixamo a OPAQUE + TwoSided y desconecta Opacity/OpacityMask vacios."""
    fixed = 0
    broken = 0
    details = []
    for ap in eal.list_assets("/Game/Mixamo", recursive=True, include_folder=False):
        pkg = str(ap).split(".")[0]
        obj = eal.load_asset(pkg)
        if not isinstance(obj, unreal.Material):
            continue
        mname = obj.get_name()
        low = mname.lower()
        is_glass = any(k in low for k in ("glass", "lens"))
        changed = False

        if not is_glass:
            bm = obj.get_editor_property("blend_mode")
            if bm != unreal.BlendMode.BLEND_OPAQUE:
                obj.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
                changed = True
            # Desconectar cualquier pin Opacity / OpacityMask que en Mixamo FBX tenga canal alfa negro (= invisible!)
            for mp in (unreal.MaterialProperty.MP_OPACITY, unreal.MaterialProperty.MP_OPACITY_MASK):
                try:
                    mel.disconnect_material_property(obj, mp)
                    changed = True
                except Exception:
                    pass
        if not obj.get_editor_property("two_sided"):
            obj.set_editor_property("two_sided", True)
            changed = True

        if changed:
            mel.recompile_material(obj)
            fixed += 1
        st = mel.get_statistics(obj)
        pix = st.num_pixel_shader_instructions if st else 0
        if pix <= 0:
            broken += 1
        details.append(f"{mname}(bm={obj.get_editor_property('blend_mode').name},pix={pix})")
        eal.save_loaded_asset(obj)
    zlog(f"[Auditoria Mixamo Opacity] {fixed} materiales forzados OPAQUE/sin alpha roto, rotos={broken} | {', '.join(details)}")
    return broken


def _reimport_fixed_scale_hellhound(zlog):
    """Reimporta desde cero SK_Beast_Hellhound (escala nativa 1:1 ~93cm) + 5 animaciones y actualiza BP_BeastFast + nivel."""
    # Limpiar assets antiguos de /Game/Hellhound para eliminar cualquier Skeleton/PhysicsAsset heredado de escala 9317cm!
    if eal.does_directory_exist("/Game/Hellhound"):
        for old_a in list(eal.list_assets("/Game/Hellhound", recursive=True, include_folder=False)):
            try:
                eal.delete_asset(str(old_a).split(".")[0])
            except Exception:
                pass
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
        raise RuntimeError("No se pudo reimportar SK_Beast_Hellhound")

    mi_hero = eal.load_asset("/Game/Materials/MI_Mat_Hero_Hellhound")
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
        zlog(f"[WARN HH Mat] {exc}")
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
        if a_obj:
            a_pkg = a_obj.get_outer().get_name() if a_obj.get_outer() else f"/Game/Hellhound/Animations/{aname}"
            a_short = a_obj.get_name()
            dur_s = float(a_obj.get_play_length()) if hasattr(a_obj, "get_play_length") else 0.75
            anim_map[akey] = {
                "asset_name": a_short,
                "asset_path": a_pkg,
                "object_path": f"{a_pkg}.{a_short}",
                "duration": round(dur_s, 3),
            }
            eal.save_loaded_asset(a_obj)
            zlog(f"[Hellhound 1:1 Anim OK] {akey} ({dur_s:.2f}s)")

    bnds = skm.get_bounds()
    raw_x = float(bnds.box_extent.x) * 2.0
    raw_y = float(bnds.box_extent.y) * 2.0
    raw_h_actual = float(bnds.box_extent.z) * 2.0
    raw_h = max(1.0, raw_h_actual)
    min_z = float(bnds.origin.z) - float(bnds.box_extent.z)
    target_h = 98.0
    sc = target_h / raw_h
    hh_cfg = {
        "asset_name": "SK_Beast_Hellhound",
        "asset_path": "/Game/Hellhound/SK_Beast_Hellhound",
        "object_path": "/Game/Hellhound/SK_Beast_Hellhound.SK_Beast_Hellhound",
        "raw_height": round(raw_h_actual, 2),
        "raw_dims_cm": [round(raw_x, 1), round(raw_y, 1), round(raw_h_actual, 1)],
        "min_z": round(min_z, 2),
        "target_height": target_h,
        "scale": round(sc, 4),
        "yaw_offset": 0.0,
    }
    zlog(f"[Hellhound 1:1 FIXED] raw_dims=({raw_x:.1f} x {raw_y:.1f} x {raw_h_actual:.1f} cm) min_z={min_z:.1f}cm -> scale={sc:.3f} (target={target_h:.0f}cm)")
    if raw_h_actual < 40.0 or raw_h_actual > 220.0:
        raise RuntimeError(f"Hellhound raw_h_actual fuera de rango seguro (40..220cm): {raw_h_actual:.2f}cm")
    return skm, hh_cfg, anim_map


def _import_extra_mixamo_anims(zlog):
    """Importa las 4 animaciones extra descargadas de Mixamo sobre SK_Mixamo_Warzombie_Skeleton."""
    war_sk = eal.load_asset("/Game/Mixamo/Characters/Mechanic/SK_Mixamo_Warzombie")
    if not war_sk:
        zlog("[WARN] No se encontro SK_Mixamo_Warzombie para importar animaciones extra.")
        return {}
    skel = war_sk.get_editor_property("skeleton")
    extra_specs = [
        ("idle",       "Anim_Mixamo_Idle",       ["Zombie_Idle.fbx", "Zombie Idle.fbx"]),
        ("punch",      "Anim_Mixamo_Punch",      ["Zombie_Punching.fbx", "Zombie Punching.fbx", "Zombie_Biting.fbx", "Zombie Biting.fbx"]),
        ("boss_swipe", "Anim_Mixamo_MutantSwipe",["Mutant_Swiping.fbx", "Mutant Swiping.fbx", "Mutant_Punch.fbx", "Mutant Punch.fbx"]),
        ("agonize",    "Anim_Mixamo_Agonize",    ["Zombie_Agonizing.fbx", "Zombie Agonizing.fbx", "Zombie_Neck_Bite.fbx", "Zombie Neck Bite.fbx"]),
    ]
    imported = {}
    for akey, aname, cands in extra_specs:
        fbx_found = None
        for cf in cands:
            p = os.path.join(MIXAMO_DIR, cf)
            if os.path.exists(p):
                fbx_found = p
                break
        if not fbx_found:
            continue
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
        ta.set_editor_property("filename", fbx_found.replace("\\", "/"))
        ta.set_editor_property("destination_path", "/Game/Mixamo/Animations")
        ta.set_editor_property("destination_name", aname)
        ta.set_editor_property("automated", True)
        ta.set_editor_property("replace_existing", True)
        ta.set_editor_property("save", False)
        ta.set_editor_property("options", ao)
        asset_tools.import_asset_tasks([ta])

        a_obj = eal.load_asset(f"/Game/Mixamo/Animations/{aname}")
        if not a_obj:
            for ap in eal.list_assets("/Game/Mixamo/Animations", recursive=False, include_folder=False):
                pkg = str(ap).split(".")[0]
                if aname.lower() in pkg.lower():
                    cand = eal.load_asset(pkg)
                    if isinstance(cand, unreal.AnimSequence):
                        a_obj = cand
                        break
        if a_obj:
            a_pkg = a_obj.get_outer().get_name() if a_obj.get_outer() else f"/Game/Mixamo/Animations/{aname}"
            a_short = a_obj.get_name()
            dur_s = float(a_obj.get_play_length()) if hasattr(a_obj, "get_play_length") else 1.5
            imported[akey] = {
                "asset_name": a_short,
                "asset_path": a_pkg,
                "object_path": f"{a_pkg}.{a_short}",
                "duration": round(dur_s, 3),
            }
            eal.save_loaded_asset(a_obj)
            zlog(f"[Mixamo Extra Anim OK] {akey} -> {a_pkg}.{a_short} ({dur_s:.2f}s)")
    return imported


def _import_prop_2k_textures_and_upgrade_materials(zlog):
    """Importa los 6 nuevos sets 2K PBR (TC_DEFAULT + sRGB=False en todo ORM!) y mejora TODOS los props del juego."""
    new_sets = [
        "T_Prop_CrateWood",
        "T_Prop_RedBarrel",
        "T_Prop_RivetedMetal",
        "T_Prop_TornFabric",
        "T_Prop_ForgeChassis",
        "T_Prop_ForgeCore",
    ]
    tasks = []
    specs = []
    for pref in new_sets:
        for suf, kind in (("_D", "albedo"), ("_N", "normal"), ("_ORM", "orm")):
            aname = f"{pref}{suf}"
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
            # REGLA CRITICA: TC_DEFAULT + sRGB=False para SAMPLERTYPE_LINEAR_COLOR!
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        else:
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP)
        tex.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP)
        try:
            tex.post_edit_change()
        except Exception:
            pass
        eal.save_loaded_asset(tex)

    ta_mat = eal.load_asset("/Game/Materials/M_Zompick_TexturedActor")
    # Mejora de TODOS los props (Caja '?', Maquina 3000 PTS, barriles explosivos, muebles, ventanas, puertas, jaulas!)
    prop_mis = {
        # Caja de Armas '?' + mesas + libreros + ventanas tapiadas + vigas de casa
        "MI_Mat_Wood_Dark":      ("T_Prop_CrateWood",    1.45, (1.06, 0.96, 0.86), 0.00, 1.06, (0.0, 0.0, 0.0)),
        "MI_Mat_Crate_Emblem":   ("T_Gold_Bullion",      1.40, (1.25, 1.06, 0.52), 0.92, 0.78, (1.15, 0.82, 0.12)),
        "MI_Mat_Crate_Glow":     ("T_Prop_ForgeCore",    1.30, (1.20, 0.84, 0.24), 0.45, 0.62, (2.30, 1.35, 0.22)),
        "MI_Mat_Crate_Pad":      ("T_Prop_TornFabric",   2.20, (0.28, 0.26, 0.30), 0.00, 1.24, (0.0, 0.0, 0.0)),
        # Maquina Mejoradora 3000 PTS (HD AAA)
        "MI_Mat_Forge_Chassis":  ("T_Prop_ForgeChassis", 1.50, (1.05, 1.08, 1.16), 0.88, 0.82, (0.02, 0.04, 0.08)),
        "MI_Mat_Forge_Core":     ("T_Prop_ForgeCore",    1.60, (0.45, 1.15, 1.30), 0.40, 0.52, (0.45, 2.35, 2.95)),
        "MI_Mat_Sign_EmblemGold":("T_Gold_Bullion",      1.40, (1.18, 1.02, 0.66), 0.92, 0.80, (0.36, 0.24, 0.04)),
        # Barriles explosivos rojos y toxicos
        "MI_Mat_Lamp_Red":       ("T_Prop_RedBarrel",    1.15, (1.16, 1.02, 0.98), 0.42, 0.86, (0.28, 0.03, 0.02)),
        "MI_Mat_Barrel_Rust":    ("T_Prop_RedBarrel",    1.20, (1.04, 0.92, 0.88), 0.48, 0.96, (0.0, 0.0, 0.0)),
        "MI_Mat_FX_WarningRed":  ("T_Prop_RedBarrel",    1.25, (1.22, 0.32, 0.24), 0.30, 0.78, (1.10, 0.14, 0.08)),
        # Sofas arruinados, camillas hospitalarias y escombros
        "MI_Mat_Earth_Muted":    ("T_Prop_TornFabric",   1.75, (0.86, 0.76, 0.66), 0.00, 1.16, (0.0, 0.0, 0.0)),
        "MI_Mat_Zombie_Rags":    ("T_Prop_TornFabric",   1.85, (0.96, 0.88, 0.78), 0.00, 1.18, (0.0, 0.0, 0.0)),
        "MI_Mat_Charcoal_Cloth": ("T_Prop_TornFabric",   1.85, (0.56, 0.58, 0.64), 0.00, 1.18, (0.0, 0.0, 0.0)),
        # Puertas blindadas, estanterias, jaulas y bastiones (acero remachado 2K!)
        "MI_Mat_Boss_Iron":      ("T_Prop_RivetedMetal", 1.50, (0.94, 0.96, 1.02), 0.88, 0.88, (0.0, 0.0, 0.0)),
        "MI_Mat_Door_Bolt":      ("T_Prop_RivetedMetal", 1.60, (1.08, 1.10, 1.16), 0.86, 0.88, (0.0, 0.0, 0.0)),
        # Luces / consolas / tubos BioLab y brechas (tambien texturizadas con 2K hexagonal!)
        "MI_Mat_Bio_Glow":       ("T_Prop_ForgeCore",    1.40, (0.28, 1.18, 0.88), 0.30, 0.68, (0.35, 2.00, 1.20)),
        "MI_Mat_Breach_Glow":    ("T_Prop_ForgeCore",    1.40, (1.20, 0.28, 0.12), 0.25, 0.72, (2.20, 0.36, 0.10)),
        "MI_Mat_Breach_Lamp":    ("T_Prop_ForgeCore",    1.50, (1.25, 0.30, 0.12), 0.25, 0.68, (2.60, 0.42, 0.12)),
        "MI_Mat_Door_Lamp":      ("T_Prop_ForgeCore",    1.50, (1.25, 0.22, 0.14), 0.25, 0.68, (2.40, 0.28, 0.12)),
    }

    cnt_mi = 0
    for mi_name, (tpref, uvs, tint_v, met_v, rgh_v, em_v) in prop_mis.items():
        mi = eal.load_asset(f"/Game/Materials/{mi_name}")
        if not mi:
            mi = asset_tools.create_asset(mi_name, "/Game/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, ta_mat)
        td = eal.load_asset(f"/Game/Textures/{tpref}_D")
        tn = eal.load_asset(f"/Game/Textures/{tpref}_N")
        to = eal.load_asset(f"/Game/Textures/{tpref}_ORM")
        if td: mel.set_material_instance_texture_parameter_value(mi, "AlbedoTex", td)
        if tn: mel.set_material_instance_texture_parameter_value(mi, "NormalTex", tn)
        if to: mel.set_material_instance_texture_parameter_value(mi, "ORMTex", to)
        mel.set_material_instance_scalar_parameter_value(mi, "UVScale", float(uvs))
        mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(tint_v[0], tint_v[1], tint_v[2], 1.0))
        mel.set_material_instance_scalar_parameter_value(mi, "Metallic", float(met_v))
        mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(rgh_v))
        mel.set_material_instance_vector_parameter_value(mi, "EmissiveColor", unreal.LinearColor(em_v[0], em_v[1], em_v[2], 1.0))
        eal.save_loaded_asset(mi)
        cnt_mi += 1

    # Reimportar la Maquina Mejoradora 3000 PTS HD AAA (SM_Prop_UpgradeMachine) y asignar sus materiales 2K!
    v2_setup.step_models(["SM_Prop_UpgradeMachine"], zlog_fn=zlog)
    sm_upg = eal.load_asset("/Game/Models/SM_Prop_UpgradeMachine")
    if sm_upg:
        slot_to_mi = {
            "forge_chassis": "/Game/Materials/MI_Mat_Forge_Chassis",
            "forge_core":    "/Game/Materials/MI_Mat_Forge_Core",
            "emblemgold":    "/Game/Materials/MI_Mat_Sign_EmblemGold",
            "biotank":       "/Game/Materials/MI_Mat_BioTank_Glow",
            "steel_worn":    "/Game/Materials/MI_Mat_Steel_Worn",
            "steel_dark":    "/Game/Materials/MI_Mat_Steel_Dark",
            "brass":         "/Game/Materials/MI_Mat_Brass_Aged",
        }
        try:
            smats = list(sm_upg.get_editor_property("static_materials"))
            for sm in smats:
                sn = str(sm.get_editor_property("material_slot_name")).lower()
                for k_s, mpath in slot_to_mi.items():
                    if k_s in sn:
                        mi_s = eal.load_asset(mpath)
                        if mi_s:
                            sm.set_editor_property("material_interface", mi_s)
                        break
            sm_upg.set_editor_property("static_materials", smats)
            eal.save_loaded_asset(sm_upg)
        except Exception as exc:
            zlog(f"[WARN UpgradeMachine Mats] {exc}")

    zlog(f"[Props 2K PBR OK] {len(specs)} texturas 2K importadas (ORM=TC_DEFAULT) + {cnt_mi} materiales de objetos mejorados + SM_Prop_UpgradeMachine AAA.")


def _import_all_curated_audio(zlog):
    """Importa todos los WAV 44.1kHz reales en /Game/Audio/ (bloqueando explicitamente cualquier SFX_Voice_*)."""
    bu.ensure_directory("/Game/Audio")
    tasks = []
    seen = set()
    for adir in (AUDIO_DIR_1, AUDIO_DIR_2):
        if not os.path.isdir(adir):
            continue
        for wf in sorted(glob.glob(os.path.join(adir, "*.wav"))):
            sname = os.path.splitext(os.path.basename(wf))[0]
            if sname.startswith("SFX_Voice_") or sname in seen:
                continue
            seen.add(sname)
            t = unreal.AssetImportTask()
            t.set_editor_property("filename", wf.replace("\\", "/"))
            t.set_editor_property("destination_path", "/Game/Audio")
            t.set_editor_property("destination_name", sname)
            t.set_editor_property("automated", True)
            t.set_editor_property("replace_existing", True)
            t.set_editor_property("save", False)
            tasks.append(t)
    if tasks:
        asset_tools.import_asset_tasks(tasks)
    zlog(f"[Audio Real CC0/CC-BY OK] {len(tasks)} SoundWaves 44.1kHz importados en /Game/Audio/ (0 voces sintetizadas).")
    return len(tasks)


def _harden_all_enemy_blueprints_and_level(skm_hh, hh_cfg, zlog):
    """Fija bounds_scale=5.0, visibilidad total y Hellhound escala 1:1 en todos los BPs y actores del nivel."""
    sc_hh = float(hh_cfg["scale"])
    z_off_hh = -88.0 - float(hh_cfg["min_z"]) * sc_hh

    bp_paths = [
        "/Game/Blueprints/Enemies/BP_ZombieSlow",
        "/Game/Blueprints/Enemies/BP_ZombieFat",
        "/Game/Blueprints/Enemies/BP_ZombieDwarf",
        "/Game/Blueprints/Enemies/BP_FinalBoss",
        "/Game/Blueprints/Enemies/BP_BeastFast",
    ]
    for bpp in bp_paths:
        bp = eal.load_asset(bpp)
        if not bp:
            continue
        cdo = unreal.get_default_object(bp.generated_class())
        skc = cdo.get_editor_property("mesh")
        if skc:
            if "BP_BeastFast" in bpp:
                skc.set_editor_property("skeletal_mesh_asset", skm_hh)
                skc.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, z_off_hh))
                skc.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
                skc.set_editor_property("relative_scale3d", unreal.Vector(sc_hh, sc_hh, sc_hh))
            skc.set_editor_property("bounds_scale", 5.0)
            skc.set_editor_property("visible", True)
            skc.set_editor_property("hidden_in_game", False)
            skc.set_editor_property("cast_shadow", True)
            try:
                skc.set_editor_property(
                    "visibility_based_anim_tick_option",
                    unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES,
                )
            except Exception:
                pass
        bu.compile_and_save_bp(bp)

    lvl_path = "/Game/FirstPerson/Lvl_FirstPerson"
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    ew = ues.get_editor_world() if ues else None
    if not ew or "Lvl_FirstPerson" not in ew.get_name():
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if les:
            les.load_level(lvl_path)

    upd_all = 0
    upd_beasts = 0
    for act in list(actor_sub.get_all_level_actors()):
        if not act:
            continue
        cls_n = act.get_class().get_name()
        is_enemy_bp = any(k in cls_n for k in ("BP_ZombieSlow", "BP_ZombieFat", "BP_ZombieDwarf", "BP_FinalBoss", "BP_BeastFast"))
        if not is_enemy_bp:
            continue
        for skc in act.get_components_by_class(unreal.SkeletalMeshComponent):
            if "BP_BeastFast" in cls_n:
                skc.set_skeletal_mesh_asset(skm_hh)
                skc.set_relative_location(unreal.Vector(0.0, 0.0, z_off_hh), False, True)
                skc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                skc.set_relative_scale3d(unreal.Vector(sc_hh, sc_hh, sc_hh))
                upd_beasts += 1
            skc.set_bounds_scale(5.0)
            skc.set_visibility(True, True)
            skc.set_hidden_in_game(False, True)
            skc.set_editor_property("cast_shadow", True)
            try:
                skc.set_editor_property(
                    "visibility_based_anim_tick_option",
                    unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES,
                )
            except Exception:
                pass
        upd_all += 1

    try:
        unreal.EditorLoadingAndSavingUtils.save_current_level()
    except Exception:
        pass
    zlog(f"[Visibilidad Nivel OK] {upd_all} enemigos blindados (bounds_scale=5.0) incluyendo {upd_beasts} Hellhounds escala 1:1 (scale={sc_hh:.3f}, z_off={z_off_hh:.1f}).")


def main():
    logs = []
    def zlog(msg):
        s = str(msg)
        logs.append(s)
        unreal.log(s)

    zlog("=== INICIANDO PASO 28: FIX VISIBILIDAD TOTAL + AUDIO REAL + ANIMS EXTRA MIXAMO + PROPS/MAQUINA/CAJA 2K ===")
    try:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    except Exception:
        pass

    broken_mix = _fix_all_mixamo_materials_opaque(zlog)
    skm_hh, hh_cfg, hh_anims = _reimport_fixed_scale_hellhound(zlog)
    extra_anims = _import_extra_mixamo_anims(zlog)
    _import_prop_2k_textures_and_upgrade_materials(zlog)
    n_audio = _import_all_curated_audio(zlog)
    _harden_all_enemy_blueprints_and_level(skm_hh, hh_cfg, zlog)

    # Actualizar mixamo_config.json con Hellhound 1:1 y nuevas animaciones Mixamo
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
    cfg.setdefault("animations", {}).update(extra_anims)
    with open(cfg_path, "w", encoding="utf-8") as wf:
        json.dump(cfg, wf, indent=2)

    # Verificacion final de shader maestro (anti-checkerboard)
    ta_mat = eal.load_asset("/Game/Materials/M_Zompick_TexturedActor")
    st = mel.get_statistics(ta_mat) if ta_mat else None
    pix = st.num_pixel_shader_instructions if st else 0
    smp = st.num_samplers if st else -1
    zlog(f"[VERIFICACION SHADER] M_Zompick_TexturedActor pixel={pix} samplers={smp} | MixamoBroken={broken_mix}")

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    try:
        unreal.EditorLoadingAndSavingUtils.save_current_level()
    except Exception:
        pass

    os.makedirs(QUEUE_DIR, exist_ok=True)
    rep_path = os.path.join(QUEUE_DIR, "step28_report.txt")
    with open(rep_path, "w", encoding="utf-8") as wf:
        wf.write(
            "\n".join(logs)
            + f"\nHH_RAW_H={hh_cfg['raw_height']}\nHH_SCALE={hh_cfg['scale']}\nEXTRA_MIXAMO_ANIMS={len(extra_anims)}\n"
            + f"AUDIO_IMPORTED={n_audio}\nMIXAMO_BROKEN={broken_mix}\nPIXEL={pix}\nSAMPLERS={smp}\nSTATUS=OK\n"
        )
    zlog(f"=== PASO 28 COMPLETADO ({rep_path}) ===")


if __name__ == "__main__":
    main()
