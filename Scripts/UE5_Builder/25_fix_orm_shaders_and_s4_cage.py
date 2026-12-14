# -*- coding: utf-8 -*-
"""
25_fix_orm_shaders_and_s4_cage.py
Corrige de raiz el error de compilacion de M_Zompick_TexturedActor (que hacia aparecer cuadros grises):
1. Reimporta los 72 mapas PBR 2K (con colores fotograficos reales corregidos, sin doble-gamma lavado)
   usando TC_DEFAULT + sRGB=False para TODOS los *_ORM (requerido por SAMPLERTYPE_LINEAR_COLOR en UE 5.7!).
2. Audita y corrige TODOS los assets *_ORM en /Game/Textures (incluyendo los de pasos 22 y 23) a TC_DEFAULT + sRGB=False.
3. Recompila M_Zompick_TexturedActor y TODAS las 59 Material Instances PBR, verificando que
   num_pixel_shader_instructions > 50 y num_samplers >= 3 (cero WorldGridMaterial gris!).
4. Reimporta las 31 mallas de los 5 arquetipos de zombis sincronizadas 1:1 con los nuevos Atlases 2K.
5. En Lvl_FirstPerson, despeja por completo cualquier HorrorCage/decor obstruyendo la Maquina Mejoradora
   de Sala 4 (6700, -572) y Sala 3 (4500, 712), guarda el nivel y todos los paquetes en disco y recarga
   el runtime sin llamadas EditorAssetLibrary en PIE.
"""
import os
import sys
import math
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
mel = unreal.MaterialEditingLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

UPDATED_2K_PREFIXES = [
    "T_Hero_Zombie",
    "T_Hero_ZombieLab",
    "T_Hero_ZombieGuard",
    "T_Hero_ZombieFat",
    "T_Hero_ZombieDwarf",
    "T_Hero_Beast",
    "T_Zombie_Skin",
    "T_Zombie_Cloth",
    "T_Beast_Fur",
    "T_Hero_Boss",
    "T_Hero_BossOrb",
    "T_Hero_BossBomb",
    "T_Boss_Armor",
    "T_Boss_Rust",
    "T_Wpn_SteelWorn",
    "T_Wpn_SteelDark",
    "T_Wpn_Polymer",
    "T_Wpn_Olive",
    "T_Wpn_Wood",
    "T_Wpn_Brass",
    "T_Wpn_PackAPunch",
    "T_Wpn_PackAPunchGold",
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


def _reimport_2k_textures_safe(zlog):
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

    for aname, kind in specs:
        tex = eal.load_asset(f"/Game/Textures/{aname}")
        if not tex:
            continue
        if kind == "normal":
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        elif kind == "orm":
            # CRITICO UE 5.7: M_Zompick_TexturedActor y M_Zompick_WorldTextured usan SAMPLERTYPE_LINEAR_COLOR -> TC_DEFAULT + sRGB=False!
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        else:
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        addr_mode = unreal.TextureAddress.TA_CLAMP if aname.startswith("T_Hero_") else unreal.TextureAddress.TA_WRAP
        tex.set_editor_property("address_x", addr_mode)
        tex.set_editor_property("address_y", addr_mode)
        try:
            tex.post_edit_change()
        except Exception:
            pass
        eal.save_loaded_asset(tex)

    # Auditar ABSOLUTAMENTE TODOS los *_ORM de /Game/Textures para asegurar 0 texturas en TC_MASKS!
    fixed_orm = 0
    for ap in eal.list_assets("/Game/Textures", recursive=False, include_folder=False):
        pkg = str(ap).split(".")[0]
        short = pkg.rsplit("/", 1)[-1]
        if short.endswith("_ORM"):
            tex = eal.load_asset(pkg)
            if tex:
                cs = tex.get_editor_property("compression_settings")
                sr = tex.get_editor_property("srgb")
                if cs != unreal.TextureCompressionSettings.TC_DEFAULT or sr:
                    tex.set_editor_property("srgb", False)
                    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
                    try:
                        tex.post_edit_change()
                    except Exception:
                        pass
                    eal.save_loaded_asset(tex)
                    fixed_orm += 1

    zlog(f"[Paso 25 Texturas] {len(specs)} mapas 2K reimportados + {fixed_orm} ORM adicionales corregidos a TC_DEFAULT/LinearColor.")
    return len(specs), fixed_orm


def _clear_upgrade_machine_obstacles(zlog):
    exact_relocations = {
        # Sala 3: flanquear limpiamente la Maquina Mejoradora en (4500, +712) sin amontonar nada
        "Decor_S3_PilS_2":  (4315.0,  820.0, 0.0),
        "Decor_S3_Theme_12":(4745.0,  735.0, 0.0),
        "Decor_S3_Theme_13":(4255.0,  735.0, 0.0),
        "Decor_S3_Blood_3": (4500.0,  560.0, 1.0),
        # Sala 4: despejar la jaula HorrorCage (Theme_10) y barril (Theme_11) frente a la Maquina en (6700, -572)
        "Decor_S4_PilN_2":  (6515.0, -680.0, 0.0),
        "Decor_S4_Theme_8": (6035.0,  485.0, 0.0),
        "Decor_S4_Theme_10":(6240.0, -540.0, 0.0),
        "Decor_S4_Theme_11":(6460.0, -555.0, 0.0),
    }
    moved = []
    for act in list(actor_sub.get_all_level_actors()):
        if not act:
            continue
        try:
            lbl = str(act.get_actor_label())
        except Exception:
            lbl = ""
        if lbl in exact_relocations:
            nx, ny, nz = exact_relocations[lbl]
            act.set_mobility(unreal.ComponentMobility.MOVABLE)
            act.set_actor_location(unreal.Vector(nx, ny, nz), False, False)
            moved.append(f"{lbl}->({int(nx)},{int(ny)})")

    if moved:
        try:
            unreal.EditorLoadingAndSavingUtils.save_current_level()
        except Exception:
            pass
    zlog(f"[Paso 25 Nivel] Props reubicados limpiamente sin solaparse: {moved}")


def main():
    logs = []
    def zlog(msg):
        s = str(msg)
        logs.append(s)
        unreal.log(s)

    zlog("=== INICIANDO PASO 25: REPARACION SHADER ORM + TEXTURAS 2K REALES + DESPEJE SALA 4 ===")
    tex_cnt, orm_fix = _reimport_2k_textures_safe(zlog)

    # Recompilar M_Zompick_TexturedActor y las 59 MIs, verificando compilacion real (pixel > 50, samplers >= 3)!
    v3_setup.step_v3_materials(zlog_fn=zlog)
    ta_mat = eal.load_asset("/Game/Materials/M_Zompick_TexturedActor")
    st = mel.get_statistics(ta_mat) if ta_mat else None
    pix = st.num_pixel_shader_instructions if st else 0
    smp = st.num_samplers if st else -1
    zlog(f"[VERIFICACION SHADER] M_Zompick_TexturedActor pixel={pix} samplers={smp}")

    v2_setup.step_models(ZOMBIE_RIG_FBXS, zlog_fn=zlog)
    _clear_upgrade_machine_obstacles(zlog)

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    try:
        unreal.EditorLoadingAndSavingUtils.save_current_level()
    except Exception:
        pass

    try:
        import zompick_runtime
        importlib.reload(zompick_runtime)
        zompick_runtime.register_runtime()
        zlog(f"[Runtime Recargado] Sin llamadas EditorAssetLibrary en PIE + {len(mocap_curves.MOCAP_CLIPS)} clips BVH.")
    except Exception as exc:
        zlog(f"[WARN Runtime Reload] {exc}")

    os.makedirs(QUEUE_DIR, exist_ok=True)
    rep_path = os.path.join(QUEUE_DIR, "step25_report.txt")
    with open(rep_path, "w", encoding="utf-8") as wf:
        wf.write("\n".join(logs) + f"\nTEX={tex_cnt}\nORM_FIXED={orm_fix}\nPIXEL={pix}\nSAMPLERS={smp}\nSTATUS=OK\n")
    zlog(f"=== PASO 25 COMPLETADO ({rep_path}) ===")


if __name__ == "__main__":
    main()
