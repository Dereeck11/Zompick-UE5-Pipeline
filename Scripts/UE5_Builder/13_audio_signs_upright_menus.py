# -*- coding: utf-8 -*-
"""
13_audio_signs_upright_menus.py
Implementa las 5 mejoras solicitadas por el usuario:
1. Generacion e importacion de efectos de sonido (.wav -> /Game/Audio/SFX_*) para disparos, cuchillo,
   recarga, hitmarker de impacto, muerte de enemigo, dano al jugador, drops, caja de armero, puerta y UI.
2. Correccion de rotacion (unreal.Rotator(roll=0, pitch=0, yaw=...)) en todos los enemigos, perros/bestias,
   Jefe Final, armeros y ventanas para que NUNCA salgan de cabeza ni de lado.
3. Hitmarker visual [ X ] y texto de impacto/vida del enemigo en WBP_HUD al acertar un tiro.
4. Carteles 3D explicativos (TextRenderActor) sobre cada Caja de Armero (500 pts) y cada Puerta de Sala.
5. Menu Principal al iniciar Play (con fondo 100% congelado):
   - Opcion 1: INICIAR PARTIDA
   - Opcion 2: GUIA Y DETALLES DEL JUEGO (5 Niveles/Salas, Puntos, Caja de 500 pts, Llave y Escudo 8s)
   - Opcion 3: SALIR DEL EDITOR
"""
import os
import sys
import math
import wave
import struct
import random
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
AUDIO_STAGE_DIR = os.path.join(BUILDER_DIR, "GeneratedAudio")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
importlib.reload(bu)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()


# =============================================================================
# 1. GENERADOR DE SONIDOS (.WAV PCM 16-BIT) E IMPORTADOR A /Game/Audio/
# =============================================================================
def write_wav(filepath, samples, sample_rate=22050):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with wave.open(filepath, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            val = int(max(-1.0, min(1.0, s)) * 32767.0)
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))


def generate_all_sfx_wavs():
    sr = 22050
    random.seed(42)

    # 1. SFX_Gunshot_Pistol (Disparo seco tactico)
    s_pistol = []
    for i in range(int(sr * 0.16)):
        t = i / sr
        env = math.exp(-t * 28.0)
        bang = (random.uniform(-1.0, 1.0) * 0.7 + math.sin(2 * math.pi * 160.0 * math.exp(-t * 12.0) * t) * 0.6)
        s_pistol.append(bang * env)
    write_wav(os.path.join(AUDIO_STAGE_DIR, "SFX_Gunshot_Pistol.wav"), s_pistol, sr)

    # 2. SFX_Gunshot_Heavy (Disparo potente de Escopeta / Pistola Pesada)
    s_heavy = []
    for i in range(int(sr * 0.26)):
        t = i / sr
        env = math.exp(-t * 16.0)
        boom = (random.uniform(-1.0, 1.0) * 0.8 + math.sin(2 * math.pi * 95.0 * math.exp(-t * 8.0) * t) * 0.75)
        s_heavy.append(boom * env)
    write_wav(os.path.join(AUDIO_STAGE_DIR, "SFX_Gunshot_Heavy.wav"), s_heavy, sr)

    # 3. SFX_Knife_Slash (Corte rapido de cuchillo)
    s_knife = []
    for i in range(int(sr * 0.12)):
        t = i / sr
        env = math.sin(math.pi * (t / 0.12))
        swish = random.uniform(-0.6, 0.6) * math.sin(2 * math.pi * (900.0 - t * 4000.0) * t)
        s_knife.append(swish * env)
    write_wav(os.path.join(AUDIO_STAGE_DIR, "SFX_Knife_Slash.wav"), s_knife, sr)

    # 4. SFX_Reload (Doble clic mecanico de cargador)
    s_reload = []
    for i in range(int(sr * 0.35)):
        t = i / sr
        c1 = math.exp(-(t - 0.04) ** 2 * 4500.0) * math.sin(2 * math.pi * 520.0 * t) if t >= 0.03 else 0.0
        c2 = math.exp(-(t - 0.24) ** 2 * 4500.0) * math.sin(2 * math.pi * 780.0 * t) if t >= 0.22 else 0.0
        s_reload.append((c1 + c2) * 0.85)
    write_wav(os.path.join(AUDIO_STAGE_DIR, "SFX_Reload.wav"), s_reload, sr)

    # 5. SFX_HitMarker (Tick tactico claro al impactar a un enemigo)
    s_hit = []
    for i in range(int(sr * 0.07)):
        t = i / sr
        env = math.exp(-t * 55.0)
        tone = math.sin(2 * math.pi * 1650.0 * t) * 0.65 + math.sin(2 * math.pi * 2400.0 * t) * 0.35
        s_hit.append(tone * env)
    write_wav(os.path.join(AUDIO_STAGE_DIR, "SFX_HitMarker.wav"), s_hit, sr)

    # 6. SFX_Enemy_Death (Baja confirmada grave)
    s_death = []
    for i in range(int(sr * 0.24)):
        t = i / sr
        env = math.exp(-t * 14.0)
        thud = math.sin(2 * math.pi * (240.0 - t * 650.0) * t) * 0.7 + random.uniform(-0.3, 0.3)
        s_death.append(thud * env)
    write_wav(os.path.join(AUDIO_STAGE_DIR, "SFX_Enemy_Death.wav"), s_death, sr)

    # 7. SFX_Player_Hurt (Impacto recibido por el jugador)
    s_hurt = []
    for i in range(int(sr * 0.20)):
        t = i / sr
        env = math.exp(-t * 18.0)
        hit = math.sin(2 * math.pi * 115.0 * t) * 0.8 + random.uniform(-0.4, 0.4)
        s_hurt.append(hit * env)
    write_wav(os.path.join(AUDIO_STAGE_DIR, "SFX_Player_Hurt.wav"), s_hurt, sr)

    # 8. SFX_Pickup (Recoger Drop / Llave / Escudo)
    s_pick = []
    for i in range(int(sr * 0.22)):
        t = i / sr
        freq = 580.0 if t < 0.10 else 880.0
        env = math.exp(-(t % 0.11) * 18.0)
        s_pick.append(math.sin(2 * math.pi * freq * t) * env * 0.65)
    write_wav(os.path.join(AUDIO_STAGE_DIR, "SFX_Pickup.wav"), s_pick, sr)

    # 9. SFX_Locker_Buy (Abrir Caja de Armero 500 pts / Puerta)
    s_locker = []
    for i in range(int(sr * 0.32)):
        t = i / sr
        freq = 440.0 if t < 0.10 else (660.0 if t < 0.20 else 990.0)
        env = math.exp(-(t % 0.10) * 16.0)
        s_locker.append(math.sin(2 * math.pi * freq * t) * env * 0.70)
    write_wav(os.path.join(AUDIO_STAGE_DIR, "SFX_Locker_Buy.wav"), s_locker, sr)

    # 10. SFX_UI_Click (Clic de boton en Menu)
    s_click = []
    for i in range(int(sr * 0.045)):
        t = i / sr
        env = math.exp(-t * 75.0)
        s_click.append(math.sin(2 * math.pi * 1100.0 * t) * env * 0.6)
    write_wav(os.path.join(AUDIO_STAGE_DIR, "SFX_UI_Click.wav"), s_click, sr)


def import_all_sfx_to_unreal(zlog_fn):
    bu.ensure_directory("/Game/Audio")
    generate_all_sfx_wavs()
    sfx_names = [
        "SFX_Gunshot_Pistol", "SFX_Gunshot_Heavy", "SFX_Knife_Slash", "SFX_Reload",
        "SFX_HitMarker", "SFX_Enemy_Death", "SFX_Player_Hurt", "SFX_Pickup",
        "SFX_Locker_Buy", "SFX_UI_Click",
    ]
    tasks = []
    for sname in sfx_names:
        if eal.load_asset(f"/Game/Audio/{sname}"):
            continue
        wav_file = os.path.join(AUDIO_STAGE_DIR, f"{sname}.wav").replace("\\", "/")
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", wav_file)
        t.set_editor_property("destination_path", "/Game/Audio")
        t.set_editor_property("destination_name", sname)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        tasks.append(t)
    if tasks:
        asset_tools.import_asset_tasks(tasks)
    zlog_fn(f"[Audio] {len(sfx_names)} efectos de sonido (.wav) listos en /Game/Audio/.")


# =============================================================================
# 2. CORREGIR ORIENTACION VERTICAL (roll=0, pitch=0, yaw=...) EN EL NIVEL
# =============================================================================
def fix_all_rotations_and_spawn_signs(zlog_fn):
    # Limpiar carteles 3D previos si existen
    for act in actor_sub.get_all_level_actors():
        lbl = act.get_actor_label()
        if "Cartel3D_" in lbl:
            actor_sub.destroy_actor(act)

    # Corregir rotaciones de todos los actores del nivel (evitando el bug posicional roll, pitch, yaw)
    for act in actor_sub.get_all_level_actors():
        lbl = act.get_actor_label()
        if "Pool_Enemy_" in lbl:
            act.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), True)
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                if "EnemyVisualMesh" in smc.get_name():
                    smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, -88.0), False, True)
                    smc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
        elif "Sala5_JefeFinal" in lbl:
            act.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0), True)
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                if "BossVisualMesh" in smc.get_name():
                    smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, -150.0), False, True)
                    smc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
        elif "ArmeroAleatorio" in lbl:
            loc = act.get_actor_location()
            # Si esta en el muro norte (Y < 0), mira hacia el sur (+Y -> yaw=90); si esta en el sur (Y > 0), mira hacia -Y (yaw=-90)
            target_yaw = 90.0 if loc.y < 0 else -90.0
            act.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=target_yaw), True)
            # Crear Cartel 3D encima de la Caja del Armero explicando como funciona
            sign_z = 265.0
            inward_y = loc.y + (35.0 if loc.y < 0 else -35.0)
            spawn_3d_sign(
                f"Cartel3D_{lbl}_Titulo", "Zompick_Map/Carteles3D",
                (loc.x, inward_y, sign_z + 32.0), target_yaw,
                "CAJA DE ARMERO ALEATORIO [500 PTS]", 34.0, (255, 210, 60)
            )
            spawn_3d_sign(
                f"Cartel3D_{lbl}_Info", "Zompick_Map/Carteles3D",
                (loc.x, inward_y, sign_z - 5.0), target_yaw,
                "Presiona [E] con 500 pts -> Obten SMG, Escopeta, Rifle o Pistola Pesada", 22.0, (220, 235, 255)
            )
        elif "VentanaSpawn" in lbl:
            loc = act.get_actor_location()
            target_yaw = 90.0 if loc.y < 0 else -90.0
            act.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=target_yaw), True)
        elif "PuertaSalida" in lbl:
            loc = act.get_actor_location()
            act.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), True)
            # Crear Cartel 3D encima de cada Puerta de Salida mirando hacia el jugador (-X -> yaw=180)
            spawn_3d_sign(
                f"Cartel3D_{lbl}_Titulo", "Zompick_Map/Carteles3D",
                (loc.x - 35.0, 0.0, 415.0), 180.0,
                "PUERTA BLOQUEADA CON LLAVE", 34.0, (255, 120, 80)
            )
            spawn_3d_sign(
                f"Cartel3D_{lbl}_Info", "Zompick_Map/Carteles3D",
                (loc.x - 35.0, 0.0, 378.0), 180.0,
                "Elimina al ULTIMO enemigo de la sala para recoger la LLAVE y presiona [E]", 21.0, (235, 240, 245)
            )

    zlog_fn("[Nivel] Rotaciones corregidas (roll=0, pitch=0, yaw) y Carteles 3D creados sobre Armeros y Puertas.")


def spawn_3d_sign(label, folder, loc_xyz, yaw_deg, text_str, world_size, rgb):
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
        trc.set_text_render_color(unreal.Color(rgb[0], rgb[1], rgb[2], 255))
    return tra


# =============================================================================
# 3. ACTUALIZAR WBP_HUD (HITMARKER + INFO IMPACTO) Y WBP_MainMenu / WBP_SettingsMenu
# =============================================================================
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


def reset_wbp_canvas(wbp_path, opaque_bg=True):
    wbp = eal.load_asset(wbp_path)
    wt = unreal.find_object(wbp, "WidgetTree")
    overlay = unreal.find_object(wt, "Overlay_19")
    overlay.clear_children()

    canvas = unreal.new_object(unreal.CanvasPanel, wt, "RootCanvas")
    oslot = overlay.add_child_to_overlay(canvas)
    oslot.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_FILL)
    oslot.set_vertical_alignment(unreal.VerticalAlignment.V_ALIGN_FILL)

    if opaque_bg:
        bg = unreal.new_object(unreal.Border, wt, "FullscreenVignette")
        bg.set_brush_color(unreal.LinearColor(0.015, 0.018, 0.024, 0.98))
        bg_slot = canvas.add_child_to_canvas(bg)
        bg_slot.set_anchors(make_fullscreen_anchors())
        bg_slot.set_offsets(unreal.Margin(0.0, 0.0, 0.0, 0.0))
    return wbp, wt, canvas


def update_hud_and_menus(zlog_fn):
    # 1. Agregar Hitmarker [ X ] y feedback de dano enemigo al centro de WBP_HUD
    wbp_hud = eal.load_asset("/Game/UI/WBP_HUD")
    if wbp_hud:
        wt_hud = unreal.find_object(wbp_hud, "WidgetTree")
        canvas_hud = unreal.find_object(wt_hud, "RootCanvas")
        if canvas_hud:
            # Reposicionar la mira [+] con anclaje exactamente al centro (0.5, 0.5)
            old_ch = unreal.find_object(wt_hud, "Txt_Crosshair")
            if old_ch:
                try:
                    canvas_hud.remove_child(old_ch)
                except Exception:
                    pass
            add_centered_text(wt_hud, canvas_hud, "Txt_Crosshair", "[ + ]", (0, 0), (120, 32), (0.85, 0.95, 0.85, 0.90), 17)
            add_centered_text(wt_hud, canvas_hud, "Txt_HitMarker", "", (0, 0), (160, 36), (1.0, 0.25, 0.15, 1.0), 21)
            add_centered_text(wt_hud, canvas_hud, "Txt_HitInfo", "", (0, 34), (480, 28), (1.0, 0.82, 0.25, 1.0), 14)

            # Centrar tambien el prompt de interaccion [E] bajo la mira
            old_pr = unreal.find_object(wt_hud, "Txt_InteractPrompt")
            if old_pr:
                try:
                    canvas_hud.remove_child(old_pr)
                except Exception:
                    pass
            add_centered_text(wt_hud, canvas_hud, "Txt_InteractPrompt", "", (0, 72), (760, 34), (1.0, 0.90, 0.30, 1.0), 16)

        unreal.BlueprintEditorLibrary.compile_blueprint(wbp_hud)
        eal.save_loaded_asset(wbp_hud)

    # 2. WBP_MainMenu:
    #    - Opcion 1: INICIAR PARTIDA
    #    - Opcion 2: GUIA Y DETALLES DEL JUEGO (Niveles, Puntos, Caja y Reglas)
    #    - Opcion 3: SALIR DEL EDITOR
    wbp_main, wt, canvas = reset_wbp_canvas("/Game/UI/WBP_MainMenu", opaque_bg=True)
    add_centered_border(wt, canvas, "Main_OuterFrame", (0, 0), (740, 460), (0.22, 0.34, 0.24, 1.0))
    add_centered_border(wt, canvas, "Main_InnerCard", (0, 0), (732, 452), (0.04, 0.05, 0.07, 1.0))
    add_centered_border(wt, canvas, "Main_TopStripe", (0, -218), (732, 10), (0.20, 0.55, 0.30, 1.0))

    add_centered_text(wt, canvas, "Txt_Title", "ZOMPICK — TACTICAL SURVIVAL FPS", (0, -162), (680, 44), (0.88, 0.94, 0.86, 1.0), 25)
    add_centered_text(wt, canvas, "Txt_Subtitle", "Sobrevive a las 5 Salas Cerradas, desbloquea el Armero Aleatorio y derrota al Jefe Final", (0, -118), (680, 28), (0.65, 0.72, 0.78, 1.0), 13)

    add_centered_button(wt, canvas, "Btn_Play", "Lbl_Play", "[ CLIC / ENTER ]   1. INICIAR PARTIDA (SALA 1)", (0, -32), (540, 56), (0.14, 0.40, 0.22, 1.0), (1, 1, 1, 1), 16)
    add_centered_button(wt, canvas, "Btn_Settings", "Lbl_Settings", "[ CLIC / TECLA C ]   2. GUIA DEL JUEGO (NIVELES, PUNTOS Y REGLAS)", (0, 38), (540, 54), (0.14, 0.22, 0.32, 1.0), (0.92, 0.96, 1.0, 1.0), 14)
    add_centered_button(wt, canvas, "Btn_Quit", "Lbl_Quit", "[ CLIC / TECLA Q ]   3. SALIR DEL EDITOR", (0, 106), (540, 52), (0.28, 0.10, 0.10, 1.0), (0.98, 0.88, 0.88, 1.0), 15)

    add_centered_text(wt, canvas, "Txt_FooterHint", "El juego permanece en pausa total mientras estas en el menu.", (0, 182), (640, 24), (0.50, 0.55, 0.60, 1.0), 12)
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_main)
    eal.save_loaded_asset(wbp_main)

    # 3. WBP_SettingsMenu -> GUIA COMPLETA DEL JUEGO (Niveles, Puntos, Caja de 500 pts, Escudo 8s y Ajustes)
    wbp_set, wt, canvas = reset_wbp_canvas("/Game/UI/WBP_SettingsMenu", opaque_bg=True)
    add_centered_border(wt, canvas, "Guide_OuterFrame", (0, 0), (880, 560), (0.20, 0.32, 0.42, 1.0))
    add_centered_border(wt, canvas, "Guide_InnerCard", (0, 0), (872, 552), (0.04, 0.05, 0.07, 1.0))
    add_centered_border(wt, canvas, "Guide_TopStripe", (0, -268), (872, 10), (0.22, 0.48, 0.68, 1.0))

    add_centered_text(wt, canvas, "Txt_SetTitle", "GUIA DE SUPERVIVENCIA, NIVELES Y PUNTOS", (0, -225), (800, 38), (0.85, 0.92, 1.0, 1.0), 21)

    add_centered_border(wt, canvas, "Guide_Box1", (0, -145), (810, 78), (0.07, 0.09, 0.12, 1.0))
    add_centered_text(wt, canvas, "Txt_GuideRooms", "PROGRESION DE LOS 5 NIVELES (SALAS CERRADAS CONGELADAS):\n• Sala 1: 15 enemigos (+50 pts/baja)   |   Sala 2: 22 enemigos (+75 pts/baja)   |   Sala 3: 30 enemigos (+100 pts/baja)\n• Sala 4: 38 enemigos (+125 pts/baja)  |   Sala 5: ARENA DEL JEFE FINAL (2000 HP + Oleadas de apoyo, +1000 pts)", (0, -145), (790, 70), (0.88, 0.90, 0.94, 1.0), 12)

    add_centered_border(wt, canvas, "Guide_Box2", (0, -52), (810, 78), (0.07, 0.09, 0.12, 1.0))
    add_centered_text(wt, canvas, "Txt_GuideRules", "CAJA DE ARMERO ALEATORIO, LLAVE DE SALA Y DROPS:\n• LLAVE DE SALA: El ULTIMO enemigo de cada sala suelta siempre la Llave. Recogela y pulsa [E] en la Puerta para avanzar.\n• CAJA DEL ARMERO (500 PTS): Pulsa [E] frente a la caja teniendo >=500 pts para obtener SMG, Escopeta, Rifle o Pistola Pesada.", (0, -52), (790, 70), (0.95, 0.85, 0.45, 1.0), 12)

    add_centered_border(wt, canvas, "Guide_Box3", (0, 38), (810, 68), (0.07, 0.09, 0.12, 1.0))
    add_centered_text(wt, canvas, "Txt_GuideCombat", "COMBATE, INVENTARIO (2 RANURAS) Y ESCUDO DE 8 SEGUNDOS:\n• [1] Cuchillo Tactico (sin balas)  |  [2] Arma de Fuego ([R] Recargar)  |  Escudo Azul: Absorbe todo el dano durante 8.0s exactos.", (0, 38), (790, 60), (0.65, 0.90, 0.75, 1.0), 12)

    # Controles rapidos de Calidad y Volumen integrados abajo
    add_centered_button(wt, canvas, "Btn_QualityCycle", "Lbl_QualityCycle", "CALIDAD GRAFICA: MEDIA/BAJA (60 FPS) [F1]", (-210, 125), (380, 44), (0.12, 0.20, 0.28, 1.0), (0.9, 0.95, 1.0, 1.0), 12)
    add_centered_button(wt, canvas, "Btn_VolumeCycle", "Lbl_VolumeCycle", "VOLUMEN DE SONIDO: 100% [F2]", (210, 125), (380, 44), (0.12, 0.20, 0.28, 1.0), (0.9, 0.95, 1.0, 1.0), 12)

    add_centered_button(wt, canvas, "Btn_BackSettings", "Lbl_BackSettings", "[ CLIC / ENTER / B ]   VOLVER AL MENU ANTERIOR", (0, 205), (500, 52), (0.14, 0.38, 0.22, 1.0), (1, 1, 1, 1), 15)

    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_set)
    eal.save_loaded_asset(wbp_set)
    zlog_fn("[UI] WBP_HUD (con Hitmarker [X]), WBP_MainMenu y WBP_SettingsMenu (Guia completa) compilados.")


def run_all():
    zlog_fn = globals().get("zlog", unreal.log)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if les and les.is_in_play_in_editor():
        les.editor_request_end_play()

    zlog_fn("=================================================================")
    zlog_fn("  APLICANDO SONIDOS, ROTACION VERTICAL, HITMARKER, CARTELES Y MENU")
    zlog_fn("=================================================================")

    import_all_sfx_to_unreal(zlog_fn)
    fix_all_rotations_and_spawn_signs(zlog_fn)
    update_hud_and_menus(zlog_fn)

    import zompick_runtime
    importlib.reload(zompick_runtime)
    zompick_runtime.register_runtime()

    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    zlog_fn("=================================================================")
    zlog_fn("  TODAS LAS MEJORAS APLICADAS Y GUARDADAS EXITOSAMENTE")
    zlog_fn("=================================================================")


run_all()
