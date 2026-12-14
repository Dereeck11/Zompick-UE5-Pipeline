# -*- coding: utf-8 -*-
"""
32_import_all_variety_and_forge_upgrade.py
Importa e integra en UE 5.7:
1. 11 nuevos SoundWaves reales CC0 de muerte (SFX_Enemy_Death_1..8 y SFX_Beast_Death_1..3).
2. 6 nuevas animaciones de Mixamo sobre SK_Mixamo_Warzombie_Skeleton:
   - walk_mutant (Mutant_Walking), walk_crawl (Zombie_Crawl), run_zombie (Zombie_Running)
   - death_fallback (Falling_Back_Death), death_zombie (Zombie_Death), death_flyback (Flying_Back_Death)
3. 2da variante realista de perro: Infernal Magma Hound (/Game/MagmaHound_Realistic/SK_MagmaHound_Realistic)
   con sus texturas PBR de lava emisiva, deteccion automatica de escala 1:1, orientacion y animaciones.
4. 3ra variante visual de perro: M_HellHound_Body_Plague (Sabueso Plaga toxico verde bioluminiscente).
5. Mejora visual de materiales e iluminacion de las Maquinas Mejoradoras de Sala 3 y Sala 4.
"""
import os
import sys
import json
import unreal

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
MIXAMO_DIR = os.path.join(PROJECT_DIR, "Mixamo_Assets")
MAGMA_DIR = os.path.join(MIXAMO_DIR, "MagmaHound_Sketchfab")
MAGMA_FBX = os.path.join(MAGMA_DIR, "source", "fire_dog.fbx").replace("\\", "/")
MAGMA_TEX = os.path.join(MAGMA_DIR, "textures")
AUDIO_DIR = os.path.join(BUILDER_DIR, "GeneratedAudio")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
al = unreal.AnimationLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

OUT = []
def log(msg):
    s = f"[STEP32] {msg}"
    OUT.append(s)
    unreal.log(s)

try:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
except Exception:
    pass

# =====================================================================
# 1. IMPORTAR 11 NUEVOS SONIDOS DE MUERTE (ZOMBIS + PERROS)
# =====================================================================
death_wavs = [
    "SFX_Enemy_Death_1", "SFX_Enemy_Death_2", "SFX_Enemy_Death_3", "SFX_Enemy_Death_4",
    "SFX_Enemy_Death_5", "SFX_Enemy_Death_6", "SFX_Enemy_Death_7", "SFX_Enemy_Death_8",
    "SFX_Beast_Death_1", "SFX_Beast_Death_2", "SFX_Beast_Death_3",
]
atasks = []
for sname in death_wavs:
    fp = os.path.join(AUDIO_DIR, f"{sname}.wav").replace("\\", "/")
    if not os.path.exists(fp):
        continue
    t = unreal.AssetImportTask()
    t.filename = fp
    t.destination_path = "/Game/Audio"
    t.destination_name = sname
    t.replace_existing = True
    t.automated = True
    t.save = False
    atasks.append(t)
if atasks:
    asset_tools.import_asset_tasks(atasks)
for sname in death_wavs:
    sw = eal.load_asset(f"/Game/Audio/{sname}")
    if sw:
        eal.save_loaded_asset(sw)
log(f"Audio muerte importado: {len(atasks)} SoundWaves.")

# =====================================================================
# 2. IMPORTAR 6 NUEVAS ANIMACIONES DE MIXAMO
# =====================================================================
war_sk = eal.load_asset("/Game/Mixamo/Characters/Mechanic/SK_Mixamo_Warzombie")
war_skel = war_sk.get_editor_property("skeleton") if war_sk else None
mixamo_new_specs = [
    ("walk_mutant",    "Anim_Mixamo_MutantWalk",    "Mutant_Walking.fbx"),
    ("walk_crawl",     "Anim_Mixamo_Crawl",         "Zombie_Crawl.fbx"),
    ("run_zombie",     "Anim_Mixamo_ZombieRunning", "Zombie_Running.fbx"),
    ("death_fallback", "Anim_Mixamo_FallBackDeath", "Falling_Back_Death.fbx"),
    ("death_zombie",   "Anim_Mixamo_ZombieDeath",   "Zombie_Death.fbx"),
    ("death_flyback",  "Anim_Mixamo_FlyBackDeath",  "Flying_Back_Death.fbx"),
]
new_mix_anims = {}
if war_skel:
    for akey, aname, fname in mixamo_new_specs:
        fbx_p = os.path.join(MIXAMO_DIR, fname).replace("\\", "/")
        if not os.path.exists(fbx_p):
            log(f"WARN: Falta {fbx_p}")
            continue
        ao = unreal.FbxImportUI()
        ao.set_editor_property("import_mesh", False)
        ao.set_editor_property("import_as_skeletal", True)
        ao.set_editor_property("import_animations", True)
        ao.set_editor_property("import_materials", False)
        ao.set_editor_property("import_textures", False)
        ao.set_editor_property("automated_import_should_detect_type", False)
        ao.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
        ao.set_editor_property("skeleton", war_skel)
        ad = ao.get_editor_property("anim_sequence_import_data")
        ad.set_editor_property("import_meshes_in_bone_hierarchy", False)
        ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
        ad.set_editor_property("convert_scene", True)

        ta = unreal.AssetImportTask()
        ta.set_editor_property("filename", fbx_p)
        ta.set_editor_property("destination_path", "/Game/Mixamo/Animations")
        ta.set_editor_property("destination_name", aname)
        ta.set_editor_property("automated", True)
        ta.set_editor_property("replace_existing", True)
        ta.set_editor_property("save", False)
        ta.set_editor_property("options", ao)
        asset_tools.import_asset_tasks([ta])

        aobj = eal.load_asset(f"/Game/Mixamo/Animations/{aname}")
        if aobj:
            dur = float(aobj.get_play_length())
            pkg = aobj.get_outer().get_name() if aobj.get_outer() else f"/Game/Mixamo/Animations/{aname}"
            short = aobj.get_name()
            new_mix_anims[akey] = {
                "asset_name": short,
                "asset_path": pkg,
                "object_path": f"{pkg}.{short}",
                "duration": round(dur, 3),
            }
            eal.save_loaded_asset(aobj)
            log(f"Mixamo Anim OK: {akey} -> {short} ({dur:.2f}s)")

# =====================================================================
# 3. IMPORTAR 2DA VARIANTE REALISTA DE PERRO: INFERNAL MAGMA HOUND
# =====================================================================
MAGMA_ROOT = "/Game/MagmaHound_Realistic"
MAGMA_TEX_DST = f"{MAGMA_ROOT}/Textures"
MAGMA_MAT_DST = f"{MAGMA_ROOT}/Materials"
if eal.does_directory_exist(MAGMA_ROOT):
    for ap in list(eal.list_assets(MAGMA_ROOT, recursive=True, include_folder=False)):
        try:
            eal.delete_asset(str(ap).split(".")[0])
        except Exception:
            pass
bu.ensure_directory(MAGMA_ROOT)
bu.ensure_directory(MAGMA_TEX_DST)
bu.ensure_directory(MAGMA_MAT_DST)

m_tex_specs = [
    ("T_MagmaHound_D",  "fire_dog_mtl_albedo.jpeg",    "albedo"),
    ("T_MagmaHound_N",  "fire_dog_mtl_normal.png",     "normal"),
    ("T_MagmaHound_AO", "fire_dog_mtl_AO.jpeg",        "linear"),
    ("T_MagmaHound_R",  "fire_dog_mtl_roughness.jpeg", "linear"),
    ("T_MagmaHound_E",  "fire_dog_mtl_emissive.jpeg",  "albedo"),
]
mt_tasks = []
for aname, fname, kind in m_tex_specs:
    fp = os.path.join(MAGMA_TEX, fname).replace("\\", "/")
    if not os.path.exists(fp):
        continue
    t = unreal.AssetImportTask()
    t.filename = fp
    t.destination_path = MAGMA_TEX_DST
    t.destination_name = aname
    t.replace_existing = True
    t.automated = True
    t.save = False
    mt_tasks.append(t)
if mt_tasks:
    asset_tools.import_asset_tasks(mt_tasks)

m_tex = {}
for aname, fname, kind in m_tex_specs:
    tx = eal.load_asset(f"{MAGMA_TEX_DST}/{aname}")
    if not tx:
        continue
    if kind == "normal":
        tx.set_editor_property("srgb", False)
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    elif kind == "linear":
        tx.set_editor_property("srgb", False)
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    else:
        tx.set_editor_property("srgb", True)
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    try:
        tx.post_edit_change()
    except Exception:
        pass
    eal.save_loaded_asset(tx)
    m_tex[aname] = tx

def _build_skm_pbr_mat(mpath_dir, mname, d_tex, n_tex, ao_tex, r_tex, e_tex, tint_rgb=(1.0, 1.0, 1.0), em_tint=(1.0, 1.0, 1.0), em_boost=5.0):
    mpath = f"{mpath_dir}/{mname}"
    mat = eal.load_asset(mpath)
    if not mat:
        mat = asset_tools.create_asset(mname, mpath_dir, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_skeletal_mesh", True)

    sam_d = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -620, -320)
    if d_tex:
        sam_d.set_editor_property("texture", d_tex)
        sam_d.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    c_tint = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -620, -480)
    c_tint.set_editor_property("constant", unreal.LinearColor(tint_rgb[0], tint_rgb[1], tint_rgb[2], 1.0))
    mul_d = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -380, -340)
    mel.connect_material_expressions(sam_d, "RGB", mul_d, "A")
    mel.connect_material_expressions(c_tint, "", mul_d, "B")

    exp_flash = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -380, -520)
    exp_flash.set_editor_property("parameter_name", "HitFlash")
    exp_flash.set_editor_property("default_value", 0.0)
    exp_fcol = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -380, -640)
    exp_fcol.set_editor_property("parameter_name", "HitFlashColor")
    exp_fcol.set_editor_property("default_value", unreal.LinearColor(1.0, 0.22, 0.08, 1.0))
    lerp_bc = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -140, -360)
    mel.connect_material_expressions(mul_d, "", lerp_bc, "A")
    mel.connect_material_expressions(exp_fcol, "RGB", lerp_bc, "B")
    mel.connect_material_expressions(exp_flash, "", lerp_bc, "Alpha")
    mel.connect_material_property(lerp_bc, "", unreal.MaterialProperty.MP_BASE_COLOR)

    if ao_tex:
        sam_ao = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -620, -100)
        sam_ao.set_editor_property("texture", ao_tex)
        sam_ao.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        mel.connect_material_property(sam_ao, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    if n_tex:
        sam_n = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -620, 120)
        sam_n.set_editor_property("texture", n_tex)
        sam_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        mel.connect_material_property(sam_n, "RGB", unreal.MaterialProperty.MP_NORMAL)
    if r_tex:
        sam_r = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -620, 340)
        sam_r.set_editor_property("texture", r_tex)
        sam_r.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        mel.connect_material_property(sam_r, "R", unreal.MaterialProperty.MP_ROUGHNESS)

    mul_f = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -200, 660)
    c_f = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -360, 700)
    c_f.set_editor_property("r", 3.5)
    mel.connect_material_expressions(exp_flash, "", mul_f, "A")
    mel.connect_material_expressions(c_f, "", mul_f, "B")
    mul_fc = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -40, 660)
    mel.connect_material_expressions(exp_fcol, "RGB", mul_fc, "A")
    mel.connect_material_expressions(mul_f, "", mul_fc, "B")

    if e_tex:
        sam_e = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -620, 560)
        sam_e.set_editor_property("texture", e_tex)
        sam_e.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
        c_et = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -620, 740)
        c_et.set_editor_property("constant", unreal.LinearColor(em_tint[0] * em_boost, em_tint[1] * em_boost, em_tint[2] * em_boost, 1.0))
        mul_e = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -240, 560)
        mel.connect_material_expressions(sam_e, "RGB", mul_e, "A")
        mel.connect_material_expressions(c_et, "", mul_e, "B")
        add_e = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, 120, 600)
        mel.connect_material_expressions(mul_e, "", add_e, "A")
        mel.connect_material_expressions(mul_fc, "", add_e, "B")
        mel.connect_material_property(add_e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        mel.connect_material_property(mul_fc, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat

mat_magma = _build_skm_pbr_mat(
    MAGMA_MAT_DST, "M_MagmaHound_Lava",
    m_tex.get("T_MagmaHound_D"), m_tex.get("T_MagmaHound_N"),
    m_tex.get("T_MagmaHound_AO"), m_tex.get("T_MagmaHound_R"),
    m_tex.get("T_MagmaHound_E"),
    tint_rgb=(1.05, 0.96, 0.92), em_tint=(1.35, 0.48, 0.12), em_boost=4.5,
)

# 3ra variante visual de perro: Sabueso Plaga (verde bioluminiscente toxico sobre SK_HellHound_Realistic)
hh_d = eal.load_asset("/Game/Hellhound_Realistic/Textures/T_HHReal_Body_D")
hh_n = eal.load_asset("/Game/Hellhound_Realistic/Textures/T_HHReal_Body_N")
hh_ao = eal.load_asset("/Game/Hellhound_Realistic/Textures/T_HHReal_Body_AO")
hh_r = eal.load_asset("/Game/Hellhound_Realistic/Textures/T_HHReal_Body_R")
hh_e = eal.load_asset("/Game/Hellhound_Realistic/Textures/T_HHReal_Body_E")
mat_plague = _build_skm_pbr_mat(
    "/Game/Hellhound_Realistic/Materials", "M_HellHound_Body_Plague",
    hh_d, hh_n, hh_ao, hh_r, hh_e,
    tint_rgb=(0.68, 0.92, 0.66), em_tint=(0.20, 1.35, 0.35), em_boost=5.5,
)
log("Materiales M_MagmaHound_Lava y M_HellHound_Body_Plague creados.")

# Importar fire_dog.fbx (primero a escala 1.0 para medir, y si necesita re-escala lo ajustamos en mixamo_config.json!)
opts = unreal.FbxImportUI()
opts.set_editor_property("import_mesh", True)
opts.set_editor_property("import_as_skeletal", True)
opts.set_editor_property("import_animations", True)
opts.set_editor_property("import_materials", False)
opts.set_editor_property("import_textures", False)
opts.set_editor_property("automated_import_should_detect_type", False)
opts.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
sk_d = opts.get_editor_property("skeletal_mesh_import_data")
sk_d.set_editor_property("use_t0_as_ref_pose", True)
sk_d.set_editor_property("update_skeleton_reference_pose", True)
sk_d.set_editor_property("convert_scene", True)
ad = opts.get_editor_property("anim_sequence_import_data")
ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
ad.set_editor_property("convert_scene", True)

t_mag = unreal.AssetImportTask()
t_mag.set_editor_property("filename", MAGMA_FBX)
t_mag.set_editor_property("destination_path", MAGMA_ROOT)
t_mag.set_editor_property("destination_name", "SK_MagmaHound_Realistic")
t_mag.set_editor_property("automated", True)
t_mag.set_editor_property("replace_existing", True)
t_mag.set_editor_property("save", False)
t_mag.set_editor_property("options", opts)
asset_tools.import_asset_tasks([t_mag])

mag_skm = None
mag_anims = {}
for ap in list(eal.list_assets(MAGMA_ROOT, recursive=False, include_folder=False)):
    pkg = str(ap).split(".")[0]
    obj = eal.load_asset(pkg)
    if isinstance(obj, unreal.SkeletalMesh):
        mag_skm = obj
    elif isinstance(obj, unreal.AnimSequence):
        mag_anims[obj.get_name()] = (pkg, obj)

if mag_skm:
    mats_m = list(mag_skm.get_editor_property("materials"))
    for sm in mats_m:
        sm.set_editor_property("material_interface", mat_magma)
    mag_skm.set_editor_property("materials", mats_m)
    eal.save_loaded_asset(mag_skm)

    bm = mag_skm.get_bounds()
    mdx, mdy, mdz = float(bm.box_extent.x) * 2.0, float(bm.box_extent.y) * 2.0, float(bm.box_extent.z) * 2.0
    m_min_z = float(bm.origin.z) - float(bm.box_extent.z)
    log(f"MagmaHound Bounds: origin=({bm.origin.x:.1f},{bm.origin.y:.1f},{bm.origin.z:.1f}) dims=({mdx:.1f} x {mdy:.1f} x {mdz:.1f} cm) min_z={m_min_z:.2f}")

    # Inspeccionar orientacion y escala root en nivel
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level("/Game/FirstPerson/Lvl_FirstPerson")
    beasts = [a for a in actor_sub.get_all_level_actors() if a and "BP_BeastFast" in a.get_class().get_name()]
    mag_yaw = 0.0
    mag_root = None
    mag_ref_scl = 1.0
    if beasts:
        # Usar temporalmente el ultimo beast para consultar huesos, luego restaurar su mesh original!
        skc_t = beasts[-1].get_components_by_class(unreal.SkeletalMeshComponent)[0]
        orig_mesh = skc_t.get_skeletal_mesh_asset()
        skc_t.set_skeletal_mesh_asset(mag_skm)
        nb = skc_t.get_num_bones()
        hx = hy = tx = ty = None
        for i in range(nb):
            bn = str(skc_t.get_bone_name(i))
            tfc = skc_t.get_socket_transform(bn, unreal.RelativeTransformSpace.RTS_COMPONENT)
            tfp = skc_t.get_socket_transform(bn, unreal.RelativeTransformSpace.RTS_PARENT_BONE_SPACE)
            if i == 0:
                mag_root = bn
                mag_ref_scl = float(tfp.scale3d.x)
                log(f"  MagmaHound [0] ROOT '{bn}' parent_scl={mag_ref_scl:.3f}")
            low = bn.lower()
            if any(k in low for k in ("head", "jaw", "neck", "snout")) and hx is None:
                hx, hy = float(tfc.translation.x), float(tfc.translation.y)
                log(f"  MagmaHound HEAD '{bn}' comp=({hx:.1f},{hy:.1f},{tfc.translation.z:.1f})")
            if any(k in low for k in ("tail", "pelvis", "hip", "butt")) and tx is None:
                tx, ty = float(tfc.translation.x), float(tfc.translation.y)
                log(f"  MagmaHound TAIL '{bn}' comp=({tx:.1f},{ty:.1f},{tfc.translation.z:.1f})")
        if hx is not None and tx is not None:
            vx, vy = hx - tx, hy - ty
            if abs(vx) >= abs(vy):
                mag_yaw = 0.0 if vx >= 0 else 180.0
            else:
                mag_yaw = -90.0 if vy >= 0 else 90.0
            log(f"  MagmaHound orientacion: head-tail=({vx:.1f},{vy:.1f}) -> yaw={mag_yaw}")
        skc_t.set_skeletal_mesh_asset(orig_mesh)

    for aname, (pkg, aobj) in mag_anims.items():
        if mag_root:
            try:
                tf0 = al.get_bone_pose_for_frame(aobj, mag_root, 0, False)
                log(f"  MagmaHound Anim {aname}: dur={aobj.get_play_length():.3f}s root_scl={tf0.scale3d.x:.3f} (ref={mag_ref_scl:.3f})")
                if abs(float(tf0.scale3d.x) - mag_ref_scl) > 0.25:
                    ctrl = aobj.controller
                    dm = ctrl.get_model() if hasattr(ctrl, "get_model") else None
                    nk = int(dm.get_number_of_keys()) if dm and hasattr(dm, "get_number_of_keys") else int(al.get_num_frames(aobj))
                    pks, rks, sks = [], [], []
                    for f in range(nk):
                        tff = al.get_bone_pose_for_frame(aobj, mag_root, f, False)
                        pks.append(tff.translation)
                        rks.append(tff.rotation)
                        sks.append(unreal.Vector(mag_ref_scl, mag_ref_scl, mag_ref_scl))
                    ctrl.open_bracket(unreal.Text("Fix Magma Root Scale"))
                    ctrl.set_bone_track_keys(unreal.Name(mag_root), pks, rks, sks)
                    ctrl.close_bracket()
                    log(f"    -> AUTO-FIX Root scale en {aname} -> {mag_ref_scl:.3f}")
            except Exception as e:
                log(f"  MagmaHound Anim check err: {e}")
        eal.save_loaded_asset(aobj)

    # Registrar en mixamo_config.json
    cfg_path = os.path.join(BUILDER_DIR, "mixamo_config.json")
    with open(cfg_path, "r", encoding="utf-8") as rf:
        cfg = json.load(rf)

    mag_target_h = 92.0
    mag_sc = mag_target_h / max(1.0, mdz)
    mpkg = mag_skm.get_outer().get_name() if mag_skm.get_outer() else f"{MAGMA_ROOT}/SK_MagmaHound_Realistic"
    mshort = mag_skm.get_name()
    cfg.setdefault("characters", {})["beast_magma"] = {
        "asset_name": mshort,
        "asset_path": mpkg,
        "object_path": f"{mpkg}.{mshort}",
        "raw_height": round(mdz, 2),
        "raw_dims_cm": [round(mdx, 1), round(mdy, 1), round(mdz, 1)],
        "min_z": round(m_min_z, 2),
        "target_height": mag_target_h,
        "scale": round(mag_sc, 4),
        "yaw_offset": mag_yaw,
    }
    cfg.setdefault("animations", {}).update(new_mix_anims)

    # Registrar animaciones de MagmaHound
    mag_walk = None
    mag_idle = None
    for k, (pkg, aobj) in mag_anims.items():
        info = {"asset_name": k, "asset_path": pkg, "object_path": f"{pkg}.{k}", "duration": round(float(aobj.get_play_length()), 3)}
        if "walk" in k.lower() or "run" in k.lower() or "move" in k.lower():
            mag_walk = info
        elif "idle" in k.lower() or "breath" in k.lower() or "stand" in k.lower():
            mag_idle = info
        else:
            if not mag_walk:
                mag_walk = info
            elif not mag_idle:
                mag_idle = info
    if mag_walk:
        cfg["animations"]["magma_run"] = mag_walk
    if mag_idle:
        cfg["animations"]["magma_idle"] = mag_idle

    with open(cfg_path, "w", encoding="utf-8") as wf:
        json.dump(cfg, wf, indent=2)
    log("mixamo_config.json actualizado con 6 animaciones Mixamo + MagmaHound.")

# =====================================================================
# 4. MEJORAR MATERIALES E ILUMINACION DE LA MAQUINA DE MEJORA (PACK-A-PUNCH)
# =====================================================================
forge_tweaks = {
    "MI_Mat_Forge_Chassis":  ((0.26, 0.30, 0.38), 0.92, 0.42, (0.01, 0.03, 0.06)),
    "MI_Mat_Forge_Core":     ((0.20, 1.05, 1.35), 0.30, 0.28, (0.35, 2.80, 3.60)),
    "MI_Mat_Sign_EmblemGold":((1.35, 1.08, 0.42), 0.96, 0.32, (0.65, 0.44, 0.08)),
}
for mname, (bc, met, rgh, em) in forge_tweaks.items():
    mi = eal.load_asset(f"/Game/Materials/{mname}")
    if mi:
        mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(bc[0], bc[1], bc[2], 1.0))
        mel.set_material_instance_scalar_parameter_value(mi, "Metallic", float(met))
        mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(rgh))
        mel.set_material_instance_vector_parameter_value(mi, "EmissiveColor", unreal.LinearColor(em[0], em[1], em[2], 1.0))
        eal.save_loaded_asset(mi)
log("Materiales de la Maquina Mejoradora refinados (acero obsidiana + plasma cian + oro forjado).")

unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

with open("C:/Users/MSI STEALTH/.gemini/antigravity/brain/428e18af-f247-405d-8c93-2abd51e771ff/scratch/step32_out.txt", "w", encoding="utf-8") as wf:
    wf.write("\n".join(OUT))
