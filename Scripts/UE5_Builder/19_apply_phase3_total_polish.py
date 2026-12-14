# -*- coding: utf-8 -*-
"""
19_apply_phase3_total_polish.py
Integra en Unreal Engine 5.7 el Pulido Total de Fase 3 (13 Sistemas Esteticos + Game Feel AAA):
1. Importa texturas PBR 2K de Decals/Humo + 6 Texturas UI HD RGBA (Escudo Hexagonal de Pantalla, Scope Mil-Dot y Reticulas Dinamicas).
2. Compila las nuevas Material Instances 2K PBR (MI_Mat_Decal_BulletHole, MI_Mat_Decal_Scorch, MI_Mat_FX_Smoke, MI_Mat_FX_Ember, etc.).
3. Importa las 18 mallas 3D de Fase 3 (Cargadores moviles de rifle/pistola/escopeta, Decals de impacto/sangre/hollin, Humo volumetrico,
   Brasas del reactor, Fragmentos oseos de Headshot y los 9 Props de Narrativa Ambiental para las 5 Salas).
4. Actualiza in-place BP_ZompickCharacter (añade ReloadMagMesh_BlenderReady + mejora PlayerFlashlight con sombras suaves y dispersion volumetrica)
   y recompila todas las interfaces UMG (WBP_HUD con reticula dinamica de 4 pips + anillo escopeta + visor de escudo + banner de sector).
5. Configura Lvl_FirstPerson con PostProcessVolume maestro (ZompickMasterPPV), pools de Decals/Humo/Gore/Numeros de Daño 3D,
   los 9 tipos de Props Narrativos en las 5 Salas, enjambres de brasas incandescentes en Sala 5 y puntos de chispas/vapor!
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
import v2_setup
import v3_setup
import v3_ui_menus

importlib.reload(bu)
importlib.reload(v2_setup)
importlib.reload(v3_setup)
importlib.reload(v3_ui_menus)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


PHASE3_COMBAT_AND_FX_MODELS = [
    "SM_ReloadMag_Curved", "SM_ReloadMag_Pistol", "SM_ReloadShell_12G",
    "SM_Decal_BulletHole", "SM_Decal_BloodPool", "SM_Decal_ScorchMark",
    "SM_FX_SmokePuff", "SM_FX_EmberCluster", "SM_Prop_GoreChunk",
]

PHASE3_STORY_PROP_MODELS = [
    "SM_Story_OverturnedTable", "SM_Story_OldBookshelf",
    "SM_Story_WarehouseRack", "SM_Story_PalletStack",
    "SM_Story_BioCryoPod", "SM_Story_MedGurney",
    "SM_Story_TurbineGenerator", "SM_Story_CableSpool",
    "SM_Story_ReactorPylon",
]


def _update_character_and_ui(zlog):
    def lm(n):
        return eal.load_asset(f"/Game/Models/{n}")

    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
    if bp_char:
        cam_h, _ = bu.find_subobject_by_name(bp_char, "FirstPersonCamera")
        parent_cam = cam_h if cam_h is not None else bu.get_root_handle(bp_char)

        # 1. Componente 3D de Cargador Desmontable para animaciones reales de recarga!
        _, c_mag = bu.find_subobject_by_name(bp_char, "ReloadMagMesh_BlenderReady")
        if not c_mag:
            _, c_mag = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "ReloadMagMesh_BlenderReady", parent_cam)
        if c_mag:
            c_mag.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            if lm("SM_ReloadMag_Curved"):
                c_mag.set_editor_property("static_mesh", lm("SM_ReloadMag_Curved"))
            c_mag.set_editor_property("relative_location", unreal.Vector(34.0, 12.0, -24.0))
            c_mag.set_editor_property("relative_scale3d", unreal.Vector(0.92, 0.92, 0.92))
            c_mag.set_collision_profile_name("NoCollision")
            c_mag.set_editor_property("cast_shadow", False)
            c_mag.set_editor_property("visible", False)
            c_mag.set_editor_property("hidden_in_game", True)

        # 2. Linterna Tactica Volumetrica con Sombras Dinamicas Suaves y Haz de Niebla!
        _, c_fl = bu.find_subobject_by_name(bp_char, "PlayerFlashlight")
        if c_fl:
            c_fl.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            c_fl.set_editor_property("intensity", 24.0)
            c_fl.set_editor_property("attenuation_radius", 2450.0)
            c_fl.set_editor_property("inner_cone_angle", 14.0)
            c_fl.set_editor_property("outer_cone_angle", 29.0)
            c_fl.set_editor_property("cast_shadows", True)
            try:
                c_fl.set_editor_property("volumetric_scattering_intensity", 2.65)
            except Exception:
                pass
            try:
                c_fl.set_editor_property("light_color", unreal.Color(r=236, g=244, b=255, a=255))
            except Exception:
                pass

        bu.compile_and_save_bp(bp_char)

    v3_ui_menus.rebuild_all_v3_ui(zlog_fn=zlog)
    zlog("[Phase 3 Character & UI] BP_ZompickCharacter (Cargador 3D + Linterna Volumetrica con Sombras) y UI compilados.")


def _sync_phase3_level_actors(zlog):
    map_path = "/Game/FirstPerson/Lvl_FirstPerson"
    if not eal.does_asset_exist(map_path):
        zlog(f"[WARN] No existe {map_path}")
        return
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    ew = ues.get_editor_world() if ues else None
    if not ew or "Lvl_FirstPerson" not in ew.get_name():
        unreal.EditorLoadingAndSavingUtils.load_map(map_path)

    cleanup_prefixes = (
        "ZompickMasterPPV", "Pool_BulletHole_", "Pool_BloodPool_", "Pool_ScorchMark_",
        "Pool_SmokePuff_", "Pool_GoreChunk_", "Pool_DmgNum_",
        "StoryProp_", "AmbientEmber_", "EnvEmitter_",
    )
    cleanup_tags = {
        "ZompickMasterPPV", "ZompickPoolBulletHole", "ZompickPoolBloodPool", "ZompickPoolScorchMark",
        "ZompickPoolSmokePuff", "ZompickPoolGoreChunk", "ZompickPoolDmgNum",
        "ZompickStoryProp", "ZompickAmbientEmber", "ZompickSparkPoint", "ZompickSteamPoint",
    }
    removed = 0
    for act in list(actor_sub.get_all_level_actors()):
        if not act:
            continue
        lbl = str(act.get_actor_label())
        tgs = {str(t) for t in act.get_editor_property("tags")}
        if lbl.startswith(cleanup_prefixes) or (tgs & cleanup_tags):
            actor_sub.destroy_actor(act)
            removed += 1

    # 1. PostProcessVolume Maestro Unbound para Color Grading por Sala + Bloom + Aberracion Cromatica Dinamica
    ppv = actor_sub.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0.0, 0.0, 220.0), unreal.Rotator(0.0, 0.0, 0.0))
    if ppv:
        ppv.set_actor_label("ZompickMasterPPV")
        ppv.set_folder_path("Zompick_Map/Lighting_And_PostProcess")
        ppv.set_editor_property("unbound", True)
        ppv.set_editor_property("priority", 10.0)
        ppv.set_editor_property("blend_weight", 1.0)
        pps = ppv.get_editor_property("settings")
        for flag_name, val in (
            ("override_bloom_intensity", True),
            ("bloom_intensity", 0.88),
            ("override_vignette_intensity", True),
            ("vignette_intensity", 0.46),
            ("override_scene_fringe_intensity", True),
            ("scene_fringe_intensity", 0.14),
            ("override_white_temp", True),
            ("white_temp", 6000.0),
            ("override_color_saturation", True),
            ("override_color_contrast", True),
            ("override_color_gamma", True),
            ("override_color_gain", True),
        ):
            try:
                pps.set_editor_property(flag_name, val)
            except Exception:
                pass
        ppv.set_editor_property("settings", pps)
        ppv.set_editor_property("tags", [unreal.Name("ZompickMasterPPV")])

    # 2. Pools de Decals Persistentes (Balas, Charcos de Sangre, Crateres de Explosion), Humo Volumetrico y Gore
    def _spawn_sm_pool(prefix, tag_name, sm_name, count, row_y):
        sm = eal.load_asset(f"/Game/Models/{sm_name}")
        if not sm:
            return 0
        created = 0
        for i in range(count):
            loc = unreal.Vector(-950.0 + (i % 12) * 85.0, row_y - (i // 12) * 85.0, -880.0)
            a = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, loc, unreal.Rotator(0.0, 0.0, 0.0))
            if not a:
                continue
            a.set_actor_label(f"{prefix}_{i+1:02d}")
            a.set_folder_path("Zompick_Map/Pools_Phase3")
            smc = a.get_editor_property("static_mesh_component")
            if smc:
                smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
                smc.set_static_mesh(sm)
                smc.set_collision_profile_name("NoCollision")
                smc.set_editor_property("cast_shadow", False)
            a.set_editor_property("tags", [unreal.Name(tag_name)])
            a.set_actor_hidden_in_game(True)
            a.set_actor_enable_collision(False)
            created += 1
        return created

    n_bh = _spawn_sm_pool("Pool_BulletHole", "ZompickPoolBulletHole", "SM_Decal_BulletHole", 32, -1860.0)
    n_bp = _spawn_sm_pool("Pool_BloodPool",  "ZompickPoolBloodPool",  "SM_Decal_BloodPool",  24, -2080.0)
    n_sc = _spawn_sm_pool("Pool_ScorchMark", "ZompickPoolScorchMark", "SM_Decal_ScorchMark", 14, -2300.0)
    n_sm = _spawn_sm_pool("Pool_SmokePuff",  "ZompickPoolSmokePuff",  "SM_FX_SmokePuff",     28, -2520.0)
    n_gc = _spawn_sm_pool("Pool_GoreChunk",  "ZompickPoolGoreChunk",  "SM_Prop_GoreChunk",   18, -2740.0)

    # 3. Pool de Numeros de Daño Flotantes 3D (TextRenderActor orientados a la camara!)
    n_dn = 0
    for i in range(18):
        loc = unreal.Vector(-950.0 + (i % 10) * 90.0, -2960.0 - (i // 10) * 90.0, -880.0)
        ta = actor_sub.spawn_actor_from_class(unreal.TextRenderActor, loc, unreal.Rotator(0.0, 0.0, 0.0))
        if not ta:
            continue
        ta.set_actor_label(f"Pool_DmgNum_{i+1:02d}")
        ta.set_folder_path("Zompick_Map/Pools_Phase3")
        trc = ta.get_editor_property("text_render")
        if trc:
            trc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            trc.set_text(unreal.Text("-42"))
            trc.set_editor_property("world_size", 22.0)
            try:
                trc.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER)
            except Exception:
                pass
            try:
                trc.set_editor_property("vertical_alignment", unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)
            except Exception:
                pass
            trc.set_editor_property("cast_shadow", False)
        ta.set_editor_property("tags", [unreal.Name("ZompickPoolDmgNum")])
        ta.set_actor_hidden_in_game(True)
        ta.set_actor_enable_collision(False)
        n_dn += 1

    # 4. Colocacion estrategica de los Props de Narrativa Ambiental AAA en las 5 Salas (sin bloquear puertas ni spawns!)
    story_placements = [
        # Sala 1: Casa Abandonada (libreros destartalados en muros + mesas volcadas como cobertura tactica)
        (1, "SM_Story_OldBookshelf",     -680.0, -585.0, 0.0,   90.0),
        (1, "SM_Story_OldBookshelf",      560.0,  585.0, 0.0,  -90.0),
        (1, "SM_Story_OverturnedTable",  -190.0, -250.0, 0.0,   24.0),
        (1, "SM_Story_OverturnedTable",   360.0,  240.0, 0.0, -156.0),
        # Sala 2: Almacen en Cruz (racks pesados de acero + pilas de tarimas con lona militar)
        (2, "SM_Story_WarehouseRack",    1520.0, -665.0, 0.0,   90.0),
        (2, "SM_Story_WarehouseRack",    2860.0,  665.0, 0.0,  -90.0),
        (2, "SM_Story_PalletStack",      1560.0,  555.0, 0.0,  -26.0),
        (2, "SM_Story_PalletStack",      2840.0, -555.0, 0.0,  146.0),
        # Sala 3: BioLab Octogonal (capsulas criogenicas luminiscentes + camillas quirurgicas manchadas)
        (3, "SM_Story_BioCryoPod",       4180.0, -685.0, 0.0,   90.0),
        (3, "SM_Story_BioCryoPod",       4820.0,  685.0, 0.0,  -90.0),
        (3, "SM_Story_MedGurney",        4120.0,  310.0, 0.0,  -32.0),
        (3, "SM_Story_MedGurney",        4880.0, -310.0, 0.0,  148.0),
        # Sala 4: Tunel Hexagonal de Turbinas (generadores de bobina de cobre + carretes gigantes de cable)
        (4, "SM_Story_TurbineGenerator", 6180.0, -560.0, 0.0,    0.0),
        (4, "SM_Story_TurbineGenerator", 7220.0,  560.0, 0.0,  180.0),
        (4, "SM_Story_CableSpool",       6220.0,  535.0, 0.0,   35.0),
        (4, "SM_Story_CableSpool",       7180.0, -535.0, 0.0,  -40.0),
        # Sala 5: Rotonda del Reactor OMEGA-09 (4 pilones termicos gigantes de contencion carmesi)
        (5, "SM_Story_ReactorPylon",     8350.0, -820.0, 0.0,   35.0),
        (5, "SM_Story_ReactorPylon",     8350.0,  820.0, 0.0,  -35.0),
        (5, "SM_Story_ReactorPylon",     9720.0, -840.0, 0.0,  145.0),
        (5, "SM_Story_ReactorPylon",     9720.0,  840.0, 0.0, -145.0),
    ]
    n_story = 0
    for idx_s, (r_idx, sm_name, sx, sy, sz, syaw) in enumerate(story_placements, start=1):
        sm_p = eal.load_asset(f"/Game/Models/{sm_name}")
        if not sm_p:
            continue
        sp_act = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(sx, sy, sz), unreal.Rotator(0.0, 0.0, syaw))
        if not sp_act:
            continue
        sp_act.set_actor_label(f"StoryProp_R{r_idx}_{sm_name.replace('SM_Story_', '')}_{idx_s:02d}")
        sp_act.set_folder_path(f"Zompick_Map/Room_{r_idx}_StoryProps")
        smc = sp_act.get_editor_property("static_mesh_component")
        if smc:
            smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            smc.set_static_mesh(sm_p)
            smc.set_collision_profile_name("BlockAll")
            smc.set_editor_property("cast_shadow", True)
        sp_act.set_editor_property("tags", [unreal.Name("ZompickStoryProp"), unreal.Name(f"Room:{r_idx}")])
        n_story += 1

    # 5. Brasas Volcanicas Ascendentes en Sala 5 (SM_FX_EmberCluster) + Emisores Ambientales de Chispas/Vapor
    sm_ember = eal.load_asset("/Game/Models/SM_FX_EmberCluster")
    ember_coords = [
        (8280.0, -520.0,  40.0), (8280.0,  520.0, 120.0),
        (8780.0, -780.0, 190.0), (8780.0,  780.0,  80.0),
        (9150.0, -440.0, 260.0), (9150.0,  440.0, 140.0),
        (9580.0, -720.0,  95.0), (9580.0,  720.0, 220.0),
        (10020.0, -380.0, 160.0), (10020.0, 380.0, 65.0),
    ]
    n_emb = 0
    if sm_ember:
        for idx_e, (ex, ey, ez) in enumerate(ember_coords, start=1):
            ea = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(ex, ey, ez), unreal.Rotator(0.0, 0.0, idx_e * 37.0))
            if not ea:
                continue
            ea.set_actor_label(f"AmbientEmber_R5_{idx_e:02d}")
            ea.set_folder_path("Zompick_Map/Room_5_StoryProps")
            smc = ea.get_editor_property("static_mesh_component")
            if smc:
                smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
                smc.set_static_mesh(sm_ember)
                smc.set_collision_profile_name("NoCollision")
                smc.set_editor_property("cast_shadow", False)
            ea.set_editor_property("tags", [unreal.Name("ZompickAmbientEmber")])
            n_emb += 1

    env_emitters = [
        # Chispas electricas de techo en Salas 2 y 4
        ("ZompickSparkPoint", 2, 1850.0, -320.0, 515.0),
        ("ZompickSparkPoint", 2, 2550.0,  340.0, 515.0),
        ("ZompickSparkPoint", 4, 6350.0, -290.0, 535.0),
        ("ZompickSparkPoint", 4, 7050.0,  290.0, 535.0),
        # Fugas de vapor a presion en tuberias de Salas 2, 3 y 4
        ("ZompickSteamPoint", 2, 2200.0, -690.0, 185.0),
        ("ZompickSteamPoint", 3, 4500.0, -790.0, 175.0),
        ("ZompickSteamPoint", 3, 4500.0,  790.0, 175.0),
        ("ZompickSteamPoint", 4, 6700.0, -650.0, 195.0),
        ("ZompickSteamPoint", 4, 6700.0,  650.0, 195.0),
    ]
    for idx_em, (etag, r_idx, ex, ey, ez) in enumerate(env_emitters, start=1):
        em_a = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(ex, ey, ez), unreal.Rotator(0.0, 0.0, 0.0))
        if not em_a:
            continue
        em_a.set_actor_label(f"EnvEmitter_R{r_idx}_{etag.replace('Zompick', '')}_{idx_em:02d}")
        em_a.set_folder_path(f"Zompick_Map/Room_{r_idx}_StoryProps")
        smc_em = em_a.get_editor_property("static_mesh_component")
        if smc_em:
            smc_em.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            smc_em.set_collision_profile_name("NoCollision")
            smc_em.set_editor_property("cast_shadow", False)
        em_a.set_editor_property("tags", [unreal.Name(etag), unreal.Name(f"Room:{r_idx}")])
        em_a.set_actor_hidden_in_game(True)
        em_a.set_actor_enable_collision(False)

    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    zlog(
        f"[Lvl_FirstPerson Fase 3] PPV Maestro + Pools (BulletHoles={n_bh}, BloodPools={n_bp}, Scorch={n_sc}, "
        f"Smoke={n_sm}, Gore={n_gc}, DmgNums={n_dn}) + StoryProps={n_story} + Embers={n_emb} guardados (limpios={removed})."
    )


def run_all():
    zlog = unreal.log
    already_imported = (
        eal.does_asset_exist("/Game/Textures/T_UI_ScopeOverlay")
        and eal.does_asset_exist("/Game/Materials/MI_Mat_Decal_BulletHole")
        and all(eal.does_asset_exist(f"/Game/Models/{m}") for m in PHASE3_COMBAT_AND_FX_MODELS + PHASE3_STORY_PROP_MODELS)
    )
    if not already_imported:
        zlog("=== [FASE 3 AAA 1/5] Importando Texturas PBR 2K de Decals/Humo y UI HD de Reticulas/Escudo ===")
        v3_setup.step_v3_textures_and_audio(zlog_fn=zlog)

        zlog("=== [FASE 3 AAA 2/5] Compilando Material Instances 2K PBR de Decals, Humo, Brasas y Props ===")
        v2_setup.step_materials_missing(zlog_fn=zlog)
        v3_setup.step_v3_materials(zlog_fn=zlog)

        zlog(f"=== [FASE 3 AAA 3/5] Importando {len(PHASE3_COMBAT_AND_FX_MODELS)} Mallas de Cargadores, Decals, Humo y Gore ===")
        v2_setup.step_models(PHASE3_COMBAT_AND_FX_MODELS, zlog_fn=zlog)

        zlog(f"=== [FASE 3 AAA 4/5] Importando {len(PHASE3_STORY_PROP_MODELS)} Mallas de Props de Narrativa Ambiental ===")
        v2_setup.step_models(PHASE3_STORY_PROP_MODELS, zlog_fn=zlog)
    else:
        zlog("=== [FASE 3 AAA 1-4/5] Texturas, Materiales y 18 Mallas Fase 3 ya importados y verificados en /Game/ ===")

    zlog("=== [FASE 3 AAA 5/5] Actualizando Personaje, HUD Dinamico, PostProcessVolume, Pools y Props en Lvl_FirstPerson ===")
    _update_character_and_ui(zlog)
    _sync_phase3_level_actors(zlog)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    zlog("=== INTEGRACION FASE 3 PULIDO TOTAL AAA COMPLETADA Y GUARDADA EXITOSAMENTE ===")


if __name__ == "__main__":
    run_all()
