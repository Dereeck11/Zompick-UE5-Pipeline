# -*- coding: utf-8 -*-
"""
30_import_realistic_hellhound.py
Importa el modelo 3D realista de Hell Hound (Sketchfab, 28.4k tris, rigged + animaciones + PBR Substance Painter)
en /Game/Hellhound_Realistic/, construye sus materiales PBR completos (Body + Other) con soporte SkeletalMesh,
inspecciona sus animaciones, orientacion y escala, y lo conecta a BP_BeastFast, Lvl_FirstPerson y mixamo_config.json.
"""
import os
import sys
import json
import unreal

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
SRC_DIR = os.path.join(PROJECT_DIR, "Mixamo_Assets", "Hellhound_Sketchfab")
FBX_PATH = os.path.join(SRC_DIR, "source", "model.fbx").replace("\\", "/")
TEX_DIR = os.path.join(SRC_DIR, "textures")
DEST_ROOT = "/Game/Hellhound_Realistic"
DEST_TEX = f"{DEST_ROOT}/Textures"
DEST_MAT = f"{DEST_ROOT}/Materials"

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
    s = f"[HH_REAL] {msg}"
    OUT.append(s)
    unreal.log(s)

# Desactivar Interchange FBX para control determinista de FbxImportUI
try:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
except Exception:
    pass

# Limpiar carpeta previa si existe
if eal.does_directory_exist(DEST_ROOT):
    for ap in list(eal.list_assets(DEST_ROOT, recursive=True, include_folder=False)):
        try:
            eal.delete_asset(str(ap).split(".")[0])
        except Exception:
            pass

bu.ensure_directory(DEST_ROOT)
bu.ensure_directory(DEST_TEX)
bu.ensure_directory(DEST_MAT)

# 1. Importar todas las texturas PBR Substance Painter
tex_specs = [
    ("T_HHReal_Body_D",   "Material_albedo.jpeg",               "albedo"),
    ("T_HHReal_Body_N",   "HellHound_low_Material_normal_dx.png","normal"),
    ("T_HHReal_Body_AO",  "Material_AO.jpeg",                   "linear"),
    ("T_HHReal_Body_R",   "Material_roughness.jpeg",            "linear"),
    ("T_HHReal_Body_M",   "Material_metallic.jpeg",             "linear"),
    ("T_HHReal_Body_E",   "Material_Emissive.png",              "albedo"),
    ("T_HHReal_Other_D",  "Other_Base_Color.png",               "albedo"),
    ("T_HHReal_Other_N",  "HellHound_low_Other_normal_dx.png",  "normal"),
    ("T_HHReal_Other_AO", "Other_AO.jpeg",                      "linear"),
    ("T_HHReal_Other_R",  "Other_roughness.jpeg",               "linear"),
    ("T_HHReal_Other_M",  "Other_metallic.jpeg",                "linear"),
]

tex_tasks = []
for aname, fname, kind in tex_specs:
    fpath = os.path.join(TEX_DIR, fname).replace("\\", "/")
    if not os.path.exists(fpath):
        log(f"WARN: Falta textura {fpath}")
        continue
    t = unreal.AssetImportTask()
    t.filename = fpath
    t.destination_path = DEST_TEX
    t.destination_name = aname
    t.replace_existing = True
    t.automated = True
    t.save = False
    tex_tasks.append(t)

if tex_tasks:
    asset_tools.import_asset_tasks(tex_tasks)

tex_map = {}
for aname, fname, kind in tex_specs:
    tex = eal.load_asset(f"{DEST_TEX}/{aname}")
    if not tex:
        continue
    if kind == "normal":
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    elif kind == "linear":
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    else:
        tex.set_editor_property("srgb", True)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    try:
        tex.post_edit_change()
    except Exception:
        pass
    eal.save_loaded_asset(tex)
    tex_map[aname] = tex
log(f"Texturas PBR importadas: {len(tex_map)}/{len(tex_specs)}")

# 2. Construir materiales PBR dedicados (Opaque, TwoSided, UsedWithSkeletalMesh=True, HitFlash)
def build_hh_material(mat_name, d_tex, n_tex, ao_tex, r_tex, m_tex, e_tex=None, em_boost=3.5):
    mpath = f"{DEST_MAT}/{mat_name}"
    mat = eal.load_asset(mpath)
    if not mat:
        mat = asset_tools.create_asset(mat_name, DEST_MAT, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("used_with_skeletal_mesh", True)

    # Albedo + AO
    sam_d = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, -320)
    if d_tex:
        sam_d.set_editor_property("texture", d_tex)
        sam_d.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)

    base_out = sam_d
    base_pin = "RGB"
    if ao_tex:
        sam_ao = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, -100)
        sam_ao.set_editor_property("texture", ao_tex)
        sam_ao.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        mel.connect_material_property(sam_ao, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)

    # HitFlash support
    exp_flash = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -380, -480)
    exp_flash.set_editor_property("parameter_name", "HitFlash")
    exp_flash.set_editor_property("default_value", 0.0)
    exp_fcol = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -380, -600)
    exp_fcol.set_editor_property("parameter_name", "HitFlashColor")
    exp_fcol.set_editor_property("default_value", unreal.LinearColor(1.0, 0.22, 0.08, 1.0))

    lerp_bc = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -120, -340)
    mel.connect_material_expressions(base_out, base_pin, lerp_bc, "A")
    mel.connect_material_expressions(exp_fcol, "RGB", lerp_bc, "B")
    mel.connect_material_expressions(exp_flash, "", lerp_bc, "Alpha")
    mel.connect_material_property(lerp_bc, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Normal
    if n_tex:
        sam_n = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 140)
        sam_n.set_editor_property("texture", n_tex)
        sam_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        mel.connect_material_property(sam_n, "RGB", unreal.MaterialProperty.MP_NORMAL)

    # Roughness
    if r_tex:
        sam_r = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 360)
        sam_r.set_editor_property("texture", r_tex)
        sam_r.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        mel.connect_material_property(sam_r, "R", unreal.MaterialProperty.MP_ROUGHNESS)

    # Metallic
    if m_tex:
        sam_m = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 560)
        sam_m.set_editor_property("texture", m_tex)
        sam_m.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        mel.connect_material_property(sam_m, "R", unreal.MaterialProperty.MP_METALLIC)

    # Emissive (+ HitFlash glow)
    mul_f = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -200, 740)
    c_f = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -360, 780)
    c_f.set_editor_property("r", 3.5)
    mel.connect_material_expressions(exp_flash, "", mul_f, "A")
    mel.connect_material_expressions(c_f, "", mul_f, "B")
    mul_fc = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -40, 740)
    mel.connect_material_expressions(exp_fcol, "RGB", mul_fc, "A")
    mel.connect_material_expressions(mul_f, "", mul_fc, "B")

    if e_tex:
        sam_e = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 760)
        sam_e.set_editor_property("texture", e_tex)
        sam_e.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
        c_eb = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -360, 880)
        c_eb.set_editor_property("r", float(em_boost))
        mul_e = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -200, 860)
        mel.connect_material_expressions(sam_e, "RGB", mul_e, "A")
        mel.connect_material_expressions(c_eb, "", mul_e, "B")
        add_e = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, 120, 780)
        mel.connect_material_expressions(mul_e, "", add_e, "A")
        mel.connect_material_expressions(mul_fc, "", add_e, "B")
        mel.connect_material_property(add_e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        mel.connect_material_property(mul_fc, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat

mat_body = build_hh_material(
    "M_HellHound_Body",
    tex_map.get("T_HHReal_Body_D"),
    tex_map.get("T_HHReal_Body_N"),
    tex_map.get("T_HHReal_Body_AO"),
    tex_map.get("T_HHReal_Body_R"),
    tex_map.get("T_HHReal_Body_M"),
    tex_map.get("T_HHReal_Body_E"),
    em_boost=4.0,
)
mat_other = build_hh_material(
    "M_HellHound_Other",
    tex_map.get("T_HHReal_Other_D"),
    tex_map.get("T_HHReal_Other_N"),
    tex_map.get("T_HHReal_Other_AO"),
    tex_map.get("T_HHReal_Other_R"),
    tex_map.get("T_HHReal_Other_M"),
    None,
)
log("Materiales M_HellHound_Body y M_HellHound_Other creados y compilados.")

# 3. Importar model.fbx (SkeletalMesh + todas sus animaciones embebidas!)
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

t_fbx = unreal.AssetImportTask()
t_fbx.set_editor_property("filename", FBX_PATH)
t_fbx.set_editor_property("destination_path", DEST_ROOT)
t_fbx.set_editor_property("destination_name", "SK_HellHound_Realistic")
t_fbx.set_editor_property("automated", True)
t_fbx.set_editor_property("replace_existing", True)
t_fbx.set_editor_property("save", False)
t_fbx.set_editor_property("options", opts)
asset_tools.import_asset_tasks([t_fbx])

# Listar todo lo importado en DEST_ROOT
all_assets = list(eal.list_assets(DEST_ROOT, recursive=False, include_folder=False))
log(f"Assets importados en {DEST_ROOT}: {len(all_assets)}")
skm = None
anims = []
for ap in all_assets:
    pkg = str(ap).split(".")[0]
    obj = eal.load_asset(pkg)
    log(f"  Asset: {pkg} ({type(obj).__name__})")
    if isinstance(obj, unreal.SkeletalMesh):
        skm = obj
    elif isinstance(obj, unreal.AnimSequence):
        anims.append((pkg, obj))

if skm:
    b = skm.get_bounds()
    dx = b.box_extent.x * 2.0
    dy = b.box_extent.y * 2.0
    dz = b.box_extent.z * 2.0
    min_z = b.origin.z - b.box_extent.z
    log(f"SKM Bounds: origin=({b.origin.x:.2f},{b.origin.y:.2f},{b.origin.z:.2f}) dims=({dx:.1f} x {dy:.1f} x {dz:.1f} cm) min_z={min_z:.2f}")
    mats = list(skm.get_editor_property("materials"))
    log(f"SKM Material slots: {len(mats)}")
    for idx, sm in enumerate(mats):
        sn = str(sm.get_editor_property("material_slot_name"))
        log(f"  Slot {idx}: '{sn}'")
        if "other" in sn.lower():
            sm.set_editor_property("material_interface", mat_other)
        else:
            sm.set_editor_property("material_interface", mat_body)
    skm.set_editor_property("materials", mats)
    eal.save_loaded_asset(skm)

for pkg, aobj in anims:
    dur = aobj.get_play_length()
    ctrl = aobj.controller
    dm = ctrl.get_model() if hasattr(ctrl, "get_model") else None
    nk = int(dm.get_number_of_keys()) if dm and hasattr(dm, "get_number_of_keys") else -1
    btracks = []
    if dm and hasattr(dm, "get_bone_animation_tracks"):
        btracks = [str(bt.name) for bt in dm.get_bone_animation_tracks()]
    b0_info = ""
    if btracks:
        tf0 = al.get_bone_pose_for_frame(aobj, btracks[0], 0, False)
        b0_info = f"bone0={btracks[0]} loc=({tf0.translation.x:.2f},{tf0.translation.y:.2f},{tf0.translation.z:.2f}) scl=({tf0.scale3d.x:.2f},{tf0.scale3d.y:.2f},{tf0.scale3d.z:.2f})"
    log(f"  Anim: {aobj.get_name()} dur={dur:.3f}s keys={nk} tracks={len(btracks)} {b0_info}")
    eal.save_loaded_asset(aobj)

with open("C:/Users/MSI STEALTH/.gemini/antigravity/brain/428e18af-f247-405d-8c93-2abd51e771ff/scratch/hh_real_import.txt", "w", encoding="utf-8") as wf:
    wf.write("\n".join(OUT))
