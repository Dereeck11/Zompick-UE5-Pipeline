# -*- coding: utf-8 -*-
"""
31_wire_realistic_hellhound.py
Reimporta SK_HellHound_Realistic a escala 1:1 (~101cm de altura) con sus 6 animaciones,
asigna M_HellHound_Body y M_HellHound_Other, verifica orientacion (+X vs -X) y escala de hueso raiz
en animaciones vs ref pose, y lo conecta a BP_BeastFast, Lvl_FirstPerson y mixamo_config.json.
"""
import os
import sys
import json
import unreal

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
SRC_DIR = os.path.join(PROJECT_DIR, "Mixamo_Assets", "Hellhound_Sketchfab")
FBX_PATH = os.path.join(SRC_DIR, "source", "model.fbx").replace("\\", "/")
DEST_ROOT = "/Game/Hellhound_Realistic"
DEST_MAT = f"{DEST_ROOT}/Materials"

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu

eal = unreal.EditorAssetLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
al = unreal.AnimationLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

OUT = []
def log(msg):
    s = f"[HH_WIRE] {msg}"
    OUT.append(s)
    unreal.log(s)

try:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
except Exception:
    pass

# Borrar solo los assets del FBX previo (dejando Textures y Materials intactos!)
for ap in list(eal.list_assets(DEST_ROOT, recursive=False, include_folder=False)):
    try:
        eal.delete_asset(str(ap).split(".")[0])
    except Exception:
        pass

# 1. Importar a escala 0.048 (~97 cm de altura real!)
IMPORT_SCALE = 0.048
opts = unreal.FbxImportUI()
opts.set_editor_property("import_mesh", True)
opts.set_editor_property("import_as_skeletal", True)
opts.set_editor_property("import_animations", True)
opts.set_editor_property("import_materials", False)
opts.set_editor_property("import_textures", False)
opts.set_editor_property("automated_import_should_detect_type", False)
opts.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
sk_d = opts.get_editor_property("skeletal_mesh_import_data")
sk_d.set_editor_property("use_t0_as_ref_pose", True)
sk_d.set_editor_property("update_skeleton_reference_pose", True)
sk_d.set_editor_property("convert_scene", True)
sk_d.set_editor_property("import_uniform_scale", IMPORT_SCALE)
ad = opts.get_editor_property("anim_sequence_import_data")
ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
ad.set_editor_property("convert_scene", True)
ad.set_editor_property("import_uniform_scale", IMPORT_SCALE)

t_fbx = unreal.AssetImportTask()
t_fbx.set_editor_property("filename", FBX_PATH)
t_fbx.set_editor_property("destination_path", DEST_ROOT)
t_fbx.set_editor_property("destination_name", "SK_HellHound_Realistic")
t_fbx.set_editor_property("automated", True)
t_fbx.set_editor_property("replace_existing", True)
t_fbx.set_editor_property("save", False)
t_fbx.set_editor_property("options", opts)
asset_tools.import_asset_tasks([t_fbx])

mat_body = eal.load_asset(f"{DEST_MAT}/M_HellHound_Body")
mat_other = eal.load_asset(f"{DEST_MAT}/M_HellHound_Other")

skm = None
anims_by_name = {}
for ap in list(eal.list_assets(DEST_ROOT, recursive=False, include_folder=False)):
    pkg = str(ap).split(".")[0]
    obj = eal.load_asset(pkg)
    if isinstance(obj, unreal.SkeletalMesh):
        skm = obj
    elif isinstance(obj, unreal.AnimSequence):
        anims_by_name[obj.get_name()] = (pkg, obj)

if not skm:
    raise RuntimeError("No se encontro SK_HellHound_Realistic tras importar!")

# Asignar materiales PBR
mats = list(skm.get_editor_property("materials"))
for idx, sm in enumerate(mats):
    sn = str(sm.get_editor_property("material_slot_name")).lower()
    if "other" in sn and mat_other:
        sm.set_editor_property("material_interface", mat_other)
    elif mat_body:
        sm.set_editor_property("material_interface", mat_body)
skm.set_editor_property("materials", mats)
eal.save_loaded_asset(skm)

b = skm.get_bounds()
dx = float(b.box_extent.x) * 2.0
dy = float(b.box_extent.y) * 2.0
dz = float(b.box_extent.z) * 2.0
min_z = float(b.origin.z) - float(b.box_extent.z)
log(f"SKM 1:1 Bounds: origin=({b.origin.x:.2f},{b.origin.y:.2f},{b.origin.z:.2f}) dims=({dx:.1f} x {dy:.1f} x {dz:.1f} cm) min_z={min_z:.2f}")

# 2. Cargar Lvl_FirstPerson para inspeccionar huesos en ref pose (orientacion y escala del hueso raiz!)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/FirstPerson/Lvl_FirstPerson")

beasts = [a for a in actor_sub.get_all_level_actors() if a and "BP_BeastFast" in a.get_class().get_name()]
yaw_offset = 0.0
root_bone_name = None
root_ref_scale = 1.0

if beasts:
    skc0 = beasts[0].get_components_by_class(unreal.SkeletalMeshComponent)[0]
    skc0.set_skeletal_mesh_asset(skm)
    nb = skc0.get_num_bones()
    log(f"Num bones: {nb}")
    head_x = None
    tail_x = None
    head_y = None
    tail_y = None
    for i in range(nb):
        bn = str(skc0.get_bone_name(i))
        tf_comp = skc0.get_socket_transform(bn, unreal.RelativeTransformSpace.RTS_COMPONENT)
        tf_par = skc0.get_socket_transform(bn, unreal.RelativeTransformSpace.RTS_PARENT_BONE_SPACE)
        if i == 0:
            root_bone_name = bn
            root_ref_scale = float(tf_par.scale3d.x)
            log(f"  [0] ROOT '{bn}' parent_scl=({tf_par.scale3d.x:.3f},{tf_par.scale3d.y:.3f},{tf_par.scale3d.z:.3f}) comp_loc=({tf_comp.translation.x:.1f},{tf_comp.translation.y:.1f},{tf_comp.translation.z:.1f})")
        low = bn.lower()
        if any(k in low for k in ("head", "skull", "jaw", "snout")) and head_x is None:
            head_x, head_y = float(tf_comp.translation.x), float(tf_comp.translation.y)
            log(f"  HEAD bone '{bn}' comp_loc=({tf_comp.translation.x:.1f},{tf_comp.translation.y:.1f},{tf_comp.translation.z:.1f})")
        if any(k in low for k in ("tail", "pelvis", "hip")) and tail_x is None:
            tail_x, tail_y = float(tf_comp.translation.x), float(tf_comp.translation.y)
            log(f"  TAIL/PELVIS bone '{bn}' comp_loc=({tf_comp.translation.x:.1f},{tf_comp.translation.y:.1f},{tf_comp.translation.z:.1f})")
    if head_x is not None and tail_x is not None:
        vx = head_x - tail_x
        vy = head_y - tail_y
        if abs(vx) >= abs(vy):
            yaw_offset = 0.0 if vx >= 0 else 180.0
        else:
            yaw_offset = -90.0 if vy >= 0 else 90.0
        log(f"Orientacion detectada: head-tail=({vx:.1f}, {vy:.1f}) -> yaw_offset={yaw_offset}")

# 3. Verificar escala del hueso raiz en todas las animaciones (auto-fix si difiere de root_ref_scale!)
for aname, (pkg, aobj) in anims_by_name.items():
    if root_bone_name:
        try:
            tf0 = al.get_bone_pose_for_frame(aobj, root_bone_name, 0, False)
            log(f"  Anim {aname}: dur={aobj.get_play_length():.3f}s root_f0_scl=({tf0.scale3d.x:.3f},{tf0.scale3d.y:.3f},{tf0.scale3d.z:.3f}) (ref={root_ref_scale:.3f})")
            if abs(float(tf0.scale3d.x) - root_ref_scale) > 0.25:
                ctrl = aobj.controller
                dm = ctrl.get_model() if hasattr(ctrl, "get_model") else None
                nk = int(dm.get_number_of_keys()) if dm and hasattr(dm, "get_number_of_keys") else int(al.get_num_frames(aobj))
                pks, rks, sks = [], [], []
                for f in range(nk):
                    tff = al.get_bone_pose_for_frame(aobj, root_bone_name, f, False)
                    pks.append(tff.translation)
                    rks.append(tff.rotation)
                    sks.append(unreal.Vector(root_ref_scale, root_ref_scale, root_ref_scale))
                ctrl.open_bracket(unreal.Text("Match Root Ref Scale"))
                ctrl.set_bone_track_keys(unreal.Name(root_bone_name), pks, rks, sks)
                ctrl.close_bracket()
                log(f"    -> AUTO-CORREGIDA escala de Root en {aname} a {root_ref_scale:.3f}!")
        except Exception as e:
            log(f"  Anim {aname} check err: {e}")
    eal.save_loaded_asset(aobj)

# 4. Calcular escala final (target_height = 96 cm) y conectar BP_BeastFast + 16 sabuesos en nivel + mixamo_config.json
target_h = 96.0
sc = target_h / max(10.0, dz)
z_off = -88.0 - min_z * sc

bp_b = eal.load_asset("/Game/Blueprints/Enemies/BP_BeastFast")
if bp_b:
    cdo_b = unreal.get_default_object(bp_b.generated_class())
    skc_b = cdo_b.get_editor_property("mesh")
    if skc_b:
        skc_b.set_editor_property("skeletal_mesh_asset", skm)
        skc_b.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, z_off))
        skc_b.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_offset))
        skc_b.set_editor_property("relative_scale3d", unreal.Vector(sc, sc, sc))
        skc_b.set_editor_property("bounds_scale", 5.0)
        skc_b.set_editor_property("visible", True)
        skc_b.set_editor_property("hidden_in_game", False)
        skc_b.set_editor_property("cast_shadow", True)
        try:
            skc_b.set_editor_property(
                "visibility_based_anim_tick_option",
                unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES,
            )
        except Exception:
            pass
    bu.compile_and_save_bp(bp_b)
    log(f"BP_BeastFast actualizado (scale={sc:.4f}, z_off={z_off:.2f}, yaw={yaw_offset})")

for b_act in beasts:
    for skc in b_act.get_components_by_class(unreal.SkeletalMeshComponent):
        skc.set_skeletal_mesh_asset(skm)
        skc.set_relative_location(unreal.Vector(0.0, 0.0, z_off), False, True)
        skc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_offset), False, True)
        skc.set_relative_scale3d(unreal.Vector(sc, sc, sc))
        skc.set_bounds_scale(5.0)
        skc.set_visibility(True, True)
        skc.set_hidden_in_game(False, True)
        skc.set_editor_property("cast_shadow", True)
        try:
            skc.set_editor_property(
                "visibility_based_anim_tick_option",
                unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES,
            )
        except Exception:
            pass

unreal.EditorLoadingAndSavingUtils.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log(f"Lvl_FirstPerson guardado con {len(beasts)} Hellhounds realistas.")

# 5. Actualizar mixamo_config.json
def _find_anim(substr):
    for k, (pkg, aobj) in anims_by_name.items():
        if substr.lower() in k.lower():
            return {
                "asset_name": k,
                "asset_path": pkg,
                "object_path": f"{pkg}.{k}",
                "duration": round(float(aobj.get_play_length()), 3),
            }
    return None

cfg_path = os.path.join(BUILDER_DIR, "mixamo_config.json")
with open(cfg_path, "r", encoding="utf-8") as rf:
    cfg = json.load(rf)

sk_pkg = skm.get_outer().get_name() if skm.get_outer() else f"{DEST_ROOT}/SK_HellHound_Realistic"
sk_name = skm.get_name()
cfg.setdefault("characters", {})["beast"] = {
    "asset_name": sk_name,
    "asset_path": sk_pkg,
    "object_path": f"{sk_pkg}.{sk_name}",
    "raw_height": round(dz, 2),
    "raw_dims_cm": [round(dx, 1), round(dy, 1), round(dz, 1)],
    "min_z": round(min_z, 2),
    "target_height": target_h,
    "scale": round(sc, 4),
    "yaw_offset": yaw_offset,
}

anim_walk = _find_anim("walk")
anim_atk = _find_anim("attack") or _find_anim("roar")
anim_roar = _find_anim("roar") or anim_atk
anim_shake = _find_anim("headshake") or anim_roar
anim_idle = _find_anim("breathing") or anim_walk

if anim_walk:
    cfg["animations"]["hh_gallop"] = anim_walk
if anim_atk:
    cfg["animations"]["hh_bite"] = anim_atk
if anim_roar:
    cfg["animations"]["hh_leap"] = anim_roar
if anim_shake:
    cfg["animations"]["hh_hit"] = anim_shake
if anim_idle:
    cfg["animations"]["hh_death"] = anim_roar or anim_idle

with open(cfg_path, "w", encoding="utf-8") as wf:
    json.dump(cfg, wf, indent=2)
log("mixamo_config.json actualizado con SK_HellHound_Realistic y sus animaciones.")

with open("C:/Users/MSI STEALTH/.gemini/antigravity/brain/428e18af-f247-405d-8c93-2abd51e771ff/scratch/hh_wire_out.txt", "w", encoding="utf-8") as wf:
    wf.write("\n".join(OUT))
