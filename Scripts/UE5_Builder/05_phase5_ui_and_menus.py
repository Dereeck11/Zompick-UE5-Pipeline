# -*- coding: utf-8 -*-
"""
FASE 5: Sistema Completo de Interfaz UMG (/Game/UI):
1. WBP_MainMenu (Jugar, Configuracion, Salir)
2. WBP_SettingsMenu (Calidad Grafica/Resolucion, Volumen Maestro, Sensibilidad del Raton)
3. WBP_HUD (Barra HP 100, Barra Azul Escudo Temporal 8s con contador, Puntos, Sala X/5,
   Enemigos restantes, Arma equipada + Cargador/Reserva, Icono Llave obtenida,
   Prompt flotante [E] Armero 500 pts / Puerta, Barra de Vida del Jefe Final en Sala 5)
4. WBP_PauseMenu (ESC/P: Reanudar, Configuracion, Reiniciar Partida, Menu Principal)
5. WBP_GameOver (HP=0: Reintentar, Menu Principal)
6. WBP_Victory (Jefe Sala 5 derrotado: Puntos totales, Volver a jugar, Menu Principal)
"""
import os
import sys
import unreal

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

eal = unreal.EditorAssetLibrary


def make_slate_color(r, g, b, a=1.0):
    return unreal.SlateColor(unreal.LinearColor(r, g, b, a))


def add_text_to_canvas(wt, canvas, name, text_str, pos, size, color=(1.0, 1.0, 1.0, 1.0), font_size=18):
    tb = unreal.new_object(unreal.TextBlock, wt, name)
    tb.set_text(unreal.Text(text_str))
    tb.set_color_and_opacity(make_slate_color(*color))
    try:
        font = tb.get_editor_property("font")
        font.set_editor_property("size", font_size)
        tb.set_editor_property("font", font)
    except Exception:
        pass
    slot = canvas.add_child_to_canvas(tb)
    slot.set_position(unreal.Vector2D(pos[0], pos[1]))
    slot.set_size(unreal.Vector2D(size[0], size[1]))
    return tb, slot


def add_bar_to_canvas(wt, canvas, name, pos, size, percent, color=(0.1, 0.85, 0.25, 1.0)):
    pb = unreal.new_object(unreal.ProgressBar, wt, name)
    pb.set_percent(percent)
    pb.set_fill_color_and_opacity(unreal.LinearColor(*color))
    slot = canvas.add_child_to_canvas(pb)
    slot.set_position(unreal.Vector2D(pos[0], pos[1]))
    slot.set_size(unreal.Vector2D(size[0], size[1]))
    return pb, slot


def add_button_to_canvas(wt, canvas, btn_name, label_name, label_str, pos, size, bg_color=(0.15, 0.22, 0.35, 0.95)):
    btn = unreal.new_object(unreal.Button, wt, btn_name)
    btn.set_background_color(unreal.LinearColor(*bg_color))
    slot = canvas.add_child_to_canvas(btn)
    slot.set_position(unreal.Vector2D(pos[0], pos[1]))
    slot.set_size(unreal.Vector2D(size[0], size[1]))

    tb = unreal.new_object(unreal.TextBlock, wt, label_name)
    tb.set_text(unreal.Text(label_str))
    tb.set_color_and_opacity(make_slate_color(1.0, 1.0, 1.0, 1.0))
    btn.add_child(tb)
    return btn, tb


def create_clean_wbp(asset_name):
    dest = f"/Game/UI/{asset_name}"
    if not eal.does_directory_exist("/Game/UI"):
        eal.make_directory("/Game/UI")
    if eal.does_asset_exist(dest):
        eal.delete_asset(dest)
    eal.duplicate_asset("/Game/Input/Touch/UI_TouchSimple", dest)
    wbp = eal.load_asset(dest)
    wt = unreal.find_object(wbp, "WidgetTree")
    overlay = unreal.find_object(wt, "Overlay_19")
    overlay.clear_children()

    canvas = unreal.new_object(unreal.CanvasPanel, wt, "RootCanvas")
    oslot = overlay.add_child_to_overlay(canvas)
    oslot.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_FILL)
    oslot.set_vertical_alignment(unreal.VerticalAlignment.V_ALIGN_FILL)
    return wbp, wt, canvas


def build_phase_5():
    zlog_fn = globals().get("zlog", unreal.log)
    zlog_fn("=================================================================")
    zlog_fn("  INICIANDO FASE 5: CONSTRUCCION DE INTERFAZ UMG COMPLETA (/Game/UI)")
    zlog_fn("=================================================================")

    # 1. WBP_HUD (HUD Completo en Partida)
    wbp_hud, wt, canvas = create_clean_wbp("WBP_HUD")
    # Esquina Superior Izquierda: Vida (100 HP) + Escudo Temporal Azul (8.0s)
    add_text_to_canvas(wt, canvas, "Txt_HPLabel", "VIDA: 100 / 100 HP", (40, 32), (320, 28), (0.3, 1.0, 0.4, 1.0), 16)
    add_bar_to_canvas(wt, canvas, "Bar_HP", (40, 62), (320, 24), 1.0, (0.15, 0.90, 0.30, 1.0))
    add_text_to_canvas(wt, canvas, "Txt_ShieldLabel", "ESCUDO TEMPORAL (8s): INACTIVO", (40, 94), (360, 26), (0.25, 0.75, 1.0, 1.0), 15)
    add_bar_to_canvas(wt, canvas, "Bar_Shield", (40, 122), (320, 20), 0.0, (0.05, 0.60, 1.0, 1.0))

    # Esquina Superior Derecha: Puntos, Sala X/5 y Enemigos Restantes
    add_text_to_canvas(wt, canvas, "Txt_Points", "PUNTOS: 100 PTS", (1480, 32), (380, 34), (1.0, 0.85, 0.2, 1.0), 20)
    add_text_to_canvas(wt, canvas, "Txt_RoomInfo", "SALA ACTUAL: 1 / 5", (1480, 70), (380, 30), (0.9, 0.95, 1.0, 1.0), 17)
    add_text_to_canvas(wt, canvas, "Txt_EnemiesLeft", "ENEMIGOS RESTANTES: 15", (1480, 104), (380, 28), (1.0, 0.45, 0.35, 1.0), 16)
    add_text_to_canvas(wt, canvas, "Txt_KeyStatus", "LLAVE DE SALA: PENDIENTE", (1480, 138), (380, 28), (0.2, 0.95, 0.95, 1.0), 15)

    # Centro Superior: Barra de Vida del Jefe Final (Sala 5)
    add_text_to_canvas(wt, canvas, "Txt_BossName", "JEFE FINAL ABISMAL - SALA 5 (2000 / 2000 HP)", (620, 28), (680, 30), (1.0, 0.2, 0.5, 1.0), 18)
    add_bar_to_canvas(wt, canvas, "Bar_BossHP", (560, 62), (800, 26), 1.0, (0.95, 0.08, 0.35, 1.0))

    # Centro: Reticula FPS y Prompt Flotante de Interaccion [E]
    add_text_to_canvas(wt, canvas, "Txt_Crosshair", "[ + ]", (940, 525), (60, 30), (0.85, 1.0, 0.85, 0.9), 18)
    add_text_to_canvas(wt, canvas, "Txt_InteractPrompt", "", (610, 620), (700, 36), (1.0, 0.92, 0.25, 1.0), 18)
    add_text_to_canvas(wt, canvas, "Txt_EventBanner", "", (560, 175), (800, 36), (0.3, 1.0, 0.95, 1.0), 17)

    # Esquina Inferior Derecha: Arma Equipada (Ranuras 1 y 2) y Municion (Cargador / Reserva)
    add_text_to_canvas(wt, canvas, "Txt_WeaponEquipped", "ARMA [2]: PISTOLA PEQUENA", (1420, 920), (450, 32), (0.95, 0.95, 1.0, 1.0), 18)
    add_text_to_canvas(wt, canvas, "Txt_AmmoCounter", "MUNICION: 12 / 60  ([R] Recargar)", (1420, 956), (450, 34), (1.0, 0.88, 0.30, 1.0), 19)
    add_text_to_canvas(wt, canvas, "Txt_SlotsHint", "[1] Cuchillo Tactico  |  [2] Arma de Fuego  |  [E] Interactuar  |  [P] Pausa", (40, 1015), (900, 26), (0.75, 0.82, 0.90, 0.85), 13)

    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_hud)
    eal.save_loaded_asset(wbp_hud)
    zlog_fn("[UI] Creado y compilado: /Game/UI/WBP_HUD")

    # 2. WBP_MainMenu (Menu Principal)
    wbp_main, wt, canvas = create_clean_wbp("WBP_MainMenu")
    bg_border = unreal.new_object(unreal.Border, wt, "BgBorder")
    bg_border.set_brush_color(unreal.LinearColor(0.03, 0.05, 0.09, 0.92))
    bslot = canvas.add_child_to_canvas(bg_border)
    bslot.set_position(unreal.Vector2D(0, 0))
    bslot.set_size(unreal.Vector2D(1920, 1080))

    add_text_to_canvas(wt, canvas, "Txt_Title", "ZOMPICK: SURVIVAL FPS", (640, 180), (680, 60), (0.2, 0.95, 0.45, 1.0), 34)
    add_text_to_canvas(wt, canvas, "Txt_Subtitle", "5 Salas Cerradas | Escudo Temporal 8s | Armero Aleatorio | Jefe Final", (580, 250), (800, 32), (0.80, 0.88, 1.0, 1.0), 16)
    add_button_to_canvas(wt, canvas, "Btn_Play", "Lbl_Play", "JUGAR (INICIAR EN SALA 1) [ENTER]", (710, 360), (500, 64), (0.12, 0.65, 0.28, 0.98))
    add_button_to_canvas(wt, canvas, "Btn_Settings", "Lbl_Settings", "CONFIGURACION (CALIDAD / AUDIO / RATON) [C]", (710, 450), (500, 64), (0.15, 0.38, 0.68, 0.98))
    add_button_to_canvas(wt, canvas, "Btn_Quit", "Lbl_Quit", "SALIR DEL JUEGO [Q]", (710, 540), (500, 64), (0.65, 0.14, 0.16, 0.98))
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_main)
    eal.save_loaded_asset(wbp_main)
    zlog_fn("[UI] Creado y compilado: /Game/UI/WBP_MainMenu")

    # 3. WBP_SettingsMenu (Menu de Configuracion Funcional)
    wbp_set, wt, canvas = create_clean_wbp("WBP_SettingsMenu")
    s_border = unreal.new_object(unreal.Border, wt, "SettingsBg")
    s_border.set_brush_color(unreal.LinearColor(0.04, 0.06, 0.12, 0.95))
    sslot = canvas.add_child_to_canvas(s_border)
    sslot.set_position(unreal.Vector2D(360, 140))
    sslot.set_size(unreal.Vector2D(1200, 780))

    add_text_to_canvas(wt, canvas, "Txt_SetTitle", "CONFIGURACION DEL JUEGO", (680, 180), (600, 48), (0.3, 0.85, 1.0, 1.0), 26)
    add_text_to_canvas(wt, canvas, "Txt_QualityVal", "CALIDAD GRAFICA: ALTA (Escala 100%)", (480, 280), (650, 34), (1.0, 1.0, 1.0, 1.0), 18)
    add_button_to_canvas(wt, canvas, "Btn_QualityCycle", "Lbl_QualityCycle", "CAMBIAR CALIDAD GRAFICA [F1]", (1060, 272), (380, 48), (0.20, 0.42, 0.72, 1.0))

    add_text_to_canvas(wt, canvas, "Txt_VolumeVal", "VOLUMEN MAESTRO: 100%", (480, 370), (650, 34), (1.0, 1.0, 1.0, 1.0), 18)
    add_button_to_canvas(wt, canvas, "Btn_VolumeCycle", "Lbl_VolumeCycle", "AJUSTAR VOLUMEN MAESTRO [F2]", (1060, 362), (380, 48), (0.20, 0.42, 0.72, 1.0))

    add_text_to_canvas(wt, canvas, "Txt_SensVal", "SENSIBILIDAD DEL RATON: 1.0x", (480, 460), (650, 34), (1.0, 1.0, 1.0, 1.0), 18)
    add_button_to_canvas(wt, canvas, "Btn_SensCycle", "Lbl_SensCycle", "AJUSTAR SENSIBILIDAD RATON [F3]", (1060, 452), (380, 48), (0.20, 0.42, 0.72, 1.0))

    add_button_to_canvas(wt, canvas, "Btn_BackSettings", "Lbl_BackSettings", "GUARDAR Y VOLVER [ESC / B]", (710, 620), (500, 60), (0.14, 0.62, 0.30, 1.0))
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_set)
    eal.save_loaded_asset(wbp_set)
    zlog_fn("[UI] Creado y compilado: /Game/UI/WBP_SettingsMenu")

    # 4. WBP_PauseMenu (Menu de Pausa ESC / P)
    wbp_pause, wt, canvas = create_clean_wbp("WBP_PauseMenu")
    p_border = unreal.new_object(unreal.Border, wt, "PauseBg")
    p_border.set_brush_color(unreal.LinearColor(0.02, 0.04, 0.08, 0.88))
    pslot = canvas.add_child_to_canvas(p_border)
    pslot.set_position(unreal.Vector2D(510, 180))
    pslot.set_size(unreal.Vector2D(900, 700))

    add_text_to_canvas(wt, canvas, "Txt_PauseTitle", "JUEGO EN PAUSA", (780, 220), (450, 48), (1.0, 0.88, 0.25, 1.0), 28)
    add_button_to_canvas(wt, canvas, "Btn_Resume", "Lbl_Resume", "REANUDAR PARTIDA [P / ENTER]", (710, 320), (500, 58), (0.14, 0.62, 0.30, 1.0))
    add_button_to_canvas(wt, canvas, "Btn_PauseSettings", "Lbl_PauseSettings", "CONFIGURACION [C]", (710, 400), (500, 58), (0.18, 0.40, 0.70, 1.0))
    add_button_to_canvas(wt, canvas, "Btn_Restart", "Lbl_Restart", "REINICIAR PARTIDA (SALA 1) [K]", (710, 480), (500, 58), (0.72, 0.45, 0.12, 1.0))
    add_button_to_canvas(wt, canvas, "Btn_PauseMainMenu", "Lbl_PauseMainMenu", "VOLVER AL MENU PRINCIPAL [M]", (710, 560), (500, 58), (0.65, 0.15, 0.18, 1.0))
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_pause)
    eal.save_loaded_asset(wbp_pause)
    zlog_fn("[UI] Creado y compilado: /Game/UI/WBP_PauseMenu")

    # 5. WBP_GameOver (Pantalla de Game Over cuando HP llega a 0)
    wbp_go, wt, canvas = create_clean_wbp("WBP_GameOver")
    go_border = unreal.new_object(unreal.Border, wt, "GameOverBg")
    go_border.set_brush_color(unreal.LinearColor(0.18, 0.02, 0.03, 0.92))
    goslot = canvas.add_child_to_canvas(go_border)
    goslot.set_position(unreal.Vector2D(0, 0))
    goslot.set_size(unreal.Vector2D(1920, 1080))

    add_text_to_canvas(wt, canvas, "Txt_GOTitle", "HAS CAIDO - GAME OVER", (670, 240), (650, 60), (1.0, 0.20, 0.20, 1.0), 34)
    add_text_to_canvas(wt, canvas, "Txt_GOStats", "PUNTOS OBTENIDOS: 0  |  SALA ALCANZADA: 1 / 5", (640, 330), (700, 38), (1.0, 0.85, 0.75, 1.0), 20)
    add_button_to_canvas(wt, canvas, "Btn_GORetry", "Lbl_GORetry", "REINTENTAR DESDE SALA 1 [ENTER]", (710, 430), (500, 64), (0.15, 0.65, 0.28, 1.0))
    add_button_to_canvas(wt, canvas, "Btn_GOMainMenu", "Lbl_GOMainMenu", "MENU PRINCIPAL [M]", (710, 520), (500, 64), (0.45, 0.15, 0.18, 1.0))
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_go)
    eal.save_loaded_asset(wbp_go)
    zlog_fn("[UI] Creado y compilado: /Game/UI/WBP_GameOver")

    # 6. WBP_Victory (Pantalla de Victoria al derrotar al Jefe Final de la Sala 5)
    wbp_vic, wt, canvas = create_clean_wbp("WBP_Victory")
    v_border = unreal.new_object(unreal.Border, wt, "VictoryBg")
    v_border.set_brush_color(unreal.LinearColor(0.03, 0.16, 0.08, 0.93))
    vslot = canvas.add_child_to_canvas(v_border)
    vslot.set_position(unreal.Vector2D(0, 0))
    vslot.set_size(unreal.Vector2D(1920, 1080))

    add_text_to_canvas(wt, canvas, "Txt_VicTitle", "¡VICTORIA! JEFE FINAL DERROTADO", (580, 220), (800, 60), (0.25, 1.0, 0.45, 1.0), 34)
    add_text_to_canvas(wt, canvas, "Txt_VicScore", "PUNTUACION FINAL TOTAL: 0 PTS", (660, 315), (650, 42), (1.0, 0.88, 0.20, 1.0), 24)
    add_text_to_canvas(wt, canvas, "Txt_VicSub", "Has purgado las 5 Salas Cerradas de Zompick.", (680, 370), (650, 32), (0.85, 0.95, 1.0, 1.0), 17)
    add_button_to_canvas(wt, canvas, "Btn_VicReplay", "Lbl_VicReplay", "VOLVER A JUGAR (NUEVA PARTIDA) [ENTER]", (710, 450), (500, 64), (0.14, 0.68, 0.32, 1.0))
    add_button_to_canvas(wt, canvas, "Btn_VicMainMenu", "Lbl_VicMainMenu", "MENU PRINCIPAL [M]", (710, 540), (500, 64), (0.18, 0.36, 0.62, 1.0))
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_vic)
    eal.save_loaded_asset(wbp_vic)
    zlog_fn("[UI] Creado y compilado: /Game/UI/WBP_Victory")

    zlog_fn("=================================================================")
    zlog_fn("  FASE 5 (ASSETS UMG) COMPLETADA CON EXITO")
    zlog_fn("=================================================================")


build_phase_5()
