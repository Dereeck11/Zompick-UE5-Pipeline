# -*- coding: utf-8 -*-
"""
v3_ui_menus.py
Construye/actualiza todas las interfaces UMG (/Game/UI/) con diseño tactico moderno,
anchoring responsive (100% centrado a cualquier resolucion/aspecto), estilos hover/press reales
sobre Button.widget_style y HUD limpio con anuncios breves que no obstaculizan la mira.
"""
import os
import sys
import unreal

eal = unreal.EditorAssetLibrary


def _sc(r, g, b, a=1.0):
    return unreal.SlateColor(unreal.LinearColor(r, g, b, a))


def _anc(min_x, min_y, max_x=None, max_y=None):
    if max_x is None:
        max_x = min_x
    if max_y is None:
        max_y = min_y
    anc = unreal.Anchors()
    anc.set_editor_property("minimum", unreal.Vector2D(min_x, min_y))
    anc.set_editor_property("maximum", unreal.Vector2D(max_x, max_y))
    return anc


def _slot(canvas, widget, anc_tuple, align_tuple, pos_tuple, size_tuple, z_order=0):
    slot = canvas.add_child_to_canvas(widget)
    slot.set_anchors(_anc(*anc_tuple))
    slot.set_alignment(unreal.Vector2D(*align_tuple))
    slot.set_position(unreal.Vector2D(*pos_tuple))
    slot.set_size(unreal.Vector2D(*size_tuple))
    try:
        slot.set_z_order(z_order)
    except Exception:
        pass
    return slot


def _full_slot(canvas, widget, z_order=0):
    slot = canvas.add_child_to_canvas(widget)
    slot.set_anchors(_anc(0.0, 0.0, 1.0, 1.0))
    slot.set_offsets(unreal.Margin())
    try:
        slot.set_z_order(z_order)
    except Exception:
        pass
    return slot


def _add_border(wt, canvas, name, anc, align, pos, size, rgba, tex_path=None, hit_test=False, z_order=0):
    bd = unreal.new_object(unreal.Border, wt, name)
    if tex_path:
        tex = eal.load_asset(tex_path)
        if tex:
            bd.set_brush_from_texture(tex)
    bd.set_brush_color(unreal.LinearColor(*rgba))
    bd.set_visibility(unreal.SlateVisibility.VISIBLE if hit_test else unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    _slot(canvas, bd, anc, align, pos, size, z_order=z_order)
    return bd


def _add_img(wt, canvas, name, anc, align, pos, size, tex_path, tint=(1, 1, 1, 1), angle_deg=0.0, full=False, z_order=0):
    img = unreal.new_object(unreal.Image, wt, name)
    try:
        img.set_editor_property("is_variable", False)
    except Exception:
        pass
    tex = eal.load_asset(tex_path) if tex_path else None
    if tex:
        img.set_brush_from_texture(tex, False)
    img.set_color_and_opacity(unreal.LinearColor(*tint))
    if abs(angle_deg) > 0.01:
        img.set_render_transform_angle(angle_deg)
    img.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    if full:
        _full_slot(canvas, img, z_order=z_order)
    else:
        _slot(canvas, img, anc, align, pos, size, z_order=z_order)
    return img


def _add_text(wt, canvas, name, text_str, anc, align, pos, size, rgba=(1, 1, 1, 1), font_size=16, justify=unreal.TextJustify.LEFT, z_order=1):
    tb = unreal.new_object(unreal.TextBlock, wt, name)
    try:
        tb.set_editor_property("is_variable", False)
    except Exception:
        pass
    tb.set_text(unreal.Text(text_str))
    tb.set_color_and_opacity(_sc(*rgba))
    tb.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    try:
        tb.set_editor_property("justification", justify)
        tb.set_editor_property("auto_wrap_text", True)
    except Exception:
        pass
    try:
        font = tb.get_editor_property("font")
        font.set_editor_property("size", font_size)
        tb.set_editor_property("font", font)
    except Exception:
        pass
    _slot(canvas, tb, anc, align, pos, size, z_order=z_order)
    return tb


def _add_bar(wt, canvas, name, anc, align, pos, size, pct, rgba, z_order=1):
    pb = unreal.new_object(unreal.ProgressBar, wt, name)
    try:
        pb.set_editor_property("is_variable", False)
    except Exception:
        pass
    pb.set_percent(pct)
    pb.set_fill_color_and_opacity(unreal.LinearColor(*rgba))
    pb.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    _slot(canvas, pb, anc, align, pos, size, z_order=z_order)
    return pb


def _make_brush(tex, tint_rgba, w=512.0, h=128.0):
    br = unreal.SlateBrush()
    if tex:
        br.set_editor_property("resource_object", tex)
    br.set_editor_property("draw_as", unreal.SlateBrushDrawType.IMAGE if tex else unreal.SlateBrushDrawType.BOX)
    br.set_editor_property("tint_color", _sc(*tint_rgba))
    return br


def _add_tactical_button(wt, canvas, btn_name, lbl_name, label_str, anc, align, pos, size,
                         col_normal=None, col_hover=None, col_press=None, font_size=17, z_order=5,
                         btn_tex_path="/Game/Textures/T_UI_BtnTactical_Steel"):
    btn = unreal.new_object(unreal.Button, wt, btn_name)
    btn_tex = eal.load_asset(btn_tex_path) if btn_tex_path else None
    using_styled_tex = (btn_tex is not None and "BtnTactical_" in str(btn_tex_path))
    if not btn_tex:
        btn_tex = eal.load_asset("/Game/Textures/T_UI_BtnBg")
    sfx_click = eal.load_asset("/Game/Audio/SFX_UI_Click")

    if using_styled_tex:
        c_norm = col_normal or (0.94, 0.96, 0.98, 0.97)
        c_hov  = col_hover  or (1.18, 1.18, 1.18, 1.00)
        c_prs  = col_press  or (0.72, 0.74, 0.78, 1.00)
    else:
        c_norm = col_normal or (0.16, 0.24, 0.34, 0.96)
        c_hov  = col_hover  or (0.26, 0.42, 0.60, 1.00)
        c_prs  = col_press  or (0.10, 0.16, 0.24, 1.00)

    style = btn.get_editor_property("widget_style")
    style.set_editor_property("normal", _make_brush(btn_tex, c_norm, size[0], size[1]))
    style.set_editor_property("hovered", _make_brush(btn_tex, c_hov, size[0], size[1]))
    style.set_editor_property("pressed", _make_brush(btn_tex, c_prs, size[0], size[1]))
    style.set_editor_property("normal_foreground", _sc(0.96, 0.98, 1.0, 1.0))
    style.set_editor_property("hovered_foreground", _sc(1.0, 0.98, 0.86, 1.0))
    style.set_editor_property("pressed_foreground", _sc(0.84, 0.88, 0.92, 1.0))
    if sfx_click:
        try:
            ss = unreal.SlateSound()
            ss.set_editor_property("resource_object", sfx_click)
            style.set_editor_property("pressed_slate_sound", ss)
        except Exception:
            pass
    btn.set_editor_property("widget_style", style)
    btn.set_background_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    try:
        btn.set_editor_property("is_focusable", False)
        btn.set_editor_property("click_method", unreal.ButtonClickMethod.MOUSE_DOWN)
        btn.set_editor_property("touch_method", unreal.ButtonTouchMethod.DOWN)
    except Exception:
        pass
    _slot(canvas, btn, anc, align, pos, size, z_order=z_order)

    tb = unreal.new_object(unreal.TextBlock, wt, lbl_name)
    tb.set_text(unreal.Text(label_str))
    tb.set_color_and_opacity(_sc(0.96, 0.97, 0.99, 1.0))
    tb.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    try:
        tb.set_editor_property("justification", unreal.TextJustify.CENTER)
        font = tb.get_editor_property("font")
        font.set_editor_property("size", font_size)
        tb.set_editor_property("font", font)
    except Exception:
        pass
    btn.add_child(tb)
    return btn, tb


def _prepare_clean_wbp(asset_name):
    dest = f"/Game/UI/{asset_name}"
    if not eal.does_directory_exist("/Game/UI"):
        eal.make_directory("/Game/UI")
    wbp = eal.load_asset(dest)
    if not wbp:
        eal.duplicate_asset("/Game/Input/Touch/UI_TouchSimple", dest)
        wbp = eal.load_asset(dest)
    wt = unreal.find_object(wbp, "WidgetTree")
    overlay = unreal.find_object(wt, "Overlay_19")
    overlay.clear_children()

    canvas = unreal.new_object(unreal.CanvasPanel, wt, f"RootCanvas_{asset_name}")
    oslot = overlay.add_child_to_overlay(canvas)
    oslot.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_FILL)
    oslot.set_vertical_alignment(unreal.VerticalAlignment.V_ALIGN_FILL)
    return wbp, wt, canvas


def _compile_save(wbp):
    unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
    eal.save_loaded_asset(wbp)


# =============================================================================
# 1. WBP_HUD (Limpio, banners breves arriba, caja compacta abajo)
# =============================================================================
def build_v3_hud(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    wbp, wt, canvas = _prepare_clean_wbp("WBP_HUD")

    _add_img(wt, canvas, "Img_DamageVignette", (0, 0), (0, 0), (0, 0), (100, 100), "/Game/Textures/T_UI_DamageVignette", (1.0, 1.0, 1.0, 0.0), full=True)
    _add_img(wt, canvas, "Img_HealVignette", (0, 0), (0, 0), (0, 0), (100, 100), "/Game/Textures/T_UI_DamageVignette", (0.14, 1.0, 0.46, 0.0), full=True)
    _add_img(wt, canvas, "Img_ShieldVignette", (0, 0), (0, 0), (0, 0), (100, 100), "/Game/Textures/T_UI_DamageVignette", (0.15, 0.72, 1.0, 0.0), full=True)
    _add_img(wt, canvas, "Img_ShieldScreenHex", (0, 0), (0, 0), (0, 0), (100, 100), "/Game/Textures/T_UI_ShieldScreenHex", (1.0, 1.0, 1.0, 0.0), full=True, z_order=0)
    _add_img(wt, canvas, "Img_ScopeOverlay", (0, 0), (0, 0), (0, 0), (100, 100), "/Game/Textures/T_UI_ScopeOverlay", (1.0, 1.0, 1.0, 0.0), full=True, z_order=2)
    _add_img(wt, canvas, "Img_DmgLeft",   (0.0, 0.5), (0.0, 0.5), (0, 0),   (220, 680), "/Game/Textures/T_UI_DamageEdge", (1.0, 1.0, 1.0, 0.0), 0.0)
    _add_img(wt, canvas, "Img_DmgRight",  (1.0, 0.5), (1.0, 0.5), (0, 0),   (220, 680), "/Game/Textures/T_UI_DamageEdge", (1.0, 1.0, 1.0, 0.0), 180.0)
    _add_img(wt, canvas, "Img_DmgTop",    (0.5, 0.0), (0.5, 0.5), (0, 90),  (190, 920), "/Game/Textures/T_UI_DamageEdge", (1.0, 1.0, 1.0, 0.0), 90.0)
    _add_img(wt, canvas, "Img_DmgBottom", (0.5, 1.0), (0.5, 0.5), (0, -90), (190, 920), "/Game/Textures/T_UI_DamageEdge", (1.0, 1.0, 1.0, 0.0), -90.0)

    # Superior izquierda: Bio-Monitor AAA (Chasis biselado HD + Rastro de dano diferido + Barras cristal/hexagonal!)
    _add_border(wt, canvas, "HUD_HPBg", (0.0, 0.0), (0.0, 0.0), (16, 14), (432, 134), (1.0, 1.0, 1.0, 0.98), "/Game/Textures/T_UI_HPFrame", z_order=1)
    _add_img(wt, canvas, "Img_BioMonitor", (0.0, 0.0), (0.0, 0.0), (28, 25), (48, 48), "/Game/Textures/T_UI_BioMonitorIcon", (0.35, 1.0, 0.58, 1.0), z_order=2)
    _add_text(wt, canvas, "Txt_HPTag", "BIO-MONITOR // VITAL", (0.0, 0.0), (0.0, 0.0), (86, 22), (165, 18), (0.58, 0.96, 0.78, 0.92), 10, z_order=2)
    _add_text(wt, canvas, "Txt_HPLabel", "100 / 100 HP", (0.0, 0.0), (0.0, 0.0), (222, 20), (208, 22), (0.42, 1.0, 0.58, 1.0), 14, unreal.TextJustify.RIGHT, z_order=2)
    _add_border(wt, canvas, "HUD_HPTrack", (0.0, 0.0), (0.0, 0.0), (86, 46), (344, 24), (0.02, 0.03, 0.05, 0.92), z_order=2)
    _add_bar(wt, canvas, "Bar_HP_Trail", (0.0, 0.0), (0.0, 0.0), (88, 48), (340, 20), 1.0, (1.0, 0.30, 0.20, 0.92), z_order=2)
    _add_bar(wt, canvas, "Bar_HP", (0.0, 0.0), (0.0, 0.0), (88, 48), (340, 20), 1.0, (0.16, 0.94, 0.44, 1.0), z_order=3)
    _add_img(wt, canvas, "Img_HPSegments", (0.0, 0.0), (0.0, 0.0), (86, 46), (344, 24), "/Game/Textures/T_UI_BarSegmented", (1.0, 1.0, 1.0, 0.96), z_order=4)

    _add_img(wt, canvas, "Img_ShieldIcon", (0.0, 0.0), (0.0, 0.0), (29, 86), (46, 46), "/Game/Textures/T_UI_ShieldHexIcon", (0.35, 0.85, 1.0, 0.95), z_order=2)
    _add_text(wt, canvas, "Txt_ShieldLabel", "ESCUDO REACTIVO: INACTIVO", (0.0, 0.0), (0.0, 0.0), (86, 84), (344, 20), (0.48, 0.88, 1.0, 1.0), 11, unreal.TextJustify.LEFT, z_order=2)
    _add_border(wt, canvas, "HUD_ShieldTrack", (0.0, 0.0), (0.0, 0.0), (86, 108), (344, 18), (0.02, 0.04, 0.08, 0.92), z_order=2)
    _add_bar(wt, canvas, "Bar_Shield_Trail", (0.0, 0.0), (0.0, 0.0), (88, 110), (340, 14), 0.0, (0.85, 0.96, 1.0, 0.88), z_order=2)
    _add_bar(wt, canvas, "Bar_Shield", (0.0, 0.0), (0.0, 0.0), (88, 110), (340, 14), 0.0, (0.12, 0.78, 1.0, 1.0), z_order=3)
    _add_img(wt, canvas, "Img_ShieldSegments", (0.0, 0.0), (0.0, 0.0), (86, 108), (344, 18), "/Game/Textures/T_UI_ShieldBarHex", (1.0, 1.0, 1.0, 0.96), z_order=4)

    # Superior derecha: Puntos, Sector con Barra de Color Identitaria, Enemigos y Llave
    _add_border(wt, canvas, "HUD_StatsBg", (1.0, 0.0), (1.0, 0.0), (-16, 14), (392, 138), (1.0, 1.0, 1.0, 0.96), "/Game/Textures/T_UI_PanelBg", z_order=1)
    _add_border(wt, canvas, "SectorColorStrip", (1.0, 0.0), (1.0, 0.0), (-18, 48), (6, 26), (1.0, 0.72, 0.25, 0.96), z_order=3)
    _add_text(wt, canvas, "Txt_Points", "PUNTOS: 50 pts", (1.0, 0.0), (1.0, 0.0), (-30, 20), (356, 28), (1.0, 0.86, 0.25, 1.0), 17, unreal.TextJustify.RIGHT, z_order=2)
    _add_text(wt, canvas, "Txt_RoomInfo", "SALA 1/5 · CASA ABANDONADA", (1.0, 0.0), (1.0, 0.0), (-30, 50), (356, 22), (1.0, 0.92, 0.65, 1.0), 13, unreal.TextJustify.RIGHT, z_order=2)
    _add_text(wt, canvas, "Txt_EnemiesLeft", "Enemigos restantes: 15/15", (1.0, 0.0), (1.0, 0.0), (-30, 76), (356, 22), (1.0, 0.48, 0.38, 1.0), 13, unreal.TextJustify.RIGHT, z_order=2)
    _add_text(wt, canvas, "Txt_KeyStatus", "LLAVE: EN EL ULTIMO ENEMIGO", (1.0, 0.0), (1.0, 0.0), (-30, 102), (356, 22), (0.30, 0.94, 0.94, 1.0), 12, unreal.TextJustify.RIGHT, z_order=2)

    # Centro superior: Jefe Final (3 Fases con marcadores 60% y 10%), Notificaciones Toast y Alerta Roja
    w_bfrm = _add_border(wt, canvas, "BossHPFrame", (0.5, 0.0), (0.5, 0.0), (0, 10), (576, 54), (0.16, 0.04, 0.06, 0.0), z_order=1)
    w_btxt = _add_text(wt, canvas, "Txt_BossName", "JEFE FINAL - SALA 5", (0.5, 0.0), (0.5, 0.0), (0, 14), (540, 24), (1.0, 0.28, 0.32, 1.0), 14, unreal.TextJustify.CENTER, z_order=2)
    w_bbar = _add_bar(wt, canvas, "Bar_BossHP", (0.5, 0.0), (0.5, 0.0), (0, 40), (536, 15), 1.0, (0.94, 0.12, 0.22, 1.0), z_order=2)
    w_bm60 = _add_border(wt, canvas, "BossPhaseMark60", (0.5, 0.0), (0.5, 0.0), (53.6, 40), (3, 17), (1.0, 0.92, 0.45, 0.88), z_order=3)
    w_bm10 = _add_border(wt, canvas, "BossPhaseMark10", (0.5, 0.0), (0.5, 0.0), (-214.4, 40), (3, 17), (1.0, 0.28, 0.20, 0.95), z_order=3)
    for _bw in (w_bfrm, w_btxt, w_bbar, w_bm60, w_bm10):
        _bw.set_visibility(unreal.SlateVisibility.COLLAPSED)

    _add_border(wt, canvas, "BannerCardBg", (0.5, 0.0), (0.5, 0.0), (0, 70), (700, 46), (0.92, 0.96, 1.0, 0.0), "/Game/Textures/T_UI_ToastFrame", z_order=2)
    _add_border(wt, canvas, "BannerAccentBar", (0.5, 0.0), (0.5, 0.0), (-328, 79), (8, 28), (0.25, 0.85, 1.0, 0.0), z_order=3)
    _add_text(wt, canvas, "Txt_EventBanner", "", (0.5, 0.0), (0.5, 0.0), (0, 81), (640, 26), (0.92, 0.98, 1.0, 1.0), 14, unreal.TextJustify.CENTER, z_order=4)

    _add_border(wt, canvas, "KeyAlertBox", (0.5, 0.0), (0.5, 0.0), (0, 122), (620, 36), (0.12, 0.38, 0.16, 0.0), "/Game/Textures/T_UI_ToastFrame", z_order=3)
    _add_text(wt, canvas, "Txt_KeyBannerBig", "", (0.5, 0.0), (0.5, 0.0), (0, 129), (580, 24), (1.0, 0.94, 0.28, 1.0), 13, unreal.TextJustify.CENTER, z_order=4)

    _add_border(wt, canvas, "BossAlertFrame", (0.5, 0.0), (0.5, 0.0), (0, 118), (920, 108), (1.0, 1.0, 1.0, 0.0), "/Game/Textures/T_UI_AlertRedBanner", z_order=4)
    _add_img(wt, canvas, "Img_BossAlertSkullL", (0.5, 0.0), (0.5, 0.0), (-396, 134), (72, 72), "/Game/Textures/T_UI_Badge_FinalBoss", (1.0, 1.0, 1.0, 0.0), z_order=5)
    _add_img(wt, canvas, "Img_BossAlertSkullR", (0.5, 0.0), (0.5, 0.0), ( 396, 134), (72, 72), "/Game/Textures/T_UI_Badge_FinalBoss", (1.0, 1.0, 1.0, 0.0), z_order=5)
    _add_text(wt, canvas, "Txt_BossAlertTitle", "", (0.5, 0.0), (0.5, 0.0), (0, 132), (720, 38), (1.0, 0.20, 0.16, 1.0), 24, unreal.TextJustify.CENTER, z_order=5)
    _add_text(wt, canvas, "Txt_BossAlertSub", "", (0.5, 0.0), (0.5, 0.0), (0, 176), (760, 26), (1.0, 0.90, 0.72, 1.0), 13, unreal.TextJustify.CENTER, z_order=5)

    # Emblema Visual Emergente de Power-Up / Plus (MAX AMMO!, VIDA RESTAURADA, ESCUDO, PUNTOS!)
    w_pcard = _add_border(wt, canvas, "PickupBadgeCard", (0.5, 0.73), (0.5, 0.5), (0, 0), (496, 86), (0.03, 0.05, 0.08, 0.0), "/Game/Textures/T_UI_ToastFrame", z_order=4)
    w_picon = _add_img(wt, canvas, "Img_PickupBadgeIcon", (0.5, 0.73), (0.5, 0.5), (-192, 0), (74, 74), "/Game/Textures/T_UI_Badge_MaxAmmo", (1.0, 1.0, 1.0, 0.0), z_order=5)
    w_ptit  = _add_text(wt, canvas, "Txt_PickupBadgeTitle", "", (0.5, 0.73), (0.5, 0.5), (36, -13), (364, 30), (1.0, 0.90, 0.28, 1.0), 19, unreal.TextJustify.LEFT, z_order=5)
    w_psub  = _add_text(wt, canvas, "Txt_PickupBadgeSub", "", (0.5, 0.73), (0.5, 0.5), (36, 17), (364, 22), (0.88, 0.96, 1.0, 1.0), 11, unreal.TextJustify.LEFT, z_order=5)
    for _pw in (w_pcard, w_picon, w_ptit, w_psub):
        _pw.set_visibility(unreal.SlateVisibility.COLLAPSED)

    # Tarjeta cinematica de Transicion de Sector (aparece al cruzar hacia un nuevo sector)
    w_sbg = _add_border(wt, canvas, "SectorIntroBg", (0.5, 0.22), (0.5, 0.5), (0, 0), (680, 74), (0.02, 0.04, 0.07, 0.0), "/Game/Textures/T_UI_ToastFrame", z_order=4)
    w_sln = _add_border(wt, canvas, "SectorIntroLine", (0.5, 0.22), (0.5, 0.5), (0, 2), (480, 2), (0.35, 0.92, 1.0, 0.0), z_order=5)
    w_sti = _add_text(wt, canvas, "Txt_SectorIntroTitle", "", (0.5, 0.22), (0.5, 0.5), (0, -14), (640, 30), (0.96, 0.98, 1.0, 1.0), 20, unreal.TextJustify.CENTER, z_order=5)
    w_ssu = _add_text(wt, canvas, "Txt_SectorIntroSub", "", (0.5, 0.22), (0.5, 0.5), (0, 18), (640, 22), (0.68, 0.90, 1.0, 0.95), 11, unreal.TextJustify.CENTER, z_order=5)
    for _sw in (w_sbg, w_sln, w_sti, w_ssu):
        _sw.set_visibility(unreal.SlateVisibility.COLLAPSED)

    # Reticula Dinamica Reactiva (4 pips moviles + punto central + anillo de escopeta) + Hitmarkers
    w_legacy_xh = _add_text(wt, canvas, "Txt_Crosshair", "", (0.5, 0.5), (0.5, 0.5), (0, 0), (36, 36), (0.90, 0.98, 0.90, 0.0), 19, unreal.TextJustify.CENTER, z_order=3)
    w_legacy_xh.set_visibility(unreal.SlateVisibility.COLLAPSED)
    _add_img(wt, canvas, "XH_CenterDot",   (0.5, 0.5), (0.5, 0.5), (0, 0),   (6, 6),   "/Game/Textures/T_UI_CrosshairDot",  (0.92, 1.0, 0.94, 0.92), z_order=3)
    _add_img(wt, canvas, "XH_Top",         (0.5, 0.5), (0.5, 0.5), (0, -14), (4, 14),  "/Game/Textures/T_UI_CrosshairPipV", (0.92, 1.0, 0.94, 0.90), z_order=3)
    _add_img(wt, canvas, "XH_Bottom",      (0.5, 0.5), (0.5, 0.5), (0, 14),  (4, 14),  "/Game/Textures/T_UI_CrosshairPipV", (0.92, 1.0, 0.94, 0.90), z_order=3)
    _add_img(wt, canvas, "XH_Left",        (0.5, 0.5), (0.5, 0.5), (-14, 0), (14, 4),  "/Game/Textures/T_UI_CrosshairPip",  (0.92, 1.0, 0.94, 0.90), z_order=3)
    _add_img(wt, canvas, "XH_Right",       (0.5, 0.5), (0.5, 0.5), (14, 0),  (14, 4),  "/Game/Textures/T_UI_CrosshairPip",  (0.92, 1.0, 0.94, 0.90), z_order=3)
    _add_img(wt, canvas, "XH_ShotgunRing", (0.5, 0.5), (0.5, 0.5), (0, 0),   (56, 56), "/Game/Textures/T_UI_ShotgunReticle", (0.92, 1.0, 0.94, 0.0), z_order=3)
    _add_img(wt, canvas, "Img_HitMarker",    (0.5, 0.5), (0.5, 0.5), (0, 0),   (40, 40), "/Game/Textures/T_UI_HitCross",    (1.0, 0.25, 0.15, 0.0), z_order=4)
    _add_img(wt, canvas, "Img_HeadshotIcon", (0.5, 0.5), (0.5, 0.5), (0, -44), (52, 52), "/Game/Textures/T_UI_HeadshotIcon", (1.0, 0.85, 0.15, 0.0), z_order=4)
    _add_text(wt, canvas, "Txt_HitMarker", "", (0.5, 0.5), (0.5, 0.5), (0, 0), (120, 30), (1.0, 0.22, 0.12, 1.0), 18, unreal.TextJustify.CENTER, z_order=3)
    _add_text(wt, canvas, "Txt_HitInfo", "", (0.5, 0.5), (0.5, 0.5), (0, 34), (480, 22), (1.0, 0.86, 0.30, 1.0), 12, unreal.TextJustify.CENTER, z_order=3)
    _add_border(wt, canvas, "InteractPromptCard", (0.5, 0.5), (0.5, 0.5), (0, 128), (740, 42), (0.90, 0.94, 1.0, 0.0), "/Game/Textures/T_UI_ToastFrame", z_order=3)
    _add_text(wt, canvas, "Txt_InteractPrompt", "", (0.5, 0.5), (0.5, 0.5), (0, 128), (700, 26), (1.0, 0.92, 0.32, 1.0), 14, unreal.TextJustify.CENTER, z_order=4)

    # Tarjeta AAA de la Caja Militar de Armas abajo-centro (4 barras visuales + comparador de ranuras [1]/[2] + insignias!)
    # IMPORTANTE: todos los widgets de la caja inician COLLAPSED y _set_locker_vis los activa todos juntos al abrir la caja
    locker_widgets = [
        _add_border(wt, canvas, "LockerOfferCard",  (0.5, 1.0), (0.5, 1.0), (0, -86), (828, 268), (0.02, 0.03, 0.05, 0.0), z_order=1),
        _add_border(wt, canvas, "LockerOfferFrame", (0.5, 1.0), (0.5, 1.0), (0, -86), (824, 264), (1.0, 1.0, 1.0, 0.0), "/Game/Textures/T_UI_LockerCard_Offer", z_order=2),
        _add_text(wt, canvas, "Txt_LockerTitle", "", (0.5, 1.0), (0.5, 1.0), (0, -326), (720, 24), (1.0, 0.90, 0.32, 1.0), 13, unreal.TextJustify.CENTER, z_order=5),

        # Vitrina holografica izquierda con insignia de Rareza arriba y Modo de Disparo abajo
        _add_border(wt, canvas, "LockerVitrinaBg", (0.5, 1.0), (0.5, 1.0), (-268, -152), (248, 152), (0.03, 0.05, 0.08, 0.0), z_order=2),
        _add_img(wt, canvas, "LockerWeaponSpot", (0.5, 1.0), (0.5, 1.0), (-268, -154), (244, 142), "/Game/Textures/T_UI_WeaponSpotlight", (0.35, 1.0, 0.65, 0.0), z_order=3),
        _add_img(wt, canvas, "Img_LockerWeapon", (0.5, 1.0), (0.5, 1.0), (-268, -170), (222, 111), "/Game/Textures/T_Weapon_SmallPistol", (1.0, 1.0, 1.0, 0.0), z_order=4),
        _add_border(wt, canvas, "LockerRarityBadge", (0.5, 1.0), (0.5, 1.0), (-268, -280), (186, 22), (0.16, 0.72, 0.42, 0.0), z_order=4),
        _add_text(wt, canvas, "Txt_LockerRarity", "", (0.5, 1.0), (0.5, 1.0), (-268, -281), (180, 18), (1.0, 1.0, 1.0, 1.0), 10, unreal.TextJustify.CENTER, z_order=5),
        _add_border(wt, canvas, "LockerModeBadge", (0.5, 1.0), (0.5, 1.0), (-268, -154), (186, 20), (0.08, 0.14, 0.22, 0.0), z_order=4),
        _add_text(wt, canvas, "Txt_LockerMode", "", (0.5, 1.0), (0.5, 1.0), (-268, -155), (180, 18), (0.78, 0.94, 1.0, 1.0), 9, unreal.TextJustify.CENTER, z_order=5),

        # Panel derecho superior: Nombre grande del Arma
        _add_text(wt, canvas, "Txt_LockerWeaponArt", "", (0.5, 1.0), (0.5, 1.0), (124, -282), (496, 28), (0.98, 0.99, 1.0, 1.0), 18, unreal.TextJustify.LEFT, z_order=5),

        # Fila 1 de Barras Visuales: DAÑO (izquierda) y CADENCIA (derecha)
        _add_text(wt, canvas, "Txt_LockerDmgLbl", "", (0.5, 1.0), (0.5, 1.0), (-64, -252), (120, 16), (1.0, 0.80, 0.42, 1.0), 10, unreal.TextJustify.LEFT, z_order=5),
        _add_text(wt, canvas, "Txt_LockerDmgVal", "", (0.5, 1.0), (0.5, 1.0), (48, -252), (112, 16), (0.45, 1.0, 0.62, 1.0), 10, unreal.TextJustify.RIGHT, z_order=5),
        _add_bar(wt, canvas, "Bar_LockerDmg", (0.5, 1.0), (0.5, 1.0), (-10, -236), (228, 13), 0.0, (1.0, 0.56, 0.16, 0.0), z_order=3),
        _add_img(wt, canvas, "Img_LockerDmgSeg", (0.5, 1.0), (0.5, 1.0), (-10, -236), (228, 13), "/Game/Textures/T_UI_BarSegmented", (1.0, 1.0, 1.0, 0.0), z_order=4),

        _add_text(wt, canvas, "Txt_LockerRateLbl", "", (0.5, 1.0), (0.5, 1.0), (204, -252), (120, 16), (0.52, 0.92, 1.0, 1.0), 10, unreal.TextJustify.LEFT, z_order=5),
        _add_text(wt, canvas, "Txt_LockerRateVal", "", (0.5, 1.0), (0.5, 1.0), (316, -252), (112, 16), (0.86, 0.96, 1.0, 1.0), 10, unreal.TextJustify.RIGHT, z_order=5),
        _add_bar(wt, canvas, "Bar_LockerRate", (0.5, 1.0), (0.5, 1.0), (258, -236), (228, 13), 0.0, (0.24, 0.84, 1.0, 0.0), z_order=3),
        _add_img(wt, canvas, "Img_LockerRateSeg", (0.5, 1.0), (0.5, 1.0), (258, -236), (228, 13), "/Game/Textures/T_UI_BarSegmented", (1.0, 1.0, 1.0, 0.0), z_order=4),

        # Fila 2 de Barras Visuales: PRECISION / CRITICO (izquierda) y MUNICION (derecha)
        _add_text(wt, canvas, "Txt_LockerAccLbl", "", (0.5, 1.0), (0.5, 1.0), (-64, -214), (120, 16), (0.48, 0.98, 0.68, 1.0), 10, unreal.TextJustify.LEFT, z_order=5),
        _add_text(wt, canvas, "Txt_LockerAccVal", "", (0.5, 1.0), (0.5, 1.0), (48, -214), (112, 16), (1.0, 0.88, 0.36, 1.0), 10, unreal.TextJustify.RIGHT, z_order=5),
        _add_bar(wt, canvas, "Bar_LockerAcc", (0.5, 1.0), (0.5, 1.0), (-10, -198), (228, 13), 0.0, (0.22, 0.94, 0.56, 0.0), z_order=3),
        _add_img(wt, canvas, "Img_LockerAccSeg", (0.5, 1.0), (0.5, 1.0), (-10, -198), (228, 13), "/Game/Textures/T_UI_BarSegmented", (1.0, 1.0, 1.0, 0.0), z_order=4),

        _add_text(wt, canvas, "Txt_LockerAmmoLbl", "", (0.5, 1.0), (0.5, 1.0), (204, -214), (120, 16), (1.0, 0.86, 0.36, 1.0), 10, unreal.TextJustify.LEFT, z_order=5),
        _add_text(wt, canvas, "Txt_LockerAmmoVal", "", (0.5, 1.0), (0.5, 1.0), (316, -214), (112, 16), (0.96, 0.96, 1.0, 1.0), 10, unreal.TextJustify.RIGHT, z_order=5),
        _add_bar(wt, canvas, "Bar_LockerAmmo", (0.5, 1.0), (0.5, 1.0), (258, -198), (228, 13), 0.0, (0.98, 0.78, 0.22, 0.0), z_order=3),
        _add_img(wt, canvas, "Img_LockerAmmoSeg", (0.5, 1.0), (0.5, 1.0), (258, -198), (228, 13), "/Game/Textures/T_UI_BarSegmented", (1.0, 1.0, 1.0, 0.0), z_order=4),

        # Comparador Visual de Ranuras [1] vs [2] (muestra claramente cual conservas y cual reemplazas!)
        _add_border(wt, canvas, "LockerSlot1Pill", (0.5, 1.0), (0.5, 1.0), (-10, -158), (232, 30), (0.06, 0.09, 0.14, 0.0), z_order=3),
        _add_text(wt, canvas, "Txt_LockerSlot1Cmp", "", (0.5, 1.0), (0.5, 1.0), (-10, -162), (222, 22), (0.82, 0.88, 0.95, 1.0), 10, unreal.TextJustify.CENTER, z_order=5),
        _add_border(wt, canvas, "LockerSlot2Pill", (0.5, 1.0), (0.5, 1.0), (258, -158), (232, 30), (0.38, 0.24, 0.05, 0.0), z_order=3),
        _add_text(wt, canvas, "Txt_LockerSlot2Cmp", "", (0.5, 1.0), (0.5, 1.0), (258, -162), (222, 22), (1.0, 0.90, 0.42, 1.0), 10, unreal.TextJustify.CENTER, z_order=5),

        # Compatibilidad legacy oculta
        _add_text(wt, canvas, "Txt_LockerStats", "", (0.5, 1.0), (0.5, 1.0), (124, -158), (10, 10), (0, 0, 0, 0), 8, unreal.TextJustify.LEFT, z_order=1),
        _add_text(wt, canvas, "Txt_LockerReplaceInfo", "", (0.5, 1.0), (0.5, 1.0), (124, -158), (10, 10), (0, 0, 0, 0), 8, unreal.TextJustify.LEFT, z_order=1),

        # Barra segmentada de tiempo + Franja de acciones inferior
        _add_bar(wt, canvas, "Bar_LockerTimer", (0.5, 1.0), (0.5, 1.0), (0, -134), (776, 10), 0.0, (0.95, 0.75, 0.18, 0.0), z_order=3),
        _add_img(wt, canvas, "Img_LockerTimerSeg", (0.5, 1.0), (0.5, 1.0), (0, -134), (776, 10), "/Game/Textures/T_UI_BarSegmented", (1.0, 1.0, 1.0, 0.0), z_order=4),
        _add_border(wt, canvas, "LockerActionPillBg", (0.5, 1.0), (0.5, 1.0), (0, -96), (776, 28), (0.06, 0.24, 0.14, 0.0), z_order=3),
        _add_text(wt, canvas, "Txt_LockerActions", "", (0.5, 1.0), (0.5, 1.0), (0, -99), (760, 22), (0.45, 1.0, 0.65, 1.0), 12, unreal.TextJustify.CENTER, z_order=5),
    ]
    for _lw in locker_widgets:
        _lw.set_visibility(unreal.SlateVisibility.COLLAPSED)

    # Inferior derecha: 2 ranuras con tarjetas biseladas HD y mini-iconos PNG
    _add_border(wt, canvas, "Slot1Card", (1.0, 1.0), (1.0, 1.0), (-298, -16), (268, 86), (0.85, 0.92, 1.0, 0.90), "/Game/Textures/T_UI_WeaponSlotCard")
    _add_img(wt, canvas, "Img_Slot1Weapon", (1.0, 1.0), (1.0, 1.0), (-446, -42), (108, 54), "/Game/Textures/T_Weapon_Knife", (1.0, 1.0, 1.0, 0.95))
    _add_text(wt, canvas, "Txt_Slot1State", "[1] CUCHILLO", (1.0, 1.0), (1.0, 1.0), (-308, -68), (140, 24), (0.95, 0.95, 1.0, 1.0), 11, unreal.TextJustify.RIGHT)
    _add_text(wt, canvas, "Txt_Slot1Ammo", "MELEE", (1.0, 1.0), (1.0, 1.0), (-308, -28), (140, 22), (0.72, 0.82, 0.90, 1.0), 11, unreal.TextJustify.RIGHT)

    _add_border(wt, canvas, "Slot2Card", (1.0, 1.0), (1.0, 1.0), (-18, -16), (268, 86), (0.85, 1.0, 0.92, 0.96), "/Game/Textures/T_UI_WeaponSlotCard")
    _add_img(wt, canvas, "Img_Slot2Weapon", (1.0, 1.0), (1.0, 1.0), (-166, -42), (108, 54), "/Game/Textures/T_Weapon_SmallPistol", (1.0, 1.0, 1.0, 0.95))
    _add_text(wt, canvas, "Txt_WeaponEquipped", "[2] PISTOLA", (1.0, 1.0), (1.0, 1.0), (-28, -68), (140, 24), (1.0, 0.90, 0.35, 1.0), 11, unreal.TextJustify.RIGHT)
    _add_text(wt, canvas, "Txt_AmmoCounter", "12 / 60", (1.0, 1.0), (1.0, 1.0), (-28, -28), (140, 22), (0.95, 0.95, 1.0, 1.0), 12, unreal.TextJustify.RIGHT)

    _add_text(wt, canvas, "Txt_SlotsHint", "[RMB] Apuntar  |  [1]/[2] Arma  |  [R] Recargar  |  [F] Inspeccionar  |  [Shift] Correr  |  [E] Interactuar  |  [P] Pausa", (0.0, 1.0), (0.0, 1.0), (20, -16), (820, 22), (0.72, 0.78, 0.85, 0.84), 10)

    _compile_save(wbp)
    zlog_fn("[v3 UI] WBP_HUD compilado y guardado.")


# =============================================================================
def _add_clean_horror_button(wt, canvas, btn_name, lbl_name, label_str, anc, align, pos, size,
                             accent_rgba=(0.86, 0.16, 0.14, 1.0), is_primary=False, font_size=16, z_order=5):
    """Boton AAA minimalista oscuro (estilo Resident Evil / CoD Zombies): mate ahumado, barra lateral fina, cero cajas neon."""
    btn = unreal.new_object(unreal.Button, wt, btn_name)
    sfx_click = eal.load_asset("/Game/Audio/SFX_UI_Click")

    if is_primary:
        c_norm = (0.14, 0.04, 0.045, 0.88)
        c_hov  = (0.58, 0.10, 0.10,  0.96)
        c_prs  = (0.36, 0.06, 0.06,  1.00)
    else:
        c_norm = (0.045, 0.052, 0.066, 0.84)
        c_hov  = (0.15,  0.17,  0.21,  0.96)
        c_prs  = (0.08,  0.09,  0.12,  1.00)

    style = btn.get_editor_property("widget_style")
    style.set_editor_property("normal", _make_brush(None, c_norm, size[0], size[1]))
    style.set_editor_property("hovered", _make_brush(None, c_hov, size[0], size[1]))
    style.set_editor_property("pressed", _make_brush(None, c_prs, size[0], size[1]))
    style.set_editor_property("normal_foreground", _sc(0.94, 0.95, 0.97, 1.0))
    style.set_editor_property("hovered_foreground", _sc(1.0, 1.0, 1.0, 1.0))
    style.set_editor_property("pressed_foreground", _sc(0.82, 0.84, 0.88, 1.0))
    if sfx_click:
        try:
            ss = unreal.SlateSound()
            ss.set_editor_property("resource_object", sfx_click)
            style.set_editor_property("pressed_slate_sound", ss)
        except Exception:
            pass
    btn.set_editor_property("widget_style", style)
    btn.set_background_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    try:
        btn.set_editor_property("is_focusable", False)
        btn.set_editor_property("click_method", unreal.ButtonClickMethod.MOUSE_DOWN)
        btn.set_editor_property("touch_method", unreal.ButtonTouchMethod.DOWN)
    except Exception:
        pass
    _slot(canvas, btn, anc, align, pos, size, z_order=z_order)

    # Barra fina de acento a la izquierda del boton
    ax = pos[0] - (size[0] * align[0])
    ay = pos[1] - (size[1] * align[1])
    _add_border(wt, canvas, f"{btn_name}_Accent", anc, (0.0, 0.0), (ax, ay), (4, size[1]), accent_rgba, z_order=z_order + 1)

    tb = unreal.new_object(unreal.TextBlock, wt, lbl_name)
    tb.set_text(unreal.Text(label_str))
    tb.set_color_and_opacity(_sc(0.95, 0.96, 0.98, 1.0))
    tb.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    try:
        tb.set_editor_property("justification", unreal.TextJustify.CENTER)
        font = tb.get_editor_property("font")
        font.set_editor_property("size", font_size)
        tb.set_editor_property("font", font)
    except Exception:
        pass
    btn.add_child(tb)
    return btn, tb


def _add_keycap_pill(wt, canvas, prefix, key_str, desc_str, anc, align, pos, key_w=48, desc_w=82, accent=(0.45, 0.48, 0.54, 0.85), z_order=4):
    """Tecla tactica sobria monocromatica (carbon oscuro + borde metalico fino, sin colores neon chillones)."""
    px, py = pos
    _add_border(wt, canvas, f"{prefix}_KeyGlow", anc, align, (px, py), (key_w + 2, 24), (accent[0], accent[1], accent[2], 0.55), z_order=z_order)
    _add_border(wt, canvas, f"{prefix}_KeyBg", anc, align, (px + 1, py + 1), (key_w, 22), (0.04, 0.045, 0.055, 0.95), z_order=z_order + 1)
    _add_text(wt, canvas, f"{prefix}_KeyTxt", key_str, anc, align, (px + 1, py + 3), (key_w, 18), (0.94, 0.95, 0.97, 1.0), 9, unreal.TextJustify.CENTER, z_order=z_order + 2)
    if desc_str:
        _add_text(wt, canvas, f"{prefix}_Desc", desc_str, anc, align, (px + key_w + 8, py + 4), (desc_w, 18), (0.72, 0.76, 0.82, 0.92), 9, unreal.TextJustify.LEFT, z_order=z_order + 2)


# =============================================================================
# 2. WBP_MainMenu (Estilo AAA Survival Horror Limpio + Jefe Final OMEGA-09 en vivo)
# =============================================================================
def build_v3_main_menu(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    wbp, wt, canvas = _prepare_clean_wbp("WBP_MainMenu")

    # Viñeta sutil: deja el 68% derecho completamente limpio mostrando al Jefe Final en vivo!
    _add_img(wt, canvas, "Img_MenuBg", (0, 0), (0, 0), (0, 0), (100, 100), "/Game/Textures/T_UI_MenuVignette", (1.0, 1.0, 1.0, 0.86), full=True, z_order=0)

    # Columna izquierda ahumada minimalista (sin caja arcade ni bordes amarillos chillones)
    _add_border(wt, canvas, "MenuLeftPanel", (0.0, 0.0, 0.0, 1.0), (0.0, 0.0), (0, 0), (450, 0), (0.018, 0.020, 0.026, 0.78), z_order=1)
    _add_border(wt, canvas, "MenuRightHairline", (0.0, 0.0, 0.0, 1.0), (0.0, 0.0), (450, 0), (1, 0), (0.82, 0.16, 0.14, 0.45), z_order=2)

    # Titulo cinematografico ZOMPICK
    _add_text(wt, canvas, "Txt_TitleGlow", "ZOMPICK", (0.0, 0.5), (0.0, 0.5), (46, -242), (360, 66), (0.72, 0.10, 0.10, 0.85), 52, z_order=2)
    _add_text(wt, canvas, "Txt_Title", "ZOMPICK", (0.0, 0.5), (0.0, 0.5), (43, -245), (360, 66), (0.96, 0.96, 0.97, 1.0), 52, z_order=3)
    _add_border(wt, canvas, "MenuAccentLine", (0.0, 0.5), (0.0, 0.5), (44, -198), (120, 3), (0.86, 0.16, 0.14, 0.96), z_order=3)
    _add_text(wt, canvas, "Txt_Subtitle", "PROTOCOLO OMEGA-09  |  SURVIVAL HORROR", (0.0, 0.5), (0.0, 0.5), (44, -176), (360, 22), (0.78, 0.80, 0.84, 0.92), 10, z_order=3)
    _add_text(wt, canvas, "Txt_MissionTag", "5 SECTORES  ·  30 ARMAS  ·  JEFE FINAL", (0.0, 0.5), (0.0, 0.5), (44, -152), (360, 20), (0.58, 0.62, 0.68, 0.88), 9, z_order=3)

    # Botones limpios AAA (sin iconos rotos ni cajas neon!)
    _add_clean_horror_button(
        wt, canvas, "Btn_Play", "Lbl_Play", "INICIAR MISION",
        (0.0, 0.5), (0.0, 0.5), (44, -76), (356, 58),
        accent_rgba=(0.90, 0.18, 0.16, 1.0), is_primary=True, font_size=18, z_order=5
    )
    _add_clean_horror_button(
        wt, canvas, "Btn_Settings", "Lbl_Settings", "AJUSTES DE COMBATE",
        (0.0, 0.5), (0.0, 0.5), (44, -4), (356, 50),
        accent_rgba=(0.56, 0.62, 0.70, 0.90), is_primary=False, font_size=14, z_order=5
    )
    _add_clean_horror_button(
        wt, canvas, "Btn_Quit", "Lbl_Quit", "SALIR DEL JUEGO",
        (0.0, 0.5), (0.0, 0.5), (44, 60), (356, 48),
        accent_rgba=(0.62, 0.22, 0.22, 0.90), is_primary=False, font_size=14, z_order=5
    )

    # Separador sobrio + Briefing breve
    _add_border(wt, canvas, "BriefDivider", (0.0, 0.5), (0.0, 0.5), (44, 114), (356, 1), (0.42, 0.46, 0.52, 0.45), z_order=2)
    _add_text(wt, canvas, "Txt_BriefTitle", "OBJETIVO DE LA MISION", (0.0, 0.5), (0.0, 0.5), (44, 132), (356, 20), (0.90, 0.28, 0.24, 0.96), 10, z_order=2)
    _add_text(wt, canvas, "Txt_BriefMission",
              "Elimina la horda para liberar la Llave Dorada de cada sector.\n"
              "Caja de Armas (500 pts)  |  Maquina de Mejora (3000 pts).",
              (0.0, 0.5), (0.0, 0.5), (44, 166), (356, 40), (0.76, 0.80, 0.85, 0.90), 9, z_order=2)

    # Controles limpios en teclas monocromaticas sobrias
    _add_text(wt, canvas, "Txt_ControlsTitle", "CONTROLES", (0.0, 0.5), (0.0, 0.5), (44, 212), (200, 18), (0.58, 0.62, 0.68, 0.90), 9, z_order=3)
    _add_keycap_pill(wt, canvas, "MK_WASD",  "WASD",  "Mover",     (0.0, 0.5), (0.0, 0.5), (44,  238), 46, 62, z_order=4)
    _add_keycap_pill(wt, canvas, "MK_SHIFT", "SHIFT", "Correr",    (0.0, 0.5), (0.0, 0.5), (164, 238), 48, 62, z_order=4)
    _add_keycap_pill(wt, canvas, "MK_E",     "E",     "Usar",      (0.0, 0.5), (0.0, 0.5), (288, 238), 28, 66, z_order=4)
    _add_keycap_pill(wt, canvas, "MK_R",     "R",     "Recargar",  (0.0, 0.5), (0.0, 0.5), (44,  270), 28, 80, z_order=4)
    _add_keycap_pill(wt, canvas, "MK_12",    "1 / 2", "Armas",     (0.0, 0.5), (0.0, 0.5), (164, 270), 46, 64, z_order=4)
    _add_keycap_pill(wt, canvas, "MK_P",     "P",     "Pausa",     (0.0, 0.5), (0.0, 0.5), (288, 270), 28, 66, z_order=4)

    _add_text(wt, canvas, "Txt_MenuFooter", "UNREAL ENGINE 5.7  //  ZOMPICK", (0.0, 0.5), (0.0, 0.5), (44, 314), (356, 18), (0.45, 0.48, 0.54, 0.78), 8, unreal.TextJustify.LEFT, z_order=2)

    # Indicador discreto y elegante arriba a la derecha de la camara en vivo del Jefe Final
    _add_border(wt, canvas, "DioramaLiveBadge", (0.97, 0.04), (1.0, 0.0), (0, 0), (310, 34), (0.02, 0.024, 0.032, 0.72), z_order=2)
    _add_border(wt, canvas, "DioramaRecDot", (0.97, 0.04), (1.0, 0.0), (-290, 12), (10, 10), (0.94, 0.16, 0.14, 1.0), z_order=3)
    _add_text(wt, canvas, "Txt_DioramaTag", "CAM-05  |  ROTONDA OMEGA-09", (0.97, 0.04), (1.0, 0.0), (-14, 8), (264, 20), (0.86, 0.88, 0.92, 0.94), 10, unreal.TextJustify.RIGHT, z_order=3)

    _compile_save(wbp)
    zlog_fn("[v3 UI] WBP_MainMenu (Estilo AAA Survival Horror Limpio + Jefe Final en vivo) compilado y guardado.")


# =============================================================================
# 3. WBP_PauseMenu (Estilo AAA Oscuro Sobrio [P] — Sin cajas neon ni simbolos rotos)
# =============================================================================
def build_v3_pause_menu(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    wbp, wt, canvas = _prepare_clean_wbp("WBP_PauseMenu")

    dim = unreal.new_object(unreal.Border, wt, "PauseDimBgFull")
    dim.set_brush_color(unreal.LinearColor(0.01, 0.012, 0.018, 0.72))
    dim.set_visibility(unreal.SlateVisibility.VISIBLE)
    _full_slot(canvas, dim, z_order=0)

    # Panel central oscuro mate sobrio con borde fino y acento carmesi arriba
    _add_border(wt, canvas, "PausePanelBg", (0.5, 0.5), (0.5, 0.5), (0, 0), (1020, 560), (0.025, 0.028, 0.036, 0.94), z_order=1)
    _add_border(wt, canvas, "PauseTopNeonBar", (0.5, 0.5), (0.5, 0.5), (0, -279), (1020, 3), (0.86, 0.16, 0.14, 0.96), z_order=2)
    _add_border(wt, canvas, "PauseBotNeonBar", (0.5, 0.5), (0.5, 0.5), (0, 279), (1020, 1), (0.38, 0.42, 0.48, 0.45), z_order=2)

    # Cabecera limpia
    _add_text(wt, canvas, "Txt_PauseTitle", "PAUSA", (0.5, 0.5), (0.5, 0.5), (-320, -238), (320, 36), (0.96, 0.97, 0.98, 1.0), 26, unreal.TextJustify.LEFT, z_order=2)
    _add_text(wt, canvas, "Txt_PauseSubTag", "SECTOR 1: CASA ABANDONADA", (0.5, 0.5), (0.5, 0.5), (-320, -206), (480, 20), (0.70, 0.74, 0.80, 0.92), 10, unreal.TextJustify.LEFT, z_order=2)
    _add_border(wt, canvas, "PauseStateBadge", (0.5, 0.5), (0.5, 0.5), (412, -232), (132, 28), (0.76, 0.14, 0.14, 0.92), z_order=2)
    _add_text(wt, canvas, "Txt_PauseBadgeLbl", "EN PAUSA", (0.5, 0.5), (0.5, 0.5), (412, -232), (124, 20), (1.0, 0.97, 0.97, 1.0), 10, unreal.TextJustify.CENTER, z_order=3)

    # COLUMNA 1 (Izquierda): Estado del Operador
    _add_border(wt, canvas, "PauseTelemetryCard", (0.5, 0.5), (0.5, 0.5), (-326, -12), (308, 344), (0.016, 0.020, 0.028, 0.86), z_order=2)
    _add_text(wt, canvas, "Txt_PauseTeleHdr", "ESTADO DEL OPERADOR", (0.5, 0.5), (0.5, 0.5), (-326, -162), (278, 18), (0.62, 0.68, 0.74, 0.95), 9, unreal.TextJustify.LEFT, z_order=3)
    _add_text(wt, canvas, "Txt_PauseSectorName", "SECTOR 1: CASA ABANDONADA", (0.5, 0.5), (0.5, 0.5), (-326, -134), (278, 24), (0.96, 0.96, 0.98, 1.0), 12, unreal.TextJustify.LEFT, z_order=3)
    _add_text(wt, canvas, "Txt_PauseStatus", "Sector 1 / 5  |  Puntos: 50 pts  |  Enemigos: 12", (0.5, 0.5), (0.5, 0.5), (-326, -92), (278, 42), (0.82, 0.86, 0.90, 0.95), 10, unreal.TextJustify.LEFT, z_order=3)

    _add_text(wt, canvas, "Txt_PauseVitals", "Salud: 100/100 HP  |  Escudo: INACTIVO", (0.5, 0.5), (0.5, 0.5), (-326, -46), (278, 20), (0.45, 0.92, 0.58, 1.0), 10, unreal.TextJustify.LEFT, z_order=3)
    _add_bar(wt, canvas, "Bar_PauseHP", (0.5, 0.5), (0.5, 0.5), (-326, -20), (278, 14), 1.0, (0.18, 0.86, 0.44, 1.0), z_order=3)

    _add_text(wt, canvas, "Txt_PauseShieldLbl", "ESCUDO", (0.5, 0.5), (0.5, 0.5), (-326, 8), (278, 18), (0.46, 0.82, 0.98, 0.95), 9, unreal.TextJustify.LEFT, z_order=3)
    _add_bar(wt, canvas, "Bar_PauseShield", (0.5, 0.5), (0.5, 0.5), (-326, 30), (278, 12), 0.0, (0.18, 0.72, 0.96, 1.0), z_order=3)

    _add_border(wt, canvas, "PauseKeyDivider", (0.5, 0.5), (0.5, 0.5), (-326, 56), (278, 1), (0.36, 0.40, 0.46, 0.50), z_order=3)
    _add_text(wt, canvas, "Txt_PauseKeyInfo", "OBJETIVO:\nElimina a todos los infectados para liberar la Llave Dorada y abrir la compuerta [E].", (0.5, 0.5), (0.5, 0.5), (-326, 110), (278, 86), (0.76, 0.80, 0.86, 0.92), 10, unreal.TextJustify.LEFT, z_order=3)

    # COLUMNA 2 (Centro): Arsenal Equipado [1]/[2]
    _add_text(wt, canvas, "Txt_PauseLoadout", "ARSENAL EQUIPADO", (0.5, 0.5), (0.5, 0.5), (0, -162), (308, 20), (0.62, 0.68, 0.74, 0.95), 9, unreal.TextJustify.CENTER, z_order=3)

    _add_border(wt, canvas, "PauseSlot1Bg", (0.5, 0.5), (0.5, 0.5), (0, -96), (308, 106), (0.016, 0.020, 0.028, 0.88), z_order=2)
    _add_img(wt, canvas, "Img_PauseWeapon1", (0.5, 0.5), (0.5, 0.5), (-76, -98), (124, 62), "/Game/Textures/T_Weapon_Knife", (1, 1, 1, 0.96), z_order=3)
    _add_text(wt, canvas, "Txt_PauseSlot1Lbl", "[1] CUCHILLO TACTICO\nCUERPO A CUERPO", (0.5, 0.5), (0.5, 0.5), (66, -96), (156, 70), (0.88, 0.92, 0.96, 0.96), 10, unreal.TextJustify.LEFT, z_order=3)

    _add_border(wt, canvas, "PauseSlot2Bg", (0.5, 0.5), (0.5, 0.5), (0, 22), (308, 106), (0.016, 0.020, 0.028, 0.88), z_order=2)
    _add_img(wt, canvas, "Img_PauseWeapon2", (0.5, 0.5), (0.5, 0.5), (-76, 20), (124, 62), "/Game/Textures/T_Weapon_SmallPistol", (1, 1, 1, 0.96), z_order=3)
    _add_text(wt, canvas, "Txt_PauseSlot2Lbl", "[2] PISTOLA 9MM\n12 / 72", (0.5, 0.5), (0.5, 0.5), (66, 22), (156, 70), (0.96, 0.88, 0.48, 0.98), 10, unreal.TextJustify.LEFT, z_order=3)

    _add_border(wt, canvas, "PauseCtrlCard", (0.5, 0.5), (0.5, 0.5), (0, 122), (308, 72), (0.016, 0.020, 0.028, 0.86), z_order=2)
    _add_text(wt, canvas, "Txt_PauseControls", "WASD Mover  |  SHIFT Correr  |  R Recargar\n1 / 2 Arma  |  E Usar  |  F Inspeccionar", (0.5, 0.5), (0.5, 0.5), (0, 122), (290, 48), (0.72, 0.76, 0.82, 0.92), 9, unreal.TextJustify.CENTER, z_order=3)

    # COLUMNA 3 (Derecha): Botones Limpios AAA
    _add_text(wt, canvas, "Txt_PauseActionsHdr", "ACCIONES", (0.5, 0.5), (0.5, 0.5), (326, -162), (308, 18), (0.62, 0.68, 0.74, 0.95), 9, unreal.TextJustify.CENTER, z_order=3)
    _add_clean_horror_button(wt, canvas, "Btn_Resume", "Lbl_Resume", "REANUDAR COMBATE",
                             (0.5, 0.5), (0.5, 0.5), (326, -104), (308, 58),
                             accent_rgba=(0.90, 0.18, 0.16, 1.0), is_primary=True, font_size=15, z_order=5)
    _add_clean_horror_button(wt, canvas, "Btn_PauseSettings", "Lbl_PauseSettings", "AJUSTES DE COMBATE",
                             (0.5, 0.5), (0.5, 0.5), (326, -32), (308, 52),
                             accent_rgba=(0.56, 0.62, 0.70, 0.90), is_primary=False, font_size=13, z_order=5)
    _add_clean_horror_button(wt, canvas, "Btn_Restart", "Lbl_Restart", "REINICIAR DESDE SALA 1",
                             (0.5, 0.5), (0.5, 0.5), (326, 36), (308, 52),
                             accent_rgba=(0.82, 0.62, 0.24, 0.90), is_primary=False, font_size=13, z_order=5)
    _add_clean_horror_button(wt, canvas, "Btn_PauseMainMenu", "Lbl_PauseMainMenu", "MENU PRINCIPAL",
                             (0.5, 0.5), (0.5, 0.5), (326, 104), (308, 52),
                             accent_rgba=(0.68, 0.22, 0.22, 0.90), is_primary=False, font_size=13, z_order=5)

    # Atajos sobrios abajo
    _add_border(wt, canvas, "PauseBottomBarBg", (0.5, 0.5), (0.5, 0.5), (0, 224), (960, 42), (0.016, 0.020, 0.028, 0.88), z_order=2)
    _add_text(wt, canvas, "Txt_PauseHint", "", (0.5, 0.5), (0.5, 0.5), (0, 224), (10, 10), (0, 0, 0, 0), 8, unreal.TextJustify.CENTER, z_order=2)
    _add_keycap_pill(wt, canvas, "PB_P", "P / TAB", "Reanudar",       (0.5, 0.5), (0.0, 0.5), (-444, 224), 56, 110, z_order=4)
    _add_keycap_pill(wt, canvas, "PB_C", "C",       "Ajustes",        (0.5, 0.5), (0.0, 0.5), (-206, 224), 28, 110, z_order=4)
    _add_keycap_pill(wt, canvas, "PB_K", "K",       "Reiniciar",      (0.5, 0.5), (0.0, 0.5), (  14, 224), 28, 110, z_order=4)
    _add_keycap_pill(wt, canvas, "PB_M", "M",       "Menu Principal", (0.5, 0.5), (0.0, 0.5), ( 234, 224), 28, 140, z_order=4)

    _compile_save(wbp)
    zlog_fn("[v3 UI] WBP_PauseMenu (Estilo AAA Oscuro Sobrio) compilado y guardado.")


# =============================================================================
# 4. WBP_SettingsMenu, WBP_GameOver, WBP_Victory (Cohesivos con Botones Biselados)
# =============================================================================
def build_v3_settings_menu(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    wbp, wt, canvas = _prepare_clean_wbp("WBP_SettingsMenu")

    _add_img(wt, canvas, "Img_SetBg", (0, 0), (0, 0), (0, 0), (100, 100), "/Game/Textures/T_UI_MenuVignette", (1, 1, 1, 0.95), full=True, z_order=0)
    _add_border(wt, canvas, "SettingsPanel", (0.5, 0.5), (0.5, 0.5), (0, 0), (780, 500), (1.0, 1.0, 1.0, 0.98), "/Game/Textures/T_UI_PauseCommand", z_order=1)
    _add_text(wt, canvas, "Txt_SetTitle", "AJUSTES DEL SISTEMA", (0.5, 0.5), (0.5, 0.5), (0, -198), (680, 38), (0.38, 0.88, 1.0, 1.0), 23, unreal.TextJustify.CENTER, z_order=2)

    rows = [
        ("Txt_QualityVal", "CALIDAD GRAFICA: ALTA", "Btn_QualityCycle", "Lbl_QualityCycle", "CAMBIAR CALIDAD", -104),
        ("Txt_VolumeVal",  "VOLUMEN MAESTRO: 100%", "Btn_VolumeCycle",  "Lbl_VolumeCycle",  "AJUSTAR VOLUMEN", -22),
        ("Txt_SensVal",    "SENSIBILIDAD DEL RATON: 1.00x", "Btn_SensCycle", "Lbl_SensCycle", "AJUSTAR RATON", 60),
    ]
    for tname, tstr, bname, lname, bstr, ry in rows:
        _add_border(wt, canvas, f"Row_{bname}", (0.5, 0.5), (0.5, 0.5), (0, ry), (676, 66), (0.04, 0.07, 0.11, 0.84), z_order=2)
        _add_text(wt, canvas, tname, tstr, (0.5, 0.5), (0.5, 0.5), (-142, ry), (366, 28), (0.94, 0.96, 1.0, 1.0), 15, unreal.TextJustify.LEFT, z_order=3)
        _add_tactical_button(wt, canvas, bname, lname, bstr, (0.5, 0.5), (0.5, 0.5), (190, ry), (242, 48),
                             font_size=13, z_order=5, btn_tex_path="/Game/Textures/T_UI_BtnTactical_Steel")

    _add_tactical_button(wt, canvas, "Btn_BackSettings", "Lbl_BackSettings", "✔  GUARDAR Y VOLVER",
                         (0.5, 0.5), (0.5, 0.5), (0, 170), (430, 60),
                         font_size=16, z_order=5, btn_tex_path="/Game/Textures/T_UI_BtnTactical_Hero")

    _compile_save(wbp)
    zlog_fn("[v3 UI] WBP_SettingsMenu compilado y guardado.")


def build_v3_end_screens(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log

    # Game Over (Chasis de Terror Bio-Monitor Flatline sin lineas verticales + Calavera + Musica de Derrota)
    wbp_go, wt, canvas = _prepare_clean_wbp("WBP_GameOver")
    _add_img(wt, canvas, "Img_GOBg", (0, 0), (0, 0), (0, 0), (100, 100), "/Game/Textures/T_UI_GameOverVignette", (1.0, 1.0, 1.0, 0.96), full=True, z_order=0)
    _add_border(wt, canvas, "GOPanel", (0.5, 0.5), (0.5, 0.5), (0, 0), (760, 560), (1.0, 1.0, 1.0, 0.98), "/Game/Textures/T_UI_GameOverCard", z_order=1)
    _add_img(wt, canvas, "Img_GOSkull", (0.5, 0.5), (0.5, 0.5), (0, -214), (76, 76), "/Game/Textures/T_UI_DeathSkullIcon", (1.0, 1.0, 1.0, 0.98), z_order=2)
    _add_text(wt, canvas, "Txt_GOTitle", "HAS CAIDO EN COMBATE", (0.5, 0.5), (0.5, 0.5), (0, -148), (680, 44), (1.0, 0.18, 0.18, 1.0), 30, unreal.TextJustify.CENTER, z_order=2)
    _add_text(wt, canvas, "Txt_GOSubtitle", "SEÑAL VITAL PERDIDA  //  LA INFECCION HA PREVALECIDO", (0.5, 0.5), (0.5, 0.5), (0, -116), (680, 22), (0.90, 0.56, 0.54, 0.94), 10, unreal.TextJustify.CENTER, z_order=2)
    _add_border(wt, canvas, "GOStatsCard", (0.5, 0.5), (0.5, 0.5), (0, -42), (660, 44), (0.06, 0.015, 0.02, 0.82), z_order=2)
    _add_text(wt, canvas, "Txt_GOStats", "SECTOR: 1 / 5   ·   PUNTOS: 0 PTS   ·   BAJAS: 0 / 12", (0.5, 0.5), (0.5, 0.5), (0, -42), (640, 24), (0.96, 0.88, 0.82, 1.0), 13, unreal.TextJustify.CENTER, z_order=3)
    _add_tactical_button(wt, canvas, "Btn_GORetry", "Lbl_GORetry", "↺  REINTENTAR MISION",
                         (0.5, 0.5), (0.5, 0.5), (0, 34), (448, 62),
                         font_size=17, z_order=5, btn_tex_path="/Game/Textures/T_UI_BtnTactical_Hero")
    _add_tactical_button(wt, canvas, "Btn_GOMainMenu", "Lbl_GOMainMenu", "MENU PRINCIPAL",
                         (0.5, 0.5), (0.5, 0.5), (0, 110), (448, 56),
                         font_size=15, z_order=5, btn_tex_path="/Game/Textures/T_UI_BtnTactical_Amber")
    _add_tactical_button(wt, canvas, "Btn_GOQuit", "Lbl_GOQuit", "✖  SALIR DEL JUEGO",
                         (0.5, 0.5), (0.5, 0.5), (0, 182), (448, 52),
                         font_size=14, z_order=5, btn_tex_path="/Game/Textures/T_UI_BtnTactical_Crimson")
    _add_text(wt, canvas, "Txt_GOHint", "[R] Reintentar al instante   ·   [M] Menu Principal   ·   [Q] Salir", (0.5, 0.5), (0.5, 0.5), (0, 238), (640, 20), (0.72, 0.54, 0.54, 0.85), 10, unreal.TextJustify.CENTER, z_order=2)
    _compile_save(wbp_go)

    # Victory
    wbp_vic, wt, canvas = _prepare_clean_wbp("WBP_Victory")
    _add_img(wt, canvas, "Img_VicBg", (0, 0), (0, 0), (0, 0), (100, 100), "/Game/Textures/T_UI_MenuBg", (0.52, 1.0, 0.72, 0.94), full=True, z_order=0)
    _add_border(wt, canvas, "VicPanel", (0.5, 0.5), (0.5, 0.5), (0, 0), (700, 456), (0.94, 1.0, 0.96, 0.98), "/Game/Textures/T_UI_PauseCommand", z_order=1)
    _add_text(wt, canvas, "Txt_VicTitle", "¡HAS ERRADICADO LA INFECCION!", (0.5, 0.5), (0.5, 0.5), (0, -158), (640, 48), (0.30, 1.0, 0.48, 1.0), 27, unreal.TextJustify.CENTER, z_order=2)
    _add_text(wt, canvas, "Txt_VicScore", "PUNTUACION FINAL: 0 PTS", (0.5, 0.5), (0.5, 0.5), (0, -98), (640, 36), (1.0, 0.88, 0.25, 1.0), 20, unreal.TextJustify.CENTER, z_order=2)
    _add_text(wt, canvas, "Txt_VicSub", "Amenaza neutralizada en los 5 sectores · Volviendo al Menu Principal...", (0.5, 0.5), (0.5, 0.5), (0, -54), (640, 28), (0.84, 0.94, 0.98, 1.0), 13, unreal.TextJustify.CENTER, z_order=2)
    _add_tactical_button(wt, canvas, "Btn_VicReplay", "Lbl_VicReplay", "▶  JUGAR NUEVA PARTIDA",
                         (0.5, 0.5), (0.5, 0.5), (0, 22), (446, 64),
                         font_size=17, z_order=5, btn_tex_path="/Game/Textures/T_UI_BtnTactical_Hero")
    _add_tactical_button(wt, canvas, "Btn_VicMainMenu", "Lbl_VicMainMenu", "MENU PRINCIPAL",
                         (0.5, 0.5), (0.5, 0.5), (0, 106), (446, 58),
                         font_size=15, z_order=5, btn_tex_path="/Game/Textures/T_UI_BtnTactical_Steel")
    _compile_save(wbp_vic)
    zlog_fn("[v3 UI] WBP_GameOver y WBP_Victory compilados y guardados.")


def rebuild_all_v3_ui(zlog_fn=None):
    build_v3_hud(zlog_fn)
    build_v3_main_menu(zlog_fn)
    build_v3_pause_menu(zlog_fn)
    build_v3_settings_menu(zlog_fn)
    build_v3_end_screens(zlog_fn)


if __name__ == "__main__":
    rebuild_all_v3_ui(globals().get("zlog", unreal.log))
