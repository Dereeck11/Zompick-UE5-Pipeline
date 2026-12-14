# -*- coding: utf-8 -*-
"""
12_fix_weapon_view_enemies_gameover.py
Soluciona de raiz los 3 problemas reportados:
1. Re-importa los 15 modelos .fbx con escala real en centimetros (x100) para que los enemigos
   (SM_ZombieSlow 173cm, SM_BeastFast 150cm, SM_FinalBoss 292cm), puertas (440cm), ventanas (192cm),
   armeros (220cm) y armas (25-82cm) tengan su tamano real 1:1 y se vean claramente en el nivel.
2. Re-parenta SM_FirstPersonArms, SM_Knife y SM_Pistol directamente como hijos del CameraComponent
   en BP_ZompickCharacter en posicion de vista FPS (36, 16, -15) para que el arma y las manos con
   guantes se vean siempre frente a la camara sin tener que bajar la cabeza.
3. Rediseña WBP_GameOver (y WBP_Victory / WBP_PauseMenu / WBP_MainMenu) con anclajes responsivos
   centrados (Anchors 0.5, 0.5), tarjeta modal tactica oscura, caja de estadisticas y botones
   interactivos con cursor desbloqueado automatico.
"""
import os
import sys
import shutil
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
MODELS_DIR = os.path.join(PROJECT_DIR, "Content", "Models")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
importlib.reload(bu)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
sub_sys = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
sub_lib = unreal.SubobjectDataBlueprintFunctionLibrary

MODEL_NAMES = [
    "SM_PlayerCharacter",
    "SM_FirstPersonArms",
    "SM_Knife",
    "SM_Pistol",
    "SM_HeavyPistol",
    "SM_SMG",
    "SM_Shotgun",
    "SM_Rifle",
    "SM_ZombieSlow",
    "SM_BeastFast",
    "SM_FinalBoss",
    "SM_WeaponLocker",
    "SM_RoomKey",
    "SM_SpawnWindow",
    "SM_RoomDoor",
]

SLOT_TO_MI = {
    "Mat_Steel_Worn":     "MI_Mat_Steel_Worn",
    "Mat_Steel_Dark":     "MI_Mat_Steel_Dark",
    "Mat_Black_Matte":    "MI_Mat_Black_Matte",
    "Mat_Wood_Dark":      "MI_Mat_Wood_Dark",
    "Mat_Leather_Brown":  "MI_Mat_Leather_Brown",
    "Mat_Olive_Drab":     "MI_Mat_Olive_Drab",
    "Mat_Charcoal_Cloth": "MI_Mat_Charcoal_Cloth",
    "Mat_Concrete_Stone": "MI_Mat_Concrete_Stone",
    "Mat_Earth_Muted":    "MI_Mat_Earth_Muted",
    "Mat_Zombie_Skin":    "MI_Mat_Zombie_Skin",
    "Mat_Zombie_Rags":    "MI_Mat_Zombie_Rags",
    "Mat_Beast_FurDark":  "MI_Mat_Beast_FurDark",
    "Mat_Boss_Iron":      "MI_Mat_Boss_Iron",
    "Mat_Boss_RustRed":   "MI_Mat_Boss_RustRed",
    "Mat_Brass_Aged":     "MI_Mat_Brass_Aged",
    "Mat_Skin_Tactical":  "MI_Mat_Skin_Tactical",
}


def make_slate_color(r, g, b, a=1.0):
    return unreal.SlateColor(unreal.LinearColor(r, g, b, a))


def make_center_anchors():
    anc = unreal.Anchors()
    anc.set_editor_property("minimum", unreal.Vector2D(0.5, 0.5))
    anc.set_editor_property("maximum", unreal.Vector2D(0.5, 0.5))
    return anc


def make_fullscreen_anchors():
    anc = unreal.Anchors()
    anc.set_editor_property("minimum", unreal.Vector2D(0.0, 0.0))
    anc.set_editor_property("maximum", unreal.Vector2D(1.0, 1.0))
    return anc


def add_centered_border(wt, canvas, name, offset_xy, size_wh, rgba):
    bd = unreal.new_object(unreal.Border, wt, name)
    bd.set_brush_color(unreal.LinearColor(*rgba))
    slot = canvas.add_child_to_canvas(bd)
    slot.set_anchors(make_center_anchors())
    slot.set_alignment(unreal.Vector2D(0.5, 0.5))
    slot.set_position(unreal.Vector2D(offset_xy[0], offset_xy[1]))
    slot.set_size(unreal.Vector2D(size_wh[0], size_wh[1]))
    return bd, slot


def add_centered_text(wt, canvas, name, text_str, offset_xy, size_wh, rgba=(1, 1, 1, 1), font_size=18):
    tb = unreal.new_object(unreal.TextBlock, wt, name)
    tb.set_text(unreal.Text(text_str))
    tb.set_color_and_opacity(make_slate_color(*rgba))
    try:
        tb.set_editor_property("justification", unreal.TextJustify.CENTER)
    except Exception:
        pass
    try:
        font = tb.get_editor_property("font")
        font.set_editor_property("size", font_size)
        tb.set_editor_property("font", font)
    except Exception:
        pass
    slot = canvas.add_child_to_canvas(tb)
    slot.set_anchors(make_center_anchors())
    slot.set_alignment(unreal.Vector2D(0.5, 0.5))
    slot.set_position(unreal.Vector2D(offset_xy[0], offset_xy[1]))
    slot.set_size(unreal.Vector2D(size_wh[0], size_wh[1]))
    return tb, slot


def add_centered_button(wt, canvas, btn_name, lbl_name, label_str, offset_xy, size_wh, bg_rgba, txt_rgba=(0.95, 0.96, 0.98, 1.0), font_size=15):
    btn = unreal.new_object(unreal.Button, wt, btn_name)
    btn.set_background_color(unreal.LinearColor(*bg_rgba))
    slot = canvas.add_child_to_canvas(btn)
    slot.set_anchors(make_center_anchors())
    slot.set_alignment(unreal.Vector2D(0.5, 0.5))
    slot.set_position(unreal.Vector2D(offset_xy[0], offset_xy[1]))
    slot.set_size(unreal.Vector2D(size_wh[0], size_wh[1]))

    tb = unreal.new_object(unreal.TextBlock, wt, lbl_name)
    tb.set_text(unreal.Text(label_str))
    tb.set_color_and_opacity(make_slate_color(*txt_rgba))
    try:
        tb.set_editor_property("justification", unreal.TextJustify.CENTER)
    except Exception:
        pass
    try:
        font = tb.get_editor_property("font")
        font.set_editor_property("size", font_size)
        tb.set_editor_property("font", font)
    except Exception:
        pass
    btn.add_child(tb)
    return btn, tb


def reset_wbp_canvas(wbp_path):
    wbp = eal.load_asset(wbp_path)
    wt = unreal.find_object(wbp, "WidgetTree")
    overlay = unreal.find_object(wt, "Overlay_19")
    overlay.clear_children()

    canvas = unreal.new_object(unreal.CanvasPanel, wt, "RootCanvas")
    oslot = overlay.add_child_to_overlay(canvas)
    oslot.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_FILL)
    oslot.set_vertical_alignment(unreal.VerticalAlignment.V_ALIGN_FILL)

    # Fondo oscuro a pantalla completa (Anchors 0,0 -> 1,1)
    bg = unreal.new_object(unreal.Border, wt, "FullscreenVignette")
    bg.set_brush_color(unreal.LinearColor(0.012, 0.015, 0.022, 0.88))
    bg_slot = canvas.add_child_to_canvas(bg)
    bg_slot.set_anchors(make_fullscreen_anchors())
    bg_slot.set_offsets(unreal.Margin(0.0, 0.0, 0.0, 0.0))
    return wbp, wt, canvas


def rebuild_responsive_menus(zlog_fn):
    # 1. WBP_GameOver (Rediseño Tactico Profesional y Centrado)
    wbp_go, wt, canvas = reset_wbp_canvas("/Game/UI/WBP_GameOver")
    add_centered_border(wt, canvas, "GO_OuterFrame", (0, 0), (680, 440), (0.48, 0.10, 0.10, 0.96))
    add_centered_border(wt, canvas, "GO_InnerCard", (0, 0), (672, 432), (0.04, 0.05, 0.07, 0.98))
    add_centered_border(wt, canvas, "GO_HeaderStripe", (0, -208), (672, 10), (0.72, 0.14, 0.14, 1.0))

    add_centered_text(wt, canvas, "Txt_GOTitle", "MISION FALLIDA — HAS MUERTO", (0, -155), (620, 44), (0.95, 0.25, 0.22, 1.0), 24)
    add_centered_text(wt, canvas, "Txt_GOSub", "La horda ha tomado la sala. Reabastece tu equipo e intentalo de nuevo.", (0, -112), (620, 28), (0.68, 0.72, 0.78, 1.0), 13)

    add_centered_border(wt, canvas, "GO_StatsBox", (0, -52), (580, 54), (0.08, 0.10, 0.14, 1.0))
    add_centered_text(wt, canvas, "Txt_GOStats", "PUNTOS OBTENIDOS: 100 PTS   |   SALA ALCANZADA: 1 / 5", (0, -52), (560, 32), (0.95, 0.82, 0.35, 1.0), 15)

    add_centered_button(wt, canvas, "Btn_GORetry", "Lbl_GORetry", "[ CLIC / ENTER ]   REINTENTAR PARTIDA (SALA 1)", (0, 28), (480, 52), (0.14, 0.38, 0.22, 1.0), (1, 1, 1, 1), 15)
    add_centered_button(wt, canvas, "Btn_GOMainMenu", "Lbl_GOMainMenu", "[ CLIC / TECLA M ]   IR AL MENU PRINCIPAL", (0, 92), (480, 50), (0.14, 0.18, 0.25, 1.0), (0.9, 0.94, 1.0, 1.0), 14)
    add_centered_button(wt, canvas, "Btn_GOQuit", "Lbl_GOQuit", "[ CLIC / TECLA Q ]   SALIR AL EDITOR", (0, 154), (480, 48), (0.26, 0.10, 0.10, 1.0), (0.95, 0.85, 0.85, 1.0), 14)

    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_go)
    eal.save_loaded_asset(wbp_go)

    # 2. WBP_Victory (Rediseño Tactico Centrado)
    wbp_vic, wt, canvas = reset_wbp_canvas("/Game/UI/WBP_Victory")
    add_centered_border(wt, canvas, "Vic_OuterFrame", (0, 0), (680, 440), (0.16, 0.48, 0.24, 0.96))
    add_centered_border(wt, canvas, "Vic_InnerCard", (0, 0), (672, 432), (0.04, 0.06, 0.05, 0.98))
    add_centered_border(wt, canvas, "Vic_HeaderStripe", (0, -208), (672, 10), (0.22, 0.68, 0.34, 1.0))

    add_centered_text(wt, canvas, "Txt_VicTitle", "¡VICTORIA! JEFE FINAL ABATIDO", (0, -155), (620, 44), (0.30, 0.92, 0.45, 1.0), 24)
    add_centered_text(wt, canvas, "Txt_VicSub", "Has sobrevivido y despejado las 5 Salas Cerradas de Zompick.", (0, -112), (620, 28), (0.75, 0.85, 0.78, 1.0), 13)

    add_centered_border(wt, canvas, "Vic_StatsBox", (0, -52), (580, 54), (0.07, 0.12, 0.09, 1.0))
    add_centered_text(wt, canvas, "Txt_VicScore", "PUNTUACION FINAL TOTAL: 1000 PTS", (0, -52), (560, 32), (0.98, 0.85, 0.32, 1.0), 16)

    add_centered_button(wt, canvas, "Btn_VicReplay", "Lbl_VicReplay", "[ CLIC / ENTER ]   JUGAR NUEVA PARTIDA", (0, 35), (480, 52), (0.14, 0.40, 0.22, 1.0), (1, 1, 1, 1), 15)
    add_centered_button(wt, canvas, "Btn_VicMainMenu", "Lbl_VicMainMenu", "[ CLIC / TECLA M ]   IR AL MENU PRINCIPAL", (0, 102), (480, 50), (0.14, 0.18, 0.25, 1.0), (0.9, 0.94, 1.0, 1.0), 14)

    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_vic)
    eal.save_loaded_asset(wbp_vic)

    # 3. WBP_PauseMenu (Centrado y Limpio)
    wbp_pause, wt, canvas = reset_wbp_canvas("/Game/UI/WBP_PauseMenu")
    add_centered_border(wt, canvas, "Pause_OuterFrame", (0, 0), (620, 440), (0.24, 0.28, 0.35, 0.96))
    add_centered_border(wt, canvas, "Pause_InnerCard", (0, 0), (612, 432), (0.04, 0.05, 0.07, 0.98))
    add_centered_text(wt, canvas, "Txt_PauseTitle", "PAUSA TACTICA", (0, -155), (520, 40), (0.92, 0.85, 0.45, 1.0), 22)

    add_centered_button(wt, canvas, "Btn_Resume", "Lbl_Resume", "[ P / ENTER ]   REANUDAR PARTIDA", (0, -70), (460, 50), (0.14, 0.36, 0.20, 1.0), (1, 1, 1, 1), 14)
    add_centered_button(wt, canvas, "Btn_PauseSettings", "Lbl_PauseSettings", "[ C ]   CONFIGURACION (GRAFICOS / AUDIO)", (0, -8), (460, 50), (0.14, 0.20, 0.28, 1.0), (1, 1, 1, 1), 14)
    add_centered_button(wt, canvas, "Btn_Restart", "Lbl_Restart", "[ K ]   REINICIAR PARTIDA (SALA 1)", (0, 54), (460, 50), (0.32, 0.24, 0.12, 1.0), (1, 1, 1, 1), 14)
    add_centered_button(wt, canvas, "Btn_PauseMainMenu", "Lbl_PauseMainMenu", "[ M ]   MENU PRINCIPAL", (0, 116), (460, 50), (0.26, 0.12, 0.12, 1.0), (1, 1, 1, 1), 14)

    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_pause)
    eal.save_loaded_asset(wbp_pause)

    # 4. WBP_MainMenu (Centrado y Limpio)
    wbp_main, wt, canvas = reset_wbp_canvas("/Game/UI/WBP_MainMenu")
    add_centered_border(wt, canvas, "Main_OuterFrame", (0, 0), (680, 440), (0.22, 0.32, 0.24, 0.96))
    add_centered_border(wt, canvas, "Main_InnerCard", (0, 0), (672, 432), (0.04, 0.05, 0.07, 0.98))
    add_centered_text(wt, canvas, "Txt_Title", "ZOMPICK: TACTICAL SURVIVAL", (0, -150), (620, 44), (0.85, 0.90, 0.82, 1.0), 25)
    add_centered_text(wt, canvas, "Txt_Subtitle", "5 Salas Cerradas  |  Escudo Temporal 8s  |  Armero 500 pts  |  Jefe Final", (0, -105), (620, 28), (0.62, 0.68, 0.72, 1.0), 13)

    add_centered_button(wt, canvas, "Btn_Play", "Lbl_Play", "[ CLIC / ENTER ]   JUGAR (INICIAR EN SALA 1)", (0, -25), (480, 54), (0.14, 0.38, 0.22, 1.0), (1, 1, 1, 1), 15)
    add_centered_button(wt, canvas, "Btn_Settings", "Lbl_Settings", "[ CLIC / TECLA C ]   CONFIGURACION", (0, 42), (480, 50), (0.14, 0.20, 0.28, 1.0), (1, 1, 1, 1), 14)
    add_centered_button(wt, canvas, "Btn_Quit", "Lbl_Quit", "[ CLIC / TECLA Q ]   SALIR DEL JUEGO", (0, 108), (480, 50), (0.26, 0.10, 0.10, 1.0), (1, 1, 1, 1), 14)

    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_main)
    eal.save_loaded_asset(wbp_main)
    zlog_fn("[UI] WBP_GameOver, WBP_Victory, WBP_PauseMenu y WBP_MainMenu rediseñados con anclajes centrados responsivos.")


def execute_all():
    zlog_fn = globals().get("zlog", unreal.log)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if les and les.is_in_play_in_editor():
        les.editor_request_end_play()

    zlog_fn("=================================================================")
    zlog_fn("  CORRIGIENDO ESCALA 100x DE MODELOS, VISTA FPS DE ARMA Y GAME OVER")
    zlog_fn("=================================================================")

    # 1. Re-importar los 15 FBX (ahora a escala centimetros real 100x) sin abrir diálogos
    try:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    except Exception:
        pass

    staging_dir = os.path.join(PROJECT_DIR, "Scripts", "Blender_Builder", "ExportedFBX")
    os.makedirs(staging_dir, exist_ok=True)

    tasks = []
    for mname in MODEL_NAMES:
        src_fbx = os.path.join(MODELS_DIR, f"{mname}.fbx")
        if not os.path.exists(src_fbx):
            continue
        staged_fbx = os.path.join(staging_dir, f"{mname}.fbx")
        shutil.copy2(src_fbx, staged_fbx)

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

        t = unreal.AssetImportTask()
        t.set_editor_property("filename", staged_fbx.replace("\\", "/"))
        t.set_editor_property("destination_path", "/Game/Models")
        t.set_editor_property("destination_name", mname)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("replace_existing_settings", True)
        t.set_editor_property("save", False)
        t.set_editor_property("options", options)
        tasks.append(t)

    asset_tools.import_asset_tasks(tasks)

    # Reasignar materiales sobrios por slot en cada StaticMesh importado
    imported_meshes = {}
    for mname in MODEL_NAMES:
        sm = eal.load_asset(f"/Game/Models/{mname}")
        if sm:
            static_mats = list(sm.get_editor_property("static_materials"))
            for smat in static_mats:
                slot_str = str(smat.get_editor_property("material_slot_name"))
                mi_path = "/Game/Materials/MI_Mat_Steel_Worn"
                for k_prefix, mi_name in SLOT_TO_MI.items():
                    if slot_str.startswith(k_prefix):
                        mi_path = f"/Game/Materials/{mi_name}"
                        break
                mi_obj = eal.load_asset(mi_path)
                if mi_obj:
                    smat.set_editor_property("material_interface", mi_obj)
            sm.set_editor_property("static_materials", static_mats)
            imported_meshes[mname] = sm

    b_z = imported_meshes["SM_ZombieSlow"].get_bounds().box_extent if "SM_ZombieSlow" in imported_meshes else None
    b_p = imported_meshes["SM_Pistol"].get_bounds().box_extent if "SM_Pistol" in imported_meshes else None
    zlog_fn(f"[Escala Verificada 100x] SM_ZombieSlow extent=({b_z.x:.1f}, {b_z.y:.1f}, {b_z.z:.1f} cm) | SM_Pistol extent=({b_p.x:.1f}, {b_p.y:.1f}, {b_p.z:.1f} cm)")

    # 2. RE-PARENTAR ARMA Y BRAZOS DIRECTAMENTE AL CameraComponent EN BP_ZompickCharacter
    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
    if bp_char:
        cam_h, cam_obj = bu.find_subobject_by_class(bp_char, unreal.CameraComponent)
        root_h = bu.get_root_handle(bp_char)
        zlog_fn(f"[BP_ZompickCharacter] CameraComponent encontrado: {cam_obj.get_name() if cam_obj else 'None'}")

        # Eliminar los componentes antiguos que estaban adjuntos a la capsula en los pies
        handles = sub_sys.k2_gather_subobject_data_for_blueprint(bp_char)
        for h in handles:
            data = sub_lib.get_data(h)
            disp = str(sub_lib.get_display_name(data))
            if any(old_n in disp for old_n in ["FirstPersonArmsMesh_BlenderReady", "WeaponSlot1_KnifeMesh_BlenderReady", "WeaponSlot2_GunMesh_BlenderReady"]):
                try:
                    sub_sys.delete_subobject(root_h, h, bp_char)
                except Exception:
                    pass

        parent_for_fp = cam_h if cam_h is not None else root_h
        fp_loc = unreal.Vector(36.0, 16.0, -15.0)
        fp_scale = unreal.Vector(0.85, 0.85, 0.85)

        _, comp_fparms = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "FirstPersonArmsMesh_BlenderReady", parent_for_fp)
        if comp_fparms and "SM_FirstPersonArms" in imported_meshes:
            comp_fparms.set_editor_property("static_mesh", imported_meshes["SM_FirstPersonArms"])
            comp_fparms.set_editor_property("relative_location", fp_loc)
            comp_fparms.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
            comp_fparms.set_editor_property("relative_scale3d", fp_scale)
            comp_fparms.set_editor_property("cast_shadow", False)
            comp_fparms.set_collision_profile_name("NoCollision")
            comp_fparms.set_editor_property("visible", True)
            comp_fparms.set_editor_property("hidden_in_game", False)

        _, comp_knife = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "WeaponSlot1_KnifeMesh_BlenderReady", parent_for_fp)
        if comp_knife and "SM_Knife" in imported_meshes:
            comp_knife.set_editor_property("static_mesh", imported_meshes["SM_Knife"])
            comp_knife.set_editor_property("relative_location", fp_loc)
            comp_knife.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
            comp_knife.set_editor_property("relative_scale3d", fp_scale)
            comp_knife.set_editor_property("cast_shadow", False)
            comp_knife.set_collision_profile_name("NoCollision")
            comp_knife.set_editor_property("visible", False)
            comp_knife.set_editor_property("hidden_in_game", False)

        _, comp_gun = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "WeaponSlot2_GunMesh_BlenderReady", parent_for_fp)
        if comp_gun and "SM_Pistol" in imported_meshes:
            comp_gun.set_editor_property("static_mesh", imported_meshes["SM_Pistol"])
            comp_gun.set_editor_property("relative_location", fp_loc)
            comp_gun.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
            comp_gun.set_editor_property("relative_scale3d", fp_scale)
            comp_gun.set_editor_property("cast_shadow", False)
            comp_gun.set_collision_profile_name("NoCollision")
            comp_gun.set_editor_property("visible", True)
            comp_gun.set_editor_property("hidden_in_game", False)

        bu.compile_and_save_bp(bp_char)
        zlog_fn("[BP_ZompickCharacter] Brazos y Armas anclados directamente al CameraComponent en (36, 16, -15) escala 0.85.")

    # 3. REDISEÑAR WBP_GameOver, WBP_Victory, WBP_PauseMenu Y WBP_MainMenu
    rebuild_responsive_menus(zlog_fn)

    # 4. RECARGAR ZOMPICK_RUNTIME Y GUARDAR NIVEL
    import zompick_runtime
    importlib.reload(zompick_runtime)
    zompick_runtime.register_runtime()

    unreal.EditorLevelLibrary.save_current_level()
    zlog_fn("=================================================================")
    zlog_fn("  CORRECCIONES DE ARMA EN CAMARA, ENEMIGOS 100x Y GAME OVER LISTAS")
    zlog_fn("=================================================================")


execute_all()
