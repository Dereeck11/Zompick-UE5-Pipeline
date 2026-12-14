# -*- coding: utf-8 -*-
"""
36_live_apply_terminal_and_cleanup_unused.py
Ejecutado EN VIVO en el Editor abierto de Unreal Engine 5.7 (via ue_remote.py):
1. Actualiza UpgradeMachine_S3 y UpgradeMachine_S4 en la escena abierta de Lvl_FirstPerson
   al nuevo modelo 3D SM_UpgradeTerminal_SciFi + M_UpgradeTerminal_SciFi (186cm altura).
2. Recarga zompick_runtime.py en el Editor abierto (soporte mando Xbox/PS4/PS5 + animacion 2 fases).
3. Elimina todas las texturas y assets obsoletos / sin uso en Content/ (antiguo perro procedural,
   antigua Maquina de Mejora SM_Prop_UpgradeMachine / UpgradeBench y texturas con 0 referencias).
4. Guarda Lvl_FirstPerson y todos los paquetes en disco.
"""
import os
import sys
import importlib
import unreal

BUILDER_DIR = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "UE5_Builder")
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

eal = unreal.EditorAssetLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

if "zlog" not in globals():
    def zlog(m):
        unreal.log("[STEP36] " + str(m))

# 1. Aplicar SM_UpgradeTerminal_SciFi + M_UpgradeTerminal_SciFi en el mundo abierto del Editor
sm_term = eal.load_asset("/Game/Models/UpgradeTerminal/SM_UpgradeTerminal_SciFi")
mat_term = eal.load_asset("/Game/Models/UpgradeTerminal/M_UpgradeTerminal_SciFi")

if not sm_term or not mat_term:
    raise RuntimeError(f"Falta asset: sm_term={sm_term} mat_term={mat_term}")

bb = sm_term.get_bounds()
bx, by, bz = float(bb.box_extent.x) * 2.0, float(bb.box_extent.y) * 2.0, float(bb.box_extent.z) * 2.0
bmin_z = float(bb.origin.z) - float(bb.box_extent.z)
sc_val = 186.0 / max(1.0, bz)
yaw_add = 90.0 if bx > by * 1.15 else 0.0
z_off = -bmin_z * sc_val

upd_m = 0
upd_l = 0
for act in list(actor_sub.get_all_level_actors()):
    if not act:
        continue
    lbl = str(act.get_actor_label())
    tags = [str(t) for t in act.get_editor_property("tags")]
    loc = act.get_actor_location()

    if "ZompickUpgradeMachine" in tags or lbl.startswith("UpgradeMachine_S"):
        smc = act.get_editor_property("static_mesh_component") if hasattr(act, "get_editor_property") else None
        if smc:
            smc.set_static_mesh(sm_term)
            for mi_i in range(smc.get_num_materials()):
                smc.set_material(mi_i, mat_term)
            act.set_actor_scale3d(unreal.Vector(sc_val, sc_val, sc_val))
            base_yaw = -90.0 if loc.y > 0 else 90.0
            act.set_actor_rotation(unreal.Rotator(0.0, 0.0, base_yaw + yaw_add), False)
            act.set_actor_location(unreal.Vector(loc.x, loc.y, z_off), False, False)
            upd_m += 1
    elif lbl.startswith("UpgradeLight_S"):
        t_names = list(act.get_editor_property("tags"))
        if unreal.Name("ZompickUpgradeLight") not in t_names:
            t_names.append(unreal.Name("ZompickUpgradeLight"))
            act.set_editor_property("tags", t_names)
        upd_l += 1

zlog(f"Escena viva actualizada: {upd_m} Maquinas -> SM_UpgradeTerminal_SciFi | {upd_l} luces etiquetadas.")

# 2. Recargar zompick_runtime en el Editor abierto
try:
    import zompick_runtime
    importlib.reload(zompick_runtime)
    zompick_runtime.register_runtime()
    zlog("zompick_runtime recargado en vivo (Gamepad + nueva animacion Terminal Sci-Fi).")
except Exception as exc:
    zlog(f"WARN reload runtime: {exc}")

# 3. Guardar nivel primero para actualizar referencias antes de borrar texturas obsoletas
unreal.EditorLoadingAndSavingUtils.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

# 4. Eliminar assets obsoletos reemplazados
obsolete_paths = [
    "/Game/Models/SM_Prop_UpgradeMachine",
    "/Game/Materials/MI_Mat_Forge_Chassis",
    "/Game/Materials/MI_Mat_Forge_Core",
    "/Game/Materials/MI_Mat_Hero_Hellhound",
    "/Game/Textures/T_Prop_ForgeChassis_D",
    "/Game/Textures/T_Prop_ForgeChassis_N",
    "/Game/Textures/T_Prop_ForgeChassis_ORM",
    "/Game/Textures/T_Prop_ForgeCore_D",
    "/Game/Textures/T_Prop_ForgeCore_N",
    "/Game/Textures/T_Prop_ForgeCore_ORM",
    "/Game/Textures/T_Hero_Hellhound_D",
    "/Game/Textures/T_Hero_Hellhound_N",
    "/Game/Textures/T_Hero_Hellhound_ORM",
]
del_obs = 0
for op in obsolete_paths:
    if eal.does_asset_exist(op):
        if eal.delete_asset(op):
            del_obs += 1

for old_dir in ("/Game/Hellhound", "/Game/Models/UpgradeBench"):
    if eal.does_directory_exist(old_dir):
        for ap in list(eal.list_assets(old_dir, recursive=True, include_folder=False)):
            pkg = str(ap).split(".")[0]
            try:
                if eal.delete_asset(pkg):
                    del_obs += 1
            except Exception:
                pass
        try:
            eal.delete_directory(old_dir)
        except Exception:
            pass

# 5. Auditar /Game/Textures y eliminar toda textura con 0 referencias (protegiendo T_UI_* / T_Weapon_* usados por ruta dinamica)
del_unused_tex = 0
kept_tex = 0
if eal.does_directory_exist("/Game/Textures"):
    for ap in list(eal.list_assets("/Game/Textures", recursive=True, include_folder=False)):
        pkg = str(ap).split(".")[0]
        short = pkg.rsplit("/", 1)[-1]
        # Proteger iconos de UI/armas/badges cargados dinamicamente por codigo en runtime
        if short.startswith(("T_UI_", "T_Weapon_")):
            kept_tex += 1
            continue
        refs = eal.find_package_referencers_for_asset(pkg, False)
        if not refs:
            try:
                if eal.delete_asset(pkg):
                    del_unused_tex += 1
                    zlog(f"  Eliminada textura sin uso: {pkg}")
            except Exception:
                pass
        else:
            kept_tex += 1

unreal.EditorLoadingAndSavingUtils.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
zlog(f"Limpieza completa: {del_obs} assets obsoletos eliminados + {del_unused_tex} texturas sin uso eliminadas ({kept_tex} texturas activas conservadas).")
