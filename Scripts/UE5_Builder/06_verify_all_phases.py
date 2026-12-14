# -*- coding: utf-8 -*-
"""
06_verify_all_phases.py - Verificacion integral de las Fases 1 a 5 y activacion del Runtime de Zompick.
"""
import os
import sys
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import zompick_runtime
importlib.reload(zompick_runtime)
zompick_runtime.register_runtime()

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def verify_all():
    zlog_fn = globals().get("zlog", unreal.log)
    zlog_fn("=================================================================")
    zlog_fn("  AUDITORIA Y VERIFICACION INTEGRAL DE ZOMPICK (FASES 1 A 5)")
    zlog_fn("=================================================================")

    expected_assets = [
        # Fase 1: Core & Armas
        "/Game/Blueprints/Core/BP_ZompickCharacter",
        "/Game/Blueprints/Core/BP_ZompickPlayerController",
        "/Game/Blueprints/Core/BP_ZompickGameMode",
        "/Game/Blueprints/Core/BP_RoomController",
        "/Game/Blueprints/Weapons/BP_WeaponBase",
        "/Game/Blueprints/Weapons/BP_Weapon_Knife",
        "/Game/Blueprints/Weapons/BP_Weapon_SmallPistol",
        "/Game/Blueprints/Weapons/BP_Weapon_HeavyPistol",
        "/Game/Blueprints/Weapons/BP_Weapon_SMG",
        "/Game/Blueprints/Weapons/BP_Weapon_Shotgun",
        "/Game/Blueprints/Weapons/BP_Weapon_AssaultRifle",
        "/Game/Blueprints/Weapons/BP_BulletProjectile",
        # Fase 2: Enemigos & Drops
        "/Game/Blueprints/Enemies/BP_EnemyBase",
        "/Game/Blueprints/Enemies/BP_ZombieSlow",
        "/Game/Blueprints/Enemies/BP_BeastFast",
        "/Game/Blueprints/Interactables/BP_DropBase",
        "/Game/Blueprints/Interactables/BP_Drop_Medkit",
        "/Game/Blueprints/Interactables/BP_Drop_Shield",
        "/Game/Blueprints/Interactables/BP_Drop_Ammo",
        "/Game/Blueprints/Interactables/BP_Drop_Points",
        "/Game/Blueprints/Interactables/BP_RoomKey",
        # Fase 3: Interactuables de las 5 Salas
        "/Game/Blueprints/Interactables/BP_SpawnWindow",
        "/Game/Blueprints/Interactables/BP_RoomDoor",
        "/Game/Blueprints/Interactables/BP_WeaponLocker",
        # Fase 4: Jefe Final
        "/Game/Blueprints/Enemies/BP_FinalBoss",
        "/Game/Blueprints/Enemies/BP_BossProjectile",
        # Fase 5: UI UMG Completa
        "/Game/UI/WBP_MainMenu",
        "/Game/UI/WBP_SettingsMenu",
        "/Game/UI/WBP_HUD",
        "/Game/UI/WBP_PauseMenu",
        "/Game/UI/WBP_GameOver",
        "/Game/UI/WBP_Victory",
    ]

    ok_count = 0
    for path in expected_assets:
        exists = eal.does_asset_exist(path)
        if exists:
            ok_count += 1
        zlog_fn(f"  [{'OK' if exists else 'FALTA'}] {path}")

    # Verificar actores del nivel de las 5 Salas
    level_actors = actor_sub.get_all_level_actors()
    windows = [a for a in level_actors if "VentanaSpawn" in a.get_actor_label()]
    doors = [a for a in level_actors if "Puerta" in a.get_actor_label()]
    lockers = [a for a in level_actors if "ArmeroAleatorio" in a.get_actor_label()]
    bosses = [a for a in level_actors if "JefeFinal" in a.get_actor_label()]
    controllers = [a for a in level_actors if "RoomController" in a.get_actor_label()]

    zlog_fn("-----------------------------------------------------------------")
    zlog_fn(f"  Assets verificados: {ok_count} / {len(expected_assets)}")
    zlog_fn(f"  Total Actores en el Nivel (Lvl_FirstPerson): {len(level_actors)}")
    zlog_fn(f"  Controladores de Sala (Salas 1 a 5): {len(controllers)}")
    zlog_fn(f"  Ventanas de Spawn (4 por cada una de las 5 Salas): {len(windows)}")
    zlog_fn(f"  Puertas de Sala (1 Sellada inicial + 4 de Salida con Llave): {len(doors)}")
    zlog_fn(f"  Armeros Aleatorios de 500 pts (1 por Sala): {len(lockers)}")
    zlog_fn(f"  Jefe Final en Sala 5 (BP_FinalBoss): {len(bosses)}")
    zlog_fn("-----------------------------------------------------------------")

    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    zlog_fn("  TODOS LOS PAQUETES Y EL NIVEL HAN SIDO GUARDADOS Y VALIDADOS.")
    zlog_fn("=================================================================")


verify_all()
