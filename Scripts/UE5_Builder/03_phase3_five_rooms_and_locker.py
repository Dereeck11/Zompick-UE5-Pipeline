# -*- coding: utf-8 -*-
"""
FASE 3: Arquitectura Modular de las 5 Salas Conectadas, 4 Ventanas de Spawn por Sala,
Puertas de Entrada (Selladas) y Salida (Bloqueadas por Llave), Estado de Congelamiento
para Salas Inactivas y Armero Aleatorio (Locker de 500 puntos).
"""
import os
import sys
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

# Recargar init_unreal para actualizar el File Bridge con ACK inmediato
init_py = os.path.join(PROJECT_DIR, "Content", "Python", "init_unreal.py")
if os.path.exists(init_py):
    with open(init_py, "r", encoding="utf-8") as f:
        exec(compile(f.read(), init_py, "exec"), globals())

import ue_blueprint_utils as bu
importlib.reload(bu)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def spawn_box_mesh(label, folder, loc, scale, mat, sm_cube, tags=None, collision=True):
    act = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
    act.set_actor_label(label)
    act.set_folder_path(folder)
    act.set_mobility(unreal.ComponentMobility.MOVABLE)
    smc = act.get_editor_property("static_mesh_component")
    smc.set_editor_property("static_mesh", sm_cube)
    act.set_actor_scale3d(unreal.Vector(*scale))
    if mat:
        smc.set_material(0, mat)
    if not collision:
        smc.set_collision_profile_name("NoCollision")
    if tags:
        act.set_editor_property("tags", [unreal.Name(t) for t in tags])
    return act


def build_phase_3():
    zlog_fn = globals().get("zlog", unreal.log)
    zlog_fn("=================================================================")
    zlog_fn("  INICIANDO FASE 3: ARQUITECTURA DE 5 SALAS, PUERTAS Y ARMERO")
    zlog_fn("=================================================================")

    # 1. Crear Materiales de Arquitectura, Puertas, Ventanas y Armero
    mat_floor = bu.create_material_instance("/Game/Materials", "MI_Zompick_Floor", (0.14, 0.16, 0.20, 1.0))
    mat_wall = bu.create_material_instance("/Game/Materials", "MI_Zompick_Wall", (0.24, 0.27, 0.33, 1.0))
    mat_ceiling = bu.create_material_instance("/Game/Materials", "MI_Zompick_Ceiling", (0.10, 0.12, 0.16, 1.0))
    mat_boss_floor = bu.create_material_instance("/Game/Materials", "MI_Zompick_BossFloor", (0.22, 0.08, 0.10, 1.0))

    mat_door_locked = bu.create_material_instance("/Game/Materials", "MI_Door_Locked_Red", (0.75, 0.12, 0.12, 1.0), glow_strength=2.5)
    mat_door_unlocked = bu.create_material_instance("/Game/Materials", "MI_Door_Unlocked_Green", (0.12, 0.80, 0.28, 1.0), glow_strength=3.0)
    mat_door_sealed = bu.create_material_instance("/Game/Materials", "MI_Door_Sealed_Steel", (0.18, 0.20, 0.24, 1.0))
    mat_window = bu.create_material_instance("/Game/Materials", "MI_SpawnWindow_Frame", (0.35, 0.22, 0.10, 1.0))
    mat_window_bars = bu.create_material_instance("/Game/Materials", "MI_SpawnWindow_Bars", (0.15, 0.15, 0.18, 1.0))
    mat_locker_body = bu.create_material_instance("/Game/Materials", "MI_WeaponLocker_Body", (0.28, 0.12, 0.55, 1.0))
    mat_locker_glow = bu.create_material_instance("/Game/Materials", "MI_WeaponLocker_Glow", (0.95, 0.72, 0.12, 1.0), glow_strength=5.0)

    sm_cube = eal.load_asset("/Game/LevelPrototyping/Meshes/SM_Cube") or eal.load_asset("/Engine/BasicShapes/Cube")
    sm_cyl = eal.load_asset("/Game/LevelPrototyping/Meshes/SM_Cylinder") or eal.load_asset("/Engine/BasicShapes/Cylinder")
    sm_door = eal.load_asset("/Game/LevelPrototyping/Interactable/Door/Meshes/SM_Door") or sm_cube

    # 2. Crear Blueprints Interactuables en /Game/Blueprints/Interactables (Blender-Ready)
    # 2a. BP_SpawnWindow (Ventana de Spawn)
    bp_win = bu.get_or_create_blueprint("/Game/Blueprints/Interactables", "BP_SpawnWindow", unreal.Actor)
    win_root = bu.get_root_handle(bp_win)
    h_wbox, comp_wbox = bu.add_component_to_blueprint(bp_win, unreal.BoxComponent, "WindowCollisionBox", win_root)
    if comp_wbox:
        comp_wbox.set_editor_property("box_extent", unreal.Vector(30.0, 90.0, 90.0))
    h_wframe, comp_wframe = bu.add_component_to_blueprint(bp_win, unreal.StaticMeshComponent, "WindowFrameMesh_BlenderReady", h_wbox if h_wbox else win_root)
    if comp_wframe:
        comp_wframe.set_editor_property("static_mesh", sm_cube)
        comp_wframe.set_editor_property("relative_scale3d", unreal.Vector(0.35, 1.8, 1.6))
        comp_wframe.set_material(0, mat_window)
    _, comp_wbars = bu.add_component_to_blueprint(bp_win, unreal.StaticMeshComponent, "WindowBarsMesh_BlenderReady", h_wframe if h_wframe else win_root)
    if comp_wbars:
        comp_wbars.set_editor_property("static_mesh", sm_cyl)
        comp_wbars.set_editor_property("relative_location", unreal.Vector(20.0, 0.0, 0.0))
        comp_wbars.set_editor_property("relative_scale3d", unreal.Vector(0.15, 0.15, 1.5))
        comp_wbars.set_material(0, mat_window_bars)
    _, comp_warrow = bu.add_component_to_blueprint(bp_win, unreal.ArrowComponent, "SpawnDirectionArrow", win_root)
    if comp_warrow:
        comp_warrow.set_editor_property("relative_location", unreal.Vector(110.0, 0.0, 0.0))
    _, comp_wlight = bu.add_component_to_blueprint(bp_win, unreal.PointLightComponent, "WindowActiveLight", win_root)
    if comp_wlight:
        comp_wlight.set_editor_property("relative_location", unreal.Vector(60.0, 0.0, 40.0))
        comp_wlight.set_editor_property("intensity", 1500.0)
        comp_wlight.set_editor_property("attenuation_radius", 320.0)
        comp_wlight.set_editor_property("light_color", unreal.Color(255, 90, 20, 255))
    bu.compile_and_save_bp(bp_win)
    zlog_fn("[Interactuable Blender-Ready] Creado: /Game/Blueprints/Interactables/BP_SpawnWindow")

    # 2b. BP_RoomDoor (Puerta de Sala con bloqueo por Llave y Sellado automatico)
    bp_door = bu.get_or_create_blueprint("/Game/Blueprints/Interactables", "BP_RoomDoor", unreal.Actor)
    door_root = bu.get_root_handle(bp_door)
    h_dcol, comp_dcol = bu.add_component_to_blueprint(bp_door, unreal.BoxComponent, "DoorBlockingCollision", door_root)
    if comp_dcol:
        comp_dcol.set_editor_property("box_extent", unreal.Vector(35.0, 180.0, 220.0))
        comp_dcol.set_collision_profile_name("BlockAllDynamic")
    h_dvis, comp_dvis = bu.add_component_to_blueprint(bp_door, unreal.StaticMeshComponent, "DoorPanelMesh_BlenderReady", h_dcol if h_dcol else door_root)
    if comp_dvis:
        comp_dvis.set_editor_property("static_mesh", sm_cube)
        comp_dvis.set_editor_property("relative_location", unreal.Vector(-20.0, -180.0, -220.0))
        comp_dvis.set_editor_property("relative_scale3d", unreal.Vector(0.40, 3.60, 4.40))
        comp_dvis.set_material(0, mat_door_locked)
    _, comp_dtrig = bu.add_component_to_blueprint(bp_door, unreal.BoxComponent, "DoorInteractTriggerBox", door_root)
    if comp_dtrig:
        comp_dtrig.set_editor_property("box_extent", unreal.Vector(220.0, 220.0, 220.0))
    _, comp_dlight = bu.add_component_to_blueprint(bp_door, unreal.PointLightComponent, "DoorLockStatusLight", door_root)
    if comp_dlight:
        comp_dlight.set_editor_property("relative_location", unreal.Vector(-60.0, 0.0, 80.0))
        comp_dlight.set_editor_property("intensity", 3200.0)
        comp_dlight.set_editor_property("attenuation_radius", 420.0)
        comp_dlight.set_editor_property("light_color", unreal.Color(255, 40, 40, 255))
    bu.compile_and_save_bp(bp_door)
    zlog_fn("[Interactuable Blender-Ready] Creado: /Game/Blueprints/Interactables/BP_RoomDoor")

    # 2c. BP_WeaponLocker (Armero Aleatorio - Costo fijo: 500 puntos)
    bp_locker = bu.get_or_create_blueprint("/Game/Blueprints/Interactables", "BP_WeaponLocker", unreal.Actor)
    loc_root = bu.get_root_handle(bp_locker)
    h_lcol, comp_lcol = bu.add_component_to_blueprint(bp_locker, unreal.BoxComponent, "LockerCollisionBox", loc_root)
    if comp_lcol:
        comp_lcol.set_editor_property("box_extent", unreal.Vector(55.0, 95.0, 125.0))
    h_lbody, comp_lbody = bu.add_component_to_blueprint(bp_locker, unreal.StaticMeshComponent, "LockerBodyMesh_BlenderReady", h_lcol if h_lcol else loc_root)
    if comp_lbody:
        comp_lbody.set_editor_property("static_mesh", sm_cube)
        comp_lbody.set_editor_property("relative_location", unreal.Vector(-45.0, -90.0, 0.0))
        comp_lbody.set_editor_property("relative_scale3d", unreal.Vector(0.90, 1.80, 2.40))
        comp_lbody.set_material(0, mat_locker_body)
    _, comp_ldoor = bu.add_component_to_blueprint(bp_locker, unreal.StaticMeshComponent, "LockerDoorMesh_BlenderReady", h_lcol if h_lcol else loc_root)
    if comp_ldoor:
        comp_ldoor.set_editor_property("static_mesh", sm_cube)
        comp_ldoor.set_editor_property("relative_location", unreal.Vector(42.0, -80.0, 20.0))
        comp_ldoor.set_editor_property("relative_scale3d", unreal.Vector(0.12, 1.60, 2.00))
        comp_ldoor.set_material(0, mat_locker_glow)
    _, comp_lprev = bu.add_component_to_blueprint(bp_locker, unreal.StaticMeshComponent, "WeaponPreviewMesh_BlenderReady", h_lcol if h_lcol else loc_root)
    if comp_lprev:
        comp_lprev.set_editor_property("static_mesh", sm_cyl)
        comp_lprev.set_editor_property("relative_location", unreal.Vector(65.0, 0.0, 130.0))
        comp_lprev.set_editor_property("relative_scale3d", unreal.Vector(0.25, 0.85, 0.25))
        comp_lprev.set_material(0, mat_locker_glow)
    _, comp_llight = bu.add_component_to_blueprint(bp_locker, unreal.PointLightComponent, "LockerAuraLight", loc_root)
    if comp_llight:
        comp_llight.set_editor_property("relative_location", unreal.Vector(90.0, 0.0, 140.0))
        comp_llight.set_editor_property("intensity", 3500.0)
        comp_llight.set_editor_property("attenuation_radius", 450.0)
        comp_llight.set_editor_property("light_color", unreal.Color(255, 195, 40, 255))
    cdo_loc = unreal.get_default_object(bp_locker.generated_class())
    cdo_loc.set_editor_property("tags", [
        unreal.Name("ZompickWeaponLocker"),
        unreal.Name("Cost:500"),
        unreal.Name("Pool:BP_Weapon_HeavyPistol,BP_Weapon_SMG,BP_Weapon_Shotgun,BP_Weapon_AssaultRifle"),
    ])
    bu.compile_and_save_bp(bp_locker)
    zlog_fn("[Interactuable Blender-Ready] Creado: /Game/Blueprints/Interactables/BP_WeaponLocker")

    # 2d. BP_RoomController (Controlador de Estado Congelado/Activo y Oleadas de cada Sala)
    bp_room_ctrl = bu.get_or_create_blueprint("/Game/Blueprints/Core", "BP_RoomController", unreal.Actor)
    bu.compile_and_save_bp(bp_room_ctrl)

    # 3. Limpiar geometria antigua de plantilla en el nivel y construir las 5 Salas Conectadas
    all_actors = actor_sub.get_all_level_actors()
    keep_classes = {
        "WorldDataLayers", "SkyAtmosphere", "DirectionalLight", "SkyLight",
        "ExponentialHeightFog", "VolumetricCloud", "PostProcessVolume",
        "WorldPartitionMiniMap", "PlayerStart", "NavigationDataChunkActor",
        "RecastNavMesh",
    }
    removed_count = 0
    for act in all_actors:
        cname = act.get_class().get_name()
        label = act.get_actor_label()
        if label == "SM_SkySphere" or cname in keep_classes:
            continue
        actor_sub.destroy_actor(act)
        removed_count += 1
    zlog_fn(f"[Mapa] Limpiados {removed_count} actores antiguos para construir las 5 Salas.")

    # Posicionar PlayerStart en el inicio de la Sala 1
    for act in actor_sub.get_all_level_actors():
        if act.get_class().get_name() == "PlayerStart":
            act.set_actor_location_and_rotation(
                unreal.Vector(-700.0, 0.0, 110.0),
                unreal.Rotator(0.0, 0.0, 0.0),
                False, True
            )

    # Nota: SM_Cube en LevelPrototyping tiene tamano 100x100x100 cm con pivote en esquina (0..100)
    # Usaremos Engine/BasicShapes/Cube cuyo pivote esta exactamente en el CENTRO (-50..+50) para precision geometrica total!
    centered_cube = eal.load_asset("/Engine/BasicShapes/Cube") or sm_cube

    # Especificacion de las 5 Salas Conectadas a lo largo del eje +X
    rooms_data = [
        {"idx": 1, "x_min": -1100.0, "x_max": 1100.0, "y_half": 1100.0, "z_h": 520.0, "enemies": 15, "frozen": False, "pts_kill": 50},
        {"idx": 2, "x_min": 1100.0,  "x_max": 3300.0, "y_half": 1100.0, "z_h": 520.0, "enemies": 22, "frozen": True,  "pts_kill": 75},
        {"idx": 3, "x_min": 3300.0,  "x_max": 5500.0, "y_half": 1100.0, "z_h": 520.0, "enemies": 30, "frozen": True,  "pts_kill": 100},
        {"idx": 4, "x_min": 5500.0,  "x_max": 7700.0, "y_half": 1100.0, "z_h": 520.0, "enemies": 38, "frozen": True,  "pts_kill": 125},
        {"idx": 5, "x_min": 7700.0,  "x_max": 10700.0, "y_half": 1400.0, "z_h": 640.0, "enemies": 999, "frozen": True, "pts_kill": 150},
    ]

    # Puerta de Entrada Sellada detras del jugador en Sala 1 (X = -1100)
    entry_door_1 = actor_sub.spawn_actor_from_class(bp_door.generated_class(), unreal.Vector(-1080.0, 0.0, 220.0), unreal.Rotator(0.0, 0.0, 0.0))
    entry_door_1.set_actor_label("Sala1_PuertaEntrada_Sellada")
    entry_door_1.set_folder_path("Zompick_Map/Sala_1")
    entry_door_1.set_editor_property("tags", [
        unreal.Name("ZompickDoor"),
        unreal.Name("DoorType:EntrySealed"),
        unreal.Name("Room:1"),
        unreal.Name("State:Sealed"),
    ])

    for r in rooms_data:
        idx = r["idx"]
        folder = f"Zompick_Map/Sala_{idx}"
        x_min, x_max = r["x_min"], r["x_max"]
        x_center = (x_min + x_max) * 0.5
        x_len = x_max - x_min
        y_half = r["y_half"]
        z_h = r["z_h"]
        floor_mat = mat_boss_floor if idx == 5 else mat_floor

        # Piso
        spawn_box_mesh(
            f"Sala{idx}_Piso", folder,
            (x_center, 0.0, -20.0),
            (x_len / 100.0, (y_half * 2.0) / 100.0, 0.4),
            floor_mat, centered_cube, tags=[f"Room:{idx}", "RoomFloor"]
        )
        # Techo (semi-abierto a la luz global pero con vigas estilizadas para iluminacion optima)
        spawn_box_mesh(
            f"Sala{idx}_TechoMarcoNorte", folder,
            (x_center, -y_half + 150.0, z_h),
            (x_len / 100.0, 3.0, 0.3),
            mat_ceiling, centered_cube, tags=[f"Room:{idx}"]
        )
        spawn_box_mesh(
            f"Sala{idx}_TechoMarcoSur", folder,
            (x_center, y_half - 150.0, z_h),
            (x_len / 100.0, 3.0, 0.3),
            mat_ceiling, centered_cube, tags=[f"Room:{idx}"]
        )

        # Muro Norte (Y = -y_half) y Muro Sur (Y = +y_half)
        spawn_box_mesh(
            f"Sala{idx}_MuroNorte", folder,
            (x_center, -y_half, z_h * 0.5),
            (x_len / 100.0, 0.4, z_h / 100.0),
            mat_wall, centered_cube, tags=[f"Room:{idx}", "RoomWall"]
        )
        spawn_box_mesh(
            f"Sala{idx}_MuroSur", folder,
            (x_center, y_half, z_h * 0.5),
            (x_len / 100.0, 0.4, z_h / 100.0),
            mat_wall, centered_cube, tags=[f"Room:{idx}", "RoomWall"]
        )

        # Muro Trasero de Sala 1 (X = -1100) y Muro Final de Sala 5 (X = 10700)
        if idx == 1:
            spawn_box_mesh(
                "Sala1_MuroTrasero", folder,
                (x_min, 0.0, z_h * 0.5),
                (0.4, (y_half * 2.0) / 100.0, z_h / 100.0),
                mat_wall, centered_cube, tags=["Room:1", "RoomWall"]
            )
        if idx == 5:
            spawn_box_mesh(
                "Sala5_MuroFinal", folder,
                (x_max, 0.0, z_h * 0.5),
                (0.4, (y_half * 2.0) / 100.0, z_h / 100.0),
                mat_wall, centered_cube, tags=["Room:5", "RoomWall"]
            )

        # Muro Divisor con Hueco Central para Puerta de Salida (Salas 1 a 4 en x_max)
        door_half_width = 180.0
        if idx < 5:
            max_y_wall = max(y_half, rooms_data[idx]["y_half"])
            seg_len = max_y_wall - door_half_width
            seg_center_y = door_half_width + seg_len * 0.5
            # Segmento Izquierdo (Norte) del muro divisor
            spawn_box_mesh(
                f"Sala{idx}_MuroDivisor_Norte", folder,
                (x_max, -seg_center_y, z_h * 0.5),
                (0.45, seg_len / 100.0, z_h / 100.0),
                mat_wall, centered_cube, tags=[f"Room:{idx}", "DividerWall"]
            )
            # Segmento Derecho (Sur) del muro divisor
            spawn_box_mesh(
                f"Sala{idx}_MuroDivisor_Sur", folder,
                (x_max, seg_center_y, z_h * 0.5),
                (0.45, seg_len / 100.0, z_h / 100.0),
                mat_wall, centered_cube, tags=[f"Room:{idx}", "DividerWall"]
            )
            # Dintel superior sobre la puerta
            spawn_box_mesh(
                f"Sala{idx}_DintelPuerta", folder,
                (x_max, 0.0, z_h - 45.0),
                (0.45, (door_half_width * 2.0) / 100.0, 0.90),
                mat_wall, centered_cube, tags=[f"Room:{idx}", "DividerLintel"]
            )

            # Spawnear Puerta de Salida (Bloqueada por Llave de la Sala idx)
            exit_door = actor_sub.spawn_actor_from_class(
                bp_door.generated_class(),
                unreal.Vector(x_max, 0.0, 220.0),
                unreal.Rotator(0.0, 0.0, 0.0)
            )
            exit_door.set_actor_label(f"Sala{idx}_PuertaSalida_HaciaSala{idx+1}")
            exit_door.set_folder_path(folder)
            exit_door.set_editor_property("tags", [
                unreal.Name("ZompickDoor"),
                unreal.Name("DoorType:ExitLocked"),
                unreal.Name(f"FromRoom:{idx}"),
                unreal.Name(f"ToRoom:{idx+1}"),
                unreal.Name("State:Locked"),
            ])

        # 4 Ventanas de Spawn por Sala (2 en Muro Norte, 2 en Muro Sur)
        win_offsets_x = [x_center - x_len * 0.25, x_center + x_len * 0.22]
        win_specs = [
            (1, win_offsets_x[0], -y_half + 45.0, 90.0),
            (2, win_offsets_x[1], -y_half + 45.0, 90.0),
            (3, win_offsets_x[0],  y_half - 45.0, -90.0),
            (4, win_offsets_x[1],  y_half - 45.0, -90.0),
        ]
        for w_num, wx, wy, wyaw in win_specs:
            win_act = actor_sub.spawn_actor_from_class(
                bp_win.generated_class(),
                unreal.Vector(wx, wy, 110.0),
                unreal.Rotator(0.0, wyaw, 0.0)
            )
            win_act.set_actor_label(f"Sala{idx}_VentanaSpawn_{w_num}")
            win_act.set_folder_path(folder)
            win_act.set_editor_property("tags", [
                unreal.Name("ZompickSpawnWindow"),
                unreal.Name(f"Room:{idx}"),
                unreal.Name(f"WindowIndex:{w_num}"),
                unreal.Name(f"Frozen:{r['frozen']}"),
            ])

        # 1 Armero Aleatorio (Locker - 500 puntos) por Sala
        locker_y = (-y_half + 125.0) if (idx % 2 == 1) else (y_half - 125.0)
        locker_yaw = 90.0 if (idx % 2 == 1) else -90.0
        locker_act = actor_sub.spawn_actor_from_class(
            bp_locker.generated_class(),
            unreal.Vector(x_center, locker_y, 0.0),
            unreal.Rotator(0.0, locker_yaw, 0.0)
        )
        locker_act.set_actor_label(f"Sala{idx}_ArmeroAleatorio_500pts")
        locker_act.set_folder_path(folder)
        locker_act.set_editor_property("tags", [
            unreal.Name("ZompickWeaponLocker"),
            unreal.Name(f"Room:{idx}"),
            unreal.Name("Cost:500"),
        ])

        # Controlador de Sala (Congelamiento y Conteo de Enemigos)
        ctrl_act = actor_sub.spawn_actor_from_class(
            bp_room_ctrl.generated_class(),
            unreal.Vector(x_center, 0.0, 250.0),
            unreal.Rotator(0.0, 0.0, 0.0)
        )
        ctrl_act.set_actor_label(f"Sala{idx}_RoomController")
        ctrl_act.set_folder_path(folder)
        ctrl_act.set_editor_property("tags", [
            unreal.Name("ZompickRoomController"),
            unreal.Name(f"Room:{idx}"),
            unreal.Name(f"TotalEnemies:{r['enemies']}"),
            unreal.Name(f"Frozen:{r['frozen']}"),
            unreal.Name(f"PointsPerKill:{r['pts_kill']}"),
        ])
        zlog_fn(f"[Sala {idx}] Construida con 4 Ventanas de Spawn, Puertas, Armero (500 pts) y Congelamiento={r['frozen']}.")

    # 4. Agregar NavMeshBoundsVolume cubriendo las 5 Salas
    nav_vol = actor_sub.spawn_actor_from_class(
        unreal.NavMeshBoundsVolume,
        unreal.Vector(4800.0, 0.0, 250.0),
        unreal.Rotator(0.0, 0.0, 0.0)
    )
    if nav_vol:
        nav_vol.set_actor_label("Zompick_NavMeshBounds_5Salas")
        nav_vol.set_folder_path("Zompick_Map")
        nav_vol.set_actor_scale3d(unreal.Vector(65.0, 18.0, 5.0))

    unreal.EditorLevelLibrary.save_current_level()
    zlog_fn("=================================================================")
    zlog_fn("  FASE 3 COMPLETADA CON EXITO (5 SALAS Y ARMERO CONSTRUIDOS)")
    zlog_fn("=================================================================")


build_phase_3()
