# -*- coding: utf-8 -*-
"""
34_apply_menus_weapons_audio_bgm_and_room5.py
1. Recompila WBP_MainMenu y WBP_PauseMenu con teclas neon, letreros llamativos y Jefe Final de fondo.
2. Importa las 4 nuevas texturas PBR 2K descargadas de AmbientCG (Metal053C, Metal034, Wood062, Fabric051)
   y actualiza todos los materiales de las 30 armas para un acabado metalico/nogal/polimero AAA.
3. Importa los 7 nuevos audios AAA de armas laser/energia + BGM_Zompick_Ambient (con looping=True).
4. Agranda la Sala 5 del Jefe Final otro +35% en X/Y (ahora ~2x el radio original / ~4x el area!).
"""
import os
import sys
import glob
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
PBR_DIR = os.path.join(PROJECT_DIR, "Scripts", "Blender_Builder", "pbr_library")
AUDIO_DIR = os.path.join(BUILDER_DIR, "GeneratedAudio")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import v3_ui_menus
importlib.reload(v3_ui_menus)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

OUT = []
def log(msg):
    s = f"[STEP34] {msg}"
    OUT.append(s)
    unreal.log(s)

# =====================================================================
# 1. RECOMPILAR MENU PRINCIPAL Y MENU DE PAUSA MEJORADOS
# =====================================================================
v3_ui_menus.build_v3_main_menu(zlog_fn=log)
v3_ui_menus.build_v3_pause_menu(zlog_fn=log)

# =====================================================================
# 2. IMPORTAR NUEVAS TEXTURAS PBR 2K PARA ARMAS (AMBIENTCG CC0)
# =====================================================================
def _find_map(folder, suffix):
    d = os.path.join(PBR_DIR, folder)
    if not os.path.isdir(d):
        return None
    for f in os.listdir(d):
        if suffix.lower() in f.lower() and f.lower().endswith((".jpg", ".png")):
            return os.path.join(d, f).replace("\\", "/")
    return None

wpn_imports = [
    ("T_WpnAAA_Gunmetal_D", _find_map("Metal053C", "_Color"),     "albedo"),
    ("T_WpnAAA_Gunmetal_N", _find_map("Metal053C", "_NormalDX"),  "normal"),
    ("T_WpnAAA_Brass_D",    _find_map("Metal034",  "_Color"),     "albedo"),
    ("T_WpnAAA_Brass_N",    _find_map("Metal034",  "_NormalDX"),  "normal"),
    ("T_WpnAAA_Walnut_D",   _find_map("Wood062",   "_Color"),     "albedo"),
    ("T_WpnAAA_Walnut_N",   _find_map("Wood062",   "_NormalDX"),  "normal"),
    ("T_WpnAAA_Carbon_D",   _find_map("Fabric051", "_Color"),     "albedo"),
    ("T_WpnAAA_Carbon_N",   _find_map("Fabric051", "_NormalDX"),  "normal"),
]
ttasks = []
for aname, fpath, kind in wpn_imports:
    if not fpath or not os.path.exists(fpath):
        log(f"WARN: Falta mapa {aname}: {fpath}")
        continue
    t = unreal.AssetImportTask()
    t.filename = fpath
    t.destination_path = "/Game/Textures"
    t.destination_name = aname
    t.replace_existing = True
    t.automated = True
    t.save = False
    ttasks.append(t)
if ttasks:
    asset_tools.import_asset_tasks(ttasks)

wtex = {}
for aname, fpath, kind in wpn_imports:
    tx = eal.load_asset(f"/Game/Textures/{aname}")
    if not tx:
        continue
    if kind == "normal":
        tx.set_editor_property("srgb", False)
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    else:
        tx.set_editor_property("srgb", True)
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    tx.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP)
    tx.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP)
    try:
        tx.post_edit_change()
    except Exception:
        pass
    eal.save_loaded_asset(tx)
    wtex[aname] = tx

# Asignar las nuevas texturas 2K a los materiales de las 30 armas (manteniendo ORM TC_DEFAULT existente!)
wpn_mat_upgrades = {
    # mi_name: (d_key, n_key, uv_scale, base_color, metallic, roughness, emissive)
    "MI_Mat_Steel_Worn":        ("T_WpnAAA_Gunmetal_D", "T_WpnAAA_Gunmetal_N", 1.85, (1.12, 1.15, 1.22), 0.90, 0.76, (0.0, 0.0, 0.0)),
    "MI_Mat_Steel_Dark":        ("T_WpnAAA_Gunmetal_D", "T_WpnAAA_Gunmetal_N", 2.00, (0.72, 0.76, 0.84), 0.88, 0.80, (0.0, 0.0, 0.0)),
    "MI_Mat_Brass_Aged":        ("T_WpnAAA_Brass_D",    "T_WpnAAA_Brass_N",    1.80, (1.22, 1.06, 0.78), 0.95, 0.72, (0.0, 0.0, 0.0)),
    "MI_Mat_Wood_Dark":         ("T_WpnAAA_Walnut_D",   "T_WpnAAA_Walnut_N",   1.70, (1.08, 0.94, 0.82), 0.00, 0.96, (0.0, 0.0, 0.0)),
    "MI_Mat_Black_Matte":       ("T_WpnAAA_Carbon_D",   "T_WpnAAA_Carbon_N",   2.60, (0.62, 0.65, 0.70), 0.08, 1.12, (0.0, 0.0, 0.0)),
    "MI_Mat_Olive_Drab":        ("T_WpnAAA_Carbon_D",   "T_WpnAAA_Carbon_N",   2.20, (0.76, 0.88, 0.68), 0.10, 1.08, (0.0, 0.0, 0.0)),
    "MI_Weapon_PackAPunch_Body":("T_WpnAAA_Gunmetal_D", "T_WpnAAA_Gunmetal_N", 2.20, (0.90, 1.18, 1.38), 0.96, 0.56, (0.20, 0.88, 1.55)),
    "MI_Weapon_PackAPunch_Gold":("T_WpnAAA_Brass_D",    "T_WpnAAA_Brass_N",    2.00, (1.35, 1.10, 0.55), 0.98, 0.52, (0.95, 0.64, 0.12)),
}
upgraded_wmats = 0
for mname, (dk, nk, uvs, bc, met, rgh, em) in wpn_mat_upgrades.items():
    mi = eal.load_asset(f"/Game/Materials/{mname}")
    if not mi:
        continue
    if wtex.get(dk):
        mel.set_material_instance_texture_parameter_value(mi, "AlbedoTex", wtex[dk])
    if wtex.get(nk):
        mel.set_material_instance_texture_parameter_value(mi, "NormalTex", wtex[nk])
    mel.set_material_instance_scalar_parameter_value(mi, "UVScale", float(uvs))
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(bc[0], bc[1], bc[2], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "Metallic", float(met))
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(rgh))
    mel.set_material_instance_vector_parameter_value(mi, "EmissiveColor", unreal.LinearColor(em[0], em[1], em[2], 1.0))
    eal.save_loaded_asset(mi)
    upgraded_wmats += 1
log(f"Armas 2K PBR actualizadas: {len(wtex)} texturas AmbientCG + {upgraded_wmats} materiales de armas.")

# =====================================================================
# 3. IMPORTAR 7 NUEVOS AUDIOS LASER/ENERGIA + BGM_ZOMPICK_AMBIENT (LOOP)
# =====================================================================
audio_names = [
    "SFX_Gun_RayGun", "SFX_Gun_Plasma", "SFX_Gun_Railgun", "SFX_Gun_Gauss",
    "SFX_Reload_Energy", "SFX_Boss_LaserCharge", "SFX_Boss_LaserFire",
    "BGM_Zompick_Ambient",
]
atasks = []
for sname in audio_names:
    fp = os.path.join(AUDIO_DIR, f"{sname}.wav").replace("\\", "/")
    if os.path.exists(fp):
        t = unreal.AssetImportTask()
        t.filename = fp
        t.destination_path = "/Game/Audio"
        t.destination_name = sname
        t.replace_existing = True
        t.automated = True
        t.save = False
        atasks.append(t)
if atasks:
    asset_tools.import_asset_tasks(atasks)
for sname in audio_names:
    sw = eal.load_asset(f"/Game/Audio/{sname}")
    if sw:
        if sname == "BGM_Zompick_Ambient":
            try:
                sw.set_editor_property("looping", True)
            except Exception:
                pass
        eal.save_loaded_asset(sw)
log(f"Audios laser + BGM importados: {len(atasks)} SoundWaves.")

# =====================================================================
# 4. AGRANDAR SALA 5 DEL JEFE FINAL OTRO +35% EN X/Y (~2x RADIO ORIGINAL!)
# =====================================================================
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/FirstPerson/Lvl_FirstPerson")

ANCHOR_X = 7700.0
EXP_SCALE = 1.35
expanded_s5 = 0
for act in list(actor_sub.get_all_level_actors()):
    if not act:
        continue
    lbl = str(act.get_actor_label())
    loc = act.get_actor_location()
    if loc.x > 7760.0 and loc.z > -400.0 and (not lbl.startswith("Pool_")):
        new_x = ANCHOR_X + (loc.x - ANCHOR_X) * EXP_SCALE
        new_y = loc.y * EXP_SCALE
        act.set_actor_location(unreal.Vector(new_x, new_y, loc.z), False, False)
        low_l = lbl.lower()
        if any(k in low_l for k in ("floor", "suelo", "ceil", "techo", "wall", "muro", "dome", "rotunda", "arena", "ring", "trim", "base", "s5_")):
            cur_s = act.get_actor_scale3d()
            act.set_actor_scale3d(unreal.Vector(cur_s.x * EXP_SCALE, cur_s.y * EXP_SCALE, cur_s.z))
        for lc in act.get_components_by_class(unreal.PointLightComponent):
            try:
                lc.set_attenuation_radius(float(lc.get_editor_property("attenuation_radius")) * 1.30)
            except Exception:
                pass
        expanded_s5 += 1

unreal.EditorLoadingAndSavingUtils.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log(f"Sala 5 expandida otro +35% ({expanded_s5} actores) y nivel guardado.")

with open("C:/Users/MSI STEALTH/.gemini/antigravity/brain/428e18af-f247-405d-8c93-2abd51e771ff/scratch/step34_out.txt", "w", encoding="utf-8") as wf:
    wf.write("\n".join(OUT))
