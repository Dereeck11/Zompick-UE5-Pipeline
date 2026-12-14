# -*- coding: utf-8 -*-
"""
10_import_blender_models.py
Importa automaticamente los 14 modelos .fbx generados en Blender hacia /Game/Models/,
crea y asigna materiales con paleta natural/apagada (cero neon, baja carga grafica),
asigna los meshes a BP_ZompickCharacter (traje + brazos FP), armas, enemigos, Jefe Final
e interactuables (*_BlenderReady), actualiza el nivel Lvl_FirstPerson y guarda todo.
"""
import os
import sys
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
MODELS_DIR = os.path.join(PROJECT_DIR, "Content", "Models")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
importlib.reload(bu)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

# Paleta sobria, natural y apagada en Unreal Engine 5.7 (Cero Emissive / Cero Neon)
MUTED_PALETTE_UE = {
    "Mat_Steel_Worn":     {"color": (0.24, 0.26, 0.28, 1.0), "metallic": 0.72, "roughness": 0.48},
    "Mat_Steel_Dark":     {"color": (0.11, 0.12, 0.14, 1.0), "metallic": 0.78, "roughness": 0.44},
    "Mat_Black_Matte":    {"color": (0.04, 0.04, 0.05, 1.0), "metallic": 0.08, "roughness": 0.86},
    "Mat_Wood_Dark":      {"color": (0.18, 0.11, 0.06, 1.0), "metallic": 0.04, "roughness": 0.80},
    "Mat_Leather_Brown":  {"color": (0.14, 0.09, 0.05, 1.0), "metallic": 0.06, "roughness": 0.74},
    "Mat_Olive_Drab":     {"color": (0.14, 0.18, 0.11, 1.0), "metallic": 0.06, "roughness": 0.78},
    "Mat_Charcoal_Cloth": {"color": (0.09, 0.10, 0.11, 1.0), "metallic": 0.04, "roughness": 0.84},
    "Mat_Concrete_Stone": {"color": (0.26, 0.27, 0.28, 1.0), "metallic": 0.04, "roughness": 0.88},
    "Mat_Earth_Muted":    {"color": (0.21, 0.17, 0.13, 1.0), "metallic": 0.04, "roughness": 0.85},
    "Mat_Zombie_Skin":    {"color": (0.27, 0.32, 0.25, 1.0), "metallic": 0.04, "roughness": 0.78},
    "Mat_Zombie_Rags":    {"color": (0.18, 0.16, 0.14, 1.0), "metallic": 0.03, "roughness": 0.88},
    "Mat_Beast_FurDark":  {"color": (0.13, 0.10, 0.08, 1.0), "metallic": 0.05, "roughness": 0.82},
    "Mat_Boss_Iron":      {"color": (0.11, 0.10, 0.12, 1.0), "metallic": 0.80, "roughness": 0.48},
    "Mat_Boss_RustRed":   {"color": (0.28, 0.09, 0.07, 1.0), "metallic": 0.42, "roughness": 0.64},
    "Mat_Brass_Aged":     {"color": (0.42, 0.33, 0.16, 1.0), "metallic": 0.75, "roughness": 0.48},
    "Mat_Skin_Tactical":  {"color": (0.40, 0.30, 0.23, 1.0), "metallic": 0.03, "roughness": 0.75},
}

MODEL_NAMES = [
    "SM_PlayerCharacter",
    "SM_FirstPersonArms",
    "SM_Knife",
    "SM_Pistol",
    "SM_HeavyPistol",
    "SM_SMG",
    "SM_Shotgun",
    "SM_Rifle",
    "SM_ZombieSlow",
    "SM_BeastFast",
    "SM_FinalBoss",
    "SM_WeaponLocker",
    "SM_RoomKey",
    "SM_SpawnWindow",
    "SM_RoomDoor",
]


def import_fbx_to_unreal(fbx_file, dest_path="/Game/Models"):
    asset_name = os.path.splitext(os.path.basename(fbx_file))[0]
    existing = eal.load_asset(f"{dest_path}/{asset_name}")
    if existing and existing.get_class().get_name() == "StaticMesh":
        return existing

    # Desactivar temporalmente Interchange para usar FbxFactory automatizado sin ventanas modales
    try:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    except Exception:
        pass

    options = unreal.FbxImportUI()
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_textures", False)
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_as_skeletal", False)
    options.set_editor_property("automated_import_should_detect_type", False)
    options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)

    sm_data = options.get_editor_property("static_mesh_import_data")
    if sm_data:
        sm_data.set_editor_property("combine_meshes", True)
        sm_data.set_editor_property("auto_generate_collision", True)
        sm_data.set_editor_property("generate_lightmap_u_vs", False)

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx_file)
    task.set_editor_property("destination_path", dest_path)
    task.set_editor_property("destination_name", asset_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("save", True)
    task.set_editor_property("options", options)

    asset_tools.import_asset_tasks([task])
    return eal.load_asset(f"{dest_path}/{asset_name}")


def run_blender_import_and_assignment():
    zlog_fn = globals().get("zlog", unreal.log)
    zlog_fn("=================================================================")
    zlog_fn("  IMPORTANDO 15 MODELOS BLENDER (.FBX) Y PALETA NATURAL APAGADA")
    zlog_fn("=================================================================")

    bu.ensure_directory("/Game/Models")
    bu.ensure_pbr_master_material()

    # 1. Crear instancias de materiales naturales/apagados (sin neon)
    ue_mats = {}
    for mat_key, mspec in MUTED_PALETTE_UE.items():
        mi = bu.create_material_instance(
            "/Game/Materials", f"MI_{mat_key}",
            mspec["color"], glow_strength=0.0,
            metallic=mspec["metallic"], roughness=mspec["roughness"],
            emissive_color=(0.0, 0.0, 0.0)
        )
        ue_mats[mat_key] = mi

    # Actualizar materiales arquitectonicos de las 5 Salas a tonos piedra/concreto gris apagado natural
    bu.create_material_instance("/Game/Materials", "MI_Zompick_Floor", (0.15, 0.16, 0.17, 1.0), metallic=0.04, roughness=0.86, emissive_color=(0.0, 0.0, 0.0))
    bu.create_material_instance("/Game/Materials", "MI_Zompick_Wall", (0.24, 0.25, 0.27, 1.0), metallic=0.04, roughness=0.88, emissive_color=(0.0, 0.0, 0.0))
    bu.create_material_instance("/Game/Materials", "MI_Zompick_Ceiling", (0.12, 0.13, 0.14, 1.0), metallic=0.04, roughness=0.88, emissive_color=(0.0, 0.0, 0.0))
    bu.create_material_instance("/Game/Materials", "MI_Zompick_BossFloor", (0.16, 0.14, 0.14, 1.0), metallic=0.06, roughness=0.85, emissive_color=(0.0, 0.0, 0.0))
    bu.create_material_instance("/Game/Materials", "MI_BossArena_Pillar", (0.20, 0.21, 0.22, 1.0), metallic=0.06, roughness=0.86, emissive_color=(0.0, 0.0, 0.0))

    # 2. Importar todos los .fbx desde Content/Models/ y asignar materiales por slot
    import shutil
    staging_dir = os.path.join(PROJECT_DIR, "Scripts", "Blender_Builder", "ExportedFBX")
    os.makedirs(staging_dir, exist_ok=True)
    imported_meshes = {}
    for mname in MODEL_NAMES:
        src_fbx = os.path.join(MODELS_DIR, f"{mname}.fbx")
        if not os.path.exists(src_fbx):
            zlog_fn(f"[ADVERTENCIA] No se encontro el archivo FBX: {src_fbx}")
            continue
        staged_fbx = os.path.join(staging_dir, f"{mname}.fbx")
        shutil.copy2(src_fbx, staged_fbx)
        fbx_path = staged_fbx.replace("\\", "/")
        sm = import_fbx_to_unreal(fbx_path, "/Game/Models")
        if sm:
            # Asignar los materiales sobrios correspondientes a cada slot del StaticMesh
            static_mats = list(sm.get_editor_property("static_materials"))
            for idx, smat in enumerate(static_mats):
                slot_str = str(smat.get_editor_property("material_slot_name"))
                matched_mi = None
                for mat_key, mi_obj in ue_mats.items():
                    if slot_str.startswith(mat_key):
                        matched_mi = mi_obj
                        break
                if matched_mi is None:
                    matched_mi = ue_mats["Mat_Steel_Worn"]
                smat.set_editor_property("material_interface", matched_mi)
            sm.set_editor_property("static_materials", static_mats)
            eal.save_loaded_asset(sm)
            imported_meshes[mname] = sm
            zlog_fn(f"[Importado OK] /Game/Models/{mname} ({len(static_mats)} slots de material asignados)")

    # 3. Asignar SM_PlayerCharacter, SM_FirstPersonArms y Armas a BP_ZompickCharacter
    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
    if bp_char:
        cdo_char = unreal.get_default_object(bp_char.generated_class())
        skm0 = cdo_char.get_editor_property("mesh")
        if skm0:
            skm0.set_editor_property("visible", False)
            skm0.set_editor_property("hidden_in_game", True)

        _, fp_skm = bu.find_subobject_by_name(bp_char, "FirstPersonMesh")
        if fp_skm:
            fp_skm.set_editor_property("visible", False)
            fp_skm.set_editor_property("hidden_in_game", True)

        root_char_h = bu.get_root_handle(bp_char)
        cam_handle, _ = bu.find_subobject_by_name(bp_char, "CameraComponent")
        if cam_handle is None:
            cam_handle = root_char_h

        # Traje completo del jugador (SM_PlayerCharacter) adjunto a la capsula (OwnerNoSee para no tapar la camara FPS)
        _, comp_suit = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "PlayerSuitMesh_BlenderReady", root_char_h)
        if comp_suit and "SM_PlayerCharacter" in imported_meshes:
            comp_suit.set_editor_property("static_mesh", imported_meshes["SM_PlayerCharacter"])
            comp_suit.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -90.0))
            comp_suit.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
            comp_suit.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
            comp_suit.set_editor_property("owner_no_see", True)
            comp_suit.set_collision_profile_name("NoCollision")

        # Brazos y manos con guantes en primera persona (SM_FirstPersonArms) adjuntos a la camara sujetando el arma
        _, comp_fparms = bu.add_component_to_blueprint(bp_char, unreal.StaticMeshComponent, "FirstPersonArmsMesh_BlenderReady", cam_handle)
        if comp_fparms and "SM_FirstPersonArms" in imported_meshes:
            comp_fparms.set_editor_property("static_mesh", imported_meshes["SM_FirstPersonArms"])
            comp_fparms.set_editor_property("relative_location", unreal.Vector(38.0, 18.0, -20.0))
            comp_fparms.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
            comp_fparms.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
            comp_fparms.set_editor_property("cast_shadow", False)
            comp_fparms.set_collision_profile_name("NoCollision")
            comp_fparms.set_editor_property("visible", True)

        # Ranura 1 en 1ra Persona: SM_Knife
        _, comp_kblade = bu.find_subobject_by_name(bp_char, "WeaponSlot1_KnifeMesh_BlenderReady")
        if comp_kblade and "SM_Knife" in imported_meshes:
            comp_kblade.set_editor_property("static_mesh", imported_meshes["SM_Knife"])
            comp_kblade.set_editor_property("relative_location", unreal.Vector(38.0, 18.0, -20.0))
            comp_kblade.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
            comp_kblade.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
            comp_kblade.set_editor_property("visible", False)

        # Ranura 2 en 1ra Persona: SM_Pistol (intercambiable en runtime con SM_HeavyPistol, SM_SMG, SM_Shotgun, SM_Rifle)
        _, comp_gun = bu.find_subobject_by_name(bp_char, "WeaponSlot2_GunMesh_BlenderReady")
        if comp_gun and "SM_Pistol" in imported_meshes:
            comp_gun.set_editor_property("static_mesh", imported_meshes["SM_Pistol"])
            comp_gun.set_editor_property("relative_location", unreal.Vector(38.0, 18.0, -20.0))
            comp_gun.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
            comp_gun.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
            comp_gun.set_editor_property("visible", True)

        # Ocultar sub-primitivas temporales antiguas del jugador
        for old_sub in [
            "FP_Knife_Grip_BlenderReady", "FP_Knife_Guard_BlenderReady",
            "FP_Gun_Grip_BlenderReady", "FP_Gun_Barrel_BlenderReady",
            "FP_Gun_Magazine_BlenderReady", "FP_Gun_SightEmissive_BlenderReady",
        ]:
            _, sub_c = bu.find_subobject_by_name(bp_char, old_sub)
            if sub_c:
                sub_c.set_editor_property("visible", False)
                sub_c.set_editor_property("hidden_in_game", True)

        bu.compile_and_save_bp(bp_char)
        zlog_fn("[BP_ZompickCharacter] Asignados SM_PlayerCharacter, SM_FirstPersonArms, SM_Knife y SM_Pistol.")

    # 4. Asignar modelos de Armas a los Blueprints en /Game/Blueprints/Weapons/
    weapon_bp_map = {
        "BP_WeaponBase": "SM_Pistol",
        "BP_Weapon_Knife": "SM_Knife",
        "BP_Weapon_SmallPistol": "SM_Pistol",
        "BP_Weapon_Pistol": "SM_Pistol",
        "BP_Weapon_HeavyPistol": "SM_HeavyPistol",
        "BP_Weapon_SMG": "SM_SMG",
        "BP_Weapon_Shotgun": "SM_Shotgun",
        "BP_Weapon_AssaultRifle": "SM_Rifle",
        "BP_Weapon_Rifle": "SM_Rifle",
    }
    for bp_wname, sm_wname in weapon_bp_map.items():
        bp_w = eal.load_asset(f"/Game/Blueprints/Weapons/{bp_wname}")
        sm_w = imported_meshes.get(sm_wname)
        if bp_w and sm_w:
            _, comp_vis = bu.find_subobject_by_name(bp_w, "WeaponVisualMesh_BlenderReady")
            if comp_vis:
                comp_vis.set_editor_property("static_mesh", sm_w)
                comp_vis.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 0.0))
                comp_vis.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
                comp_vis.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
            for extra_sub in ["Part_Grip_BlenderReady", "WeaponBarrelMesh_BlenderReady", "Part_Magazine_BlenderReady", "Part_SightEmissive_BlenderReady"]:
                _, sc = bu.find_subobject_by_name(bp_w, extra_sub)
                if sc:
                    sc.set_editor_property("visible", False)
                    sc.set_editor_property("hidden_in_game", True)
            bu.compile_and_save_bp(bp_w)
    zlog_fn("[Blueprints de Armas] Asignados SM_Knife, SM_Pistol, SM_HeavyPistol, SM_SMG, SM_Shotgun y SM_Rifle.")

    # 5. Asignar SM_ZombieSlow, SM_BeastFast y SM_FinalBoss a los Blueprints de Enemigos
    enemy_bp_map = [
        ("BP_EnemyBase", "SM_ZombieSlow", -88.0),
        ("BP_ZombieSlow", "SM_ZombieSlow", -88.0),
        ("BP_BeastFast", "SM_BeastFast", -88.0),
        ("BP_FinalBoss", "SM_FinalBoss", -150.0),
    ]
    for bp_ename, sm_ename, z_offset in enemy_bp_map:
        bp_e = eal.load_asset(f"/Game/Blueprints/Enemies/{bp_ename}")
        sm_e = imported_meshes.get(sm_ename)
        if bp_e and sm_e:
            cdo_e = unreal.get_default_object(bp_e.generated_class())
            skm_e = cdo_e.get_editor_property("mesh")
            if skm_e:
                skm_e.set_editor_property("visible", False)
                skm_e.set_editor_property("hidden_in_game", True)

            vis_comp_name = "BossVisualMesh_BlenderReady" if bp_ename == "BP_FinalBoss" else "EnemyVisualMesh_BlenderReady"
            _, comp_evis = bu.find_subobject_by_name(bp_e, vis_comp_name)
            if comp_evis:
                comp_evis.set_editor_property("static_mesh", sm_e)
                comp_evis.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, z_offset))
                comp_evis.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
                comp_evis.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
                comp_evis.set_editor_property("visible", True)
                comp_evis.set_editor_property("hidden_in_game", False)

            for old_acc in ["EnemyHeadAccent_BlenderReady", "BossChestCore_BlenderReady", "BossCrownHorns_BlenderReady"]:
                _, ac = bu.find_subobject_by_name(bp_e, old_acc)
                if ac:
                    ac.set_editor_property("visible", False)
                    ac.set_editor_property("hidden_in_game", True)

            # Atenuar luces de enemigos para mantener iluminacion sobria y natural
            for l_name in ["EnemyAuraLight", "BossAuraLight"]:
                _, lc = bu.find_subobject_by_name(bp_e, l_name)
                if lc:
                    lc.set_editor_property("intensity", 350.0 if bp_ename == "BP_FinalBoss" else 0.0)

            bu.compile_and_save_bp(bp_e)
    zlog_fn("[Blueprints de Enemigos y Jefe] Asignados SM_ZombieSlow, SM_BeastFast y SM_FinalBoss.")

    # 6. Asignar SM_WeaponLocker, SM_RoomKey, SM_SpawnWindow y SM_RoomDoor a Interactuables
    interact_map = [
        ("BP_WeaponLocker", "LockerBodyMesh_BlenderReady", "SM_WeaponLocker", (0.0, 0.0, -120.0), ["LockerDoorMesh_BlenderReady", "WeaponPreviewMesh_BlenderReady"]),
        ("BP_RoomKey", "DropVisualMesh_BlenderReady", "SM_RoomKey", (0.0, 0.0, 10.0), ["DropAccentMesh_BlenderReady"]),
        ("BP_SpawnWindow", "WindowFrameMesh_BlenderReady", "SM_SpawnWindow", (0.0, 0.0, 0.0), ["WindowBarsMesh_BlenderReady"]),
        ("BP_RoomDoor", "DoorPanelMesh_BlenderReady", "SM_RoomDoor", (0.0, 0.0, 0.0), []),
    ]
    for bp_iname, main_comp_name, sm_iname, rel_loc, hide_list in interact_map:
        bp_i = eal.load_asset(f"/Game/Blueprints/Interactables/{bp_iname}")
        sm_i = imported_meshes.get(sm_iname)
        if bp_i and sm_i:
            _, comp_m = bu.find_subobject_by_name(bp_i, main_comp_name)
            if comp_m:
                comp_m.set_editor_property("static_mesh", sm_i)
                comp_m.set_editor_property("relative_location", unreal.Vector(*rel_loc))
                comp_m.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
                comp_m.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
            for hc_name in hide_list:
                _, hc = bu.find_subobject_by_name(bp_i, hc_name)
                if hc:
                    hc.set_editor_property("visible", False)
                    hc.set_editor_property("hidden_in_game", True)
            bu.compile_and_save_bp(bp_i)
    zlog_fn("[Interactuables] Asignados SM_WeaponLocker, SM_RoomKey, SM_SpawnWindow y SM_RoomDoor.")

    # 7. Actualizar todas las instancias ya colocadas en Lvl_FirstPerson para que reflejen los nuevos meshes 1:1
    for act in actor_sub.get_all_level_actors():
        lbl = act.get_actor_label()
        if "Pool_Enemy_ZombieSlow" in lbl and "SM_ZombieSlow" in imported_meshes:
            for skc in act.get_components_by_class(unreal.SkeletalMeshComponent):
                skc.set_visibility(False, False)
                skc.set_hidden_in_game(True, False)
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                if "EnemyVisualMesh" in smc.get_name():
                    smc.set_static_mesh(imported_meshes["SM_ZombieSlow"])
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, -88.0), False, True)
                    smc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                    smc.set_visibility(True, False)
                else:
                    smc.set_visibility(False, False)
                    smc.set_hidden_in_game(True, False)
        elif "Pool_Enemy_BeastFast" in lbl and "SM_BeastFast" in imported_meshes:
            for skc in act.get_components_by_class(unreal.SkeletalMeshComponent):
                skc.set_visibility(False, False)
                skc.set_hidden_in_game(True, False)
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                if "EnemyVisualMesh" in smc.get_name():
                    smc.set_static_mesh(imported_meshes["SM_BeastFast"])
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, -88.0), False, True)
                    smc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                    smc.set_visibility(True, False)
                else:
                    smc.set_visibility(False, False)
                    smc.set_hidden_in_game(True, False)
        elif "Sala5_JefeFinal" in lbl and "SM_FinalBoss" in imported_meshes:
            for skc in act.get_components_by_class(unreal.SkeletalMeshComponent):
                skc.set_visibility(False, False)
                skc.set_hidden_in_game(True, False)
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                if "BossVisualMesh" in smc.get_name():
                    smc.set_static_mesh(imported_meshes["SM_FinalBoss"])
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, -150.0), False, True)
                    smc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                    smc.set_visibility(True, False)
                else:
                    smc.set_visibility(False, False)
                    smc.set_hidden_in_game(True, False)
        elif "ArmeroAleatorio" in lbl and "SM_WeaponLocker" in imported_meshes:
            act.set_actor_location(unreal.Vector(act.get_actor_location().x, act.get_actor_location().y, 120.0), False, True)
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                if "LockerBodyMesh" in smc.get_name():
                    smc.set_static_mesh(imported_meshes["SM_WeaponLocker"])
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, -120.0), False, True)
                    smc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                else:
                    smc.set_visibility(False, False)
                    smc.set_hidden_in_game(True, False)
        elif "VentanaSpawn" in lbl and "SM_SpawnWindow" in imported_meshes:
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                if "WindowFrameMesh" in smc.get_name():
                    smc.set_static_mesh(imported_meshes["SM_SpawnWindow"])
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, 0.0), False, True)
                    smc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                else:
                    smc.set_visibility(False, False)
                    smc.set_hidden_in_game(True, False)
        elif "Puerta" in lbl and "SM_RoomDoor" in imported_meshes:
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                if "DoorPanelMesh" in smc.get_name():
                    smc.set_static_mesh(imported_meshes["SM_RoomDoor"])
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, 0.0), False, True)
                    smc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
        elif "Pool_Key_" in lbl and "SM_RoomKey" in imported_meshes:
            for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                if "DropVisualMesh" in smc.get_name():
                    smc.set_static_mesh(imported_meshes["SM_RoomKey"])
                    smc.set_relative_location(unreal.Vector(0.0, 0.0, 0.0), False, True)
                    smc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                else:
                    smc.set_visibility(False, False)
                    smc.set_hidden_in_game(True, False)

    import zompick_runtime
    importlib.reload(zompick_runtime)
    zompick_runtime.register_runtime()

    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    zlog_fn("=================================================================")
    zlog_fn("  TODOS LOS MODELOS BLENDER IMPORTADOS, ASIGNADOS Y GUARDADOS")
    zlog_fn("=================================================================")


run_blender_import_and_assignment()
