# -*- coding: utf-8 -*-
"""
23_apply_upgrade_machine_and_fixes.py
Aplica y guarda en Unreal Engine 5.7:
1. Importa las texturas PBR de la nueva Skin de Arma Mejorada (T_Wpn_PackAPunch*, T_UI_Badge_Upgrade) y los 3 SFX limpios (sin voces).
2. Recompila materiales PBR para registrar MI_Weapon_PackAPunch_Body y MI_Weapon_PackAPunch_Gold.
3. Importa el modelo 3D SM_Prop_UpgradeMachine.fbx en /Game/Models.
4. En Lvl_FirstPerson:
   - Corrige las Cajas de Armas (Salas 1..4) desplazando las vigas/pilastras traseras (Decor_S2_PilS_2, Decor_S3_PilN_2, Decor_S4_PilS_2)
     a los costados y adelantando los cofres 32 cm para que la tapa abra 100% libre sin buguearse con vigas ni muros.
   - Coloca las Maquinas Mejoradoras de Armas de 3000 PTS en Sala 3 (4500, +708) y Sala 4 (6700, -568), con iluminacion cian-dorada,
     carteles 3D y visor holografico de arma mejorada (Pool_UpgradeDisplayWeapon).
"""
import os
import sys
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
AUDIO_SRC_DIR = os.path.join(PROJECT_DIR, "Scripts", "Audio_Builder", "out")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
import v2_setup
import v3_setup

importlib.reload(bu)
importlib.reload(v2_setup)
importlib.reload(v3_setup)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def _import_upgrade_textures_and_sfx(zlog):
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    tex_tasks = []
    tex_specs = []
    for pref in ("T_Wpn_PackAPunch", "T_Wpn_PackAPunchGold"):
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
            tex_tasks.append(t)
            tex_specs.append((aname, kind))

    badge_path = os.path.join(TEX_OUT_DIR, "T_UI_Badge_Upgrade.png")
    if os.path.exists(badge_path):
        tb = unreal.AssetImportTask()
        tb.filename = badge_path
        tb.destination_path = "/Game/Textures"
        tb.destination_name = "T_UI_Badge_Upgrade"
        tb.replace_existing = True
        tb.automated = True
        tb.save = True
        tex_tasks.append(tb)
        tex_specs.append(("T_UI_Badge_Upgrade", "ui"))

    if tex_tasks:
        asset_tools.import_asset_tasks(tex_tasks)

    for aname, kind in tex_specs:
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

    aud_tasks = []
    aud_names = ("SFX_Upgrade_Forge", "SFX_Event_Blackout", "SFX_Fat_Pop")
    for sname in aud_names:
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
        aud_tasks.append(t)
    if aud_tasks:
        asset_tools.import_asset_tasks(aud_tasks)
    for sname in aud_names:
        snd = eal.load_asset(f"/Game/Audio/{sname}")
        if snd:
            eal.save_loaded_asset(snd)

    zlog(f"[Activos Forja Elite] {len(tex_specs)} texturas y {len(aud_tasks)} sonidos limpios importados.")


def _update_level_lockers_and_upgrade_machines(zlog):
    lvl_path = "/Game/FirstPerson/Lvl_FirstPerson"
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    ew = ues.get_editor_world() if ues else None
    if not ew or "Lvl_FirstPerson" not in ew.get_name():
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if les:
            les.load_level(lvl_path)

    sm_upgrade = eal.load_asset("/Game/Models/SM_Prop_UpgradeMachine")
    sm_sign_frame = eal.load_asset("/Game/Models/SM_SignFrame_Locker")
    sm_hazard = eal.load_asset("/Game/Models/SM_Floor_Hazard")
    sm_rifle = eal.load_asset("/Game/Models/SM_Rifle")
    mi_bio_glow = eal.load_asset("/Game/Materials/MI_Mat_BioTank_Glow")

    # Limpieza idempotente de actores previos de esta pasada
    cleanup_prefixes = (
        "UpgradeMachine_S",
        "UpgradePad_S",
        "UpgradeLight_S",
        "Cartel3D_Sala3_Upgrade_",
        "Cartel3D_Sala4_Upgrade_",
        "Pool_UpgradeDisplayWeapon",
    )
    for act in list(actor_sub.get_all_level_actors()):
        if not act:
            continue
        try:
            lbl = str(act.get_actor_label())
        except Exception:
            lbl = ""
        if lbl.startswith(cleanup_prefixes):
            actor_sub.destroy_actor(act)

    # 1. Reubicar vigas/pilastras traseras de Cajas de Armas y adelantar los 4 cofres 32 cm para apertura 100% limpia!
    locker_new_pos = {
        "Sala1_ArmeroAleatorio_500pts": (0.0,   -523.0, 0.0),  # Muro Norte Y=-640 -> holgura amplia de 117 cm!
        "Sala2_ArmeroAleatorio_500pts": (2200.0, 623.0, 0.0),  # Muro Sur   Y=+740
        "Sala3_ArmeroAleatorio_500pts": (4500.0,-723.0, 0.0),  # Muro Norte Y=-840
        "Sala4_ArmeroAleatorio_500pts": (6700.0, 583.0, 0.0),  # Muro Sur   Y=+700
    }
    pilaster_shifts = {
        # Mover las vigas centrales que estaban justo detras de las Cajas de Armas y de las nuevas Maquinas Mejoradoras!
        "Decor_S2_PilS_2": 2015.0,
        "Decor_S3_PilN_2": 4315.0,
        "Decor_S3_PilS_2": 4315.0,
        "Decor_S4_PilS_2": 6515.0,
        "Decor_S4_PilN_2": 6515.0,
    }

    for act in list(actor_sub.get_all_level_actors()):
        if not act:
            continue
        try:
            lbl = str(act.get_actor_label())
        except Exception:
            lbl = ""

        if lbl in locker_new_pos:
            nx, ny, nz = locker_new_pos[lbl]
            act.set_actor_location(unreal.Vector(nx, ny, nz), False, False)
        elif lbl in pilaster_shifts:
            cur_l = act.get_actor_location()
            act.set_mobility(unreal.ComponentMobility.MOVABLE)
            act.set_actor_location(unreal.Vector(pilaster_shifts[lbl], cur_l.y, cur_l.z), False, False)
        elif lbl == "Decor_S3_Theme_12":
            # ServerRack derecho en Sala 3 -> abrir hueco central limpio en (4500, +712) para Maquina 3000 PTS
            act.set_mobility(unreal.ComponentMobility.MOVABLE)
            act.set_actor_location(unreal.Vector(4710.0, 735.0, 0.0), False, False)
        elif lbl == "Decor_S3_Theme_13":
            # ServerRack izquierdo en Sala 3
            act.set_mobility(unreal.ComponentMobility.MOVABLE)
            act.set_actor_location(unreal.Vector(4290.0, 735.0, 0.0), False, False)
        elif lbl == "Decor_S4_Theme_8":
            # Jaula decorativa que ocupaba (6700, -540) -> mover a esquina libre (6035, 485) para dejar (6700, -572) a Maquina 3000 PTS
            act.set_mobility(unreal.ComponentMobility.MOVABLE)
            act.set_actor_location(unreal.Vector(6035.0, 485.0, 0.0), False, False)

    # 2. Colocar Maquinas Mejoradoras de Armas [3000 PTS] en Sala 3 (Sur) y Sala 4 (Norte)
    upgrade_placements = [
        # (room_idx, x, y, yaw, wall_face_y, inward_sign)
        (3, 4500.0,  712.0, -90.0,  820.0, -1.0),
        (4, 6700.0, -572.0,  90.0, -680.0,  1.0),
    ]
    for r_idx, ux, uy, uyaw, wall_y, in_s in upgrade_placements:
        u_folder = f"Zompick_Map/Sala_{r_idx}"
        d_folder = f"Zompick_Map/Sala_{r_idx}/Decor"
        if sm_upgrade:
            ua = v2_setup._spawn_prop(
                sm_upgrade, f"UpgradeMachine_S{r_idx}", u_folder,
                (ux, uy, 0.0), yaw=uyaw, scale=(1.0, 1.0, 1.0), collision="BlockAll"
            )
            if ua:
                ua.set_mobility(unreal.ComponentMobility.MOVABLE)
                ua.set_editor_property("tags", [
                    unreal.Name("ZompickUpgradeMachine"),
                    unreal.Name(f"Room:{r_idx}"),
                    unreal.Name("Cost:3000"),
                ])
        if sm_hazard and mi_bio_glow:
            upad = v2_setup._spawn_prop(
                sm_hazard, f"UpgradePad_S{r_idx}", d_folder,
                (ux, uy + in_s * 95.0, 0.4), yaw=uyaw, scale=(0.85, 0.72, 1.0), collision="NoCollision"
            )
            if upad:
                smc_p = upad.get_editor_property("static_mesh_component")
                if smc_p:
                    smc_p.set_material(0, mi_bio_glow)

        v2_setup._spawn_light(
            f"UpgradeLight_S{r_idx}", d_folder,
            (ux, uy + in_s * 42.0, 155.0),
            intensity=6.8, radius=540.0, color=(56, 232, 255)
        )

        frame_y = wall_y + in_s * 38.0
        txt_y = frame_y + in_s * 6.5
        if sm_sign_frame:
            sf = v2_setup._spawn_prop(
                sm_sign_frame, f"Cartel3D_Sala{r_idx}_Upgrade_Marco",
                "Zompick_Map/Carteles3D", (ux, frame_y, 262.0), yaw=uyaw, scale=(1.08, 1.08, 1.0), collision="NoCollision"
            )
            if sf and mi_bio_glow:
                smc_sf = sf.get_editor_property("static_mesh_component")
                if smc_sf:
                    smc_sf.set_material(0, mi_bio_glow)

        v2_setup._spawn_3d_sign(
            f"Cartel3D_Sala{r_idx}_Upgrade_Titulo", "Zompick_Map/Carteles3D",
            (ux, txt_y, 276.0), uyaw, "MEJORA DE ARMA [3000 PTS]", 15.5, (64, 242, 255)
        )
        v2_setup._spawn_3d_sign(
            f"Cartel3D_Sala{r_idx}_Upgrade_Info", "Zompick_Map/Carteles3D",
            (ux, txt_y, 246.0), uyaw, "[E] Nueva Skin Elite + Plus Daño", 11.0, (255, 218, 86)
        )

    # Actor pooled para mostrar el arma mejorada girando sobre la cuna de plasma al forjar!
    udisp = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(-650.0, -480.0, -750.0), unreal.Rotator(0.0, 0.0, 0.0))
    if udisp:
        udisp.set_actor_label("Pool_UpgradeDisplayWeapon")
        udisp.set_folder_path("Zompick_Map/RuntimePools")
        udisp.set_mobility(unreal.ComponentMobility.MOVABLE)
        udisp.set_editor_property("tags", [unreal.Name("ZompickUpgradeDisplay")])
        smc_u = udisp.get_editor_property("static_mesh_component")
        if smc_u:
            smc_u.set_mobility(unreal.ComponentMobility.MOVABLE)
            if sm_rifle:
                smc_u.set_static_mesh(sm_rifle)
            smc_u.set_collision_profile_name("NoCollision")
        udisp.set_actor_hidden_in_game(True)

    unreal.EditorLevelLibrary.save_current_level()
    zlog("[Lvl_FirstPerson] Vigas tras Cajas de Armas corregidas + 2 Maquinas Mejoradoras (3000 PTS) guardadas en Salas 3 y 4.")


def run_all():
    zlog = globals().get("zlog", unreal.log)
    zlog("=== [PASO 1/4] Importando Texturas Skin Pack-a-Punch 2K, Emblema y SFX Limpios ===")
    _import_upgrade_textures_and_sfx(zlog)

    zlog("=== [PASO 2/4] Recompilando Materiales PBR (MI_Weapon_PackAPunch_Body/Gold) ===")
    v3_setup.step_v3_materials(zlog_fn=zlog)

    zlog("=== [PASO 3/4] Importando Modelo 3D SM_Prop_UpgradeMachine.fbx ===")
    v2_setup.step_models(["SM_Prop_UpgradeMachine"], zlog_fn=zlog)

    zlog("=== [PASO 4/4] Corrigiendo Vigas de Cofres y Colocando Maquinas de 3000 PTS en Salas 3 y 4 ===")
    _update_level_lockers_and_upgrade_machines(zlog)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

    try:
        import zompick_runtime
        importlib.reload(zompick_runtime)
        zompick_runtime.register_runtime()
    except Exception:
        pass

    rep_path = os.path.join(BUILDER_DIR, ".cmd_queue", "step23_report.txt")
    os.makedirs(os.path.dirname(rep_path), exist_ok=True)
    with open(rep_path, "w", encoding="utf-8") as rf:
        rf.write("STEP23_OK\n")
    zlog("=== PASO 23 APLICADO Y GUARDADO EXITOSAMENTE EN UNREAL ENGINE 5.7 ===")


if __name__ == "__main__":
    run_all()
