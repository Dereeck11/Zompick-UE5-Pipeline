# -*- coding: utf-8 -*-
"""
v2_setup.py - Modulo dividido en etapas ligeras (anti-TDR Intel Iris Xe) para:
  step_textures()         : Importa las 22 texturas PNG (/Game/Textures)
  step_materials()        : Actualiza M_Zompick_PBR_Master (HitFlash) + M_Zompick_WorldTextured + MIs
  step_models_batch(list) : Importa FBX por lotes y asigna MIs + colision compleja
  step_blueprints()       : Reconstruye limpios BP_RoomDoor, BP_SpawnWindow, BP_WeaponLocker, BP_Drop_*, BP_RoomKey, Enemigos y Jugador
  step_level()            : Decora, ilumina y repobla pools en Lvl_FirstPerson
"""
import os
import sys
import json
import shutil
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
BLENDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "Blender_Builder")
MODELS_DIR = os.path.join(PROJECT_DIR, "Content", "Models")
TEX_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
importlib.reload(bu)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
sub_sys = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
sub_lib = unreal.SubobjectDataBlueprintFunctionLibrary

V2_STRUCT_MODELS = [
    "SM_DoorFrame",
    "SM_DoorLeaf",
    "SM_SpawnBreach",
    "SM_BreachGate",
    "SM_WeaponCrate_Body",
    "SM_WeaponCrate_Lid",
]
V2_ITEM_MODELS = [
    "SM_Drop_Medkit",
    "SM_Drop_Shield",
    "SM_Drop_Ammo",
    "SM_Drop_Points",
]
V2_PROP_MODELS = [
    "SM_Prop_Crate",
    "SM_Prop_CrateSmall",
    "SM_Prop_Barrel",
    "SM_Prop_Pilaster",
    "SM_Prop_CeilingLamp",
    "SM_Prop_PipeRun",
    "SM_Trim_Base",
    "SM_Trim_Top",
    "SM_Floor_Hazard",
    "SM_Prop_WallPanelLight",
]
COMPLEX_COLLISION_MODELS = {
    "SM_DoorFrame",
    "SM_SpawnBreach",
    "SM_WeaponCrate_Body",
    "SM_Prop_PipeRun",
}

ROOMS_LAYOUT = [
    {"idx": 1, "x_min": -1100.0, "x_max": 1100.0,  "y_half": 1100.0, "z_h": 520.0},
    {"idx": 2, "x_min":  1100.0, "x_max": 3300.0,  "y_half": 1100.0, "z_h": 520.0},
    {"idx": 3, "x_min":  3300.0, "x_max": 5500.0,  "y_half": 1100.0, "z_h": 520.0},
    {"idx": 4, "x_min":  5500.0, "x_max": 7700.0,  "y_half": 1100.0, "z_h": 520.0},
    {"idx": 5, "x_min":  7700.0, "x_max": 10700.0, "y_half": 1400.0, "z_h": 640.0},
]


def _load_blender_mat_specs():
    mat_specs = {}
    for jname in ("materials_v2_structures.json", "materials_v2_items_props.json", "materials_v3.json"):
        jpath = os.path.join(BLENDER_DIR, jname)
        if os.path.exists(jpath):
            with open(jpath, "r", encoding="utf-8") as jf:
                mat_specs.update(json.load(jf))
    return mat_specs


def _get_or_update_mi_fast(package_path, asset_name, parent_mat, base_color, metallic, roughness, emissive_color):
    full_path = f"{package_path}/{asset_name}"
    mi = eal.load_asset(full_path)
    if not mi:
        factory = unreal.MaterialInstanceConstantFactoryNew()
        mi = asset_tools.create_asset(asset_name, package_path, unreal.MaterialInstanceConstant, factory)
    if mi and parent_mat:
        mel.set_material_instance_parent(mi, parent_mat)
        mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(*base_color))
        mel.set_material_instance_scalar_parameter_value(mi, "Metallic", float(metallic))
        mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(roughness))
        mel.set_material_instance_vector_parameter_value(mi, "EmissiveColor", unreal.LinearColor(emissive_color[0], emissive_color[1], emissive_color[2], 1.0))
    return mi


def step_textures(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    bu.ensure_directory("/Game/Textures")
    manifest_path = os.path.join(TEX_DIR, "textures_manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    for fname, info in manifest.items():
        src_png = os.path.join(TEX_DIR, fname)
        if not os.path.exists(src_png):
            continue
        asset_name = os.path.splitext(fname)[0]
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", src_png.replace("\\", "/"))
        task.set_editor_property("destination_path", "/Game/Textures")
        task.set_editor_property("destination_name", asset_name)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", False)
        asset_tools.import_asset_tasks([task])

        tex = eal.load_asset(f"/Game/Textures/{asset_name}")
        if tex:
            kind = info.get("kind", "tiling_albedo")
            if kind == "tiling_normal":
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                tex.set_editor_property("srgb", False)
                tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP)
                tex.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP)
            elif kind == "tiling_albedo":
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
                tex.set_editor_property("srgb", True)
                tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP)
                tex.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP)
            else:
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
                tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
                tex.set_editor_property("srgb", True)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn(f"[step_textures] {len(manifest)} texturas importadas/actualizadas.")


def _build_world_textured_graph(w_mat):
    """Construye el grafo PBR 2K triplanar usando WorldAlignedTexture (Albedo + ORM) y WorldAlignedNormal oficiales de UE5."""
    mel.delete_all_material_expressions(w_mat)
    mf_tex = eal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedTexture")
    mf_nrm = eal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedNormal")

    def_d = eal.load_asset("/Game/Textures/T_Floor_Concrete_D")
    def_n = eal.load_asset("/Game/Textures/T_Floor_Concrete_N")
    def_o = eal.load_asset("/Game/Textures/T_Floor_Concrete_ORM")

    top_d = mel.create_material_expression(w_mat, unreal.MaterialExpressionTextureObjectParameter, -560, -260)
    top_d.set_editor_property("parameter_name", "AlbedoTex")
    if def_d:
        top_d.set_editor_property("texture", def_d)

    top_n = mel.create_material_expression(w_mat, unreal.MaterialExpressionTextureObjectParameter, -560, 80)
    top_n.set_editor_property("parameter_name", "NormalTex")
    top_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    if def_n:
        top_n.set_editor_property("texture", def_n)

    top_o = mel.create_material_expression(w_mat, unreal.MaterialExpressionTextureObjectParameter, -560, 340)
    top_o.set_editor_property("parameter_name", "ORMTex")
    top_o.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    if def_o:
        top_o.set_editor_property("texture", def_o)

    tile = mel.create_material_expression(w_mat, unreal.MaterialExpressionScalarParameter, -560, -60)
    tile.set_editor_property("parameter_name", "TileSizeCM")
    tile.set_editor_property("default_value", 400.0)

    c_tex = mel.create_material_expression(w_mat, unreal.MaterialExpressionMaterialFunctionCall, -260, -220)
    c_tex.set_material_function(mf_tex)
    mel.connect_material_expressions(top_d, "", c_tex, "TextureObject")
    mel.connect_material_expressions(tile, "", c_tex, "TextureSize")

    c_nrm = mel.create_material_expression(w_mat, unreal.MaterialExpressionMaterialFunctionCall, -260, 80)
    c_nrm.set_material_function(mf_nrm)
    mel.connect_material_expressions(top_n, "", c_nrm, "TextureObject")
    mel.connect_material_expressions(tile, "", c_nrm, "TextureSize")

    c_orm = mel.create_material_expression(w_mat, unreal.MaterialExpressionMaterialFunctionCall, -260, 340)
    c_orm.set_material_function(mf_tex)
    mel.connect_material_expressions(top_o, "", c_orm, "TextureObject")
    mel.connect_material_expressions(tile, "", c_orm, "TextureSize")

    # Extraer canales ORM (R=AO, G=Roughness, B=Metallic) de XYZ Texture via DotProduct exacto
    v_r = mel.create_material_expression(w_mat, unreal.MaterialExpressionConstant3Vector, -120, 260)
    v_r.set_editor_property("constant", unreal.LinearColor(1.0, 0.0, 0.0, 1.0))
    ao_ch = mel.create_material_expression(w_mat, unreal.MaterialExpressionDotProduct, 20, 260)
    mel.connect_material_expressions(c_orm, "XYZ Texture", ao_ch, "A")
    mel.connect_material_expressions(v_r, "", ao_ch, "B")

    v_g = mel.create_material_expression(w_mat, unreal.MaterialExpressionConstant3Vector, -120, 360)
    v_g.set_editor_property("constant", unreal.LinearColor(0.0, 1.0, 0.0, 1.0))
    rgh_ch = mel.create_material_expression(w_mat, unreal.MaterialExpressionDotProduct, 20, 360)
    mel.connect_material_expressions(c_orm, "XYZ Texture", rgh_ch, "A")
    mel.connect_material_expressions(v_g, "", rgh_ch, "B")

    v_b = mel.create_material_expression(w_mat, unreal.MaterialExpressionConstant3Vector, -120, 460)
    v_b.set_editor_property("constant", unreal.LinearColor(0.0, 0.0, 1.0, 1.0))
    met_ch = mel.create_material_expression(w_mat, unreal.MaterialExpressionDotProduct, 20, 460)
    mel.connect_material_expressions(c_orm, "XYZ Texture", met_ch, "A")
    mel.connect_material_expressions(v_b, "", met_ch, "B")

    tint = mel.create_material_expression(w_mat, unreal.MaterialExpressionVectorParameter, -220, -400)
    tint.set_editor_property("parameter_name", "Tint")
    tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

    mul_col = mel.create_material_expression(w_mat, unreal.MaterialExpressionMultiply, 40, -240)
    mel.connect_material_expressions(c_tex, "XYZ Texture", mul_col, "A")
    mel.connect_material_expressions(tint, "RGB", mul_col, "B")

    mul_ao = mel.create_material_expression(w_mat, unreal.MaterialExpressionMultiply, 200, -200)
    mel.connect_material_expressions(mul_col, "", mul_ao, "A")
    mel.connect_material_expressions(ao_ch, "", mul_ao, "B")
    mel.connect_material_property(mul_ao, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(ao_ch, "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(c_nrm, "XYZ Texture", unreal.MaterialProperty.MP_NORMAL)

    met = mel.create_material_expression(w_mat, unreal.MaterialExpressionScalarParameter, 40, 540)
    met.set_editor_property("parameter_name", "Metallic")
    met.set_editor_property("default_value", 1.0)
    mul_met = mel.create_material_expression(w_mat, unreal.MaterialExpressionMultiply, 200, 480)
    mel.connect_material_expressions(met_ch, "", mul_met, "A")
    mel.connect_material_expressions(met, "", mul_met, "B")
    clp_met = mel.create_material_expression(w_mat, unreal.MaterialExpressionClamp, 340, 480)
    clp_met.set_editor_property("min_default", 0.0)
    clp_met.set_editor_property("max_default", 1.0)
    mel.connect_material_expressions(mul_met, "", clp_met, "")
    mel.connect_material_property(clp_met, "", unreal.MaterialProperty.MP_METALLIC)

    rough = mel.create_material_expression(w_mat, unreal.MaterialExpressionScalarParameter, 40, 400)
    rough.set_editor_property("parameter_name", "Roughness")
    rough.set_editor_property("default_value", 1.0)
    mul_rgh = mel.create_material_expression(w_mat, unreal.MaterialExpressionMultiply, 200, 360)
    mel.connect_material_expressions(rgh_ch, "", mul_rgh, "A")
    mel.connect_material_expressions(rough, "", mul_rgh, "B")
    clp_rgh = mel.create_material_expression(w_mat, unreal.MaterialExpressionClamp, 340, 360)
    clp_rgh.set_editor_property("min_default", 0.08)
    clp_rgh.set_editor_property("max_default", 0.98)
    mel.connect_material_expressions(mul_rgh, "", clp_rgh, "")
    mel.connect_material_property(clp_rgh, "", unreal.MaterialProperty.MP_ROUGHNESS)

    mel.recompile_material(w_mat)
    return mel.get_statistics(w_mat)


def step_materials(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    bu.ensure_directory("/Game/Materials")

    # 1. Actualizar M_Zompick_PBR_Master para soportar HitFlash
    pbr_path = "/Game/Materials/M_Zompick_PBR_Master"
    pbr_mat = eal.load_asset(pbr_path)
    if not pbr_mat:
        pbr_mat = asset_tools.create_asset("M_Zompick_PBR_Master", "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(pbr_mat)

    exp_base = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionVectorParameter, -520, -240)
    exp_base.set_editor_property("parameter_name", "BaseColor")
    exp_base.set_editor_property("default_value", unreal.LinearColor(0.18, 0.20, 0.24, 1.0))

    exp_met = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionScalarParameter, -520, -40)
    exp_met.set_editor_property("parameter_name", "Metallic")
    exp_met.set_editor_property("default_value", 0.5)
    mel.connect_material_property(exp_met, "", unreal.MaterialProperty.MP_METALLIC)

    exp_rough = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionScalarParameter, -520, 80)
    exp_rough.set_editor_property("parameter_name", "Roughness")
    exp_rough.set_editor_property("default_value", 0.5)
    mel.connect_material_property(exp_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    exp_emis = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionVectorParameter, -520, 220)
    exp_emis.set_editor_property("parameter_name", "EmissiveColor")
    exp_emis.set_editor_property("default_value", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))

    exp_flash = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionScalarParameter, -520, 400)
    exp_flash.set_editor_property("parameter_name", "HitFlash")
    exp_flash.set_editor_property("default_value", 0.0)

    exp_fcol = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionVectorParameter, -520, 500)
    exp_fcol.set_editor_property("parameter_name", "HitFlashColor")
    exp_fcol.set_editor_property("default_value", unreal.LinearColor(1.0, 0.22, 0.08, 1.0))

    mul_b = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionMultiply, -280, -140)
    c07 = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionConstant, -420, -110)
    c07.set_editor_property("r", 0.7)
    mel.connect_material_expressions(exp_flash, "", mul_b, "A")
    mel.connect_material_expressions(c07, "", mul_b, "B")
    clp_b = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionClamp, -140, -140)
    mel.connect_material_expressions(mul_b, "", clp_b, "")
    lerp_base = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionLinearInterpolate, 20, -220)
    mel.connect_material_expressions(exp_base, "RGB", lerp_base, "A")
    mel.connect_material_expressions(exp_fcol, "RGB", lerp_base, "B")
    mel.connect_material_expressions(clp_b, "", lerp_base, "Alpha")
    mel.connect_material_property(lerp_base, "", unreal.MaterialProperty.MP_BASE_COLOR)

    mul_f = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionMultiply, -280, 440)
    c38 = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionConstant, -420, 460)
    c38.set_editor_property("r", 3.8)
    mel.connect_material_expressions(exp_flash, "", mul_f, "A")
    mel.connect_material_expressions(c38, "", mul_f, "B")

    mul_fc = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionMultiply, -140, 440)
    mel.connect_material_expressions(exp_fcol, "RGB", mul_fc, "A")
    mel.connect_material_expressions(mul_f, "", mul_fc, "B")

    add_em = mel.create_material_expression(pbr_mat, unreal.MaterialExpressionAdd, 40, 260)
    mel.connect_material_expressions(exp_emis, "RGB", add_em, "A")
    mel.connect_material_expressions(mul_fc, "", add_em, "B")
    mel.connect_material_property(add_em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(pbr_mat)

    # 2. Actualizar M_Zompick_WorldTextured con WorldAlignedTexture + WorldAlignedNormal oficiales
    w_path = "/Game/Materials/M_Zompick_WorldTextured"
    w_mat = eal.load_asset(w_path)
    if not w_mat:
        w_mat = asset_tools.create_asset("M_Zompick_WorldTextured", "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
    st = _build_world_textured_graph(w_mat)
    zlog_fn(f"[M_Zompick_WorldTextured] pixel={st.num_pixel_shader_instructions} samplers={st.num_samplers}")

    # 3. Instancias World-Aligned para la arquitectura de las 5 salas
    arch_mats = {
        "MI_Zompick_Floor":     ("T_Floor_Concrete_D", "T_Floor_Concrete_N", 400.0, (1.05, 1.05, 1.08), 0.05, 0.82),
        "MI_Zompick_BossFloor": ("T_Floor_Metal_D",    "T_Floor_Metal_N",    400.0, (1.05, 0.95, 0.95), 0.55, 0.48),
        "MI_Zompick_Wall":      ("T_Wall_Concrete_D",  "T_Wall_Concrete_N",  400.0, (1.05, 1.08, 1.06), 0.04, 0.84),
        "MI_Zompick_Ceiling":   ("T_Ceiling_Panel_D",  "T_Ceiling_Panel_N",  400.0, (0.95, 0.96, 1.00), 0.32, 0.68),
        "MI_BossArena_Pillar":  ("T_Wall_Concrete_D",  "T_Wall_Concrete_N",  260.0, (0.82, 0.84, 0.88), 0.10, 0.78),
    }
    for mi_name, (td_k, tn_k, tile_v, tint_v, met_v, rgh_v) in arch_mats.items():
        mi = eal.load_asset(f"/Game/Materials/{mi_name}")
        if not mi:
            mi = asset_tools.create_asset(mi_name, "/Game/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, w_mat)
        td = eal.load_asset(f"/Game/Textures/{td_k}")
        tn = eal.load_asset(f"/Game/Textures/{tn_k}")
        if td:
            mel.set_material_instance_texture_parameter_value(mi, "AlbedoTex", td)
        if tn:
            mel.set_material_instance_texture_parameter_value(mi, "NormalTex", tn)
        mel.set_material_instance_scalar_parameter_value(mi, "TileSizeCM", float(tile_v))
        mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(tint_v[0], tint_v[1], tint_v[2], 1.0))
        mel.set_material_instance_scalar_parameter_value(mi, "Metallic", float(met_v))
        mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(rgh_v))

    # 4. Instancias PBR de Blender v2 (sin guardar cada una en loop para evitar TDR!)
    mat_specs = _load_blender_mat_specs()
    for mkey, spec in mat_specs.items():
        col = tuple(spec["color"])
        em = tuple(spec.get("emissive", [0.0, 0.0, 0.0]))
        es = float(spec.get("emissive_strength", 0.0))
        em_final = (em[0] * es, em[1] * es, em[2] * es) if es > 0.0 else (0.0, 0.0, 0.0)
        _get_or_update_mi_fast("/Game/Materials", f"MI_{mkey}", pbr_mat, col, spec["metallic"], spec["roughness"], em_final)

    _get_or_update_mi_fast("/Game/Materials", "MI_Door_Lamp_Red", pbr_mat, (0.90, 0.14, 0.10, 1.0), 0.10, 0.25, (3.2, 0.35, 0.25))
    _get_or_update_mi_fast("/Game/Materials", "MI_Door_Lamp_Green", pbr_mat, (0.12, 0.90, 0.30, 1.0), 0.10, 0.25, (0.35, 3.2, 0.85))

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn("[step_materials] Maestros e instancias actualizados y guardados.")


def step_materials_missing(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    pbr_mat = eal.load_asset("/Game/Materials/M_Zompick_PBR_Master")
    mat_specs = _load_blender_mat_specs()
    created = 0
    for mkey, spec in mat_specs.items():
        if not eal.does_asset_exist(f"/Game/Materials/MI_{mkey}"):
            col = tuple(spec["color"])
            em = tuple(spec.get("emissive", [0.0, 0.0, 0.0]))
            es = float(spec.get("emissive_strength", 0.0))
            em_final = (em[0] * es, em[1] * es, em[2] * es) if es > 0.0 else (0.0, 0.0, 0.0)
            _get_or_update_mi_fast("/Game/Materials", f"MI_{mkey}", pbr_mat, col, spec["metallic"], spec["roughness"], em_final)
            created += 1
    for lkey, lcol, lem in [
        ("MI_Door_Lamp_Red",   (0.90, 0.14, 0.10, 1.0), (3.2, 0.35, 0.25)),
        ("MI_Door_Lamp_Green", (0.12, 0.90, 0.30, 1.0), (0.35, 3.2, 0.85)),
    ]:
        if not eal.does_asset_exist(f"/Game/Materials/{lkey}"):
            _get_or_update_mi_fast("/Game/Materials", lkey, pbr_mat, lcol, 0.10, 0.25, lem)
            created += 1
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn(f"[step_materials_missing] {created} instancias creadas y guardadas.")


def step_models(model_names, zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    bu.ensure_directory("/Game/Models")
    staging_dir = os.path.join(BLENDER_DIR, "ExportedFBX")
    os.makedirs(staging_dir, exist_ok=True)
    try:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    except Exception:
        pass

    mat_specs = _load_blender_mat_specs()
    ue_mats = {}
    extra_keys = [
        "Steel_Worn", "Steel_Dark", "Mat_Boss_Iron", "Mat_Boss_Core", "Mat_Boss_Visor", "Mat_Zombie_Eye",
        "Mat_Hero_Boss", "Mat_Hero_BossOrb", "Mat_Hero_BossBomb",
        "Mat_Hero_Zombie", "Mat_Hero_ZombieLab", "Mat_Hero_ZombieGuard",
        "Mat_Hero_ZombieFat", "Mat_Hero_ZombieDwarf", "Mat_Hero_Beast",
    ]
    for k in list(mat_specs.keys()) + extra_keys:
        mi = eal.load_asset(f"/Game/Materials/MI_{k}")
        if mi:
            ue_mats[k] = mi
    # Registrar dinamicamente TODAS las Material Instances MI_* existentes en /Game/Materials para evitar cualquier fallback a metal!
    for asset_p in eal.list_assets("/Game/Materials", recursive=False, include_folder=False):
        pkg_name = str(asset_p).split(".")[0]
        short_n = pkg_name.rsplit("/", 1)[-1]
        if short_n.startswith("MI_"):
            mi_obj = eal.load_asset(pkg_name)
            if mi_obj:
                ue_mats[short_n[3:]] = mi_obj
    fallback_mi = eal.load_asset("/Game/Materials/MI_Mat_Black_Matte") or eal.load_asset("/Game/Materials/MI_Mat_Steel_Worn")

    for mname in model_names:
        staged = os.path.join(staging_dir, f"{mname}.fbx")
        src_fbx = os.path.join(MODELS_DIR, f"{mname}.fbx")
        if os.path.exists(src_fbx):
            if (not os.path.exists(staged)) or (os.path.getmtime(src_fbx) > os.path.getmtime(staged)):
                shutil.copy2(src_fbx, staged)
        elif not os.path.exists(staged):
            zlog_fn(f"[FBX WARN] Falta: {staged} y {src_fbx}")
            continue

        options = unreal.FbxImportUI()
        options.set_editor_property("import_mesh", True)
        options.set_editor_property("import_textures", False)
        options.set_editor_property("import_materials", False)
        options.set_editor_property("import_as_skeletal", False)
        options.set_editor_property("automated_import_should_detect_type", False)
        options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        sm_data = options.get_editor_property("static_mesh_import_data")
        if sm_data:
            sm_data.set_editor_property("combine_meshes", True)
            sm_data.set_editor_property("auto_generate_collision", True)
            sm_data.set_editor_property("generate_lightmap_u_vs", False)
            try:
                sm_data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
            except Exception:
                pass

        task = unreal.AssetImportTask()
        task.set_editor_property("filename", staged.replace("\\", "/"))
        task.set_editor_property("destination_path", "/Game/Models")
        task.set_editor_property("destination_name", mname)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("replace_existing_settings", True)
        task.set_editor_property("save", False)
        task.set_editor_property("options", options)
        asset_tools.import_asset_tasks([task])

        sm = eal.load_asset(f"/Game/Models/{mname}")
        if sm:
            static_mats = list(sm.get_editor_property("static_materials"))
            try:
                num_sec = sm.get_num_sections(0)
                if num_sec > 0 and len(static_mats) > num_sec:
                    static_mats = static_mats[:num_sec]
            except Exception:
                pass

            # Mapeo explicito exacto para las mallas Hero 2K (garantiza slots limpios aun al reimportar sobre mallas v3 antiguas)
            hero_explicit_slots = {
                "SM_ZombieSlow":       ["Mat_Hero_Zombie", "Mat_Zombie_Eye"],
                "SM_Zombie_Body":      ["Mat_Hero_Zombie"],
                "SM_Zombie_Head":      ["Mat_Hero_Zombie", "Mat_Zombie_Eye"],
                "SM_Zombie_ArmL":      ["Mat_Hero_Zombie"],
                "SM_Zombie_ArmR":      ["Mat_Hero_Zombie"],
                "SM_ZombieFat_Body":   ["Mat_Hero_ZombieFat"],
                "SM_ZombieFat_Head":   ["Mat_Hero_ZombieFat", "Mat_Zombie_Eye"],
                "SM_ZombieFat_ArmL":   ["Mat_Hero_ZombieFat"],
                "SM_ZombieFat_ArmR":   ["Mat_Hero_ZombieFat"],
                "SM_ZombieDwarf_Body": ["Mat_Hero_ZombieDwarf"],
                "SM_ZombieDwarf_Head": ["Mat_Hero_ZombieDwarf", "Mat_Zombie_Eye"],
                "SM_ZombieDwarf_ArmL": ["Mat_Hero_ZombieDwarf"],
                "SM_ZombieDwarf_ArmR": ["Mat_Hero_ZombieDwarf"],
                "SM_BeastFast":        ["Mat_Hero_Beast", "Mat_Lamp_Red"],
                "SM_Beast_Body":       ["Mat_Hero_Beast"],
                "SM_Beast_Head":       ["Mat_Hero_Beast", "Mat_Lamp_Red"],
                "SM_FinalBoss":        ["Mat_Hero_Boss", "Mat_Boss_Core", "Mat_Boss_Visor"],
                "SM_Boss_Body":        ["Mat_Hero_Boss", "Mat_Boss_Core"],
                "SM_Boss_Head":        ["Mat_Hero_Boss", "Mat_Boss_Visor"],
                "SM_Boss_ArmL":        ["Mat_Hero_Boss", "Mat_Boss_Core"],
                "SM_Boss_ArmR":        ["Mat_Hero_Boss", "Mat_Boss_Core"],
                "SM_Boss_OrbProjectile": ["Mat_Hero_BossOrb", "Mat_Boss_Core"],
                "SM_Boss_MortarBomb":    ["Mat_Hero_BossBomb", "Mat_Boss_Core"],
            }

            mats_sorted = sorted(ue_mats.items(), key=lambda kv: -len(kv[0]))
            exp_list = hero_explicit_slots.get(mname)
            for s_idx, smat in enumerate(static_mats):
                if exp_list and s_idx < len(exp_list):
                    slot_str = exp_list[s_idx]
                    smat.set_editor_property("material_slot_name", unreal.Name(slot_str))
                else:
                    imp_str = str(smat.get_editor_property("imported_material_slot_name"))
                    slot_str = imp_str if (imp_str and imp_str != "None") else str(smat.get_editor_property("material_slot_name"))
                    if imp_str and imp_str != "None" and str(smat.get_editor_property("material_slot_name")) != imp_str:
                        smat.set_editor_property("material_slot_name", unreal.Name(imp_str))
                matched = None
                for k, mi in mats_sorted:
                    if slot_str == k or slot_str.startswith(k):
                        matched = mi
                        break
                if not matched:
                    matched = fallback_mi
                if matched:
                    smat.set_editor_property("material_interface", matched)
                    sm.set_material(s_idx, matched)
            sm.set_editor_property("static_materials", static_mats)
            if mname in COMPLEX_COLLISION_MODELS:
                bs = sm.get_editor_property("body_setup")
                if bs:
                    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            try:
                eal.save_loaded_asset(sm)
            except Exception:
                pass
            zlog_fn(f"[FBX OK] {mname} ({len(static_mats)} slots)")

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn(f"[step_models] Lote de {len(model_names)} modelos guardado.")


def _recreate_clean_bp(folder, name, parent_class=unreal.Actor):
    path = f"{folder}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    return bu.get_or_create_blueprint(folder, name, parent_class)


def step_blueprints(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if les and les.is_in_play_in_editor():
        les.editor_request_end_play()

    # Cargar meshes
    def lm(n):
        return eal.load_asset(f"/Game/Models/{n}")

    # A) BP_RoomDoor
    bp_door = _recreate_clean_bp("/Game/Blueprints/Interactables", "BP_RoomDoor")
    dr = bu.get_root_handle(bp_door)
    _, cf = bu.add_component_to_blueprint(bp_door, unreal.StaticMeshComponent, "DoorFrameMesh", dr)
    if cf:
        cf.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        cf.set_editor_property("static_mesh", lm("SM_DoorFrame"))
        cf.set_collision_profile_name("BlockAll")
    _, cl_l = bu.add_component_to_blueprint(bp_door, unreal.StaticMeshComponent, "DoorLeafLeft", dr)
    if cl_l:
        cl_l.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        cl_l.set_editor_property("static_mesh", lm("SM_DoorLeaf"))
        cl_l.set_collision_profile_name("BlockAllDynamic")
    _, cl_r = bu.add_component_to_blueprint(bp_door, unreal.StaticMeshComponent, "DoorLeafRight", dr)
    if cl_r:
        cl_r.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        cl_r.set_editor_property("static_mesh", lm("SM_DoorLeaf"))
        cl_r.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0))
        cl_r.set_collision_profile_name("BlockAllDynamic")
    _, cdbox = bu.add_component_to_blueprint(bp_door, unreal.BoxComponent, "DoorBlockingCollision", dr)
    if cdbox:
        cdbox.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 210.0))
        cdbox.set_editor_property("box_extent", unreal.Vector(28.0, 175.0, 208.0))
        cdbox.set_collision_profile_name("BlockAll")
    for lname, lx in (("DoorLampLightFront", -68.0), ("DoorLampLightBack", 68.0)):
        _, lcomp = bu.add_component_to_blueprint(bp_door, unreal.PointLightComponent, lname, dr)
        if lcomp:
            lcomp.set_editor_property("relative_location", unreal.Vector(lx, 0.0, 415.0))
            lcomp.set_editor_property("intensity", 480.0)
            lcomp.set_editor_property("attenuation_radius", 340.0)
            lcomp.set_editor_property("light_color", unreal.Color(r=255, g=45, b=35, a=255))
            lcomp.set_editor_property("cast_shadows", False)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp_door)

    # B) BP_SpawnWindow (Brecha + Reja)
    bp_win = _recreate_clean_bp("/Game/Blueprints/Interactables", "BP_SpawnWindow")
    wr = bu.get_root_handle(bp_win)
    _, cb = bu.add_component_to_blueprint(bp_win, unreal.StaticMeshComponent, "BreachBodyMesh", wr)
    if cb:
        cb.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        cb.set_editor_property("static_mesh", lm("SM_SpawnBreach"))
        cb.set_collision_profile_name("BlockAll")
    _, cg = bu.add_component_to_blueprint(bp_win, unreal.StaticMeshComponent, "BreachGateMesh", wr)
    if cg:
        cg.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        cg.set_editor_property("static_mesh", lm("SM_BreachGate"))
        cg.set_editor_property("relative_location", unreal.Vector(128.0, 95.0, 6.0))
        cg.set_collision_profile_name("NoCollision")
    _, cw = bu.add_component_to_blueprint(bp_win, unreal.PointLightComponent, "BreachCavernLight", wr)
    if cw:
        cw.set_editor_property("relative_location", unreal.Vector(72.0, 0.0, 150.0))
        cw.set_editor_property("intensity", 750.0)
        cw.set_editor_property("attenuation_radius", 340.0)
        cw.set_editor_property("light_color", unreal.Color(r=255, g=85, b=30, a=255))
        cw.set_editor_property("cast_shadows", False)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp_win)

    # C) BP_WeaponLocker (Caja Militar + Tapa)
    bp_loc = _recreate_clean_bp("/Game/Blueprints/Interactables", "BP_WeaponLocker")
    lr = bu.get_root_handle(bp_loc)
    _, clb = bu.add_component_to_blueprint(bp_loc, unreal.StaticMeshComponent, "CrateBodyMesh", lr)
    if clb:
        clb.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        clb.set_editor_property("static_mesh", lm("SM_WeaponCrate_Body"))
        clb.set_collision_profile_name("BlockAll")
    _, cld = bu.add_component_to_blueprint(bp_loc, unreal.StaticMeshComponent, "CrateLidMesh", lr)
    if cld:
        cld.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        cld.set_editor_property("static_mesh", lm("SM_WeaponCrate_Lid"))
        cld.set_editor_property("relative_location", unreal.Vector(-45.0, 0.0, 80.0))
        cld.set_collision_profile_name("NoCollision")
    _, cll = bu.add_component_to_blueprint(bp_loc, unreal.PointLightComponent, "LockerAuraLight", lr)
    if cll:
        cll.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 120.0))
        cll.set_editor_property("intensity", 850.0)
        cll.set_editor_property("attenuation_radius", 360.0)
        cll.set_editor_property("light_color", unreal.Color(r=255, g=200, b=75, a=255))
        cll.set_editor_property("cast_shadows", False)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp_loc)

    # D) Drops & Llave
    drops_cfg = [
        ("BP_Drop_Medkit", lm("SM_Drop_Medkit"), (1.15, 1.15, 1.15), (40, 255, 95), 420.0),
        ("BP_Drop_Shield", lm("SM_Drop_Shield"), (1.15, 1.15, 1.15), (45, 160, 255), 420.0),
        ("BP_Drop_Ammo",   lm("SM_Drop_Ammo"),   (1.20, 1.20, 1.20), (255, 210, 45), 420.0),
        ("BP_Drop_Points", lm("SM_Drop_Points"), (1.15, 1.15, 1.15), (255, 190, 40), 420.0),
        ("BP_RoomKey",     lm("SM_RoomKey"),     (1.75, 1.75, 1.75), (255, 215, 70), 650.0),
    ]
    for bname, sm_obj, sc, lcol, lint in drops_cfg:
        bp_d = _recreate_clean_bp("/Game/Blueprints/Interactables", bname)
        r = bu.get_root_handle(bp_d)
        _, cs = bu.add_component_to_blueprint(bp_d, unreal.SphereComponent, "PickupTriggerSphere", r)
        if cs:
            cs.set_editor_property("sphere_radius", 85.0)
            cs.set_collision_profile_name("NoCollision")
        _, cv = bu.add_component_to_blueprint(bp_d, unreal.StaticMeshComponent, "DropVisualMesh_BlenderReady", r)
        if cv and sm_obj:
            cv.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            cv.set_editor_property("static_mesh", sm_obj)
            cv.set_editor_property("relative_scale3d", unreal.Vector(*sc))
            cv.set_collision_profile_name("NoCollision")
        _, cl = bu.add_component_to_blueprint(bp_d, unreal.PointLightComponent, "DropGlowLight", r)
        if cl:
            cl.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 28.0))
            cl.set_editor_property("intensity", lint)
            cl.set_editor_property("attenuation_radius", 260.0)
            cl.set_editor_property("light_color", unreal.Color(r=lcol[0], g=lcol[1], b=lcol[2], a=255))
            cl.set_editor_property("cast_shadows", False)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp_d)

    # E) Enemigos limpios
    for bp_ename, sm_name, z_off, rad, hh, is_boss in [
        ("BP_ZombieSlow", "SM_ZombieSlow", -88.0, 34.0, 88.0, False),
        ("BP_BeastFast",  "SM_BeastFast",  -88.0, 34.0, 88.0, False),
        ("BP_FinalBoss",  "SM_FinalBoss", -150.0, 62.0, 150.0, True),
    ]:
        bp_e = _recreate_clean_bp("/Game/Blueprints/Enemies", bp_ename, unreal.Character)
        er = bu.get_root_handle(bp_e)
        cdo_e = unreal.get_default_object(bp_e.generated_class())
        cap = cdo_e.get_editor_property("capsule_component")
        if cap:
            cap.set_editor_property("capsule_radius", rad)
            cap.set_editor_property("capsule_half_height", hh)
            cap.set_collision_profile_name("OverlapAllDynamic")
        cmc = cdo_e.get_editor_property("character_movement")
        if cmc:
            cmc.set_editor_property("gravity_scale", 0.0)
            cmc.set_editor_property("default_land_movement_mode", unreal.MovementMode.MOVE_NONE)
            cmc.set_editor_property("default_water_movement_mode", unreal.MovementMode.MOVE_NONE)
        skm = cdo_e.get_editor_property("mesh")
        if skm:
            skm.set_editor_property("skeletal_mesh_asset", None)
            skm.set_editor_property("visible", False)
            skm.set_editor_property("hidden_in_game", True)
        vis_name = "BossVisualMesh_BlenderReady" if is_boss else "EnemyVisualMesh_BlenderReady"
        _, ce = bu.add_component_to_blueprint(bp_e, unreal.StaticMeshComponent, vis_name, er)
        sm_e = lm(sm_name)
        if ce and sm_e:
            ce.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            ce.set_editor_property("static_mesh", sm_e)
            ce.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, z_off))
            ce.set_collision_profile_name("NoCollision")
            ce.set_editor_property("cast_shadow", True)
        if is_boss:
            _, cba = bu.add_component_to_blueprint(bp_e, unreal.PointLightComponent, "BossAuraLight", er)
            if cba:
                cba.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 130.0))
                cba.set_editor_property("intensity", 1200.0)
                cba.set_editor_property("attenuation_radius", 520.0)
                cba.set_editor_property("light_color", unreal.Color(r=255, g=65, b=45, a=255))
                cba.set_editor_property("cast_shadows", False)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp_e)

    # F) Jugador BP_ZompickCharacter limpio
    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
    if bp_char:
        eal.delete_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
    eal.duplicate_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter", "/Game/Blueprints/Core/BP_ZompickCharacter")
    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")

    cdo_char = unreal.get_default_object(bp_char.generated_class())
    skm0 = cdo_char.get_editor_property("mesh")
    if skm0:
        skm0.set_editor_property("visible", False)
        skm0.set_editor_property("hidden_in_game", True)
        skm0.set_editor_property("owner_no_see", True)
    _, fp_skm = bu.find_subobject_by_name(bp_char, "FirstPersonMesh")
    if fp_skm:
        fp_skm.set_editor_property("visible", False)
        fp_skm.set_editor_property("hidden_in_game", True)
        fp_skm.set_editor_property("owner_no_see", True)

    root_h = bu.get_root_handle(bp_char)
    cam_h, comp_cam = bu.find_subobject_by_class(bp_char, unreal.CameraComponent)
    parent_cam = cam_h if cam_h is not None else root_h
    if comp_cam:
        comp_cam.set_editor_property("field_of_view", 90.0)

    _, ca = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "FirstPersonArmsMesh_BlenderReady", parent_cam)
    if ca and lm("SM_FirstPersonArms"):
        ca.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        ca.set_editor_property("static_mesh", lm("SM_FirstPersonArms"))
        ca.set_editor_property("relative_location", unreal.Vector(34.0, 15.0, -17.0))
        ca.set_editor_property("relative_scale3d", unreal.Vector(0.78, 0.78, 0.78))
        ca.set_editor_property("cast_shadow", False)
        ca.set_collision_profile_name("NoCollision")
    _, ck = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "WeaponSlot1_KnifeMesh_BlenderReady", parent_cam)
    if ck and lm("SM_Knife"):
        ck.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        ck.set_editor_property("static_mesh", lm("SM_Knife"))
        ck.set_editor_property("relative_location", unreal.Vector(32.0, 11.0, -15.0))
        ck.set_editor_property("relative_rotation", unreal.Rotator(roll=-14.0, pitch=20.0, yaw=-16.0))
        ck.set_editor_property("relative_scale3d", unreal.Vector(1.15, 1.15, 1.15))
        ck.set_editor_property("cast_shadow", False)
        ck.set_collision_profile_name("NoCollision")
        ck.set_editor_property("visible", False)
        ck.set_editor_property("hidden_in_game", True)
    _, cg = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "WeaponSlot2_GunMesh_BlenderReady", parent_cam)
    if cg and lm("SM_Pistol"):
        cg.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        cg.set_editor_property("static_mesh", lm("SM_Pistol"))
        cg.set_editor_property("relative_location", unreal.Vector(34.0, 15.0, -17.0))
        cg.set_editor_property("relative_scale3d", unreal.Vector(0.88, 0.88, 0.88))
        cg.set_editor_property("cast_shadow", False)
        cg.set_collision_profile_name("NoCollision")
    _, cm = bu.add_component_to_blueprint(bp_char, unreal.PointLightComponent, "MuzzleFlashLight", parent_cam)
    if cm:
        cm.set_editor_property("relative_location", unreal.Vector(65.0, 15.0, -10.0))
        cm.set_editor_property("intensity", 0.0)
        cm.set_editor_property("attenuation_radius", 320.0)
        cm.set_editor_property("cast_shadows", False)

    for wc_name, wbp_path in [
        ("ZompickHUDWidgetComp", "/Game/UI/WBP_HUD"),
        ("ZompickMainMenuWidgetComp", "/Game/UI/WBP_MainMenu"),
        ("ZompickSettingsWidgetComp", "/Game/UI/WBP_SettingsMenu"),
        ("ZompickPauseWidgetComp", "/Game/UI/WBP_PauseMenu"),
        ("ZompickGameOverWidgetComp", "/Game/UI/WBP_GameOver"),
        ("ZompickVictoryWidgetComp", "/Game/UI/WBP_Victory"),
    ]:
        wbp_asset = eal.load_asset(wbp_path)
        _, wc_obj = bu.add_component_to_blueprint(bp_char, unreal.WidgetComponent, wc_name, root_h)
        if wc_obj and wbp_asset:
            wc_obj.set_editor_property("space", unreal.WidgetSpace.SCREEN)
            wc_obj.set_editor_property("widget_class", wbp_asset.generated_class())
            wc_obj.set_editor_property("draw_size", unreal.IntPoint(1920, 1080))
            wc_obj.set_collision_profile_name("NoCollision")
            wc_obj.set_editor_property("visible", True)

    unreal.BlueprintEditorLibrary.compile_blueprint(bp_char)
    for gm_path in ["/Game/Blueprints/Core/BP_ZompickGameMode", "/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode"]:
        gm_b = eal.load_asset(gm_path)
        if gm_b:
            cdo_gm = unreal.get_default_object(gm_b.generated_class())
            cdo_gm.set_editor_property("default_pawn_class", bp_char.generated_class())
            unreal.BlueprintEditorLibrary.compile_blueprint(gm_b)

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn("[step_blueprints] Todos los Blueprints v2 reconstruidos limpios y guardados.")


def _spawn_prop(mesh, label, folder, loc, yaw=0.0, scale=(1.0, 1.0, 1.0), collision="BlockAll"):
    if not mesh:
        return None
    act = actor_sub.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(*loc),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw)
    )
    if not act:
        return None
    act.set_actor_label(label)
    act.set_folder_path(folder)
    act.set_mobility(unreal.ComponentMobility.STATIC if collision == "NoCollision" else unreal.ComponentMobility.MOVABLE)
    smc = act.get_editor_property("static_mesh_component")
    smc.set_editor_property("static_mesh", mesh)
    smc.set_collision_profile_name(collision)
    act.set_actor_scale3d(unreal.Vector(*scale))
    return act


def _spawn_light(label, folder, loc, intensity=7.0, radius=1450.0, color=(255, 240, 215)):
    la = actor_sub.spawn_actor_from_class(unreal.PointLight, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
    if not la:
        return None
    la.set_actor_label(label)
    la.set_folder_path(folder)
    plc = la.get_editor_property("point_light_component")
    if plc:
        plc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        plc.set_editor_property("intensity", float(intensity))
        plc.set_editor_property("attenuation_radius", float(radius))
        plc.set_editor_property("use_inverse_squared_falloff", False)
        plc.set_editor_property("light_falloff_exponent", 1.35)
        plc.set_editor_property("light_color", unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
        plc.set_editor_property("cast_shadows", False)
    return la


def _spawn_3d_sign(label, folder, loc_xyz, yaw_deg, text_str, world_size, rgb):
    tra = actor_sub.spawn_actor_from_class(
        unreal.TextRenderActor,
        unreal.Vector(loc_xyz[0], loc_xyz[1], loc_xyz[2]),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_deg)
    )
    if not tra:
        return None
    tra.set_actor_label(label)
    tra.set_folder_path(folder)
    trc = tra.get_editor_property("text_render")
    if trc:
        trc.set_text(unreal.Text(text_str))
        trc.set_editor_property("world_size", world_size)
        try:
            trc.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER)
        except Exception:
            pass
        trc.set_text_render_color(unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255))
    return tra


def step_level(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    mi_floor = eal.load_asset("/Game/Materials/MI_Zompick_Floor")
    mi_bfloor = eal.load_asset("/Game/Materials/MI_Zompick_BossFloor")
    mi_wall = eal.load_asset("/Game/Materials/MI_Zompick_Wall")
    mi_ceil = eal.load_asset("/Game/Materials/MI_Zompick_Ceiling")
    mi_pillar = eal.load_asset("/Game/Materials/MI_BossArena_Pillar")
    centered_cube = eal.load_asset("/Engine/BasicShapes/Cube")

    meshes = {n: eal.load_asset(f"/Game/Models/{n}") for n in V2_STRUCT_MODELS + V2_ITEM_MODELS + V2_PROP_MODELS}

    destroy_prefixes = (
        "Sala1_Puerta", "Sala2_Puerta", "Sala3_Puerta", "Sala4_Puerta",
        "Sala1_Ventana", "Sala2_Ventana", "Sala3_Ventana", "Sala4_Ventana", "Sala5_Ventana",
        "Sala1_Armero", "Sala2_Armero", "Sala3_Armero", "Sala4_Armero", "Sala5_Armero",
        "Cartel3D_", "Pool_", "FinalBoss_Sala5", "Sala5_JefeFinal",
        "Decor_", "Sala1_Techo", "Sala2_Techo", "Sala3_Techo", "Sala4_Techo", "Sala5_Techo",
        "RoomLight_", "Sala4_DintelExtra",
    )
    for act in list(actor_sub.get_all_level_actors()):
        if act.get_actor_label().startswith(destroy_prefixes):
            actor_sub.destroy_actor(act)

    for act in actor_sub.get_all_level_actors():
        lbl = act.get_actor_label()
        if any(k in lbl for k in ("_Piso", "_Muro", "_Dintel")):
            smc = act.get_editor_property("static_mesh_component")
            if smc:
                if "Sala5_Piso" in lbl and mi_bfloor:
                    smc.set_material(0, mi_bfloor)
                elif "_Piso" in lbl and mi_floor:
                    smc.set_material(0, mi_floor)
                elif mi_wall:
                    smc.set_material(0, mi_wall)
        elif "Sala5_PilarArena" in lbl and mi_pillar:
            smc = act.get_editor_property("static_mesh_component")
            if smc:
                smc.set_material(0, mi_pillar)

    if centered_cube and mi_wall:
        d_extra = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(7700.0, 0.0, 580.0), unreal.Rotator(0, 0, 0))
        if d_extra:
            d_extra.set_actor_label("Sala4_DintelExtra_Sala5")
            d_extra.set_folder_path("Zompick_Map/Sala_4")
            smc = d_extra.get_editor_property("static_mesh_component")
            smc.set_editor_property("static_mesh", centered_cube)
            smc.set_material(0, mi_wall)
            d_extra.set_actor_scale3d(unreal.Vector(0.45, 28.0, 1.2))

    # Calibrar PostProcessVolume (AEM_MANUAL + Bias 0.0) con luces de techo non-inverse-squared
    for act in actor_sub.get_all_level_actors():
        cn = act.get_class().get_name()
        if cn == "PostProcessVolume":
            act.set_editor_property("unbound", True)
            pps = act.get_editor_property("settings")
            pps.set_editor_property("override_auto_exposure_method", True)
            pps.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
            pps.set_editor_property("override_auto_exposure_bias", True)
            pps.set_editor_property("auto_exposure_bias", 0.0)
            pps.set_editor_property("override_bloom_intensity", True)
            pps.set_editor_property("bloom_intensity", 0.14)
            act.set_editor_property("settings", pps)
        elif cn == "DirectionalLight":
            for lc in act.get_components_by_class(unreal.DirectionalLightComponent):
                lc.set_intensity(1.8)
        elif cn == "SkyLight":
            for slc in act.get_components_by_class(unreal.SkyLightComponent):
                slc.set_intensity(2.2)

    bp_door = eal.load_asset("/Game/Blueprints/Interactables/BP_RoomDoor")
    bp_win = eal.load_asset("/Game/Blueprints/Interactables/BP_SpawnWindow")
    bp_loc = eal.load_asset("/Game/Blueprints/Interactables/BP_WeaponLocker")
    bp_zslow = eal.load_asset("/Game/Blueprints/Enemies/BP_ZombieSlow")
    bp_bfast = eal.load_asset("/Game/Blueprints/Enemies/BP_BeastFast")
    bp_boss = eal.load_asset("/Game/Blueprints/Enemies/BP_FinalBoss")
    bp_key = eal.load_asset("/Game/Blueprints/Interactables/BP_RoomKey")
    bp_drop_map = {
        "Medkit": eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Medkit"),
        "Shield": eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Shield"),
        "Ammo":   eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Ammo"),
        "Points": eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Points"),
    }
    bp_orb = eal.load_asset("/Game/Blueprints/Enemies/BP_BossProjectile")
    zero_rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0)

    ed = actor_sub.spawn_actor_from_class(bp_door.generated_class(), unreal.Vector(-1080.0, 0.0, 0.0), zero_rot)
    if ed:
        ed.set_actor_label("Sala1_PuertaEntrada_Sellada")
        ed.set_folder_path("Zompick_Map/Sala_1")
        ed.set_editor_property("tags", [unreal.Name("ZompickDoor"), unreal.Name("DoorType:EntrySealed"), unreal.Name("Room:1")])

    for r in ROOMS_LAYOUT:
        idx = r["idx"]
        folder = f"Zompick_Map/Sala_{idx}"
        decor_folder = f"Zompick_Map/Decoracion_Sala_{idx}"
        x_min, x_max = r["x_min"], r["x_max"]
        x_center = (x_min + x_max) * 0.5
        x_len = x_max - x_min
        y_half = r["y_half"]
        z_h = r["z_h"]

        if centered_cube and mi_ceil:
            ca = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x_center, 0.0, z_h + 15.0), zero_rot)
            if ca:
                ca.set_actor_label(f"Sala{idx}_TechoCompleto")
                ca.set_folder_path(folder)
                smc = ca.get_editor_property("static_mesh_component")
                smc.set_editor_property("static_mesh", centered_cube)
                smc.set_material(0, mi_ceil)
                ca.set_actor_scale3d(unreal.Vector(x_len / 100.0, (y_half * 2.0) / 100.0, 0.30))

        if idx < 5:
            exit_d = actor_sub.spawn_actor_from_class(bp_door.generated_class(), unreal.Vector(x_max, 0.0, 0.0), zero_rot)
            if exit_d:
                exit_d.set_actor_label(f"Sala{idx}_PuertaSalida_HaciaSala{idx+1}")
                exit_d.set_folder_path(folder)
                exit_d.set_editor_property("tags", [
                    unreal.Name("ZompickDoor"), unreal.Name("DoorType:ExitLocked"),
                    unreal.Name(f"FromRoom:{idx}"), unreal.Name(f"ToRoom:{idx+1}")
                ])
            _spawn_3d_sign(
                f"Cartel3D_Sala{idx}_Puerta_Titulo", "Zompick_Map/Carteles3D",
                (x_max - 42.0, 0.0, 472.0), 180.0,
                f"PUERTA SALA {idx} -> {idx+1}", 26.0, (255, 130, 85)
            )
            _spawn_3d_sign(
                f"Cartel3D_Sala{idx}_Puerta_Info", "Zompick_Map/Carteles3D",
                (x_max - 42.0, 0.0, 444.0), 180.0,
                "Elimina al ULTIMO enemigo -> Recoge LLAVE -> Presiona [E]", 17.0, (225, 235, 245)
            )
            _spawn_prop(meshes.get("SM_Floor_Hazard"), f"Decor_S{idx}_DoorHazard", decor_folder, (x_max - 90.0, 0.0, 0.2), yaw=0.0, scale=(1.0, 0.9, 1.0), collision="NoCollision")
            _spawn_prop(meshes.get("SM_Prop_WallPanelLight"), f"Decor_S{idx}_BeaconN", decor_folder, (x_max - 22.0, -210.0, 260.0), yaw=180.0, collision="NoCollision")
            _spawn_prop(meshes.get("SM_Prop_WallPanelLight"), f"Decor_S{idx}_BeaconS", decor_folder, (x_max - 22.0,  210.0, 260.0), yaw=180.0, collision="NoCollision")

        win_xs = [x_center - x_len * 0.26, x_center + x_len * 0.24]
        win_specs = [
            (1, win_xs[0], -y_half + 20.0,  90.0),
            (2, win_xs[1], -y_half + 20.0,  90.0),
            (3, win_xs[0],  y_half - 20.0, -90.0),
            (4, win_xs[1],  y_half - 20.0, -90.0),
        ]
        for w_num, wx, wy, wyaw in win_specs:
            wa = actor_sub.spawn_actor_from_class(bp_win.generated_class(), unreal.Vector(wx, wy, 0.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=wyaw))
            if wa:
                wa.set_actor_label(f"Sala{idx}_VentanaSpawn_{w_num}")
                wa.set_folder_path(folder)
                wa.set_editor_property("tags", [unreal.Name("ZompickSpawnWindow"), unreal.Name(f"Room:{idx}"), unreal.Name(f"WindowIndex:{w_num}")])
            hy = wy + (155.0 if wy < 0 else -155.0)
            _spawn_prop(meshes.get("SM_Floor_Hazard"), f"Decor_S{idx}_BreachHazard_{w_num}", decor_folder, (wx, hy, 0.2), yaw=wyaw, scale=(0.8, 0.65, 1.0), collision="NoCollision")

        loc_y = (-y_half + 85.0) if (idx % 2 == 1) else (y_half - 85.0)
        loc_yaw = 90.0 if (idx % 2 == 1) else -90.0
        la = actor_sub.spawn_actor_from_class(bp_loc.generated_class(), unreal.Vector(x_center, loc_y, 0.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=loc_yaw))
        if la:
            la.set_actor_label(f"Sala{idx}_ArmeroAleatorio_500pts")
            la.set_folder_path(folder)
            la.set_editor_property("tags", [unreal.Name("ZompickWeaponLocker"), unreal.Name(f"Room:{idx}"), unreal.Name("Cost:500")])
        sign_y = loc_y + (20.0 if loc_y < 0 else -20.0)
        _spawn_3d_sign(f"Cartel3D_Sala{idx}_Armero_Titulo", "Zompick_Map/Carteles3D", (x_center, sign_y, 195.0), loc_yaw, "CAJA DE ARMAS [500 PTS]", 28.0, (255, 212, 65))
        _spawn_3d_sign(f"Cartel3D_Sala{idx}_Armero_Info", "Zompick_Map/Carteles3D", (x_center, sign_y, 165.0), loc_yaw, "Presiona [E] para sortear arma (reemplaza el arma en tu mano)", 18.0, (220, 236, 255))

        lamp_xs = [x_min + x_len * 0.25, x_min + x_len * 0.75] if idx < 5 else [x_min + x_len * 0.22, x_min + x_len * 0.50, x_min + x_len * 0.78]
        lamp_ys = [-y_half * 0.45, y_half * 0.45]
        l_idx = 0
        for lx in lamp_xs:
            for ly in lamp_ys:
                l_idx += 1
                _spawn_prop(meshes.get("SM_Prop_CeilingLamp"), f"Decor_S{idx}_Lamp_{l_idx}", decor_folder, (lx, ly, z_h), yaw=0.0, collision="NoCollision")
                _spawn_light(
                    f"RoomLight_S{idx}_{l_idx}", decor_folder,
                    (lx, ly, z_h - 55.0),
                    intensity=5.2 if idx < 5 else 6.8,
                    radius=1600.0 if idx < 5 else 1900.0,
                    color=(255, 240, 215) if idx < 5 else (255, 220, 205),
                )

        pil_xs = [x_min + 220.0, x_center - 320.0, x_center + 320.0, x_max - 220.0] if idx < 5 else [x_min + 250.0, x_center, x_max - 250.0]
        p_sz = z_h / 520.0
        for pi, px in enumerate(pil_xs, start=1):
            _spawn_prop(meshes.get("SM_Prop_Pilaster"), f"Decor_S{idx}_PilN_{pi}", decor_folder, (px, -y_half + 20.0, 0.0), yaw=90.0, scale=(1.0, 1.0, p_sz), collision="BlockAll")
            _spawn_prop(meshes.get("SM_Prop_Pilaster"), f"Decor_S{idx}_PilS_{pi}", decor_folder, (px,  y_half - 20.0, 0.0), yaw=-90.0, scale=(1.0, 1.0, p_sz), collision="BlockAll")

        num_seg = int((x_len - 200.0) // 400.0)
        start_x = x_center - (num_seg - 1) * 200.0
        for ti in range(num_seg):
            tx = start_x + ti * 400.0
            _spawn_prop(meshes.get("SM_Trim_Top"), f"Decor_S{idx}_TopN_{ti+1}", decor_folder, (tx, -y_half + 20.0, z_h - 38.0), yaw=90.0, collision="NoCollision")
            _spawn_prop(meshes.get("SM_Trim_Top"), f"Decor_S{idx}_TopS_{ti+1}", decor_folder, (tx,  y_half - 20.0, z_h - 38.0), yaw=-90.0, collision="NoCollision")
            _spawn_prop(meshes.get("SM_Prop_PipeRun"), f"Decor_S{idx}_PipeN_{ti+1}", decor_folder, (tx, -y_half + 20.0, z_h - 105.0), yaw=90.0, collision="NoCollision")
            _spawn_prop(meshes.get("SM_Prop_PipeRun"), f"Decor_S{idx}_PipeS_{ti+1}", decor_folder, (tx,  y_half - 20.0, z_h - 105.0), yaw=-90.0, collision="NoCollision")
        _spawn_prop(meshes.get("SM_Trim_Base"), f"Decor_S{idx}_BaseN_Mid", decor_folder, (x_center, -y_half + 20.0, 0.0), yaw=90.0, collision="NoCollision")
        _spawn_prop(meshes.get("SM_Trim_Base"), f"Decor_S{idx}_BaseS_Mid", decor_folder, (x_center,  y_half - 20.0, 0.0), yaw=-90.0, collision="NoCollision")

        corner_props = [
            ("SM_Prop_Crate",      (x_min + 170.0, -y_half + 140.0, 0.0), 12.0),
            ("SM_Prop_CrateSmall", (x_min + 275.0, -y_half + 125.0, 0.0), -18.0),
            ("SM_Prop_Barrel",     (x_min + 150.0, -y_half + 250.0, 0.0), 0.0),
            ("SM_Prop_Crate",      (x_min + 180.0,  y_half - 140.0, 0.0), -8.0),
            ("SM_Prop_Barrel",     (x_min + 280.0,  y_half - 135.0, 0.0), 35.0),
            ("SM_Prop_Crate",      (x_max - 210.0, -y_half + 140.0, 0.0), 22.0),
            ("SM_Prop_Barrel",     (x_max - 150.0, -y_half + 240.0, 0.0), 0.0),
            ("SM_Prop_CrateSmall", (x_max - 210.0,  y_half - 140.0, 0.0), -14.0),
            ("SM_Prop_Barrel",     (x_max - 145.0,  y_half - 230.0, 0.0), 0.0),
        ]
        if idx in (2, 3, 4):
            corner_props.extend([
                ("SM_Prop_Crate",  (x_center - 140.0, -340.0, 0.0), 25.0),
                ("SM_Prop_Barrel", (x_center - 190.0, -265.0, 0.0), 0.0),
                ("SM_Prop_Crate",  (x_center + 150.0,  340.0, 0.0), -20.0),
            ])
        for ci, (pmesh, ploc, pyaw) in enumerate(corner_props, start=1):
            _spawn_prop(meshes.get(pmesh), f"Decor_S{idx}_Cover_{ci}", decor_folder, ploc, yaw=pyaw, collision="BlockAll")

    pool_folder = "Zompick_Map/RuntimePools"
    for i in range(24):
        e = actor_sub.spawn_actor_from_class(bp_zslow.generated_class(), unreal.Vector(-2500.0 - i * 160.0, -2500.0, -600.0), zero_rot)
        if e:
            e.set_actor_label(f"Pool_Enemy_ZombieSlow_{i+1:02d}")
            e.set_folder_path(pool_folder)
            e.set_editor_property("tags", [unreal.Name("ZompickPooledEnemy"), unreal.Name("EnemyType:ZombieSlow"), unreal.Name(f"PoolIdx:{i}")])
    for i in range(16):
        e = actor_sub.spawn_actor_from_class(bp_bfast.generated_class(), unreal.Vector(-2500.0 - i * 160.0, -2900.0, -600.0), zero_rot)
        if e:
            e.set_actor_label(f"Pool_Enemy_BeastFast_{i+1:02d}")
            e.set_folder_path(pool_folder)
            e.set_editor_property("tags", [unreal.Name("ZompickPooledEnemy"), unreal.Name("EnemyType:BeastFast"), unreal.Name(f"PoolIdx:{i}")])
    boss = actor_sub.spawn_actor_from_class(bp_boss.generated_class(), unreal.Vector(9850.0, 0.0, 160.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0))
    if boss:
        boss.set_actor_label("Sala5_JefeFinal_Boss")
        boss.set_folder_path("Zompick_Map/Sala_5")
        boss.set_editor_property("tags", [unreal.Name("ZompickEnemy"), unreal.Name("ZompickFinalBoss")])
    for r_idx in range(1, 5):
        k = actor_sub.spawn_actor_from_class(bp_key.generated_class(), unreal.Vector(-2500.0 - r_idx * 160.0, -3300.0, -600.0), zero_rot)
        if k:
            k.set_actor_label(f"Pool_Key_Room_{r_idx}")
            k.set_folder_path(pool_folder)
            k.set_editor_property("tags", [unreal.Name("ZompickPooledKey"), unreal.Name(f"KeyRoom:{r_idx}")])
    drop_col_idx = 0
    for dtype, bp_d in bp_drop_map.items():
        if not bp_d:
            continue
        for i in range(5):
            drop_col_idx += 1
            da = actor_sub.spawn_actor_from_class(bp_d.generated_class(), unreal.Vector(-2500.0 - drop_col_idx * 130.0, -3550.0, -600.0), zero_rot)
            if da:
                da.set_actor_label(f"Pool_Drop_{dtype}_{i+1}")
                da.set_folder_path(pool_folder)
                da.set_editor_property("tags", [unreal.Name("ZompickPooledDrop"), unreal.Name(f"DropType:{dtype}")])
    if bp_orb:
        for i in range(6):
            oa = actor_sub.spawn_actor_from_class(bp_orb.generated_class(), unreal.Vector(-2500.0 - i * 160.0, -3800.0, -600.0), zero_rot)
            if oa:
                oa.set_actor_label(f"Pool_Proj_BossOrb_{i+1}")
                oa.set_folder_path(pool_folder)
                oa.set_editor_property("tags", [unreal.Name("ZompickPooledBossOrb")])

    sm_pistol = eal.load_asset("/Game/Models/SM_Pistol")
    disp = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(-2500.0, -4050.0, -600.0), zero_rot)
    if disp:
        disp.set_actor_label("Pool_LockerDisplayWeapon")
        disp.set_folder_path(pool_folder)
        disp.set_mobility(unreal.ComponentMobility.MOVABLE)
        disp.set_editor_property("tags", [unreal.Name("ZompickLockerDisplay")])
        smc = disp.get_editor_property("static_mesh_component")
        if smc:
            smc.set_mobility(unreal.ComponentMobility.MOVABLE)
            if sm_pistol:
                smc.set_static_mesh(sm_pistol)
            smc.set_collision_profile_name("NoCollision")
        disp.set_actor_scale3d(unreal.Vector(1.6, 1.6, 1.6))

    for act in actor_sub.get_all_level_actors():
        cn = act.get_class().get_name()
        if cn == "PostProcessVolume":
            pps = act.get_editor_property("settings")
            pps.set_editor_property("override_auto_exposure_method", True)
            pps.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
            pps.set_editor_property("override_auto_exposure_bias", True)
            pps.set_editor_property("auto_exposure_bias", 0.0)
            act.set_editor_property("settings", pps)
        elif cn == "SkyLight":
            for slc in act.get_components_by_class(unreal.SkyLightComponent):
                slc.set_intensity(2.2)

    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn("[step_level] Lvl_FirstPerson decorado, iluminado y guardado.")


def step_apply_visual_fixes(zlog_fn=None):
    """Recompila M_Zompick_WorldTextured con WorldAlignedTexture/Normal, arregla bisagra de BreachGate y calibra iluminacion."""
    zlog_fn = zlog_fn or unreal.log

    # 1. Reconstruir M_Zompick_WorldTextured
    w_mat = eal.load_asset("/Game/Materials/M_Zompick_WorldTextured")
    st = _build_world_textured_graph(w_mat)
    zlog_fn(f"[WorldMat Fixed] pixel_instr={st.num_pixel_shader_instructions} samplers={st.num_samplers}")

    # Re-aplicar parametros a las 5 instancias WorldTextured
    arch_mats = {
        "MI_Zompick_Floor":     ("T_Floor_Concrete_D", "T_Floor_Concrete_N", 400.0, (1.05, 1.05, 1.08), 0.05, 0.82),
        "MI_Zompick_BossFloor": ("T_Floor_Metal_D",    "T_Floor_Metal_N",    400.0, (1.05, 0.95, 0.95), 0.55, 0.48),
        "MI_Zompick_Wall":      ("T_Wall_Concrete_D",  "T_Wall_Concrete_N",  400.0, (1.05, 1.08, 1.06), 0.04, 0.84),
        "MI_Zompick_Ceiling":   ("T_Ceiling_Panel_D",  "T_Ceiling_Panel_N",  400.0, (0.95, 0.96, 1.00), 0.32, 0.68),
        "MI_BossArena_Pillar":  ("T_Wall_Concrete_D",  "T_Wall_Concrete_N",  260.0, (0.82, 0.84, 0.88), 0.10, 0.78),
    }
    for mi_name, (td_k, tn_k, tile_v, tint_v, met_v, rgh_v) in arch_mats.items():
        mi = eal.load_asset(f"/Game/Materials/{mi_name}")
        if mi:
            mel.set_material_instance_parent(mi, w_mat)
            td = eal.load_asset(f"/Game/Textures/{td_k}")
            tn = eal.load_asset(f"/Game/Textures/{tn_k}")
            if td:
                mel.set_material_instance_texture_parameter_value(mi, "AlbedoTex", td)
            if tn:
                mel.set_material_instance_texture_parameter_value(mi, "NormalTex", tn)
            mel.set_material_instance_scalar_parameter_value(mi, "TileSizeCM", float(tile_v))
            mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(tint_v[0], tint_v[1], tint_v[2], 1.0))
            mel.set_material_instance_scalar_parameter_value(mi, "Metallic", float(met_v))
            mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(rgh_v))

    # 2. Suavizar MI_Mat_Breach_Glow
    mi_bg = eal.load_asset("/Game/Materials/MI_Mat_Breach_Glow")
    if mi_bg:
        mel.set_material_instance_vector_parameter_value(mi_bg, "BaseColor", unreal.LinearColor(0.38, 0.09, 0.03, 1.0))
        mel.set_material_instance_vector_parameter_value(mi_bg, "EmissiveColor", unreal.LinearColor(0.55, 0.14, 0.04, 1.0))

    # 3. Corregir bisagra de BreachGateMesh en BP_SpawnWindow e instancias del nivel
    bp_win = eal.load_asset("/Game/Blueprints/Interactables/BP_SpawnWindow")
    if bp_win:
        _, cg = bu.find_subobject_by_name(bp_win, "BreachGateMesh")
        if cg:
            cg.set_editor_property("relative_location", unreal.Vector(128.0, 95.0, 6.0))
            unreal.BlueprintEditorLibrary.compile_blueprint(bp_win)

    for act in actor_sub.get_all_level_actors():
        cn = act.get_class().get_name()
        lbl = act.get_actor_label()
        if "BP_SpawnWindow" in cn:
            for sc in act.get_components_by_class(unreal.StaticMeshComponent):
                if "BreachGateMesh" in sc.get_name():
                    sc.set_relative_location(unreal.Vector(128.0, 95.0, 6.0), False, False)
                    sc.set_relative_rotation(unreal.Rotator(0.0, 0.0, 0.0), False, False)
        elif cn == "PostProcessVolume":
            pps = act.get_editor_property("settings")
            pps.set_editor_property("override_auto_exposure_method", True)
            pps.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
            pps.set_editor_property("override_auto_exposure_bias", True)
            pps.set_editor_property("auto_exposure_bias", 0.0)
            act.set_editor_property("settings", pps)
        elif lbl.startswith("RoomLight_"):
            plc = act.get_editor_property("point_light_component")
            if plc:
                plc.set_editor_property("intensity", 5.2)
                plc.set_editor_property("attenuation_radius", 1650.0)
                plc.set_editor_property("light_falloff_exponent", 1.15)
        elif cn == "SkyLight":
            for slc in act.get_components_by_class(unreal.SkyLightComponent):
                slc.set_intensity(2.2)

    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn("[step_apply_visual_fixes] Texturas world-aligned, bisagra de brechas e iluminacion guardados.")
