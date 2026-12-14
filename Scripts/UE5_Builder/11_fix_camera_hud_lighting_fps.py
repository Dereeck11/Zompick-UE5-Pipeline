# -*- coding: utf-8 -*-
"""
11_fix_camera_hud_lighting_fps.py
Version ligera para Intel Iris Xe (sin renderizado masivo de miniaturas en 1 frame para evitar TDR D3D11):
1. Camara FPS despejada: Oculta SM_PlayerCharacter en 1ra persona (OwnerNoSee=True y HiddenInGame=True)
   y posiciona SM_FirstPersonArms + Armas en la esquina inferior derecha (RelativeLocation=(28, 14, -26),
   escala 0.42) sin tapar el centro de la mira [+].
2. Cero brillo neon emisivo: PostProcessVolume con AutoExposure bloqueado (MinBrightness=1.0, MaxBrightness=1.0,
   BloomIntensity=0.1) y luces secundarias sin sombras ni deslumbramiento.
3. Elimina duplicacion de WBP_HUD y WBP_GameOver: Elimina WidgetComponents duplicados (Widget, Widget1)
   y configura una unica instancia en Viewport.
4. Optimizacion a 60 FPS para Intel Iris Xe: Aplica sg.ShadowQuality 1, sg.GlobalIlluminationQuality 0,
   sg.ReflectionQuality 0, r.Lumen.DiffuseIndirect.Allow 0 y desactiva sombras dinamicas en luces secundarias.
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
importlib.reload(bu)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mel = unreal.MaterialEditingLibrary
sub_sys = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
sub_lib = unreal.SubobjectDataBlueprintFunctionLibrary


def apply_fixes():
    zlog_fn = globals().get("zlog", unreal.log)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if les and les.is_in_play_in_editor():
        les.editor_request_end_play()

    zlog_fn("=================================================================")
    zlog_fn("  EJECUTANDO CORRECCION VISUAL, CAMARA FPS, HUD UNICO Y 60 FPS")
    zlog_fn("=================================================================")

    editor_world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

    # 1. OPTIMIZACION DE RENDIMIENTO A 60 FPS (INTEL IRIS XE)
    cvars_60fps = [
        "sg.ShadowQuality 1",
        "sg.GlobalIlluminationQuality 0",
        "sg.ReflectionQuality 0",
        "sg.PostProcessQuality 1",
        "sg.EffectsQuality 1",
        "sg.ShadingQuality 1",
        "sg.ViewDistanceQuality 1",
        "r.Lumen.DiffuseIndirect.Allow 0",
        "r.DynamicGlobalIlluminationMethod 0",
        "r.ReflectionMethod 2",
        "r.Shadow.Virtual.Enable 0",
        "r.RayTracing 0",
        "r.ScreenPercentage 85",
        "r.BloomQuality 1",
        "t.MaxFPS 60",
    ]
    for cmd in cvars_60fps:
        try:
            unreal.SystemLibrary.execute_console_command(editor_world, cmd)
        except Exception:
            pass

    try:
        gus = unreal.GameUserSettings.get_game_user_settings()
        gus.set_shadow_quality(1)
        gus.set_global_illumination_quality(0)
        gus.set_reflection_quality(0)
        gus.set_post_processing_quality(1)
        gus.set_visual_effect_quality(1)
        gus.set_shading_quality(1)
        gus.apply_settings(False)
    except Exception:
        pass
    zlog_fn("[60 FPS] Scalability Settings configurados en Low/Medium para Intel Iris Xe.")

    # 2. ACTUALIZAR PARAMETROS DE MATERIALES EN MEMORIA (SIN FORZAR 44 THUMBNAIL RENDERS EN 1 FRAME)
    natural_materials = {
        "MI_Mat_Steel_Worn":       ((0.22, 0.24, 0.26, 1.0), 0.45, 0.70),
        "MI_Mat_Steel_Dark":       ((0.10, 0.11, 0.13, 1.0), 0.50, 0.72),
        "MI_Mat_Black_Matte":      ((0.04, 0.04, 0.05, 1.0), 0.05, 0.85),
        "MI_Mat_Wood_Dark":        ((0.16, 0.10, 0.06, 1.0), 0.02, 0.80),
        "MI_Mat_Leather_Brown":    ((0.13, 0.08, 0.05, 1.0), 0.04, 0.78),
        "MI_Mat_Olive_Drab":       ((0.12, 0.16, 0.10, 1.0), 0.04, 0.78),
        "MI_Mat_Charcoal_Cloth":   ((0.08, 0.09, 0.10, 1.0), 0.02, 0.82),
        "MI_Mat_Concrete_Stone":   ((0.24, 0.25, 0.26, 1.0), 0.02, 0.85),
        "MI_Mat_Earth_Muted":      ((0.19, 0.16, 0.13, 1.0), 0.02, 0.82),
        "MI_Mat_Zombie_Skin":      ((0.24, 0.28, 0.22, 1.0), 0.02, 0.78),
        "MI_Mat_Zombie_Rags":      ((0.16, 0.15, 0.13, 1.0), 0.02, 0.85),
        "MI_Mat_Beast_FurDark":    ((0.12, 0.09, 0.07, 1.0), 0.04, 0.80),
        "MI_Mat_Boss_Iron":        ((0.10, 0.10, 0.12, 1.0), 0.55, 0.68),
        "MI_Mat_Boss_RustRed":     ((0.25, 0.09, 0.07, 1.0), 0.25, 0.75),
        "MI_Mat_Brass_Aged":       ((0.36, 0.28, 0.14, 1.0), 0.50, 0.68),
        "MI_Mat_Skin_Tactical":    ((0.35, 0.26, 0.20, 1.0), 0.02, 0.78),
        "MI_Zompick_Floor":        ((0.16, 0.17, 0.18, 1.0), 0.02, 0.85),
        "MI_Zompick_Wall":         ((0.23, 0.24, 0.25, 1.0), 0.02, 0.86),
        "MI_Zompick_Ceiling":      ((0.13, 0.14, 0.15, 1.0), 0.02, 0.86),
        "MI_Zompick_BossFloor":    ((0.15, 0.14, 0.14, 1.0), 0.04, 0.84),
        "MI_BossArena_Pillar":     ((0.20, 0.21, 0.22, 1.0), 0.04, 0.85),
    }
    for mi_name, (col, met, rough) in natural_materials.items():
        mi = eal.load_asset(f"/Game/Materials/{mi_name}")
        if mi:
            mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(*col))
            mel.set_material_instance_scalar_parameter_value(mi, "Metallic", float(met))
            mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(rough))
            mel.set_material_instance_vector_parameter_value(mi, "EmissiveColor", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))

    # 3. POSTPROCESSVOLUME CON AUTO-EXPOSURE BLOQUEADO (Min=1.0, Max=1.0, Bloom=0.1)
    ppv = None
    for act in actor_sub.get_all_level_actors():
        if act.get_class().get_name() == "PostProcessVolume":
            ppv = act
            break
    if not ppv:
        ppv = actor_sub.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        ppv.set_actor_label("Zompick_PostProcessVolume")
        ppv.set_folder_path("Zompick_Map")

    if ppv:
        try:
            ppv.set_editor_property("unbound", True)
            settings = ppv.get_editor_property("settings")
            settings.set_editor_property("override_auto_exposure_method", True)
            settings.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
            settings.set_editor_property("override_auto_exposure_bias", True)
            settings.set_editor_property("auto_exposure_bias", 10.0)
            settings.set_editor_property("override_auto_exposure_min_brightness", True)
            settings.set_editor_property("auto_exposure_min_brightness", 1.0)
            settings.set_editor_property("override_auto_exposure_max_brightness", True)
            settings.set_editor_property("auto_exposure_max_brightness", 1.0)
            settings.set_editor_property("override_bloom_intensity", True)
            settings.set_editor_property("bloom_intensity", 0.1)
            ppv.set_editor_property("settings", settings)
        except Exception as e:
            zlog_fn(f"PostProcessVolume warning: {e}")

    for act in actor_sub.get_all_level_actors():
        cname = act.get_class().get_name()
        if cname == "DirectionalLight":
            for lc in act.get_components_by_class(unreal.DirectionalLightComponent):
                lc.set_intensity(3.0)
        elif cname == "SkyLight":
            for slc in act.get_components_by_class(unreal.SkyLightComponent):
                slc.set_intensity(1.0)

    # 4. ARREGLAR CAMARA FPS, BRAZOS/CUERPO Y ELIMINAR WIDGETS DUPLICADOS EN BP_ZompickCharacter
    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
    if bp_char:
        handles = sub_sys.k2_gather_subobject_data_for_blueprint(bp_char)
        root_h = bu.get_root_handle(bp_char)
        for h in handles:
            data = sub_lib.get_data(h)
            disp = str(sub_lib.get_display_name(data))
            if disp in ("Widget", "Widget1"):
                try:
                    sub_sys.delete_subobject(root_h, h, bp_char)
                except Exception:
                    pass

        cdo_char = unreal.get_default_object(bp_char.generated_class())
        skm0 = cdo_char.get_editor_property("mesh")
        if skm0:
            skm0.set_editor_property("visible", False)
            skm0.set_editor_property("hidden_in_game", True)
            skm0.set_editor_property("owner_no_see", True)

        for hide_comp_name in ["FirstPersonMesh", "PlayerSuitMesh_BlenderReady", "ShieldAuraMesh_BlenderReady"]:
            _, hc = bu.find_subobject_by_name(bp_char, hide_comp_name)
            if hc:
                hc.set_editor_property("visible", False)
                hc.set_editor_property("hidden_in_game", True)
                hc.set_editor_property("owner_no_see", True)

        fp_loc = unreal.Vector(28.0, 14.0, -26.0)
        fp_scale = unreal.Vector(0.42, 0.42, 0.42)

        _, comp_fparms = bu.find_subobject_by_name(bp_char, "FirstPersonArmsMesh_BlenderReady")
        if comp_fparms:
            comp_fparms.set_editor_property("relative_location", fp_loc)
            comp_fparms.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
            comp_fparms.set_editor_property("relative_scale3d", fp_scale)
            comp_fparms.set_editor_property("cast_shadow", False)
            comp_fparms.set_editor_property("visible", True)
            comp_fparms.set_editor_property("hidden_in_game", False)

        _, comp_knife = bu.find_subobject_by_name(bp_char, "WeaponSlot1_KnifeMesh_BlenderReady")
        if comp_knife:
            comp_knife.set_editor_property("relative_location", fp_loc)
            comp_knife.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
            comp_knife.set_editor_property("relative_scale3d", fp_scale)
            comp_knife.set_editor_property("cast_shadow", False)
            comp_knife.set_editor_property("visible", False)

        _, comp_gun = bu.find_subobject_by_name(bp_char, "WeaponSlot2_GunMesh_BlenderReady")
        if comp_gun:
            comp_gun.set_editor_property("relative_location", fp_loc)
            comp_gun.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
            comp_gun.set_editor_property("relative_scale3d", fp_scale)
            comp_gun.set_editor_property("cast_shadow", False)
            comp_gun.set_editor_property("visible", True)

        for l_name in ["MuzzleFlashLight", "ShieldAuraLight"]:
            _, lc = bu.find_subobject_by_name(bp_char, l_name)
            if lc:
                lc.set_editor_property("cast_shadows", False)
                lc.set_editor_property("intensity", 0.0)

        bu.compile_and_save_bp(bp_char)
        zlog_fn("[BP_ZompickCharacter] Camara FPS despejada, brazos/arma en (28, 14, -26) escala 0.42 y HUD unico configurado.")

    # 5. DESACTIVAR SOMBRAS DINAMICAS Y EXCESO DE LUZ EN ACTORES DEL NIVEL
    for act in actor_sub.get_all_level_actors():
        lbl = act.get_actor_label()
        for pl in act.get_components_by_class(unreal.PointLightComponent):
            pl.set_cast_shadows(False)
            if "Pool_Enemy_" in lbl:
                pl.set_intensity(0.0)
                pl.set_visibility(False, False)
            else:
                pl.set_intensity(140.0)
                pl.set_attenuation_radius(210.0)

    import zompick_runtime
    importlib.reload(zompick_runtime)
    zompick_runtime.register_runtime()

    unreal.EditorLevelLibrary.save_current_level()
    zlog_fn("=================================================================")
    zlog_fn("  CORRECCION VISUAL, CAMARA FPS Y OPTIMIZACION 60 FPS COMPLETADA")
    zlog_fn("=================================================================")


apply_fixes()
