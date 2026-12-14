# -*- coding: utf-8 -*-
"""
Utilidades de construccion de Assets, Blueprints, Componentes Modulares (Blender-Ready)
y Materiales PBR para Unreal Engine 5.7.
"""
import unreal

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
sub_sys = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
sub_lib = unreal.SubobjectDataBlueprintFunctionLibrary
mel = unreal.MaterialEditingLibrary


def ensure_directory(folder_path):
    if not eal.does_directory_exist(folder_path):
        eal.make_directory(folder_path)
    return True


def ensure_pbr_master_material():
    ensure_directory("/Game/Materials")
    mat_path = "/Game/Materials/M_Zompick_PBR_Master"
    mat = eal.load_asset(mat_path)
    if mat:
        return mat

    factory = unreal.MaterialFactoryNew()
    mat = asset_tools.create_asset("M_Zompick_PBR_Master", "/Game/Materials", unreal.Material, factory)
    if not mat:
        return eal.load_asset("/Game/LevelPrototyping/Materials/M_FlatCol")

    exp_base = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -380, -160)
    exp_base.set_editor_property("parameter_name", "BaseColor")
    exp_base.set_editor_property("default_value", unreal.LinearColor(0.18, 0.20, 0.24, 1.0))
    mel.connect_material_property(exp_base, "", unreal.MaterialProperty.MP_BASE_COLOR)

    exp_met = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -380, 20)
    exp_met.set_editor_property("parameter_name", "Metallic")
    exp_met.set_editor_property("default_value", 0.85)
    mel.connect_material_property(exp_met, "", unreal.MaterialProperty.MP_METALLIC)

    exp_rough = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -380, 140)
    exp_rough.set_editor_property("parameter_name", "Roughness")
    exp_rough.set_editor_property("default_value", 0.28)
    mel.connect_material_property(exp_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    exp_emis = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -380, 280)
    exp_emis.set_editor_property("parameter_name", "EmissiveColor")
    exp_emis.set_editor_property("default_value", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
    mel.connect_material_property(exp_emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


def create_material_instance(package_path, asset_name, base_color, glow_strength=0.0, metallic=0.85, roughness=0.28, emissive_color=None):
    ensure_directory(package_path)
    parent_mat = ensure_pbr_master_material()
    full_path = f"{package_path}/{asset_name}"
    mi = eal.load_asset(full_path)
    if not mi:
        factory = unreal.MaterialInstanceConstantFactoryNew()
        mi = asset_tools.create_asset(asset_name, package_path, unreal.MaterialInstanceConstant, factory)

    if mi and parent_mat:
        mel.set_material_instance_parent(mi, parent_mat)
        lin_col = unreal.LinearColor(base_color[0], base_color[1], base_color[2], base_color[3] if len(base_color) > 3 else 1.0)
        mel.set_material_instance_vector_parameter_value(mi, "BaseColor", lin_col)
        mel.set_material_instance_scalar_parameter_value(mi, "Metallic", float(metallic))
        mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(roughness))

        if emissive_color is not None:
            em_col = unreal.LinearColor(emissive_color[0], emissive_color[1], emissive_color[2], 1.0)
        elif glow_strength > 0.0:
            em_col = unreal.LinearColor(base_color[0] * glow_strength, base_color[1] * glow_strength, base_color[2] * glow_strength, 1.0)
        else:
            em_col = unreal.LinearColor(0.0, 0.0, 0.0, 1.0)
        mel.set_material_instance_vector_parameter_value(mi, "EmissiveColor", em_col)
        eal.save_loaded_asset(mi)
    return mi


def get_or_create_blueprint(package_path, bp_name, parent_class=unreal.Actor):
    ensure_directory(package_path)
    full_path = f"{package_path}/{bp_name}"
    if eal.does_asset_exist(full_path):
        return eal.load_asset(full_path)

    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent_class)
    bp = asset_tools.create_asset(bp_name, package_path, unreal.Blueprint, factory)
    return bp


def find_subobject_by_name(bp, comp_name):
    handles = sub_sys.k2_gather_subobject_data_for_blueprint(bp)
    for h in handles:
        data = sub_lib.get_data(h)
        disp = str(sub_lib.get_display_name(data))
        if disp == comp_name or disp.startswith(comp_name + " ") or disp.startswith(comp_name + "_"):
            obj = sub_lib.get_object_for_blueprint(data, bp) if hasattr(sub_lib, "get_object_for_blueprint") else sub_lib.get_object(data)
            return h, obj
    return None, None


def find_subobject_by_class(bp, comp_class):
    handles = sub_sys.k2_gather_subobject_data_for_blueprint(bp)
    target_name = comp_class.static_class().get_name()
    for h in handles:
        data = sub_lib.get_data(h)
        obj = sub_lib.get_object_for_blueprint(data, bp) if hasattr(sub_lib, "get_object_for_blueprint") else sub_lib.get_object(data)
        if obj and obj.get_class().get_name() == target_name:
            return h, obj
    return None, None


def get_root_handle(bp):
    handles = sub_sys.k2_gather_subobject_data_for_blueprint(bp)
    if len(handles) >= 2:
        return handles[1]
    elif len(handles) == 1:
        return handles[0]
    return None


def add_component_to_blueprint(bp, comp_class, comp_name, parent_handle=None):
    existing_h, existing_obj = find_subobject_by_name(bp, comp_name)
    if existing_h is not None and existing_obj is not None:
        return existing_h, existing_obj

    if parent_handle is None:
        parent_handle = get_root_handle(bp)

    params = unreal.AddNewSubobjectParams()
    params.set_editor_property("parent_handle", parent_handle)
    params.set_editor_property("new_class", comp_class)
    params.set_editor_property("blueprint_context", bp)

    new_handle, fail_reason = sub_sys.add_new_subobject(params)
    if not sub_lib.is_handle_valid(new_handle):
        unreal.log_warning(f"No se pudo agregar {comp_name} a {bp.get_name()}: {fail_reason}")
        return None, None

    sub_sys.rename_subobject(new_handle, unreal.Text(comp_name))
    data = sub_lib.get_data(new_handle)
    obj = sub_lib.get_object_for_blueprint(data, bp) if hasattr(sub_lib, "get_object_for_blueprint") else sub_lib.get_object(data)
    return new_handle, obj


def compile_and_save_bp(bp):
    if bp:
        try:
            unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        except Exception as e:
            unreal.log_warning(f"Advertencia compilando {bp.get_name()}: {e}")
        eal.save_loaded_asset(bp)
