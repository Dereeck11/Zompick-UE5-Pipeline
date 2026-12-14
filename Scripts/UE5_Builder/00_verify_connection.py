# -*- coding: utf-8 -*-
import unreal

def verify_and_inspect():
    editor_sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = editor_sub.get_editor_world()
    unreal.log(f"=== CONEXION EXITOSA CON UNREAL ENGINE 5.7 ===")
    unreal.log(f"Mundo actual cargado: {world.get_name()} ({world.get_path_name()})")

    actors = actor_sub.get_all_level_actors()
    unreal.log(f"Total de actores en el nivel actual: {len(actors)}")
    for idx, act in enumerate(actors[:30]):
        unreal.log(f"  [{idx+1}] {act.get_actor_label()} ({act.get_class().get_name()})")

    # Inspeccionar assets existentes en /Game
    asset_reg = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = asset_reg.get_assets_by_path('/Game', recursive=True)
    unreal.log(f"Total de assets en /Game: {len(assets)}")
    for a in assets:
        pkg = str(a.package_name)
        if any(k in pkg for k in ['FirstPerson', 'Input', 'LevelPrototyping', 'Characters']):
            if ' __External' not in pkg and '__External' not in pkg:
                unreal.log(f"  ASSET: {pkg} [{a.asset_class_path.asset_name}]")

verify_and_inspect()
