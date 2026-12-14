# -*- coding: utf-8 -*-
"""
16_upgrade_v2_hud.py
Reconstruye /Game/UI/WBP_HUD con:
- Viñeta roja full-screen y 4 bordes direccionales de daño recibido + flash de escudo azul
- Icono de Headshot (craneo) e Hitmarker grafico (T_UI_HitCross)
- Tarjeta visual de la Caja del Armero con IMAGEN REAL 3D del arma (Img_LockerWeapon),
  nombre, estadisticas y aviso claro de que ranura [1] o [2] se reemplazara
- Panel inferior derecho de 2 ranuras con mini-iconos reales de las armas en [1] y [2]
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


def make_anchors(min_x, min_y, max_x=None, max_y=None):
    if max_x is None:
        max_x = min_x
    if max_y is None:
        max_y = min_y
    anc = unreal.Anchors()
    anc.set_editor_property("minimum", unreal.Vector2D(min_x, min_y))
    anc.set_editor_property("maximum", unreal.Vector2D(max_x, max_y))
    return anc


def add_widget_slot(canvas, widget, anc_tuple, align_tuple, pos_tuple, size_tuple):
    slot = canvas.add_child_to_canvas(widget)
    slot.set_anchors(make_anchors(*anc_tuple))
    slot.set_alignment(unreal.Vector2D(*align_tuple))
    slot.set_position(unreal.Vector2D(*pos_tuple))
    slot.set_size(unreal.Vector2D(*size_tuple))
    return slot


def add_border(wt, canvas, name, anc, align, pos, size, rgba):
    bd = unreal.new_object(unreal.Border, wt, name)
    bd.set_brush_color(unreal.LinearColor(*rgba))
    bd.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    add_widget_slot(canvas, bd, anc, align, pos, size)
    return bd


def add_image(wt, canvas, name, anc, align, pos, size, tex_path, tint=(1.0, 1.0, 1.0, 1.0), angle_deg=0.0):
    img = unreal.new_object(unreal.Image, wt, name)
    tex = eal.load_asset(tex_path) if tex_path else None
    if tex:
        img.set_brush_from_texture(tex, False)
    img.set_color_and_opacity(unreal.LinearColor(*tint))
    if abs(angle_deg) > 0.01:
        img.set_render_transform_angle(angle_deg)
    img.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    add_widget_slot(canvas, img, anc, align, pos, size)
    return img


def add_text(wt, canvas, name, text_str, anc, align, pos, size, rgba=(1, 1, 1, 1), font_size=16, justify=unreal.TextJustify.LEFT):
    tb = unreal.new_object(unreal.TextBlock, wt, name)
    tb.set_text(unreal.Text(text_str))
    tb.set_color_and_opacity(make_slate_color(*rgba))
    tb.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    try:
        tb.set_editor_property("justification", justify)
    except Exception:
        pass
    try:
        font = tb.get_editor_property("font")
        font.set_editor_property("size", font_size)
        tb.set_editor_property("font", font)
    except Exception:
        pass
    add_widget_slot(canvas, tb, anc, align, pos, size)
    return tb


def add_bar(wt, canvas, name, anc, align, pos, size, pct, rgba):
    pb = unreal.new_object(unreal.ProgressBar, wt, name)
    pb.set_percent(pct)
    pb.set_fill_color_and_opacity(unreal.LinearColor(*rgba))
    pb.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    add_widget_slot(canvas, pb, anc, align, pos, size)
    return pb


def rebuild_v2_hud():
    zlog_fn = globals().get("zlog", unreal.log)
    wbp_hud = eal.load_asset("/Game/UI/WBP_HUD")
    if not wbp_hud:
        zlog_fn("[HUD ERROR] No se encontro /Game/UI/WBP_HUD")
        return

    wt = unreal.find_object(wbp_hud, "WidgetTree")
    overlay = unreal.find_object(wt, "Overlay_19")
    overlay.clear_children()

    canvas = unreal.new_object(unreal.CanvasPanel, wt, "RootCanvas")
    oslot = overlay.add_child_to_overlay(canvas)
    oslot.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_FILL)
    oslot.set_vertical_alignment(unreal.VerticalAlignment.V_ALIGN_FILL)

    # 1. OVERLAYS FULLSCREEN DE DAÑO RECIBIDO Y ESCUDO (Alpha inicial 0.0)
    v_slot = canvas.add_child_to_canvas(
        _make_full_img(wt, "Img_DamageVignette", "/Game/Textures/T_UI_DamageVignette", (1.0, 1.0, 1.0, 0.0))
    )
    _set_full_anchors(v_slot)

    s_slot = canvas.add_child_to_canvas(
        _make_full_img(wt, "Img_ShieldVignette", "/Game/Textures/T_UI_DamageVignette", (0.15, 0.72, 1.0, 0.0))
    )
    _set_full_anchors(s_slot)

    # 4 Bordes Direccionales de Daño (Left/Right/Top/Bottom)
    add_image(wt, canvas, "Img_DmgLeft",   (0.0, 0.5), (0.0, 0.5), (0, 0),  (220, 680), "/Game/Textures/T_UI_DamageEdge", (1.0, 1.0, 1.0, 0.0),   0.0)
    add_image(wt, canvas, "Img_DmgRight",  (1.0, 0.5), (1.0, 0.5), (0, 0),  (220, 680), "/Game/Textures/T_UI_DamageEdge", (1.0, 1.0, 1.0, 0.0), 180.0)
    add_image(wt, canvas, "Img_DmgTop",    (0.5, 0.0), (0.5, 0.5), (0, 90), (190, 920), "/Game/Textures/T_UI_DamageEdge", (1.0, 1.0, 1.0, 0.0),  90.0)
    add_image(wt, canvas, "Img_DmgBottom", (0.5, 1.0), (0.5, 0.5), (0, -90),(190, 920), "/Game/Textures/T_UI_DamageEdge", (1.0, 1.0, 1.0, 0.0), -90.0)

    # 2. ESQUINA SUPERIOR IZQUIERDA: VIDA + ESCUDO
    add_border(wt, canvas, "HUD_HPBg", (0.0, 0.0), (0.0, 0.0), (20, 18), (336, 118), (0.03, 0.04, 0.06, 0.62))
    add_text(wt, canvas, "Txt_HPLabel", "VIDA: 100/100 HP", (0.0, 0.0), (0.0, 0.0), (34, 24), (310, 26), (0.35, 0.95, 0.45, 1.0), 15)
    add_bar(wt, canvas, "Bar_HP", (0.0, 0.0), (0.0, 0.0), (34, 52), (308, 20), 1.0, (0.18, 0.85, 0.32, 1.0))
    add_text(wt, canvas, "Txt_ShieldLabel", "ESCUDO TEMPORAL (8.0s): 0.0s", (0.0, 0.0), (0.0, 0.0), (34, 80), (320, 22), (0.35, 0.78, 1.0, 1.0), 13)
    add_bar(wt, canvas, "Bar_Shield", (0.0, 0.0), (0.0, 0.0), (34, 105), (308, 16), 0.0, (0.08, 0.58, 1.0, 1.0))

    # 3. ESQUINA SUPERIOR DERECHA: PUNTOS, SALA, ENEMIGOS, LLAVE
    add_border(wt, canvas, "HUD_StatsBg", (1.0, 0.0), (1.0, 0.0), (-20, 18), (390, 128), (0.03, 0.04, 0.06, 0.62))
    add_text(wt, canvas, "Txt_Points", "PUNTOS: 100 pts", (1.0, 0.0), (1.0, 0.0), (-32, 24), (366, 30), (1.0, 0.85, 0.25, 1.0), 18, unreal.TextJustify.RIGHT)
    add_text(wt, canvas, "Txt_RoomInfo", "Sala 1 / 5", (1.0, 0.0), (1.0, 0.0), (-32, 56), (366, 24), (0.90, 0.94, 1.0, 1.0), 14, unreal.TextJustify.RIGHT)
    add_text(wt, canvas, "Txt_EnemiesLeft", "Enemigos restantes: 15/15", (1.0, 0.0), (1.0, 0.0), (-32, 82), (366, 24), (1.0, 0.50, 0.40, 1.0), 14, unreal.TextJustify.RIGHT)
    add_text(wt, canvas, "Txt_KeyStatus", "LLAVE DE SALA: EN EL ULTIMO ENEMIGO", (1.0, 0.0), (1.0, 0.0), (-32, 110), (366, 24), (0.30, 0.92, 0.92, 1.0), 13, unreal.TextJustify.RIGHT)

    # 4. CENTRO SUPERIOR: JEFE FINAL, ALERTA DE LLAVE, BANNER DE EVENTOS
    add_text(wt, canvas, "Txt_BossName", "JEFE FINAL - SALA 5 (2000 / 2000 HP)", (0.5, 0.0), (0.5, 0.0), (0, 14), (640, 28), (1.0, 0.25, 0.35, 1.0), 16, unreal.TextJustify.CENTER)
    add_bar(wt, canvas, "Bar_BossHP", (0.5, 0.0), (0.5, 0.0), (0, 44), (660, 20), 1.0, (0.90, 0.12, 0.28, 1.0))
    add_border(wt, canvas, "KeyAlertBox", (0.5, 0.0), (0.5, 0.0), (0, 72), (760, 42), (0.12, 0.38, 0.16, 0.0))
    add_text(wt, canvas, "Txt_KeyBannerBig", "", (0.5, 0.0), (0.5, 0.0), (0, 79), (740, 32), (1.0, 0.92, 0.25, 1.0), 15, unreal.TextJustify.CENTER)
    add_text(wt, canvas, "Txt_EventBanner", "", (0.5, 0.0), (0.5, 0.0), (0, 126), (820, 32), (0.45, 0.95, 0.95, 1.0), 15, unreal.TextJustify.CENTER)

    # 5. CENTRO: MIRA, HITMARKERS GRAFICOS (CROSS + HEADSHOT), INFO DE IMPACTO, PROMPT
    add_text(wt, canvas, "Txt_Crosshair", "+", (0.5, 0.5), (0.5, 0.5), (0, 0), (40, 40), (0.90, 0.98, 0.90, 0.88), 20, unreal.TextJustify.CENTER)
    add_image(wt, canvas, "Img_HitMarker",    (0.5, 0.5), (0.5, 0.5), (0, 0),   (44, 44), "/Game/Textures/T_UI_HitCross",    (1.0, 0.25, 0.15, 0.0))
    add_image(wt, canvas, "Img_HeadshotIcon", (0.5, 0.5), (0.5, 0.5), (0, -48), (58, 58), "/Game/Textures/T_UI_HeadshotIcon", (1.0, 0.85, 0.15, 0.0))
    add_text(wt, canvas, "Txt_HitMarker", "", (0.5, 0.5), (0.5, 0.5), (0, 0), (140, 34), (1.0, 0.22, 0.12, 1.0), 20, unreal.TextJustify.CENTER)
    add_text(wt, canvas, "Txt_HitInfo", "", (0.5, 0.5), (0.5, 0.5), (0, 42), (620, 28), (1.0, 0.86, 0.30, 1.0), 14, unreal.TextJustify.CENTER)
    add_text(wt, canvas, "Txt_InteractPrompt", "", (0.5, 0.5), (0.5, 0.5), (0, 86), (860, 34), (1.0, 0.92, 0.30, 1.0), 15, unreal.TextJustify.CENTER)

    # 6. TARJETA VISUAL DE LA CAJA DEL ARMERO (CON IMAGEN 3D DEL ARMA + ELECCION DE RANURA)
    add_border(wt, canvas, "LockerOfferFrame", (0.5, 1.0), (0.5, 1.0), (0, -118), (740, 232), (0.65, 0.50, 0.15, 0.0))
    add_border(wt, canvas, "LockerOfferCard",  (0.5, 1.0), (0.5, 1.0), (0, -122), (732, 224), (0.04, 0.05, 0.08, 0.0))
    add_text(wt, canvas, "Txt_LockerTitle", "", (0.5, 1.0), (0.5, 1.0), (0, -314), (700, 28), (1.0, 0.85, 0.25, 1.0), 16, unreal.TextJustify.CENTER)
    add_image(wt, canvas, "Img_LockerWeapon", (0.5, 1.0), (0.5, 1.0), (-215, -206), (250, 125), "/Game/Textures/T_Weapon_SmallPistol", (1.0, 1.0, 1.0, 0.0))
    add_text(wt, canvas, "Txt_LockerWeaponArt", "", (0.5, 1.0), (0.5, 1.0), (115, -276), (430, 34), (0.95, 0.98, 1.0, 1.0), 20, unreal.TextJustify.LEFT)
    add_text(wt, canvas, "Txt_LockerStats", "", (0.5, 1.0), (0.5, 1.0), (115, -242), (430, 28), (0.76, 0.86, 0.92, 1.0), 13, unreal.TextJustify.LEFT)
    add_text(wt, canvas, "Txt_LockerReplaceInfo", "", (0.5, 1.0), (0.5, 1.0), (115, -204), (430, 44), (1.0, 0.78, 0.35, 1.0), 12, unreal.TextJustify.LEFT)
    add_bar(wt, canvas, "Bar_LockerTimer", (0.5, 1.0), (0.5, 1.0), (0, -162), (680, 12), 0.0, (0.95, 0.75, 0.18, 0.0))
    add_text(wt, canvas, "Txt_LockerActions", "", (0.5, 1.0), (0.5, 1.0), (0, -130), (700, 28), (0.35, 1.0, 0.50, 1.0), 14, unreal.TextJustify.CENTER)

    # 7. ESQUINA INFERIOR DERECHA: 2 RANURAS CON MINI-ICONO DE ARMA + MUNICION
    add_border(wt, canvas, "Slot1Card", (1.0, 1.0), (1.0, 1.0), (-304, -18), (272, 92), (0.06, 0.08, 0.11, 0.75))
    add_image(wt, canvas, "Img_Slot1Weapon", (1.0, 1.0), (1.0, 1.0), (-452, -46), (116, 58), "/Game/Textures/T_Weapon_Knife", (1.0, 1.0, 1.0, 0.95))
    add_text(wt, canvas, "Txt_Slot1State", "[1] CUCHILLO", (1.0, 1.0), (1.0, 1.0), (-312, -74), (144, 30), (0.95, 0.95, 1.0, 1.0), 12, unreal.TextJustify.RIGHT)
    add_text(wt, canvas, "Txt_Slot1Ammo", "MELEE", (1.0, 1.0), (1.0, 1.0), (-312, -32), (144, 26), (0.72, 0.82, 0.90, 1.0), 12, unreal.TextJustify.RIGHT)

    add_border(wt, canvas, "Slot2Card", (1.0, 1.0), (1.0, 1.0), (-20, -18), (272, 92), (0.12, 0.22, 0.16, 0.88))
    add_image(wt, canvas, "Img_Slot2Weapon", (1.0, 1.0), (1.0, 1.0), (-168, -46), (116, 58), "/Game/Textures/T_Weapon_SmallPistol", (1.0, 1.0, 1.0, 0.95))
    add_text(wt, canvas, "Txt_WeaponEquipped", "[2] PISTOLA", (1.0, 1.0), (1.0, 1.0), (-28, -74), (144, 30), (1.0, 0.90, 0.35, 1.0), 12, unreal.TextJustify.RIGHT)
    add_text(wt, canvas, "Txt_AmmoCounter", "12 / 60", (1.0, 1.0), (1.0, 1.0), (-28, -32), (144, 26), (0.95, 0.95, 1.0, 1.0), 13, unreal.TextJustify.RIGHT)

    # Hint inferior izquierdo
    add_text(wt, canvas, "Txt_SlotsHint", "[1]/[2] Cambiar Arma  |  [R] Recargar  |  [E] Interactuar / Caja  |  [P] Pausa", (0.0, 1.0), (0.0, 1.0), (24, -18), (740, 24), (0.72, 0.78, 0.85, 0.82), 12)

    unreal.BlueprintEditorLibrary.compile_blueprint(wbp_hud)
    eal.save_loaded_asset(wbp_hud)
    zlog_fn("[HUD v2 OK] /Game/UI/WBP_HUD compilado y guardado.")


def _make_full_img(wt, name, tex_path, tint):
    img = unreal.new_object(unreal.Image, wt, name)
    tex = eal.load_asset(tex_path)
    if tex:
        img.set_brush_from_texture(tex, False)
    img.set_color_and_opacity(unreal.LinearColor(*tint))
    img.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    return img


def _set_full_anchors(slot):
    slot.set_anchors(make_anchors(0.0, 0.0, 1.0, 1.0))
    offsets = unreal.Margin()
    slot.set_offsets(offsets)


rebuild_v2_hud()
