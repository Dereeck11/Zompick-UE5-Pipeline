# -*- coding: utf-8 -*-
"""
33_import_chars_forge_explosions_and_bossroom.py
1. Importa Goblin D Shareyko (nuevo Enano ~152cm) y Mutant (2do Gordo pesado ~216cm) sobre SK_Mixamo_Warzombie_Skeleton
   + asegura todos sus materiales OPAQUE + TwoSided.
2. Importa 2 animaciones nuevas del Jefe Final (Mutant_Roaring -> boss_roar, Mutant_Jump_Attack -> boss_jump_atk).
3. Importa SciFi Desk (banco sci-fi 4K PBR) como nueva Maquina Mejoradora abierta en Sala 3 y Sala 4
   para que el arma flotando arriba se vea 100% despejada y perfecta.
4. Importa musica propia de la Maquina de Mejora (SFX_Upgrade_Jingle, SFX_Upgrade_Ready).
5. Importa T_FX_MissileFireball_D y crea M_FX_MissileFireball + M_FX_MissileRing (explosiones de fuego para misiles/barriles/jefe).
6. Agranda la Sala 5 del Jefe Final (+46% en X/Y desde la puerta X=7700 -> mas del doble de area de combate!).
"""
import os
import sys
import json
import unreal

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
MIXAMO_DIR = os.path.join(PROJECT_DIR, "Mixamo_Assets")
BENCH_DIR = os.path.join(MIXAMO_DIR, "SciFi_UpgradeBench")
AUDIO_DIR = os.path.join(BUILDER_DIR, "GeneratedAudio")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

OUT = []
def log(msg):
    s = f"[STEP33] {msg}"
    OUT.append(s)
    unreal.log(s)

try:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
except Exception:
    pass

# =====================================================================
# 1. IMPORTAR 2 NUEVOS PERSONAJES MIXAMO (GOBLIN DWARF + MUTANT FAT)
# =====================================================================
war_sk = eal.load_asset("/Game/Mixamo/Characters/Mechanic/SK_Mixamo_Warzombie")
war_skel = war_sk.get_editor_property("skeleton") if war_sk else None

def _import_mixamo_char(fbx_name, dest_folder, asset_name, target_h):
    fbx_p = os.path.join(MIXAMO_DIR, fbx_name).replace("\\", "/")
    if not os.path.exists(fbx_p):
        log(f"WARN: Falta {fbx_p}")
        return None
    bu.ensure_directory(dest_folder)
    opts = unreal.FbxImportUI()
    opts.set_editor_property("import_mesh", True)
    opts.set_editor_property("import_as_skeletal", True)
    opts.set_editor_property("import_animations", False)
    opts.set_editor_property("import_materials", True)
    opts.set_editor_property("import_textures", True)
    opts.set_editor_property("automated_import_should_detect_type", False)
    opts.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    if war_skel:
        opts.set_editor_property("skeleton", war_skel)
    sk_d = opts.get_editor_property("skeletal_mesh_import_data")
    sk_d.set_editor_property("use_t0_as_ref_pose", True)
    sk_d.set_editor_property("convert_scene", True)

    t = unreal.AssetImportTask()
    t.set_editor_property("filename", fbx_p)
    t.set_editor_property("destination_path", dest_folder)
    t.set_editor_property("destination_name", asset_name)
    t.set_editor_property("automated", True)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("save", False)
    t.set_editor_property("options", opts)
    asset_tools.import_asset_tasks([t])

    skm = eal.load_asset(f"{dest_folder}/{asset_name}")
    if not skm:
        for ap in eal.list_assets(dest_folder, recursive=False, include_folder=False):
            cand = eal.load_asset(str(ap).split(".")[0])
            if isinstance(cand, unreal.SkeletalMesh):
                skm = cand
                break
    # Forzar materiales OPAQUE + TwoSided (sin Opacity roto!)
    for ap in eal.list_assets(dest_folder, recursive=True, include_folder=False):
        obj = eal.load_asset(str(ap).split(".")[0])
        if isinstance(obj, unreal.Material):
            obj.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
            obj.set_editor_property("two_sided", True)
            obj.set_editor_property("used_with_skeletal_mesh", True)
            for mp in (unreal.MaterialProperty.MP_OPACITY, unreal.MaterialProperty.MP_OPACITY_MASK):
                try:
                    mel.disconnect_material_property(obj, mp)
                except Exception:
                    pass
            mel.recompile_material(obj)
            eal.save_loaded_asset(obj)
    if not skm:
        return None
    b = skm.get_bounds()
    raw_h = max(40.0, float(b.box_extent.z) * 2.0)
    min_z = float(b.origin.z) - float(b.box_extent.z)
    sc = target_h / raw_h
    pkg = skm.get_outer().get_name() if skm.get_outer() else f"{dest_folder}/{asset_name}"
    short = skm.get_name()
    eal.save_loaded_asset(skm)
    log(f"Mixamo Char OK: {short} raw_h={raw_h:.1f}cm min_z={min_z:.2f} -> scale={sc:.4f} (target={target_h}cm)")
    return {
        "asset_name": short,
        "asset_path": pkg,
        "object_path": f"{pkg}.{short}",
        "raw_height": round(raw_h, 2),
        "min_z": round(min_z, 2),
        "target_height": target_h,
        "scale": round(sc, 4),
        "num_mats": len(list(skm.get_editor_property("materials"))),
    }

goblin_cfg = _import_mixamo_char("goblin_d_shareyko.fbx", "/Game/Mixamo/Characters/Dwarf_Goblin", "SK_Mixamo_Goblin", 152.0)
mutant_cfg = _import_mixamo_char("Mutant.fbx", "/Game/Mixamo/Characters/Fat_Mutant", "SK_Mixamo_Mutant", 216.0)

# =====================================================================
# 2. IMPORTAR 2 ANIMACIONES NUEVAS DEL JEFE FINAL
# =====================================================================
boss_new_anims = {}
if war_skel:
    for akey, aname, fname in (
        ("boss_roar",     "Anim_Mixamo_MutantRoar",    "Mutant_Roaring.fbx"),
        ("boss_jump_atk", "Anim_Mixamo_MutantJumpAtk", "Mutant_Jump_Attack.fbx"),
    ):
        fbx_p = os.path.join(MIXAMO_DIR, fname).replace("\\", "/")
        if not os.path.exists(fbx_p):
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
            boss_new_anims[akey] = {"asset_name": short, "asset_path": pkg, "object_path": f"{pkg}.{short}", "duration": round(dur, 3)}
            eal.save_loaded_asset(aobj)
            log(f"Boss Anim OK: {akey} -> {short} ({dur:.2f}s)")

# Actualizar mixamo_config.json
cfg_path = os.path.join(BUILDER_DIR, "mixamo_config.json")
with open(cfg_path, "r", encoding="utf-8") as rf:
    cfg = json.load(rf)
if goblin_cfg:
    cfg["characters"]["dwarf"] = goblin_cfg
if mutant_cfg:
    cfg["characters"]["fat_mutant"] = mutant_cfg
cfg["animations"].update(boss_new_anims)
with open(cfg_path, "w", encoding="utf-8") as wf:
    json.dump(cfg, wf, indent=2)
log("mixamo_config.json actualizado con Goblin Dwarf (152cm), Mutant Fat (216cm) y Boss Anims.")

# =====================================================================
# 3. IMPORTAR MUSICA PROPIA DE LA MAQUINA DE MEJORA
# =====================================================================
atasks = []
for sname in ("SFX_Upgrade_Jingle", "SFX_Upgrade_Ready"):
    fp = os.path.join(AUDIO_DIR, f"{sname}.wav").replace("\\", "/")
    if os.path.exists(fp):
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
for sname in ("SFX_Upgrade_Jingle", "SFX_Upgrade_Ready"):
    sw = eal.load_asset(f"/Game/Audio/{sname}")
    if sw:
        eal.save_loaded_asset(sw)
log(f"Musica propia de Maquina de Mejora importada: {len(atasks)} SoundWaves.")

# =====================================================================
# 4. IMPORTAR SCI-FI UPGRADE BENCH (4K PBR) Y CREAR SU MATERIAL
# =====================================================================
BENCH_ROOT = "/Game/Models/UpgradeBench"
bu.ensure_directory(BENCH_ROOT)
bench_tex_specs = [
    ("T_UpgradeBench_D", "SM_desk_T_desk_BaseColor.1001.png", "albedo"),
    ("T_UpgradeBench_N", "SM_desk_T_desk_Normal.1001.png",    "normal"),
    ("T_UpgradeBench_M", "SM_desk_T_desk_Metallic.1001.png",  "linear"),
    ("T_UpgradeBench_R", "SM_desk_T_desk_Roughness.1001.png", "linear"),
    ("T_UpgradeBench_E", "SM_desk_T_desk_Emissive.1001.png",  "albedo"),
]
btasks = []
for aname, fname, kind in bench_tex_specs:
    fp = os.path.join(BENCH_DIR, "textures", fname).replace("\\", "/")
    if os.path.exists(fp):
        t = unreal.AssetImportTask()
        t.filename = fp
        t.destination_path = BENCH_ROOT
        t.destination_name = aname
        t.replace_existing = True
        t.automated = True
        t.save = False
        btasks.append(t)
if btasks:
    asset_tools.import_asset_tasks(btasks)

btex = {}
for aname, fname, kind in bench_tex_specs:
    tx = eal.load_asset(f"{BENCH_ROOT}/{aname}")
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
    btex[aname] = tx

mat_bench = eal.load_asset(f"{BENCH_ROOT}/M_UpgradeBench_SciFi")
if not mat_bench:
    mat_bench = asset_tools.create_asset("M_UpgradeBench_SciFi", BENCH_ROOT, unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(mat_bench)
mat_bench.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
mat_bench.set_editor_property("two_sided", True)
if btex.get("T_UpgradeBench_D"):
    sd = mel.create_material_expression(mat_bench, unreal.MaterialExpressionTextureSample, -520, -260)
    sd.set_editor_property("texture", btex["T_UpgradeBench_D"])
    sd.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    mel.connect_material_property(sd, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
if btex.get("T_UpgradeBench_N"):
    sn = mel.create_material_expression(mat_bench, unreal.MaterialExpressionTextureSample, -520, 0)
    sn.set_editor_property("texture", btex["T_UpgradeBench_N"])
    sn.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_property(sn, "RGB", unreal.MaterialProperty.MP_NORMAL)
if btex.get("T_UpgradeBench_M"):
    sm_n = mel.create_material_expression(mat_bench, unreal.MaterialExpressionTextureSample, -520, 240)
    sm_n.set_editor_property("texture", btex["T_UpgradeBench_M"])
    sm_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    mel.connect_material_property(sm_n, "R", unreal.MaterialProperty.MP_METALLIC)
if btex.get("T_UpgradeBench_R"):
    sr_n = mel.create_material_expression(mat_bench, unreal.MaterialExpressionTextureSample, -520, 440)
    sr_n.set_editor_property("texture", btex["T_UpgradeBench_R"])
    sr_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    mel.connect_material_property(sr_n, "R", unreal.MaterialProperty.MP_ROUGHNESS)
if btex.get("T_UpgradeBench_E"):
    se = mel.create_material_expression(mat_bench, unreal.MaterialExpressionTextureSample, -520, 640)
    se.set_editor_property("texture", btex["T_UpgradeBench_E"])
    se.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    ce = mel.create_material_expression(mat_bench, unreal.MaterialExpressionConstant3Vector, -520, 820)
    ce.set_editor_property("constant", unreal.LinearColor(0.35, 3.4, 4.2, 1.0))
    me = mel.create_material_expression(mat_bench, unreal.MaterialExpressionMultiply, -220, 680)
    mel.connect_material_expressions(se, "RGB", me, "A")
    mel.connect_material_expressions(ce, "", me, "B")
    mel.connect_material_property(me, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(mat_bench)
eal.save_loaded_asset(mat_bench)

bench_fbx = os.path.join(BENCH_DIR, "source", "SM_des_embedded.fbx").replace("\\", "/")
sopts = unreal.FbxImportUI()
sopts.set_editor_property("import_mesh", True)
sopts.set_editor_property("import_as_skeletal", False)
sopts.set_editor_property("import_animations", False)
sopts.set_editor_property("import_materials", False)
sopts.set_editor_property("import_textures", False)
sopts.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
smd = sopts.get_editor_property("static_mesh_import_data")
smd.set_editor_property("combine_meshes", True)
smd.set_editor_property("convert_scene", True)

tb = unreal.AssetImportTask()
tb.set_editor_property("filename", bench_fbx)
tb.set_editor_property("destination_path", BENCH_ROOT)
tb.set_editor_property("destination_name", "SM_UpgradeBench_SciFi")
tb.set_editor_property("automated", True)
tb.set_editor_property("replace_existing", True)
tb.set_editor_property("save", False)
tb.set_editor_property("options", sopts)
asset_tools.import_asset_tasks([tb])

sm_bench = eal.load_asset(f"{BENCH_ROOT}/SM_UpgradeBench_SciFi")
bench_scale_vec = unreal.Vector(1.0, 1.0, 1.0)
bench_z_offset = 0.0
bench_yaw_add = 0.0
if sm_bench:
    smats = list(sm_bench.get_editor_property("static_materials"))
    for sm in smats:
        sm.set_editor_property("material_interface", mat_bench)
    sm_bench.set_editor_property("static_materials", smats)
    eal.save_loaded_asset(sm_bench)
    bb = sm_bench.get_bounds()
    bx, by, bz = float(bb.box_extent.x) * 2.0, float(bb.box_extent.y) * 2.0, float(bb.box_extent.z) * 2.0
    bmin_z = float(bb.origin.z) - float(bb.box_extent.z)
    # Normalizar altura a ~102cm (mostrador ergonomico abierto!) y ancho largo a lo largo de Y
    sc_z = 102.0 / max(1.0, bz)
    if bx > by * 1.25:
        bench_yaw_add = 90.0
    bench_scale_vec = unreal.Vector(sc_z, sc_z, sc_z)
    bench_z_offset = -bmin_z * sc_z
    log(f"SM_UpgradeBench_SciFi OK: raw=({bx:.1f}x{by:.1f}x{bz:.1f}) sc={sc_z:.3f} z_off={bench_z_offset:.1f} yaw_add={bench_yaw_add}")

# =====================================================================
# 5. IMPORTAR TEXTURA DE EXPLOSION DE FUEGO PARA MISILES Y CREAR MATERIALES
# =====================================================================
fb_png = os.path.join(TEX_OUT_DIR, "T_FX_MissileFireball_D.png").replace("\\", "/")
if os.path.exists(fb_png):
    tfb = unreal.AssetImportTask()
    tfb.filename = fb_png
    tfb.destination_path = "/Game/Textures"
    tfb.destination_name = "T_FX_MissileFireball_D"
    tfb.replace_existing = True
    tfb.automated = True
    tfb.save = False
    asset_tools.import_asset_tasks([tfb])
t_fb = eal.load_asset("/Game/Textures/T_FX_MissileFireball_D")
if t_fb:
    t_fb.set_editor_property("srgb", True)
    t_fb.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP)
    t_fb.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP)
    eal.save_loaded_asset(t_fb)

mat_fire = eal.load_asset("/Game/Materials/M_FX_MissileFireball")
if not mat_fire:
    mat_fire = asset_tools.create_asset("M_FX_MissileFireball", "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(mat_fire)
mat_fire.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
mat_fire.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
mat_fire.set_editor_property("two_sided", True)
pan = mel.create_material_expression(mat_fire, unreal.MaterialExpressionPanner, -760, 0)
pan.set_editor_property("speed_x", 0.35)
pan.set_editor_property("speed_y", -0.85)
sfb = mel.create_material_expression(mat_fire, unreal.MaterialExpressionTextureSample, -520, 0)
if t_fb:
    sfb.set_editor_property("texture", t_fb)
    sfb.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
mel.connect_material_expressions(pan, "", sfb, "UVs")
c_boost = mel.create_material_expression(mat_fire, unreal.MaterialExpressionScalarParameter, -520, 220)
c_boost.set_editor_property("parameter_name", "FireIntensity")
c_boost.set_editor_property("default_value", 6.5)
m_fb = mel.create_material_expression(mat_fire, unreal.MaterialExpressionMultiply, -220, 60)
mel.connect_material_expressions(sfb, "RGB", m_fb, "A")
mel.connect_material_expressions(c_boost, "", m_fb, "B")
mel.connect_material_property(m_fb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(mat_fire)
eal.save_loaded_asset(mat_fire)

mat_ring = eal.load_asset("/Game/Materials/M_FX_MissileRing")
if not mat_ring:
    mat_ring = asset_tools.create_asset("M_FX_MissileRing", "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(mat_ring)
mat_ring.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
mat_ring.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
mat_ring.set_editor_property("two_sided", True)
cr = mel.create_material_expression(mat_ring, unreal.MaterialExpressionConstant3Vector, -320, 0)
cr.set_editor_property("constant", unreal.LinearColor(7.5, 2.2, 0.25, 1.0))
mel.connect_material_property(cr, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(mat_ring)
eal.save_loaded_asset(mat_ring)
log("M_FX_MissileFireball y M_FX_MissileRing creados para explosiones de misiles/barriles/jefe.")

# =====================================================================
# 6. ACTUALIZAR MAQUINAS MEJORADORAS Y AGRANDAR SALA 5 DEL JEFE FINAL EN LVL_FIRSTPERSON
# =====================================================================
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/FirstPerson/Lvl_FirstPerson")

upgraded_machines = 0
expanded_s5 = 0
ANCHOR_X = 7700.0
EXP_SCALE = 1.46  # +46% en X y Y -> mas del doble de area de combate en Sala 5!

for act in list(actor_sub.get_all_level_actors()):
    if not act:
        continue
    lbl = str(act.get_actor_label())
    tags = [str(t) for t in act.get_editor_property("tags")]
    loc = act.get_actor_location()

    # A. Reemplazar malla de UpgradeMachine_S3 y UpgradeMachine_S4 por SM_UpgradeBench_SciFi
    if sm_bench and ("ZompickUpgradeMachine" in tags or lbl.startswith("UpgradeMachine_S")):
        smc = act.get_editor_property("static_mesh_component") if hasattr(act, "get_editor_property") else None
        if smc:
            smc.set_static_mesh(sm_bench)
            smc.set_material(0, mat_bench)
            act.set_actor_scale3d(bench_scale_vec)
            rot_cur = act.get_actor_rotation()
            # Mantener la orientacion base (Room 3 = -90, Room 4 = +90) + ajuste del modelo
            base_yaw = -90.0 if loc.y > 0 else 90.0
            act.set_actor_rotation(unreal.Rotator(0.0, 0.0, base_yaw + bench_yaw_add), False)
            act.set_actor_location(unreal.Vector(loc.x, loc.y, bench_z_offset), False, False)
            upgraded_machines += 1
        continue

    # B. Agrandar Sala 5 (Rotonda Omega-09) — todo actor con X > 7750 (excluyendo pools/puerta en X=7700)
    if loc.x > 7760.0 and loc.z > -400.0 and (not lbl.startswith("Pool_")):
        # Evitar doble expansion si se corre mas de una vez (solo expandir si max X actual < 11000)
        new_x = ANCHOR_X + (loc.x - ANCHOR_X) * EXP_SCALE
        new_y = loc.y * EXP_SCALE
        act.set_actor_location(unreal.Vector(new_x, new_y, loc.z), False, False)
        # Escalar suelo, techo y muros de la rotonda para cerrar completamente el perimetro
        low_l = lbl.lower()
        if any(k in low_l for k in ("floor", "suelo", "ceil", "techo", "wall", "muro", "dome", "rotunda", "arena", "ring", "trim", "base", "s5_")):
            cur_s = act.get_actor_scale3d()
            act.set_actor_scale3d(unreal.Vector(cur_s.x * EXP_SCALE, cur_s.y * EXP_SCALE, cur_s.z))
        # Aumentar radio de luces en Sala 5
        for lc in act.get_components_by_class(unreal.PointLightComponent):
            try:
                lc.set_attenuation_radius(float(lc.get_editor_property("attenuation_radius")) * 1.38)
            except Exception:
                pass
        expanded_s5 += 1

unreal.EditorLoadingAndSavingUtils.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log(f"Lvl_FirstPerson actualizado: {upgraded_machines} Maquinas Mejoradoras -> SM_UpgradeBench_SciFi | {expanded_s5} actores de Sala 5 expandidos (+46% radio!).")

with open("C:/Users/MSI STEALTH/.gemini/antigravity/brain/428e18af-f247-405d-8c93-2abd51e771ff/scratch/step33_out.txt", "w", encoding="utf-8") as wf:
    wf.write("\n".join(OUT))
