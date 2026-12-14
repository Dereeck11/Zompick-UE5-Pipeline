# -*- coding: utf-8 -*-
import unreal

zlog_fn = globals().get("zlog", unreal.log)
eal = unreal.EditorAssetLibrary

dest = "/Game/UI/WBP_HUD"
if eal.does_asset_exist(dest):
    eal.delete_asset(dest)
eal.duplicate_asset("/Game/Input/Touch/UI_TouchSimple", dest)
wbp = eal.load_asset(dest)
wt = unreal.find_object(wbp, "WidgetTree")
overlay = unreal.find_object(wt, "Overlay_19")
zlog_fn(f"Overlay_19 in WBP_HUD: {overlay}")
overlay.clear_children()

canvas = unreal.new_object(unreal.CanvasPanel, wt, "RootCanvas")
oslot = overlay.add_child_to_overlay(canvas)
oslot.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_FILL)
oslot.set_vertical_alignment(unreal.VerticalAlignment.V_ALIGN_FILL)

tb = unreal.new_object(unreal.TextBlock, wt, "Txt_Test")
tb.set_text(unreal.Text("ZOMPICK HUD ACTIVO"))
cslot = canvas.add_child_to_canvas(tb)
cslot.set_position(unreal.Vector2D(50, 50))
cslot.set_size(unreal.Vector2D(400, 50))

unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
eal.save_loaded_asset(wbp)
zlog_fn("WBP_HUD compilado y guardado exitosamente con RootCanvas y Txt_Test!")
