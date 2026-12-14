# -*- coding: utf-8 -*-
import unreal

def inspect_template():
    bp_char = unreal.EditorAssetLibrary.load_asset('/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter')
    unreal.log(f"BP_FirstPersonCharacter: {bp_char}")
    sub_sys = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sub_sys.k2_gather_subobject_data_for_blueprint(bp_char)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    for h in handles:
        data = lib.get_data(h)
        obj = lib.get_object(data)
        name = str(lib.get_display_name(data))
        unreal.log(f"  Subobject: {name} -> {obj} ({obj.get_class().get_name() if obj else 'None'})")

    # Check MaterialEditingLibrary and AssetTools
    unreal.log(f"Has MaterialEditingLibrary: {hasattr(unreal, 'MaterialEditingLibrary')}")
    unreal.log(f"Has WidgetBlueprintFactory: {hasattr(unreal, 'WidgetBlueprintFactory')}")

inspect_template()
