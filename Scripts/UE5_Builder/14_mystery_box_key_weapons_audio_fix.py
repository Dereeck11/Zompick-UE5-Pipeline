# -*- coding: utf-8 -*-
"""
14_mystery_box_key_weapons_audio_fix.py
Solucion integral y definitiva para:
1. Reconstruccion limpia de BP_ZompickCharacter (sin componentes duplicados) para que el Cuchillo [1]
   y cada Arma de Fuego [2] (Pistola, Pistola Pesada, SMG, Escopeta, Rifle) se distingan al 100% en camara.
2. Reconstruccion limpia de los 40 enemigos del Pool (BP_ZombieSlow y BP_BeastFast) sin mallas acostadas
   (CharacterMesh0 limpiado y EnemyVisualMesh_BlenderReady con rotacion roll=0, pitch=0, yaw=0).
3. Llave de Sala (BP_RoomKey) 2.4x mas grande, brillante y con Banner Gigante en WBP_HUD al caer y al tenerla.
4. Caja del Armero (500 pts) con Actor 3D de Exhibicion animada (2.0s de ruleta girando entre las armas) +
   Tarjeta Visual en WBP_HUD con la silueta/datos del arma que toco, opcion de Agarrar [E] o Rechazar [X],
   y temporizador de 10.0 segundos antes de cerrarse automaticamente.
"""
import os
import sys
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
importlib.reload(bu)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
sub_sys = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
sub_lib = unreal.SubobjectDataBlueprintFunctionLibrary


def make_slate_color(r, g, b, a=1.0):
    return unreal.SlateColor(unreal.LinearColor(r, g, b, a))


def make_center_anchors():
    anc = unreal.Anchors()
    anc.set_editor_property("minimum", unreal.Vector2D(0.5, 0.5))
    anc.set_editor_property("maximum", unreal.Vector2D(0.5, 0.5))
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


def add_centered_text(wt, canvas, name, text_str, offset_xy, size_wh, rgba=(1, 1, 1, 1), font_size=16):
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


def add_centered_bar(wt, canvas, name, offset_xy, size_wh, pct, rgba):
    pb = unreal.new_object(unreal.ProgressBar, wt, name)
    pb.set_percent(pct)
    pb.set_fill_color_and_opacity(unreal.LinearColor(*rgba))
    slot = canvas.add_child_to_canvas(pb)
    slot.set_anchors(make_center_anchors())
    slot.set_alignment(unreal.Vector2D(0.5, 0.5))
    slot.set_position(unreal.Vector2D(offset_xy[0], offset_xy[1]))
    slot.set_size(unreal.Vector2D(size_wh[0], size_wh[1]))
    return pb, slot


def add_hud_text(wt, canvas, name, text_str, pos_xy, size_wh, rgba=(1, 1, 1, 1), font_size=16):
    tb = unreal.new_object(unreal.TextBlock, wt, name)
    tb.set_text(unreal.Text(text_str))
    tb.set_color_and_opacity(make_slate_color(*rgba))
    try:
        font = tb.get_editor_property("font")
        font.set_editor_property("size", font_size)
        tb.set_editor_property("font", font)
    except Exception:
        pass
    slot = canvas.add_child_to_canvas(tb)
    slot.set_position(unreal.Vector2D(pos_xy[0], pos_xy[1]))
    slot.set_size(unreal.Vector2D(size_wh[0], size_wh[1]))
    return tb, slot


def add_hud_bar(wt, canvas, name, pos_xy, size_wh, pct, rgba):
    pb = unreal.new_object(unreal.ProgressBar, wt, name)
    pb.set_percent(pct)
    pb.set_fill_color_and_opacity(unreal.LinearColor(*rgba))
    slot = canvas.add_child_to_canvas(pb)
    slot.set_position(unreal.Vector2D(pos_xy[0], pos_xy[1]))
    slot.set_size(unreal.Vector2D(size_wh[0], size_wh[1]))
    return pb, slot


def rebuild_clean_character_bp(zlog_fn):
    """
    Reconstruye BP_ZompickCharacter desde cero a partir de BP_FirstPersonCharacter
    para eliminar cualquier componente duplicado y garantizar 1 Cuchillo y 1 Arma en camara.
    """
    char_path = "/Game/Blueprints/Core/BP_ZompickCharacter"
    if eal.does_asset_exist(char_path):
        eal.delete_asset(char_path)
    eal.duplicate_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter", char_path)
    bp_char = eal.load_asset(char_path)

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
    cam_h, _ = bu.find_subobject_by_class(bp_char, unreal.CameraComponent)
    parent_cam = cam_h if cam_h is not None else root_h

    sm_arms = eal.load_asset("/Game/Models/SM_FirstPersonArms")
    sm_knife = eal.load_asset("/Game/Models/SM_Knife")
    sm_pistol = eal.load_asset("/Game/Models/SM_Pistol")

    # 1. Brazos con guantes en 1ra persona
    _, comp_arms = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "FirstPersonArmsMesh_BlenderReady", parent_cam)
    if comp_arms and sm_arms:
        comp_arms.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        comp_arms.set_editor_property("static_mesh", sm_arms)
        comp_arms.set_editor_property("relative_location", unreal.Vector(36.0, 16.0, -15.0))
        comp_arms.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        comp_arms.set_editor_property("relative_scale3d", unreal.Vector(0.85, 0.85, 0.85))
        comp_arms.set_editor_property("cast_shadow", False)
        comp_arms.set_collision_profile_name("NoCollision")
        comp_arms.set_editor_property("visible", True)
        comp_arms.set_editor_property("hidden_in_game", False)

    # 2. Ranura 1: Cuchillo Tactico (SM_Knife) - Posicion y angulo distintivo de combate cuerpo a cuerpo
    _, comp_knife = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "WeaponSlot1_KnifeMesh_BlenderReady", parent_cam)
    if comp_knife and sm_knife:
        comp_knife.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        comp_knife.set_editor_property("static_mesh", sm_knife)
        comp_knife.set_editor_property("relative_location", unreal.Vector(34.0, 11.0, -13.0))
        comp_knife.set_editor_property("relative_rotation", unreal.Rotator(roll=-14.0, pitch=22.0, yaw=-18.0))
        comp_knife.set_editor_property("relative_scale3d", unreal.Vector(1.25, 1.25, 1.25))
        comp_knife.set_editor_property("cast_shadow", False)
        comp_knife.set_collision_profile_name("NoCollision")
        comp_knife.set_editor_property("visible", False)
        comp_knife.set_editor_property("hidden_in_game", True)

    # 3. Ranura 2: Arma de Fuego Equipada (SM_Pistol / Armas de la Caja)
    _, comp_gun = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "WeaponSlot2_GunMesh_BlenderReady", parent_cam)
    if comp_gun and sm_pistol:
        comp_gun.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        comp_gun.set_editor_property("static_mesh", sm_pistol)
        comp_gun.set_editor_property("relative_location", unreal.Vector(36.0, 16.0, -15.0))
        comp_gun.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        comp_gun.set_editor_property("relative_scale3d", unreal.Vector(0.95, 0.95, 0.95))
        comp_gun.set_editor_property("cast_shadow", False)
        comp_gun.set_collision_profile_name("NoCollision")
        comp_gun.set_editor_property("visible", True)
        comp_gun.set_editor_property("hidden_in_game", False)

    # 4. Luz de fogonazo sin sombras
    _, comp_muz = bu.add_component_to_blueprint(bp_char, unreal.PointLightComponent, "MuzzleFlashLight", parent_cam)
    if comp_muz:
        comp_muz.set_editor_property("relative_location", unreal.Vector(65.0, 16.0, -10.0))
        comp_muz.set_editor_property("intensity", 0.0)
        comp_muz.set_editor_property("attenuation_radius", 320.0)
        comp_muz.set_editor_property("cast_shadows", False)

    # 5. Los 6 WidgetComponents limpios (1 de cada uno)
    ui_specs = [
        ("ZompickHUDWidgetComp", "/Game/UI/WBP_HUD"),
        ("ZompickMainMenuWidgetComp", "/Game/UI/WBP_MainMenu"),
        ("ZompickSettingsWidgetComp", "/Game/UI/WBP_SettingsMenu"),
        ("ZompickPauseWidgetComp", "/Game/UI/WBP_PauseMenu"),
        ("ZompickGameOverWidgetComp", "/Game/UI/WBP_GameOver"),
        ("ZompickVictoryWidgetComp", "/Game/UI/WBP_Victory"),
    ]
    for wc_name, wbp_path in ui_specs:
        wbp_asset = eal.load_asset(wbp_path)
        _, wc_obj = bu.add_component_to_blueprint(bp_char, unreal.WidgetComponent, wc_name, root_h)
        if wc_obj and wbp_asset:
            wc_obj.set_editor_property("space", unreal.WidgetSpace.SCREEN)
            wc_obj.set_editor_property("widget_class", wbp_asset.generated_class())
            wc_obj.set_editor_property("draw_size", unreal.IntPoint(1920, 1080))
            wc_obj.set_collision_profile_name("NoCollision")
            wc_obj.set_editor_property("visible", True)
            wc_obj.set_editor_property("hidden_in_game", False)

    bu.compile_and_save_bp(bp_char)

    # Re-vincular BP_ZompickCharacter en GameModes y WorldSettings
    editor_world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for gm_path in ["/Game/Blueprints/Core/BP_ZompickGameMode", "/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode"]:
        gm_b = eal.load_asset(gm_path)
        if gm_b:
            cdo_gm = unreal.get_default_object(gm_b.generated_class())
            cdo_gm.set_editor_property("default_pawn_class", bp_char.generated_class())
            bu.compile_and_save_bp(gm_b)

    zlog_fn("[BP_ZompickCharacter] Reconstruido desde cero sin duplicados (1 Cuchillo + 1 Arma en camara).")


def rebuild_hud_with_key_alert_and_mystery_box(zlog_fn):
    """
    Actualiza WBP_HUD con:
    - Alerta Gigante de Llave de Sala en la parte superior central (KeyAlertBorder + Txt_KeyAlertBanner)
    - Tarjeta Interactiva de la Caja del Armero (LockerOfferBorder + Icono/Silueta del Arma + Estadisticas +
      Barra de 10.0 segundos + Opciones [E] Agarrar Arma / [X] Rechazar)
    - Indicador claro de las 2 Ranuras ([1] Cuchillo vs [2] Arma de Fuego) en la esquina inferior derecha.
    """
    wbp_hud = eal.load_asset("/Game/UI/WBP_HUD")
    wt = unreal.find_object(wbp_hud, "WidgetTree")
    overlay = unreal.find_object(wt, "Overlay_19")
    overlay.clear_children()

    canvas = unreal.new_object(unreal.CanvasPanel, wt, "RootCanvas")
    oslot = overlay.add_child_to_overlay(canvas)
    oslot.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_FILL)
    oslot.set_vertical_alignment(unreal.VerticalAlignment.V_ALIGN_FILL)

    # 1. Esquina Superior Izquierda: Vida (100 HP) + Escudo Temporal Azul (8.0s)
    add_hud_text(wt, canvas, "Txt_HPLabel", "VIDA: 100/100 HP", (36, 28), (300, 26), (0.35, 0.95, 0.45, 1.0), 15)
    add_hud_bar(wt, canvas, "Bar_HP", (36, 56), (300, 22), 1.0, (0.18, 0.85, 0.32, 1.0))
    add_hud_text(wt, canvas, "Txt_ShieldLabel", "ESCUDO TEMPORAL (8.0s): 0.0s", (36, 86), (340, 24), (0.35, 0.78, 1.0, 1.0), 14)
    add_hud_bar(wt, canvas, "Bar_Shield", (36, 112), (300, 18), 0.0, (0.08, 0.58, 1.0, 1.0))

    # 2. Esquina Superior Derecha (Anclaje adaptable): Puntos, Sala, Enemigos y Estado de Llave
    add_centered_text(wt, canvas, "Txt_Points", "PUNTOS: 100 pts", (380, -285), (360, 32), (1.0, 0.85, 0.25, 1.0), 18)
    add_centered_text(wt, canvas, "Txt_RoomInfo", "Sala 1 / 5", (380, -252), (360, 26), (0.90, 0.94, 1.0, 1.0), 15)
    add_centered_text(wt, canvas, "Txt_EnemiesLeft", "Enemigos restantes: 15/15", (380, -224), (360, 26), (1.0, 0.50, 0.40, 1.0), 14)
    add_centered_text(wt, canvas, "Txt_KeyStatus", "LLAVE DE SALA: NO OBTENIDA", (380, -196), (380, 26), (0.30, 0.92, 0.92, 1.0), 14)

    # 3. ALERTA NOTORIA DE LLAVE DE SALA (Centro Superior)
    add_centered_border(wt, canvas, "KeyAlertBox", (0, -245), (720, 48), (0.12, 0.38, 0.16, 0.0))
    add_centered_text(wt, canvas, "Txt_KeyBannerBig", "", (0, -245), (700, 36), (1.0, 0.92, 0.25, 1.0), 16)

    # 4. Barra de Vida del Jefe Final (Sala 5)
    add_centered_text(wt, canvas, "Txt_BossName", "JEFE FINAL - SALA 5 (2000 / 2000 HP)", (0, -290), (640, 28), (1.0, 0.25, 0.35, 1.0), 16)
    add_centered_bar(wt, canvas, "Bar_BossHP", (0, -262), (680, 22), 1.0, (0.90, 0.12, 0.28, 1.0))

    # 5. Centro: Mira [+], Hitmarker [ X ], Info de Impacto y Banner de Eventos
    add_centered_text(wt, canvas, "Txt_EventBanner", "", (0, -185), (780, 32), (0.40, 0.95, 0.95, 1.0), 15)
    add_centered_text(wt, canvas, "Txt_Crosshair", "[ + ]", (0, 0), (100, 30), (0.85, 0.95, 0.85, 0.90), 16)
    add_centered_text(wt, canvas, "Txt_HitMarker", "", (0, 0), (140, 34), (1.0, 0.22, 0.12, 1.0), 21)
    add_centered_text(wt, canvas, "Txt_HitInfo", "", (0, 32), (520, 28), (1.0, 0.85, 0.30, 1.0), 14)
    add_centered_text(wt, canvas, "Txt_InteractPrompt", "", (0, 68), (780, 32), (1.0, 0.92, 0.30, 1.0), 15)

    # 6. TARJETA INTERACTIVA DE LA CAJA DEL ARMERO (MYSTERY BOX - 10 SEGUNDOS PARA AGARRAR O RECHAZAR)
    add_centered_border(wt, canvas, "LockerOfferFrame", (0, 155), (660, 175), (0.65, 0.50, 0.15, 0.0))
    add_centered_border(wt, canvas, "LockerOfferCard", (0, 155), (652, 167), (0.04, 0.05, 0.08, 0.0))
    add_centered_text(wt, canvas, "Txt_LockerTitle", "", (0, 92), (630, 28), (1.0, 0.85, 0.25, 1.0), 16)
    add_centered_text(wt, canvas, "Txt_LockerWeaponArt", "", (0, 128), (630, 34), (0.90, 0.96, 1.0, 1.0), 18)
    add_centered_text(wt, canvas, "Txt_LockerStats", "", (0, 160), (630, 24), (0.72, 0.82, 0.88, 1.0), 13)
    add_centered_bar(wt, canvas, "Bar_LockerTimer", (0, 188), (560, 14), 0.0, (0.95, 0.75, 0.18, 0.0))
    add_centered_text(wt, canvas, "Txt_LockerActions", "", (0, 215), (630, 28), (0.35, 1.0, 0.50, 1.0), 14)

    # 7. Inferior Derecha: Visualizacion Clara de Ambas Ranuras ([1] Cuchillo y [2] Arma) + Balas
    add_centered_text(wt, canvas, "Txt_Slot1State", "[1] CUCHILLO TACTICO", (360, 215), (420, 26), (0.60, 0.65, 0.70, 1.0), 14)
    add_centered_text(wt, canvas, "Txt_WeaponEquipped", "▶ [2] PISTOLA PEQUENA (EQUIPADA)", (360, 244), (420, 30), (1.0, 0.90, 0.35, 1.0), 16)
    add_centered_text(wt, canvas, "Txt_AmmoCounter", "BALAS: 12 / 60  ([R] Recargar)", (360, 274), (420, 28), (0.95, 0.95, 1.0, 1.0), 15)
    add_centered_text(wt, canvas, "Txt_SlotsHint", "[1] Cuchillo  |  [2] Arma de Fuego  |  [R] Recargar  |  [E] Interactuar / Agarrar  |  [P] Pausa", (-180, 285), (620, 24), (0.70, 0.76, 0.82, 0.85), 12)

    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_hud)
    eal.save_loaded_asset(wbp_hud)
    zlog_fn("[WBP_HUD] Actualizado con Banner Gigante de Llave, Tarjeta de Caja del Armero (10s) y Selector de 2 Ranuras.")


def rebuild_clean_enemies_and_locker_preview(zlog_fn):
    """
    Reconstruye limpiamente BP_ZombieSlow, BP_BeastFast, BP_FinalBoss y los 40 enemigos del Pool
    en Lvl_FirstPerson para que NUNCA tengan mallas inclinadas (CharacterMesh0 vacio y oculto),
    agrega el Actor 3D de Exhibicion de la Caja del Armero (Pool_LockerDisplayWeapon) y agranda BP_RoomKey.
    """
    sm_zslow = eal.load_asset("/Game/Models/SM_ZombieSlow")
    sm_bfast = eal.load_asset("/Game/Models/SM_BeastFast")
    sm_boss = eal.load_asset("/Game/Models/SM_FinalBoss")
    sm_key = eal.load_asset("/Game/Models/SM_RoomKey")
    sm_pistol = eal.load_asset("/Game/Models/SM_Pistol")

    # 1. Limpiar Blueprints de enemigos para que CharacterMesh0 no tenga malla acostada
    for bp_name, sm_asset, z_off in [
        ("BP_EnemyBase", sm_zslow, -88.0),
        ("BP_ZombieSlow", sm_zslow, -88.0),
        ("BP_BeastFast", sm_bfast, -88.0),
        ("BP_FinalBoss", sm_boss, -150.0),
    ]:
        bp_e = eal.load_asset(f"/Game/Blueprints/Enemies/{bp_name}")
        if not bp_e:
            continue
        cdo_e = unreal.get_default_object(bp_e.generated_class())
        skm_e = cdo_e.get_editor_property("mesh")
        if skm_e:
            skm_e.set_editor_property("skeletal_mesh_asset", None)
            skm_e.set_editor_property("visible", False)
            skm_e.set_editor_property("hidden_in_game", True)
            skm_e.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0))

        vis_comp_name = "BossVisualMesh_BlenderReady" if bp_name == "BP_FinalBoss" else "EnemyVisualMesh_BlenderReady"
        _, comp_vis = bu.find_subobject_by_name(bp_e, vis_comp_name)
        if comp_vis and sm_asset:
            comp_vis.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            comp_vis.set_editor_property("static_mesh", sm_asset)
            comp_vis.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, z_off))
            comp_vis.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            comp_vis.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
            comp_vis.set_editor_property("visible", True)
            comp_vis.set_editor_property("hidden_in_game", False)
        bu.compile_and_save_bp(bp_e)

    # 2. Limpiar y recrear los 40 enemigos del Pool en Lvl_FirstPerson, las 4 Llaves (escala 2.4x) y el Actor de Exhibicion de la Caja
    for act in actor_sub.get_all_level_actors():
        lbl = act.get_actor_label()
        if any(k in lbl for k in ["Pool_Enemy_", "Pool_Key_", "Pool_LockerDisplayWeapon"]):
            actor_sub.destroy_actor(act)

    bp_zslow = eal.load_asset("/Game/Blueprints/Enemies/BP_ZombieSlow")
    bp_bfast = eal.load_asset("/Game/Blueprints/Enemies/BP_BeastFast")
    bp_key = eal.load_asset("/Game/Blueprints/Interactables/BP_RoomKey")

    pool_folder = "Zompick_Map/RuntimePools"
    zero_rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0)

    for i in range(24):
        e_act = actor_sub.spawn_actor_from_class(
            bp_zslow.generated_class(),
            unreal.Vector(-2500.0 - i * 160.0, -2500.0, -600.0),
            zero_rot
        )
        if e_act:
            e_act.set_actor_label(f"Pool_Enemy_ZombieSlow_{i+1:02d}")
            e_act.set_folder_path(pool_folder)
            e_act.set_editor_property("tags", [
                unreal.Name("ZompickPooledEnemy"),
                unreal.Name("EnemyType:ZombieSlow"),
                unreal.Name(f"PoolIdx:{i}"),
            ])
            for skc in e_act.get_components_by_class(unreal.SkeletalMeshComponent):
                skc.set_skeletal_mesh_asset(None)
                skc.set_visibility(False, True)
                skc.set_hidden_in_game(True, True)
            for smc in e_act.get_components_by_class(unreal.StaticMeshComponent):
                if "EnemyVisualMesh" in smc.get_name():
                    smc.set_mobility(unreal.ComponentMobility.MOVABLE)
                    smc.set_static_mesh(sm_zslow)
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, -88.0), False, True)
                    smc.set_relative_rotation(zero_rot, False, True)
                    smc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                    smc.set_visibility(True, False)
                    smc.set_hidden_in_game(False, False)
                else:
                    smc.set_visibility(False, False)
                    smc.set_hidden_in_game(True, False)

    for i in range(16):
        e_act = actor_sub.spawn_actor_from_class(
            bp_bfast.generated_class(),
            unreal.Vector(-2500.0 - i * 160.0, -2900.0, -600.0),
            zero_rot
        )
        if e_act:
            e_act.set_actor_label(f"Pool_Enemy_BeastFast_{i+1:02d}")
            e_act.set_folder_path(pool_folder)
            e_act.set_editor_property("tags", [
                unreal.Name("ZompickPooledEnemy"),
                unreal.Name("EnemyType:BeastFast"),
                unreal.Name(f"PoolIdx:{i}"),
            ])
            for skc in e_act.get_components_by_class(unreal.SkeletalMeshComponent):
                skc.set_skeletal_mesh_asset(None)
                skc.set_visibility(False, True)
                skc.set_hidden_in_game(True, True)
            for smc in e_act.get_components_by_class(unreal.StaticMeshComponent):
                if "EnemyVisualMesh" in smc.get_name():
                    smc.set_mobility(unreal.ComponentMobility.MOVABLE)
                    smc.set_static_mesh(sm_bfast)
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, -88.0), False, True)
                    smc.set_relative_rotation(zero_rot, False, True)
                    smc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                    smc.set_visibility(True, False)
                    smc.set_hidden_in_game(False, False)
                else:
                    smc.set_visibility(False, False)
                    smc.set_hidden_in_game(True, False)

    # 3. Recrear las 4 Llaves de Sala con Escala Grande (2.4x) y Luz Dorada Brillante para que sean super notorias
    for r_idx in range(1, 5):
        k_act = actor_sub.spawn_actor_from_class(
            bp_key.generated_class(),
            unreal.Vector(-2500.0 - r_idx * 160.0, -3300.0, -600.0),
            zero_rot
        )
        if k_act:
            k_act.set_actor_label(f"Pool_Key_Room_{r_idx}")
            k_act.set_folder_path(pool_folder)
            k_act.set_editor_property("tags", [
                unreal.Name("ZompickPooledKey"),
                unreal.Name(f"KeyRoom:{r_idx}"),
            ])
            for smc in k_act.get_components_by_class(unreal.StaticMeshComponent):
                if "DropVisualMesh" in smc.get_name():
                    smc.set_mobility(unreal.ComponentMobility.MOVABLE)
                    if sm_key:
                        smc.set_static_mesh(sm_key)
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, 0.0), False, True)
                    smc.set_relative_rotation(zero_rot, False, True)
                    smc.set_relative_scale3d(unreal.Vector(2.4, 2.4, 2.4))
                    smc.set_visibility(True, False)
                else:
                    smc.set_visibility(False, False)
                    smc.set_hidden_in_game(True, False)
            for pl in k_act.get_components_by_class(unreal.PointLightComponent):
                pl.set_cast_shadows(False)
                pl.set_intensity(1600.0)
                pl.set_attenuation_radius(380.0)
                pl.set_light_color(unreal.LinearColor(1.0, 0.85, 0.15, 1.0))

    # 4. Crear el Actor 3D de Exhibicion de la Caja del Armero (Pool_LockerDisplayWeapon)
    disp_act = actor_sub.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(-2500.0, -3900.0, -600.0),
        zero_rot
    )
    if disp_act:
        disp_act.set_actor_label("Pool_LockerDisplayWeapon")
        disp_act.set_folder_path(pool_folder)
        disp_act.set_mobility(unreal.ComponentMobility.MOVABLE)
        disp_act.set_editor_property("tags", [unreal.Name("ZompickLockerDisplay")])
        smc = disp_act.get_editor_property("static_mesh_component")
        smc.set_mobility(unreal.ComponentMobility.MOVABLE)
        if sm_pistol:
            smc.set_static_mesh(sm_pistol)
        smc.set_collision_profile_name("NoCollision")
        disp_act.set_actor_scale3d(unreal.Vector(1.6, 1.6, 1.6))

    zlog_fn("[Pools] 40 Enemigos reconstruidos 100% verticales, 4 Llaves 2.4x y Actor 3D de Caja del Armero listos.")


def execute_all():
    zlog_fn = globals().get("zlog", unreal.log)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if les and les.is_in_play_in_editor():
        les.editor_request_end_play()

    zlog_fn("=================================================================")
    zlog_fn("  APLICANDO CAJA MISTERIOSA (10s), LLAVE NOTORIA, ARMAS Y SONIDOS")
    zlog_fn("=================================================================")

    rebuild_hud_with_key_alert_and_mystery_box(zlog_fn)
    rebuild_clean_character_bp(zlog_fn)
    rebuild_clean_enemies_and_locker_preview(zlog_fn)

    import zompick_runtime
    importlib.reload(zompick_runtime)
    zompick_runtime.register_runtime()

    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    zlog_fn("=================================================================")
    zlog_fn("  TODAS LAS MEJORAS COMPILADAS Y GUARDADAS EXITOSAMENTE")
    zlog_fn("=================================================================")


execute_all()
