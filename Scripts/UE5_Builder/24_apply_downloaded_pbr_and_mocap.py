# -*- coding: utf-8 -*-
"""
24_apply_downloaded_pbr_and_mocap.py
Importa y guarda en Unreal Engine 5.7 todos los recursos 2K PBR descargados (AmbientCG + Poly Haven)
y recarga el motor de animaciones con captura optica real (.BVH mocap_curves):
1. Importa en /Game/Textures los 24 sets PBR 2048x2048 actualizados (_D, _N, _ORM = 72 mapas 2K):
   - 5 Arquetipos de Zombis + Enano + Gordo (T_Hero_Zombie*, T_Zombie_Skin, T_Zombie_Cloth)
   - Sabuesos (T_Hero_Beast, T_Beast_Fur)
   - Jefe Final OMEGA-09 + Proyectiles (T_Hero_Boss, T_Hero_BossOrb, T_Hero_BossBomb, T_Boss_Armor, T_Boss_Rust)
   - Las 29 Armas + Skin Mejorada 3000 PTS (T_Wpn_SteelWorn, T_Wpn_SteelDark, T_Wpn_Polymer, T_Wpn_Olive, T_Wpn_Wood, T_Wpn_Brass, T_Wpn_PackAPunch*)
   - Manos, Guantes Perforados y Mangas Kevlar del Jugador FPS (T_Skin_Glove, T_Leather_Tactical)
2. Reimporta en /Game/Models las 31 mallas articuladas de los 5 arquetipos de zombis con UVs sincronizadas 1:1 a los nuevos Atlases 2K.
3. Recompila M_Zompick_TexturedActor y las Material Instances PBR (step_v3_materials).
4. Recarga mocap_curves + zompick_runtime y guarda todos los paquetes en disco.
"""
import os
import sys
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
QUEUE_DIR = os.path.join(BUILDER_DIR, ".cmd_queue")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
import v2_setup
import v3_setup
import mocap_curves

importlib.reload(bu)
importlib.reload(v2_setup)
importlib.reload(v3_setup)
importlib.reload(mocap_curves)

eal = unreal.EditorAssetLibrary

UPDATED_2K_PREFIXES = [
    # 5 familias de Zombis + Enano + Gordo + Sabuesos
    "T_Hero_Zombie",
    "T_Hero_ZombieLab",
    "T_Hero_ZombieGuard",
    "T_Hero_ZombieFat",
    "T_Hero_ZombieDwarf",
    "T_Hero_Beast",
    "T_Zombie_Skin",
    "T_Zombie_Cloth",
    "T_Beast_Fur",
    # Jefe Final OMEGA-09 + proyectiles y armadura
    "T_Hero_Boss",
    "T_Hero_BossOrb",
    "T_Hero_BossBomb",
    "T_Boss_Armor",
    "T_Boss_Rust",
    # Las 29 Armas + Skin Elite 3000 PTS
    "T_Wpn_SteelWorn",
    "T_Wpn_SteelDark",
    "T_Wpn_Polymer",
    "T_Wpn_Olive",
    "T_Wpn_Wood",
    "T_Wpn_Brass",
    "T_Wpn_PackAPunch",
    "T_Wpn_PackAPunchGold",
    # Personaje FPS (manos, guantes y mangas tacticas)
    "T_Skin_Glove",
    "T_Leather_Tactical",
]

ZOMBIE_RIG_FBXS = [
    "SM_ZombieSlow",
    "SM_Zombie_Body", "SM_Zombie_Head", "SM_Zombie_ArmL", "SM_Zombie_ArmR", "SM_Zombie_LegL", "SM_Zombie_LegR",
    "SM_ZombieLab_Body", "SM_ZombieLab_Head", "SM_ZombieLab_ArmL", "SM_ZombieLab_ArmR", "SM_ZombieLab_LegL", "SM_ZombieLab_LegR",
    "SM_ZombieGuard_Body", "SM_ZombieGuard_Head", "SM_ZombieGuard_ArmL", "SM_ZombieGuard_ArmR", "SM_ZombieGuard_LegL", "SM_ZombieGuard_LegR",
    "SM_ZombieFat_Body", "SM_ZombieFat_Head", "SM_ZombieFat_ArmL", "SM_ZombieFat_ArmR", "SM_ZombieFat_LegL", "SM_ZombieFat_LegR",
    "SM_ZombieDwarf_Body", "SM_ZombieDwarf_Head", "SM_ZombieDwarf_ArmL", "SM_ZombieDwarf_ArmR", "SM_ZombieDwarf_LegL", "SM_ZombieDwarf_LegR",
]


def _import_all_updated_2k_textures(zlog):
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    tasks = []
    specs = []
    for pref in UPDATED_2K_PREFIXES:
        for suf, kind in (("_D", "albedo"), ("_N", "normal"), ("_ORM", "orm")):
            aname = f"{pref}{suf}"
            fpath = os.path.join(TEX_OUT_DIR, f"{aname}.png").replace("\\", "/")
            if not os.path.exists(fpath):
                continue
            t = unreal.AssetImportTask()
            t.filename = fpath
            t.destination_path = "/Game/Textures"
            t.destination_name = aname
            t.replace_existing = True
            t.automated = True
            t.save = False
            tasks.append(t)
            specs.append((aname, kind))

    if tasks:
        asset_tools.import_asset_tasks(tasks)

    saved_cnt = 0
    for aname, kind in specs:
        tex = eal.load_asset(f"/Game/Textures/{aname}")
        if not tex:
            continue
        if kind == "normal":
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        elif kind == "orm":
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        else:
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        addr_mode = unreal.TextureAddress.TA_CLAMP if aname.startswith("T_Hero_") else unreal.TextureAddress.TA_WRAP
        tex.set_editor_property("address_x", addr_mode)
        tex.set_editor_property("address_y", addr_mode)
        eal.save_loaded_asset(tex)
        saved_cnt += 1

    zlog(f"[Paso 24 Texturas 2K] {saved_cnt} mapas PBR 2048x2048 importados y configurados en /Game/Textures.")
    return saved_cnt


def main():
    logs = []
    def zlog(msg):
        s = str(msg)
        logs.append(s)
        unreal.log(s)

    zlog("=== INICIANDO PASO 24: TEXTURAS PBR 2K GRATUITAS + MOCAP BVH EN TODO EL JUEGO ===")
    tex_cnt = _import_all_updated_2k_textures(zlog)
    v3_setup.step_v3_materials(zlog_fn=zlog)
    v2_setup.step_models(ZOMBIE_RIG_FBXS, zlog_fn=zlog)

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

    try:
        import zompick_runtime
        importlib.reload(zompick_runtime)
        zompick_runtime.register_runtime()
        zlog(f"[Runtime Mocap] zompick_runtime recargado con {len(mocap_curves.MOCAP_CLIPS)} clips BVH reales.")
    except Exception as exc:
        zlog(f"[WARN Runtime Reload] {exc}")

    os.makedirs(QUEUE_DIR, exist_ok=True)
    rep_path = os.path.join(QUEUE_DIR, "step24_report.txt")
    with open(rep_path, "w", encoding="utf-8") as wf:
        wf.write("\n".join(logs) + f"\nTOTAL_TEXTURES={tex_cnt}\nMOCAP_CLIPS={len(mocap_curves.MOCAP_CLIPS)}\nSTATUS=OK\n")
    zlog(f"=== PASO 24 COMPLETADO Y GUARDADO ({rep_path}) ===")


if __name__ == "__main__":
    main()
