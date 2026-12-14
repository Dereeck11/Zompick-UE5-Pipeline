# -*- coding: utf-8 -*-
"""
29_fix_hellhound_anim_scale.py
Corrige la escala del hueso Root (1.0 -> 100.0) en las 5 animaciones del Sabueso / Hellhound
(/Game/Hellhound/Animations/Anim_Hellhound_*) para que coincida con la Reference Pose
de SK_Beast_Hellhound (Root scale = 100.0) y no encoja al perro 100x al reproducir animaciones.
"""
import unreal

eal = unreal.EditorAssetLibrary
al = unreal.AnimationLibrary

ANIMS = [
    "/Game/Hellhound/Animations/Anim_Hellhound_Gallop",
    "/Game/Hellhound/Animations/Anim_Hellhound_Bite",
    "/Game/Hellhound/Animations/Anim_Hellhound_Leap",
    "/Game/Hellhound/Animations/Anim_Hellhound_Hit",
    "/Game/Hellhound/Animations/Anim_Hellhound_Death",
]

out = []
def log(msg):
    out.append(msg)
    unreal.log("[FIX_HH] " + msg)

for apath in ANIMS:
    anim = eal.load_asset(apath)
    if not anim:
        log(f"ERROR: No se encontro {apath}")
        continue

    ctrl = anim.controller
    dm = ctrl.get_model() if hasattr(ctrl, "get_model") else None
    if dm and hasattr(dm, "get_number_of_keys"):
        n_keys = int(dm.get_number_of_keys())
    elif hasattr(al, "get_num_frames"):
        n_keys = int(al.get_num_frames(anim))
    else:
        n_keys = max(2, int(round(anim.get_play_length() * 30.0)) + 1)

    log(f"Procesando {apath} (keys={n_keys})...")

    # Leer poses actuales del hueso Root en cada frame
    pos_keys = []
    rot_keys = []
    scl_keys = []
    for f in range(n_keys):
        tf = al.get_bone_pose_for_frame(anim, "Root", f, False)
        pos_keys.append(tf.translation)
        rot_keys.append(tf.rotation)
        scl_keys.append(unreal.Vector(100.0, 100.0, 100.0))

    ctrl.open_bracket(unreal.Text("Fix Hellhound Root Scale 100x"))
    ok = ctrl.set_bone_track_keys(unreal.Name("Root"), pos_keys, rot_keys, scl_keys)
    ctrl.close_bracket()

    # Verificar
    t0 = al.get_bone_pose_for_frame(anim, "Root", 0, False)
    t_last = al.get_bone_pose_for_frame(anim, "Root", max(0, n_keys - 1), False)
    p0 = al.get_bone_pose_for_frame(anim, "Pelvis", 0, False)
    log(
        f"  set_bone_track_keys={ok} | Root f0 scl=({t0.scale3d.x:.1f},{t0.scale3d.y:.1f},{t0.scale3d.z:.1f}) "
        f"fLast scl=({t_last.scale3d.x:.1f},{t_last.scale3d.y:.1f},{t_last.scale3d.z:.1f}) | "
        f"Pelvis f0 loc=({p0.translation.x:.3f},{p0.translation.y:.3f},{p0.translation.z:.3f})"
    )
    saved = eal.save_loaded_asset(anim)
    log(f"  Guardado: {saved}")
