# -*- coding: utf-8 -*-
import unreal
import ue_blueprint_utils as bu

zlog_fn = globals().get("zlog", unreal.log)
eal = unreal.EditorAssetLibrary

bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
wbp_hud = eal.load_asset("/Game/UI/WBP_HUD")

root_h = bu.get_root_handle(bp_char)
_, wc = bu.add_component_to_blueprint(bp_char, unreal.WidgetComponent, "ZompickHUDWidgetComp", root_h)
if wc:
    wc.set_editor_property("space", unreal.WidgetSpace.SCREEN)
    wc.set_editor_property("widget_class", wbp_hud.generated_class())
    wc.set_editor_property("draw_size", unreal.IntPoint(1920, 1080))
    wc.set_editor_property("collision_enabled", unreal.CollisionEnabled.NO_COLLISION)
    zlog_fn("ZompickHUDWidgetComp configurado exitosamente con IntPoint(1920, 1080)!")
bu.compile_and_save_bp(bp_char)
