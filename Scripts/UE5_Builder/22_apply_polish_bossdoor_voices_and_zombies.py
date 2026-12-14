# -*- coding: utf-8 -*-
"""
22_apply_polish_bossdoor_voices_and_zombies.py
Aplica en Unreal Engine 5.7 todas las mejoras solicitadas:
1. Reimporta las 15 texturas PBR 2K brillantes sin AO negro de los 5 arquetipos de zombis + 5 emblemas HUD 512x512.
2. Importa las 7 ondas de audio nuevas (Voces MAX AMMO / FINAL BOSS / BONUS POINTS + SFX de puntos 'TING', curacion, escudo y barriles).
3. Recompila M_Zompick_TexturedActor (con piso seguro de AO >= 0.72), MIs de zombis y MIs de la Puerta de Terror del Jefe Final.
4. Desactiva permanentemente ReloadMagMesh_BlenderReady en BP_ZompickCharacter y recompila WBP_HUD.
5. En Lvl_FirstPerson:
   - Transforma la Puerta 4 -> Sala 5 en una Compuerta de Terror del Jefe Final (acero carmesi, franjas hazard brillantes, cadenas, sangre, balizas rojas y cartel 'FINAL BOSS: OMEGA-09').
   - Coloca plataforma de emergencia + baliza verde en (9850, 0) detras de donde emerge el Jefe Final (9240, 0) para el Plus de Vida al 100%.
   - Añade carteles 3D claros de identidad de sala y Barriles Rojos Explosivos disparables (ZompickExplosiveBarrel) en las Salas 1 a 4.
"""
import os
import sys
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
AUDIO_SRC_DIR = os.path.join(PROJECT_DIR, "Scripts", "Audio_Builder", "out")
UI_SRC_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
import v2_setup
import v3_setup
import v3_ui_menus

importlib.reload(bu)
importlib.reload(v2_setup)
importlib.reload(v3_setup)
importlib.reload(v3_ui_menus)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

ZOMBIE_HERO_PREFIXES = [
    "T_Hero_Zombie",
    "T_Hero_ZombieLab",
    "T_Hero_ZombieGuard",
    "T_Hero_ZombieFat",
    "T_Hero_ZombieDwarf",
]

UI_BADGE_NAMES = [
    "T_UI_Badge_MaxAmmo",
    "T_UI_Badge_Heal",
    "T_UI_Badge_Shield",
    "T_UI_Badge_Points",
    "T_UI_Badge_FinalBoss",
]

NEW_AUDIO_NAMES = [
    "SFX_Pickup_Points",
    "SFX_Pickup_Shield",
    "SFX_Pickup_Heal",
    "SFX_Barrel_Explode",
    "SFX_Voice_MaxAmmo",
    "SFX_Voice_FinalBoss",
    "SFX_Voice_DoublePts",
]


def _import_textures_and_badges(zlog):
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    tasks = []
    specs = []

    for pref in ZOMBIE_HERO_PREFIXES:
        for suf, kind in (("_D", "albedo"), ("_N", "normal"), ("_ORM", "orm")):
            aname = f"{pref}{suf}"
            fpath = os.path.join(TEX_OUT_DIR, f"{aname}.png")
            if not os.path.exists(fpath):
                continue
            t = unreal.AssetImportTask()
            t.filename = fpath
            t.destination_path = "/Game/Textures"
            t.destination_name = aname
            t.replace_existing = True
            t.automated = True
            t.save = True
            tasks.append(t)
            specs.append((aname, kind))

    for bname in UI_BADGE_NAMES:
        fpath = os.path.join(UI_SRC_DIR, f"{bname}.png")
        if not os.path.exists(fpath):
            continue
        t = unreal.AssetImportTask()
        t.filename = fpath
        t.destination_path = "/Game/Textures"
        t.destination_name = bname
        t.replace_existing = True
        t.automated = True
        t.save = True
        tasks.append(t)
        specs.append((bname, "ui"))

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
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        elif kind == "ui":
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
            try:
                tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
            except Exception:
                pass
        else:
            tex.set_editor_property("srgb", True)
        eal.save_loaded_asset(tex)

    zlog(f"[Texturas y Emblemas] {len(specs)} texturas 2K y emblemas HUD importados y guardados.")


def _import_new_audio(zlog):
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    tasks = []
    for sname in NEW_AUDIO_NAMES:
        fpath = os.path.join(AUDIO_SRC_DIR, f"{sname}.wav")
        if not os.path.exists(fpath):
            continue
        t = unreal.AssetImportTask()
        t.filename = fpath
        t.destination_path = "/Game/Audio"
        t.destination_name = sname
        t.replace_existing = True
        t.automated = True
        t.save = True
        tasks.append(t)
    if tasks:
        asset_tools.import_asset_tasks(tasks)
    for sname in NEW_AUDIO_NAMES:
        snd = eal.load_asset(f"/Game/Audio/{sname}")
        if snd:
            eal.save_loaded_asset(snd)
    zlog(f"[Audio] {len(tasks)} ondas WAV (voces MAX AMMO / FINAL BOSS y sonidos de plus) importadas.")


def _fix_character_reload_mag(zlog):
    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter") or eal.load_asset("/Game/Blueprints/Characters/BP_ZompickCharacter")
    if not bp_char:
        return
    _, mag_c = bu.find_subobject_by_name(bp_char, "ReloadMagMesh_BlenderReady")
    if mag_c:
        mag_c.set_editor_property("static_mesh", None)
        mag_c.set_editor_property("visible", False)
        mag_c.set_editor_property("hidden_in_game", True)
    bu.compile_and_save_bp(bp_char)
    zlog("[BP_ZompickCharacter] ReloadMagMesh_BlenderReady vaciado y oculto permanentemente.")


def _upgrade_level_boss_door_barrels_and_signs(zlog):
    lvl_path = "/Game/FirstPerson/Lvl_FirstPerson"
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    ew = ues.get_editor_world() if ues else None
    if not ew or "Lvl_FirstPerson" not in ew.get_name():
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if les:
            les.load_level(lvl_path)

    mi_boss_steel = eal.load_asset("/Game/Materials/MI_BossDoor_BloodSteel")
    mi_boss_glow = eal.load_asset("/Game/Materials/MI_BossDoor_HazardGlow")
    mi_blood = eal.load_asset("/Game/Materials/MI_Mat_Blood_Dark")
    mi_med_glow = eal.load_asset("/Game/Materials/MI_Mat_Cross_Green")
    sm_chains = eal.load_asset("/Game/Models/SM_Prop_WallChains")
    sm_hazard = eal.load_asset("/Game/Models/SM_Floor_Hazard")
    sm_blood = eal.load_asset("/Game/Models/SM_Decal_BloodPool")
    sm_barrel = eal.load_asset("/Game/Models/SM_Prop_Barrel")
    sm_ring = eal.load_asset("/Game/Models/SM_FX_WarningRing")

    # Limpiar actores previos de esta pasada para idempotencia perfecta
    cleanup_prefixes = (
        "BossDoorHorror_",
        "ExplosiveBarrel_S",
        "BarrelRing_S",
        "SectorWallBanner_",
        "Sala5_BossEmergencePad",
        "Sala5_FullHealPad",
        "Sala5_FullHealLight",
        "Sala5_FullHealSign",
    )
    existing_actors = list(actor_sub.get_all_level_actors())
    for act in existing_actors:
        if not act:
            continue
        try:
            lbl = str(act.get_actor_label())
        except Exception:
            lbl = ""
        if lbl.startswith(cleanup_prefixes):
            actor_sub.destroy_actor(act)

    # 1. Transformar la Puerta 4 -> Sala 5 (X = 7700) en la Compuerta de Terror del Jefe Final + actualizar carteles (100% ASCII para RobotoDistanceField!)
    for act in list(actor_sub.get_all_level_actors()):
        if not act:
            continue
        try:
            lbl = str(act.get_actor_label())
        except Exception:
            lbl = ""

        # Limpiar overrides obsoletos en zombis pooled para que usen las nuevas MIs brillantes
        cls_n = act.get_class().get_name()
        if any(z in cls_n for z in ("BP_ZombieSlow", "BP_ZombieFat", "BP_ZombieDwarf")):
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                cn = smc.get_name()
                if "EnemyVisualMesh" in cn or "Zombie" in cn:
                    smc.set_editor_property("override_materials", [])

        if lbl == "Sala4_PuertaSalida_HaciaSala5":
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                sn = smc.get_name()
                if ("DoorLeafLeft" in sn or "DoorLeafRight" in sn) and mi_boss_steel:
                    n_mats = max(1, smc.get_num_materials())
                    for m_i in range(n_mats):
                        smc.set_material(m_i, mi_boss_glow if m_i == 1 and mi_boss_glow else mi_boss_steel)
                elif "DoorFrameMesh" in sn and mi_boss_steel:
                    for m_i in range(smc.get_num_materials()):
                        cur_m = smc.get_material(m_i)
                        m_nm = cur_m.get_name() if cur_m else ""
                        if "Door_Lamp" not in m_nm:
                            smc.set_material(m_i, mi_boss_steel)
            for plc in act.get_components_by_class(unreal.PointLightComponent):
                plc.set_light_color(unreal.LinearColor(1.0, 0.05, 0.03, 1.0), True)
                plc.set_intensity(2800.0)

        elif lbl == "Cartel3D_Sala4_Puerta_Marco" and mi_boss_glow:
            smc = act.get_editor_property("static_mesh_component")
            if smc:
                smc.set_material(0, mi_boss_glow)

        elif lbl == "Decor_S4_DoorHazard" and mi_boss_glow:
            smc = act.get_editor_property("static_mesh_component")
            if smc:
                smc.set_material(0, mi_boss_glow)
            act.set_actor_scale3d(unreal.Vector(1.35, 1.25, 1.0))

        elif lbl == "Cartel3D_Sala4_Puerta_Titulo":
            trc = act.get_editor_property("text_render")
            if trc:
                trc.set_text(unreal.Text("[!] PELIGRO MORTAL: FINAL BOSS [!]"))
                trc.set_editor_property("world_size", 19.5)
                trc.set_text_render_color(unreal.Color(r=255, g=36, b=28, a=255))

        elif lbl == "Cartel3D_Sala4_Puerta_Info":
            trc = act.get_editor_property("text_render")
            if trc:
                trc.set_text(unreal.Text(">> OMEGA-09 DETRAS DE ESTA PUERTA [E] <<"))
                trc.set_editor_property("world_size", 12.0)
                trc.set_text_render_color(unreal.Color(r=255, g=208, b=82, a=255))

        elif lbl in ("Decor_S2_Theme_9", "Decor_S4_Theme_10", "Decor_S4_Theme_11"):
            tags_cur = list(act.get_editor_property("tags"))
            if unreal.Name("ZompickExplosiveBarrel") not in tags_cur:
                tags_cur.append(unreal.Name("ZompickExplosiveBarrel"))
                act.set_editor_property("tags", tags_cur)
            smc = act.get_editor_property("static_mesh_component")
            if smc and mi_boss_steel:
                smc.set_mobility(unreal.ComponentMobility.MOVABLE)
                smc.set_material(0, mi_boss_steel)

    # Decoracion extra de terror en la Puerta 4 -> Jefe Final (cadenas colgantes, charcos de sangre y doble baliza carmesi!)
    s4_decor = "Zompick_Map/Sala_4/Decor"
    if sm_chains:
        for idx_c, (cy, cyaw) in enumerate([(-145.0, 15.0), (145.0, -15.0), (0.0, 90.0)], start=1):
            ca = v2_setup._spawn_prop(sm_chains, f"BossDoorHorror_Chain_{idx_c}", s4_decor, (7668.0, cy, 405.0), yaw=cyaw, scale=(1.15, 1.15, 1.25), collision="NoCollision")
            if ca and mi_boss_steel:
                smc = ca.get_editor_property("static_mesh_component")
                if smc:
                    smc.set_material(0, mi_boss_steel)
    if sm_blood:
        for idx_b, (bx, by, byaw, bsc) in enumerate([(7615.0, -55.0, 22.0, 1.35), (7635.0, 65.0, -38.0, 1.25)], start=1):
            ba = v2_setup._spawn_prop(sm_blood, f"BossDoorHorror_Blood_{idx_b}", s4_decor, (bx, by, 0.7), yaw=byaw, scale=(bsc, bsc, 1.0), collision="NoCollision")
            if ba and mi_blood:
                smc = ba.get_editor_property("static_mesh_component")
                if smc:
                    smc.set_material(0, mi_blood)
    for idx_hb, (hy, spd_b) in enumerate([(-215.0, 1.85), (215.0, 2.15)], start=1):
        hba = v2_setup._spawn_light(f"BossDoorHorror_Beacon_{idx_hb}", s4_decor, (7658.0, hy, 338.0), intensity=7.2, radius=640.0, color=(255, 18, 12))
        if hba:
            hba.set_editor_property("tags", [unreal.Name("ZompickHorrorBeacon"), unreal.Name(f"BeaconSpeed:{spd_b}")])

    # 2. Sala 5: Escotilla de Emergencia del Jefe en (9240, 0) + Altar Esmeralda del Plus 100% Vida detras de el en (9850, 0)!
    s5_decor = "Zompick_Map/Sala_5/Decor"
    if sm_hazard and mi_boss_glow:
        ep = v2_setup._spawn_prop(sm_hazard, "Sala5_BossEmergencePad", s5_decor, (9240.0, 0.0, 0.5), yaw=0.0, scale=(1.55, 1.55, 1.0), collision="NoCollision")
        if ep:
            smc = ep.get_editor_property("static_mesh_component")
            if smc:
                smc.set_material(0, mi_boss_glow)
    if sm_hazard and mi_med_glow:
        hp_pad = v2_setup._spawn_prop(sm_hazard, "Sala5_FullHealPad", s5_decor, (9850.0, 0.0, 10.5), yaw=0.0, scale=(0.95, 0.95, 1.0), collision="NoCollision")
        if hp_pad:
            smc = hp_pad.get_editor_property("static_mesh_component")
            if smc:
                smc.set_material(0, mi_med_glow)
    v2_setup._spawn_light("Sala5_FullHealLight", s5_decor, (9850.0, 0.0, 115.0), intensity=6.5, radius=520.0, color=(46, 255, 128))
    v2_setup._spawn_3d_sign(
        "Sala5_FullHealSign", "Zompick_Map/Carteles3D",
        (9850.0, 0.0, 138.0), 180.0,
        "[+] VIDA AL 100% [+]", 15.5, (72, 255, 148)
    )

    # 3. Letreros 3D murales claros de Identidad de Sala en Salas 1..5 + Barriles Rojos Explosivos en Salas 1..4!
    sector_wall_headers = [
        (1, 0.0,     598.0, -90.0, 345.0, "SALA 1 / 5  -  CASA INFECTADA",        (255, 194, 88)),
        (2, 2200.0, -768.0,  90.0, 410.0, "SALA 2 / 5  -  ALMACEN INDUSTRIAL",    (255, 218, 68)),
        (3, 4500.0,  768.0, -90.0, 420.0, "SALA 3 / 5  -  BIOLAB CRIOGENICO",     (64, 248, 220)),
        (4, 6700.0, -688.0,  90.0, 420.0, "SALA 4 / 5  -  TUNEL DE TURBINAS",     (255, 132, 48)),
        (5, 9100.0,    0.0, 180.0, 560.0, "SALA 5 / 5  -  NUCLEO FINAL BOSS",     (255, 48, 42)),
    ]
    for s_i, sx, sy, syaw, sz, stitle, scol in sector_wall_headers:
        v2_setup._spawn_3d_sign(
            f"SectorWallBanner_S{s_i}", "Zompick_Map/Carteles3D",
            (sx, sy, sz), syaw, stitle, 21.0, scol
        )

    barrel_spots = [
        # (room, x, y) colocados en pasillos de combate donde pasan las hordas!
        (1, -460.0,  215.0),
        (1,  540.0, -185.0),
        (2, 1740.0,    0.0),
        (2, 2660.0, -135.0),
        (3, 4020.0,    0.0),
        (3, 4980.0,    0.0),
        (4, 6160.0,  160.0),
        (4, 7240.0, -160.0),
    ]
    if sm_barrel:
        for idx_br, (r_b, bx, by) in enumerate(barrel_spots, start=1):
            b_folder = f"Zompick_Map/Sala_{r_b}/Decor"
            b_act = v2_setup._spawn_prop(
                sm_barrel, f"ExplosiveBarrel_S{r_b}_{idx_br}", b_folder,
                (bx, by, 0.0), yaw=idx_br * 37.0, scale=(1.08, 1.08, 1.08), collision="BlockAll"
            )
            if b_act:
                b_act.set_mobility(unreal.ComponentMobility.MOVABLE)
                b_act.set_editor_property("tags", [unreal.Name("ZompickExplosiveBarrel"), unreal.Name(f"Room:{r_b}")])
                smc_b = b_act.get_editor_property("static_mesh_component")
                if smc_b:
                    smc_b.set_mobility(unreal.ComponentMobility.MOVABLE)
                    if mi_boss_steel:
                        smc_b.set_material(0, mi_boss_steel)
                    if mi_boss_glow and smc_b.get_num_materials() > 1:
                        smc_b.set_material(1, mi_boss_glow)
            if sm_ring:
                r_act = v2_setup._spawn_prop(
                    sm_ring, f"BarrelRing_S{r_b}_{idx_br}", b_folder,
                    (bx, by, 1.2), yaw=0.0, scale=(0.85, 0.85, 1.0), collision="NoCollision"
                )
                if r_act:
                    r_act.set_mobility(unreal.ComponentMobility.MOVABLE)
                    r_act.set_editor_property("tags", [unreal.Name("ZompickBarrelRing")])
                    smc_r = r_act.get_editor_property("static_mesh_component")
                    if smc_r:
                        smc_r.set_mobility(unreal.ComponentMobility.MOVABLE)
                        smc_r.set_editor_property("cast_shadow", False)

    unreal.EditorLevelLibrary.save_current_level()
    zlog("[Lvl_FirstPerson] Puerta del Jefe Final de terror, Plus 100% Vida detras del Jefe, carteles de sala y barriles explosivos guardados.")


def run_all():
    zlog = globals().get("zlog", unreal.log)
    zlog("=== [PASO 1/5] Importando Texturas 2K Brillantes de Zombis y 5 Emblemas HUD ===")
    _import_textures_and_badges(zlog)

    zlog("=== [PASO 2/5] Importando Voces MAX AMMO / FINAL BOSS y Sonidos de Plus ===")
    _import_new_audio(zlog)

    zlog("=== [PASO 3/5] Recompilando Materiales PBR (AO Seguro >= 0.72) y MIs de Puerta del Jefe ===")
    v3_setup.step_v3_materials(zlog_fn=zlog)

    zlog("=== [PASO 4/5] Quitando Cargador Flotante y Compilando WBP_HUD Mejorado ===")
    _fix_character_reload_mag(zlog)
    v3_ui_menus.build_v3_hud(zlog_fn=zlog)

    zlog("=== [PASO 5/5] Mejorando Puerta Final Boss, Plus 100% Vida, Identidad de Salas y Barriles Explosivos ===")
    _upgrade_level_boss_door_barrels_and_signs(zlog)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

    try:
        import zompick_runtime
        importlib.reload(zompick_runtime)
        zompick_runtime.register_runtime()
    except Exception:
        pass
    rep_path = os.path.join(BUILDER_DIR, ".cmd_queue", "step22_report.txt")
    os.makedirs(os.path.dirname(rep_path), exist_ok=True)
    with open(rep_path, "w", encoding="utf-8") as rf:
        rf.write("STEP22_OK\n")
    zlog("=== TODAS LAS MEJORAS APLICADAS Y GUARDADAS EXITOSAMENTE EN UNREAL ENGINE 5.7 ===")


if __name__ == "__main__":
    run_all()
