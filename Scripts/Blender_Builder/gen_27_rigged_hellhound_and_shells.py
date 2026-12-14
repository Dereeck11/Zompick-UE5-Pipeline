# -*- coding: utf-8 -*-
"""
gen_27_rigged_hellhound_and_shells.py
Ejecutado en Blender 4.2 LTS (--background --python):
1. Construye un Sabueso Mutante / Hellhound de Alta Definicion (SK_Beast_Hellhound) de cuerpo continuo
   con esqueleto real de 24 huesos (Pelvis, Spine, Chest, Neck, Head, Jaw articulada, Tail1..3, 4 patas de 3 segmentos),
   hornea su Atlas PBR 2K (T_Hero_Hellhound_D/N/ORM) en GPU Cycles usando los escaneos 2K de AmbientCG + Poly Haven
   (pelaje oscuro apelmazado, costillas ensangrentadas expuestas, colmillos de hueso y ojos ardientes)
   y exporta:
   - SK_Beast_Hellhound.fbx (Skeletal Mesh + Armature + UVs limpias)
   - Anim_Hellhound_Gallop.fbx (Galope canino rotatorio real con flexion de columna, rodillas, mandibula y cola!)
   - Anim_Hellhound_Bite.fbx   (Mordida agresiva con mandibula abriendose 48 grados y zarpazo!)
   - Anim_Hellhound_Leap.fbx   (Salto depredador aereo con garras delanteras extendidas!)
   - Anim_Hellhound_Hit.fbx    (Retroceso y sacudida craneal al recibir impactos!)
   - Anim_Hellhound_Death.fbx  (Desplome esqueletal completo rodando de costado!)
2. Construye los casquillos 3D fisicos de expulsion balistica para las armas:
   - SM_FX_BrassCasing.fbx   (Casquillo de laton mecanizado con culote, ranura extractora y boca hueca)
   - SM_FX_ShotgunShell.fbx  (Cartucho rojo estriado calibre 12 con culote de laton brillante)
"""
import os
import sys
import json
import math
import struct
import zlib
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "Content", "Models")
STAGING_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")
HELLHOUND_OUT = os.path.join(PROJECT_DIR, "Mixamo_Assets", "Hellhound")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
PBR_LIB_DIR = os.path.join(SCRIPT_DIR, "pbr_library")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_utils as bu
import hd_aaa_builder as hd


def _pick_pbr(cands):
    for c in cands:
        d = os.path.join(PBR_LIB_DIR, c)
        if os.path.isdir(d) and any(f.lower().endswith((".png", ".jpg")) for f in os.listdir(d)):
            return c
    return cands[-1]


def _force_safe_orm(mat, min_r=0.78, min_ao=0.82):
    if not mat or not mat.use_nodes:
        return mat
    nt = mat.node_tree
    bsdf = nt.nodes.get("MainBSDF")
    orm = nt.nodes.get("_BakeORM")
    if not bsdf or not orm:
        return mat
    for n in nt.nodes:
        if n.bl_idname == "ShaderNodeAmbientOcclusion":
            n.inputs["Distance"].default_value = 3.0
    if orm.inputs["Red"].is_linked:
        mx_ao = nt.nodes.new("ShaderNodeMath")
        mx_ao.operation = 'MAXIMUM'
        mx_ao.inputs[1].default_value = min_ao
        nt.links.new(orm.inputs["Red"].links[0].from_socket, mx_ao.inputs[0])
        nt.links.new(mx_ao.outputs["Value"], orm.inputs["Red"])
    else:
        orm.inputs["Red"].default_value = max(min_ao, orm.inputs["Red"].default_value)
    if bsdf.inputs["Roughness"].is_linked:
        mx_r = nt.nodes.new("ShaderNodeMath")
        mx_r.operation = 'MAXIMUM'
        mx_r.inputs[1].default_value = min_r
        nt.links.new(bsdf.inputs["Roughness"].links[0].from_socket, mx_r.inputs[0])
        nt.links.new(mx_r.outputs["Value"], bsdf.inputs["Roughness"])
        nt.links.new(mx_r.outputs["Value"], orm.inputs["Green"])
    else:
        bsdf.inputs["Roughness"].default_value = max(min_r, bsdf.inputs["Roughness"].default_value)
        orm.inputs["Green"].default_value = bsdf.inputs["Roughness"].default_value
    return mat


def _write_png_fast(arr_01, filepath):
    u8 = np.clip(arr_01 * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    h, w, c = u8.shape
    raw = np.concatenate([np.zeros((h, 1), dtype=np.uint8), u8.reshape(h, w * c)], axis=1).tobytes()
    def _chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    idat = zlib.compress(raw, level=4)
    with open(filepath, "wb") as wf:
        wf.write(b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b""))


def _make_hellhound_shader_loader():
    fur_set = _pick_pbr(["PH_MonsterBark", "Bark014", "Ground068", "Ground054"])
    flesh_set = _pick_pbr(["Leather037", "Ground068", "Rock035"])
    bone_set = _pick_pbr(["Rock035", "Ground068"])

    def _loader(mname):
        if mname == "_HH_Fur":
            m = hd.build_hybrid_cycles_material(
                "_HH_Fur", fur_set,
                base_tint=(0.48, 0.36, 0.30),
                edge_wear_color=(0.76, 0.62, 0.52), edge_wear_amount=0.38,
                crevice_color=(0.14, 0.06, 0.05), crevice_amount=0.36,
                blood_stain_amount=0.34, roughness_mult=1.18, metallic_override=0.0, box_scale=0.055, bump_strength=0.72,
            )
            return _force_safe_orm(m, 0.80, 0.82)
        if mname == "_HH_Flesh":
            m = hd.build_hybrid_cycles_material(
                "_HH_Flesh", flesh_set,
                base_tint=(0.74, 0.14, 0.12),
                edge_wear_color=(0.94, 0.28, 0.22), edge_wear_amount=0.36,
                crevice_color=(0.20, 0.03, 0.03), crevice_amount=0.40,
                blood_stain_amount=0.55, roughness_mult=0.68, metallic_override=0.0, box_scale=0.060, bump_strength=0.68,
            )
            return _force_safe_orm(m, 0.56, 0.82)
        if mname == "_HH_Bone":
            m = hd.build_hybrid_cycles_material(
                "_HH_Bone", bone_set,
                base_tint=(1.08, 1.00, 0.80),
                edge_wear_color=(1.22, 1.16, 0.98), edge_wear_amount=0.42,
                crevice_color=(0.34, 0.16, 0.12), crevice_amount=0.32,
                blood_stain_amount=0.18, roughness_mult=0.92, metallic_override=0.0, box_scale=0.065, bump_strength=0.42,
            )
            return _force_safe_orm(m, 0.68, 0.84)
        # Emisivo de ojos infernales (Mat_Zombie_Eye)
        mat = bpy.data.materials.get(mname)
        if not mat:
            mat = bpy.data.materials.new(name=mname)
            mat.use_nodes = True
            nt = mat.node_tree
            bsdf = nt.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Base Color"].default_value = (1.0, 0.34, 0.06, 1.0)
                bsdf.inputs["Roughness"].default_value = 0.18
                if "Emission Color" in bsdf.inputs:
                    bsdf.inputs["Emission Color"].default_value = (1.0, 0.34, 0.06, 1.0)
                    bsdf.inputs["Emission Strength"].default_value = 5.0
        return mat
    return _loader


# =============================================================================
# 1. CONSTRUCCION ANATOMICA + ARMATURE 24 HUESOS + 5 ANIMACIONES DEL HELLHOUND
# Orientacion en Blender (metros -> luego x100 cm):
#   +X = Frente (hocico), -X = Cola, +Z = Arriba, Z=0 = Suelo (patas apoyadas!)
# =============================================================================
def _build_hellhound_mesh():
    b = hd.HDMeshBuilder("SK_Beast_Hellhound")

    # A. Torso canino musculoso continuo (de cadera X=-0.38 a pecho/cuello X=+0.42, altura pecho Z=0.58)
    b.add_lofted_tube(
        [
            ((-0.44, 0.0, 0.56), 0.115, 0.108),  # Grupa trasera
            ((-0.30, 0.0, 0.55), 0.132, 0.122),  # Pelvis
            ((-0.12, 0.0, 0.52), 0.125, 0.112),  # Cintura delgada musculosa
            (( 0.08, 0.0, 0.56), 0.172, 0.156),  # Caja toracica profunda
            (( 0.26, 0.0, 0.60), 0.192, 0.172),  # Pecho ancho musculoso de rottweiler/lobo
            (( 0.40, 0.0, 0.65), 0.140, 0.132),  # Base del cuello
            (( 0.52, 0.0, 0.72), 0.104, 0.100),  # Cuello superior hacia craneo
        ],
        "_HH_Fur", segs_u=34, segs_v=28, lobe_freq=4, lobe_amp=0.06, noise_amp=0.008, noise_freq=9.0
    )

    # Flancos desgarrados sangrientos + 5 pares de costillas curvas expuestas (firma horror!)
    for side in (-1.0, 1.0):
        b.add_sculpted_sphere((0.12, side * 0.145, 0.55), (0.20, 0.055, 0.125), "_HH_Flesh", subdivisions=3, noise_amp=0.008)
        for ri in range(5):
            rx = 0.00 + ri * 0.058
            b.add_lofted_tube(
                [
                    ((rx,        side * 0.065, 0.68), 0.012, 0.011),
                    ((rx + 0.02, side * 0.188, 0.58), 0.011, 0.010),
                    ((rx + 0.03, side * 0.135, 0.43), 0.009, 0.009),
                ],
                "_HH_Bone", segs_u=12, segs_v=10
            )

    # Cresta dorsal de vertebras oseas sobresaliendo del lomo
    for si in range(7):
        sx = -0.26 + si * 0.095
        sz = 0.68 + (0.06 if si >= 4 else 0.0)
        b.add_lofted_tube(
            [
                ((sx, 0.0, sz - 0.02), 0.024, 0.018),
                ((sx - 0.035, 0.0, sz + 0.065), 0.005, 0.005),
            ],
            "_HH_Bone", segs_u=10, segs_v=6
        )

    # B. Craneo canino feroz + Hocico superior + Orejas puntiagudas echadas atras + Ojos infernales
    b.add_sculpted_sphere((0.58, 0.0, 0.74), (0.145, 0.118, 0.112), "_HH_Fur", subdivisions=4, noise_amp=0.005)
    # Hocico superior
    b.add_lofted_tube(
        [
            ((0.64, 0.0, 0.74), 0.088, 0.082),
            ((0.76, 0.0, 0.72), 0.068, 0.064),
            ((0.86, 0.0, 0.71), 0.048, 0.052),
        ],
        "_HH_Fur", segs_u=22, segs_v=12, noise_amp=0.004
    )
    # Trufa oscura / encia ensangrentada superior
    b.add_sculpted_sphere((0.88, 0.0, 0.72), (0.028, 0.032, 0.024), "_HH_Flesh", subdivisions=2)
    b.add_sculpted_sphere((0.75, 0.0, 0.68), (0.105, 0.054, 0.024), "_HH_Flesh", subdivisions=2)
    # Ojos encendidos + cejas fruncidas + orejas rasgadas echadas atras
    for side in (-1.0, 1.0):
        b.add_sculpted_sphere((0.675, side * 0.056, 0.785), (0.022, 0.020, 0.018), "Mat_Zombie_Eye", subdivisions=3)
        b.add_lofted_tube(
            [
                ((0.55, side * 0.082, 0.81), 0.036, 0.020),
                ((0.46, side * 0.115, 0.88), 0.022, 0.012),
                ((0.39, side * 0.130, 0.92), 0.006, 0.005),
            ],
            "_HH_Fur", segs_u=12, segs_v=8
        )
        # Colmillos superiores afilados
        for fx, fy, flen in ((0.83, 0.036, 0.052), (0.78, 0.044, 0.034), (0.73, 0.046, 0.030)):
            b.add_lofted_tube(
                [
                    ((fx, side * fy, 0.685), 0.0085, 0.0085),
                    ((fx + 0.004, side * fy, 0.685 - flen), 0.0018, 0.0018),
                ],
                "_HH_Bone", segs_u=8, segs_v=5
            )

    # C. Mandibula inferior separada geometricamente para abrir/cerrar con el hueso 'Jaw' (pivote en X=0.61, Z=0.66)
    b.add_lofted_tube(
        [
            ((0.61, 0.0, 0.65), 0.062, 0.068),
            ((0.74, 0.0, 0.635), 0.046, 0.052),
            ((0.84, 0.0, 0.632), 0.032, 0.038),
        ],
        "_HH_Flesh", segs_u=18, segs_v=10
    )
    # Lengua colgante + colmillos inferiores
    b.add_lofted_tube(
        [
            ((0.68, 0.0, 0.648), 0.024, 0.028),
            ((0.81, 0.0, 0.644), 0.016, 0.024),
        ],
        "_HH_Flesh", segs_u=12, segs_v=8
    )
    for side in (-1.0, 1.0):
        for fx, fy, flen in ((0.815, 0.030, 0.044), (0.76, 0.038, 0.028)):
            b.add_lofted_tube(
                [
                    ((fx, side * fy, 0.645), 0.0075, 0.0075),
                    ((fx + 0.003, side * fy, 0.645 + flen), 0.0016, 0.0016),
                ],
                "_HH_Bone", segs_u=8, segs_v=5
            )

    # D. Cola huesuda sinuosa (X=-0.43 hacia X=-0.88)
    b.add_lofted_tube(
        [
            ((-0.42, 0.0, 0.58), 0.044, 0.044),
            ((-0.56, 0.0, 0.62), 0.032, 0.032),
            ((-0.72, 0.0, 0.59), 0.022, 0.022),
            ((-0.88, 0.0, 0.53), 0.010, 0.010),
        ],
        "_HH_Fur", segs_u=16, segs_v=16, noise_amp=0.004
    )

    # E. 4 Patas caninas articuladas de 3 tramos (Hombro/Cadera -> Rodilla/Codo -> Corvejon/Muneca -> Garra en Z=0.0!)
    leg_defs = [
        # (is_front, side, hip_pos, knee_pos, ankle_pos, paw_pos)
        (True,  -1.0, ( 0.27, -0.155, 0.54), ( 0.21, -0.165, 0.30), ( 0.24, -0.160, 0.09), ( 0.31, -0.160, 0.03)),
        (True,   1.0, ( 0.27,  0.155, 0.54), ( 0.21,  0.165, 0.30), ( 0.24,  0.160, 0.09), ( 0.31,  0.160, 0.03)),
        (False, -1.0, (-0.31, -0.148, 0.54), (-0.25, -0.162, 0.32), (-0.36, -0.158, 0.14), (-0.29, -0.158, 0.03)),
        (False,  1.0, (-0.31,  0.148, 0.54), (-0.25,  0.162, 0.32), (-0.36,  0.158, 0.14), (-0.29,  0.158, 0.03)),
    ]
    for is_front, side, p0, p1, p2, p3 in leg_defs:
        r0 = 0.072 if is_front else 0.082
        b.add_lofted_tube(
            [
                ((p0[0], p0[1] * 0.85, p0[2] + 0.03), r0 * 1.05, r0 * 0.95),
                (p0, r0, r0 * 0.90),
                (p1, 0.048, 0.045),
                (p2, 0.034, 0.034),
                ((p3[0] - 0.03, p3[1], 0.038), 0.038, 0.042),
                ((p3[0] + 0.04, p3[1], 0.028), 0.030, 0.046),
            ],
            "_HH_Fur", segs_u=20, segs_v=22, lobe_freq=3, lobe_amp=0.06, noise_amp=0.003
        )
        # 3 Garras oseas afiladas por pata
        for cy_o in (-0.024, 0.0, 0.024):
            b.add_lofted_tube(
                [
                    ((p3[0] + 0.045, p3[1] + cy_o, 0.026), 0.008, 0.007),
                    ((p3[0] + 0.095, p3[1] + cy_o * 1.15, 0.008), 0.0018, 0.0018),
                ],
                "_HH_Bone", segs_u=8, segs_v=5
            )

    loader = _make_hellhound_shader_loader()
    # Escala nativa en METROS (1.0m = 100cm en UE5 con apply_unit_scale=True) para importar a ~95 cm reales (scale ~1.0)!
    obj = b.build_blender_object(uniform_scale=1.0, uv_mode="smart_atlas", sharp_angle_deg=48.0, material_loader=loader)
    return obj


def _create_hellhound_armature():
    """Crea un Armature canino real de 22 huesos en escala nativa METROS (+X frente, +Z arriba, Z=0 suelo)."""
    arm_data = bpy.data.armatures.new("HellhoundArmature")
    arm_obj = bpy.data.objects.new("Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones
    bone_defs_cm = [
        # (name, parent, head_cm, tail_cm)
        ("Root",         None,          (  0.0,   0.0,   0.0), (  0.0,   0.0,  22.0)),
        ("Pelvis",       "Root",        (-28.0,   0.0,  55.0), (-12.0,   0.0,  54.0)),
        ("Spine",        "Pelvis",      (-12.0,   0.0,  54.0), ( 12.0,   0.0,  57.0)),
        ("Chest",        "Spine",       ( 12.0,   0.0,  57.0), ( 38.0,   0.0,  64.0)),
        ("Neck",         "Chest",       ( 38.0,   0.0,  64.0), ( 54.0,   0.0,  73.0)),
        ("Head",         "Neck",        ( 54.0,   0.0,  73.0), ( 84.0,   0.0,  72.0)),
        ("Jaw",          "Head",        ( 60.0,   0.0,  66.0), ( 84.0,   0.0,  63.0)),
        ("Tail1",        "Pelvis",      (-42.0,   0.0,  58.0), (-58.0,   0.0,  62.0)),
        ("Tail2",        "Tail1",       (-58.0,   0.0,  62.0), (-74.0,   0.0,  58.0)),
        ("Tail3",        "Tail2",       (-74.0,   0.0,  58.0), (-90.0,   0.0,  52.0)),
        # Patas delanteras (3 segmentos: Upper -> Lower -> Paw)
        ("LegFL_Upper",  "Chest",       ( 27.0, -15.5,  54.0), ( 21.0, -16.5,  30.0)),
        ("LegFL_Lower",  "LegFL_Upper", ( 21.0, -16.5,  30.0), ( 24.0, -16.0,   9.0)),
        ("LegFL_Paw",    "LegFL_Lower", ( 24.0, -16.0,   9.0), ( 36.0, -16.0,   3.0)),
        ("LegFR_Upper",  "Chest",       ( 27.0,  15.5,  54.0), ( 21.0,  16.5,  30.0)),
        ("LegFR_Lower",  "LegFR_Upper", ( 21.0,  16.5,  30.0), ( 24.0,  16.0,   9.0)),
        ("LegFR_Paw",    "LegFR_Lower", ( 24.0,  16.0,   9.0), ( 36.0,  16.0,   3.0)),
        # Patas traseras (3 segmentos: Upper -> Lower -> Paw)
        ("LegBL_Upper",  "Pelvis",      (-31.0, -14.8,  54.0), (-25.0, -16.2,  32.0)),
        ("LegBL_Lower",  "LegBL_Upper", (-25.0, -16.2,  32.0), (-36.0, -15.8,  14.0)),
        ("LegBL_Paw",    "LegBL_Lower", (-36.0, -15.8,  14.0), (-24.0, -15.8,   3.0)),
        ("LegBR_Upper",  "Pelvis",      (-31.0,  14.8,  54.0), (-25.0,  16.2,  32.0)),
        ("LegBR_Lower",  "LegBR_Upper", (-25.0,  16.2,  32.0), (-36.0,  15.8,  14.0)),
        ("LegBR_Paw",    "LegBR_Lower", (-36.0,  15.8,  14.0), (-24.0,  15.8,   3.0)),
    ]
    bone_defs = [
        (bn, pn, (h[0] * 0.01, h[1] * 0.01, h[2] * 0.01), (t[0] * 0.01, t[1] * 0.01, t[2] * 0.01))
        for bn, pn, h, t in bone_defs_cm
    ]

    created = {}
    for bname, pname, h, t in bone_defs:
        bone = eb.new(bname)
        bone.head = Vector(h)
        bone.tail = Vector(t)
        if pname and pname in created:
            bone.parent = created[pname]
        created[bname] = bone

    bpy.ops.object.mode_set(mode='OBJECT')
    return arm_obj, bone_defs


def _point_seg_dist(pt, a, b):
    ab = b - a
    ab_l2 = ab.dot(ab)
    if ab_l2 < 1e-8:
        return (pt - a).length
    t = max(0.0, min(1.0, (pt - a).dot(ab) / ab_l2))
    return (pt - (a + ab * t)).length


def _assign_anatomical_skin_weights(mesh_obj, arm_obj, bone_defs):
    """Asigna pesos suaves C2 por segmento anatomico en METROS (deformacion impecable de mandibula, patas y columna!)."""
    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new(name="Armature", type='ARMATURE')
    mod.object = arm_obj

    vgroups = {}
    segs = []
    for bname, _, h, t in bone_defs:
        if bname == "Root":
            continue
        vgroups[bname] = mesh_obj.vertex_groups.new(name=bname)
        segs.append((bname, Vector(h), Vector(t)))

    for v in mesh_obj.data.vertices:
        co = v.co
        # Separacion anatomica limpia para mandibula inferior vs cabeza superior (metros)
        if co.x > 0.58 and co.z < 0.672:
            vgroups["Jaw"].add([v.index], 1.0, 'REPLACE')
            continue
        if co.x > 0.55 and co.z >= 0.672:
            w_h = min(1.0, (co.x - 0.55) / 0.08)
            vgroups["Head"].add([v.index], max(0.25, w_h), 'REPLACE')
            if w_h < 0.98:
                vgroups["Neck"].add([v.index], 1.0 - w_h, 'REPLACE')
            continue

        # Para piernas vs torso, filtrar por lateralidad |y| > 0.115 y z < 0.47 para cero tirones en costillas!
        dists = []
        for bname, ha, tb in segs:
            if bname == "Jaw":
                continue
            is_leg = bname.startswith("Leg")
            if is_leg:
                want_side = -1.0 if ("L_" in bname) else 1.0
                if (co.y * want_side) < 0.045 or co.z > 0.64:
                    continue
                if ("FL_" in bname or "FR_" in bname) and co.x < 0.02:
                    continue
                if ("BL_" in bname or "BR_" in bname) and co.x > -0.04:
                    continue
            else:
                if abs(co.y) > 0.125 and co.z < 0.42:
                    continue
            d = _point_seg_dist(co, ha, tb)
            dists.append((d, bname))

        dists.sort(key=lambda x: x[0])
        top = dists[:3]
        if not top:
            vgroups["Spine"].add([v.index], 1.0, 'REPLACE')
            continue
        w_raw = [(1.0 / ((d + 0.024) ** 3.2), bn) for d, bn in top]
        s_w = sum(w for w, _ in w_raw)
        for w, bn in w_raw:
            vgroups[bn].add([v.index], w / s_w, 'REPLACE')


def _set_bone_rot(pb, rx_deg, ry_deg, rz_deg, frame):
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), 'XYZ')
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def _set_bone_loc(pb, lx, ly, lz, frame):
    # Recibe cm y convierte a metros nativos de Blender (1m = 100cm en UE5)
    pb.location = Vector((lx * 0.01, ly * 0.01, lz * 0.01))
    pb.keyframe_insert(data_path="location", frame=frame)


def _clear_action(arm_obj):
    if arm_obj.animation_data:
        arm_obj.animation_data_clear()
    for pb in arm_obj.pose.bones:
        pb.location = Vector((0.0, 0.0, 0.0))
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
        pb.scale = Vector((1.0, 1.0, 1.0))


def _export_hellhound_fbx(arm_obj, mesh_obj, filepath, bake_anim=False):
    bpy.ops.object.select_all(action='DESELECT')
    arm_obj.select_set(True)
    if mesh_obj is not None:
        mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.export_scene.fbx(
        filepath=filepath,
        use_selection=True,
        object_types={'ARMATURE', 'MESH'} if mesh_obj is not None else {'ARMATURE'},
        global_scale=1.0,
        apply_unit_scale=False,
        apply_scale_options='FBX_SCALE_NONE',
        axis_forward='X',
        axis_up='Z',
        add_leaf_bones=False,
        armature_nodetype='NULL',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
        bake_anim=bake_anim,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False,
        bake_anim_step=1.0,
        bake_anim_simplify_factor=0.0,
    )
    print(f"[Hellhound FBX OK] {filepath} (anim={bake_anim}, dims={tuple(round(v, 3) for v in arm_obj.dimensions)})")


def _author_and_export_hellhound_anims(arm_obj, out_dir):
    scene = bpy.context.scene
    scene.render.fps = 30
    pb = arm_obj.pose.bones

    # 1. GALLOP (24 frames @ 30fps = 0.80s ciclo galope rotatorio canino real!)
    _clear_action(arm_obj)
    n_f = 24
    scene.frame_start = 1
    scene.frame_end = n_f
    for f in range(1, n_f + 1):
        ph = ((f - 1) / float(n_f)) * math.tau
        _set_bone_loc(pb["Pelvis"], 0.0, math.sin(ph) * 2.5, math.cos(ph) * 7.5, f)
        _set_bone_rot(pb["Pelvis"], math.sin(ph) * 5.0, math.cos(ph) * 14.0, math.sin(ph) * 4.0, f)
        _set_bone_rot(pb["Spine"],  0.0, -math.cos(ph) * 18.0, math.sin(ph) * 5.0, f)
        _set_bone_rot(pb["Chest"],  0.0, -math.cos(ph - 0.3) * 14.0, -math.sin(ph) * 5.0, f)
        _set_bone_rot(pb["Neck"],   0.0,  math.cos(ph) * 12.0, 0.0, f)
        _set_bone_rot(pb["Head"],   math.sin(ph) * 4.0, -math.cos(ph) * 8.0, 0.0, f)
        _set_bone_rot(pb["Jaw"],    0.0, 14.0 + abs(math.sin(ph)) * 16.0, 0.0, f)
        _set_bone_rot(pb["Tail1"],  0.0, -14.0 + math.sin(ph - 0.4) * 20.0, math.cos(ph) * 16.0, f)
        _set_bone_rot(pb["Tail2"],  0.0,  math.sin(ph - 0.9) * 24.0, math.cos(ph - 0.6) * 22.0, f)
        _set_bone_rot(pb["Tail3"],  0.0,  math.sin(ph - 1.4) * 28.0, math.cos(ph - 1.2) * 26.0, f)
        # Fases rotatorias caninas: FL(0), FR(+0.85), BR(+3.0), BL(+3.85)
        for prefix, phase_off, is_front in (("LegFL", 0.0, True), ("LegFR", 0.85, True), ("LegBR", 3.0, False), ("LegBL", 3.85, False)):
            p_l = ph + phase_off
            swing = math.sin(p_l)
            lift = max(0.0, math.cos(p_l))
            up_p = swing * (42.0 if is_front else 46.0)
            lo_p = (-lift * 52.0 + max(0.0, -swing) * 18.0) if is_front else (lift * 48.0 - max(0.0, swing) * 22.0)
            pw_p = lift * 32.0 - max(0.0, -math.cos(p_l)) * 14.0
            _set_bone_rot(pb[f"{prefix}_Upper"], 0.0, up_p, 0.0, f)
            _set_bone_rot(pb[f"{prefix}_Lower"], 0.0, lo_p, 0.0, f)
            _set_bone_rot(pb[f"{prefix}_Paw"],   0.0, pw_p, 0.0, f)
    _export_hellhound_fbx(arm_obj, None, os.path.join(out_dir, "Anim_Hellhound_Gallop.fbx"), bake_anim=True)

    # 2. BITE ATTACK (18 frames @ 30fps = 0.60s: amague atras + dentellada feroz 48 deg!)
    _clear_action(arm_obj)
    n_f = 18
    scene.frame_start = 1
    scene.frame_end = n_f
    for f in range(1, n_f + 1):
        u = (f - 1) / float(n_f - 1)
        if u < 0.35:
            w = u / 0.35
            _set_bone_loc(pb["Pelvis"], -14.0 * w, 0.0, -6.0 * w, f)
            _set_bone_rot(pb["Spine"], 0.0, -14.0 * w, 0.0, f)
            _set_bone_rot(pb["Chest"], 0.0, -12.0 * w, 0.0, f)
            _set_bone_rot(pb["Head"],  0.0, -16.0 * w, 0.0, f)
            _set_bone_rot(pb["Jaw"],   0.0,  46.0 * w, 0.0, f)
            for pf in ("LegFL", "LegFR"):
                _set_bone_rot(pb[f"{pf}_Upper"], 0.0, 26.0 * w, 0.0, f)
                _set_bone_rot(pb[f"{pf}_Lower"], 0.0, -34.0 * w, 0.0, f)
        elif u < 0.68:
            w = (u - 0.35) / 0.33
            _set_bone_loc(pb["Pelvis"], -14.0 + 38.0 * w, 0.0, -6.0 + 16.0 * math.sin(w * math.pi), f)
            _set_bone_rot(pb["Spine"], 0.0, -14.0 + 32.0 * w, 0.0, f)
            _set_bone_rot(pb["Chest"], 0.0, -12.0 + 28.0 * w, 0.0, f)
            _set_bone_rot(pb["Head"],  10.0 * math.sin(w * math.pi), -16.0 + 28.0 * w, 0.0, f)
            # Cierre brusco de mandibula al llegar a w=0.7!
            jaw_a = 48.0 * max(0.0, 1.0 - max(0.0, (w - 0.35) / 0.45))
            _set_bone_rot(pb["Jaw"],   0.0, jaw_a, 0.0, f)
            for pf in ("LegFL", "LegFR"):
                _set_bone_rot(pb[f"{pf}_Upper"], 0.0, 26.0 - 72.0 * w, 0.0, f)
                _set_bone_rot(pb[f"{pf}_Lower"], 0.0, -34.0 + 30.0 * w, 0.0, f)
        else:
            w = (u - 0.68) / 0.32
            _set_bone_loc(pb["Pelvis"], 24.0 * (1.0 - w), 0.0, 0.0, f)
            _set_bone_rot(pb["Spine"], 0.0, 18.0 * (1.0 - w), 0.0, f)
            _set_bone_rot(pb["Chest"], 0.0, 16.0 * (1.0 - w), 0.0, f)
            _set_bone_rot(pb["Head"],  0.0, 12.0 * (1.0 - w), 0.0, f)
            _set_bone_rot(pb["Jaw"],   0.0,  6.0 * (1.0 - w), 0.0, f)
            for pf in ("LegFL", "LegFR"):
                _set_bone_rot(pb[f"{pf}_Upper"], 0.0, -46.0 * (1.0 - w), 0.0, f)
                _set_bone_rot(pb[f"{pf}_Lower"], 0.0,  -4.0 * (1.0 - w), 0.0, f)
        _set_bone_rot(pb["Tail1"], 0.0, 22.0 * math.sin(u * math.tau), 18.0 * math.cos(u * math.tau), f)
    _export_hellhound_fbx(arm_obj, None, os.path.join(out_dir, "Anim_Hellhound_Bite.fbx"), bake_anim=True)

    # 3. LEAP POUNCE (15 frames @ 30fps = 0.50s)
    _clear_action(arm_obj)
    n_f = 15
    scene.frame_start = 1
    scene.frame_end = n_f
    for f in range(1, n_f + 1):
        u = (f - 1) / float(n_f - 1)
        arc = math.sin(u * math.pi)
        _set_bone_loc(pb["Pelvis"], 0.0, 0.0, arc * 16.0, f)
        _set_bone_rot(pb["Pelvis"], 0.0, -24.0 * (1.0 - 2.0 * u), 0.0, f)
        _set_bone_rot(pb["Spine"],  0.0,  22.0 * arc, 0.0, f)
        _set_bone_rot(pb["Jaw"],    0.0,  42.0 * arc, 0.0, f)
        for pf in ("LegFL", "LegFR"):
            _set_bone_rot(pb[f"{pf}_Upper"], 0.0, -52.0 * arc, 0.0, f)
            _set_bone_rot(pb[f"{pf}_Lower"], 0.0, -14.0 * arc, 0.0, f)
        for pf in ("LegBL", "LegBR"):
            _set_bone_rot(pb[f"{pf}_Upper"], 0.0,  56.0 * arc, 0.0, f)
            _set_bone_rot(pb[f"{pf}_Lower"], 0.0,  22.0 * arc, 0.0, f)
    _export_hellhound_fbx(arm_obj, None, os.path.join(out_dir, "Anim_Hellhound_Leap.fbx"), bake_anim=True)

    # 4. HIT FLINCH (12 frames @ 30fps = 0.40s)
    _clear_action(arm_obj)
    n_f = 12
    scene.frame_start = 1
    scene.frame_end = n_f
    for f in range(1, n_f + 1):
        u = (f - 1) / float(n_f - 1)
        env = math.sin(u * math.pi)
        _set_bone_loc(pb["Pelvis"], -10.0 * env, 0.0, -4.0 * env, f)
        _set_bone_rot(pb["Pelvis"], 14.0 * env, -18.0 * env, 12.0 * env, f)
        _set_bone_rot(pb["Neck"],   0.0, -24.0 * env, 26.0 * env, f)
        _set_bone_rot(pb["Head"],   18.0 * env, -22.0 * env, 22.0 * env, f)
        _set_bone_rot(pb["Jaw"],    0.0, 34.0 * env, 0.0, f)
    _export_hellhound_fbx(arm_obj, None, os.path.join(out_dir, "Anim_Hellhound_Hit.fbx"), bake_anim=True)

    # 5. DEATH COLLAPSE (26 frames @ 30fps = 0.87s: rueda de costado y cae exanime al piso!)
    _clear_action(arm_obj)
    n_f = 26
    scene.frame_start = 1
    scene.frame_end = n_f
    for f in range(1, n_f + 1):
        u = (f - 1) / float(n_f - 1)
        ease = 1.0 - (1.0 - u) ** 2.3
        twitch = math.sin(u * 26.0) * 6.0 * (1.0 - u) if u > 0.55 else 0.0
        _set_bone_loc(pb["Pelvis"], -12.0 * ease, 8.0 * ease, -41.0 * ease, f)
        _set_bone_rot(pb["Pelvis"], 88.0 * ease, 16.0 * ease, -18.0 * ease, f)
        _set_bone_rot(pb["Spine"],  0.0, 18.0 * ease, 14.0 * ease, f)
        _set_bone_rot(pb["Neck"],   0.0, 24.0 * ease, 16.0 * ease, f)
        _set_bone_rot(pb["Jaw"],    0.0, 28.0 * ease, 0.0, f)
        for pf, sg in (("LegFL", 1.0), ("LegFR", -1.0), ("LegBL", 1.0), ("LegBR", -1.0)):
            _set_bone_rot(pb[f"{pf}_Upper"], sg * 24.0 * ease, (30.0 * sg) * ease + twitch, 0.0, f)
            _set_bone_rot(pb[f"{pf}_Lower"], 0.0, -38.0 * ease - twitch, 0.0, f)
    _export_hellhound_fbx(arm_obj, None, os.path.join(out_dir, "Anim_Hellhound_Death.fbx"), bake_anim=True)


def build_rigged_hellhound():
    os.makedirs(HELLHOUND_OUT, exist_ok=True)
    hd.clear_scene()
    hd.setup_cycles_gpu(samples=18)

    mesh_obj = _build_hellhound_mesh()
    # Si el Atlas 2048x2048 PBR del Hellhound ya esta horneado (y tiene las mismas UVs), reutilizarlo para velocidad; sino hornear en Cycles GPU
    dp_hh = os.path.join(TEX_OUT_DIR, "T_Hero_Hellhound_D.png")
    np_hh = os.path.join(TEX_OUT_DIR, "T_Hero_Hellhound_N.png")
    op_hh = os.path.join(TEX_OUT_DIR, "T_Hero_Hellhound_ORM.png")
    if not (os.path.exists(dp_hh) and os.path.exists(np_hh) and os.path.exists(op_hh)):
        hd.bake_object_pbr_maps(mesh_obj, "T_Hero_Hellhound", out_dir=TEX_OUT_DIR, resolution=2048, samples=18)
    else:
        print("[Hellhound Atlas 2K Cache] Reutilizando T_Hero_Hellhound_D/N/ORM.png existente.")

    # Garantizar ORM 100% seguro (AO >= 0.82, Roughness >= 0.78, Metallic = 0.0)
    op = os.path.join(TEX_OUT_DIR, "T_Hero_Hellhound_ORM.png")
    if os.path.exists(op):
        img = bpy.data.images.load(op, check_existing=False)
        img.colorspace_settings.name = 'Non-Color'
        w, h = img.size[0], img.size[1]
        arr = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(arr)
        bpy.data.images.remove(img)
        arr = arr.reshape((h, w, 4))[::-1, :, :3]
        arr_safe = np.stack([
            np.clip(arr[..., 0], 0.82, 1.0),
            np.clip(arr[..., 1], 0.78, 0.96),
            np.zeros((h, w), dtype=np.float32),
        ], axis=-1)
        _write_png_fast(arr_safe, op)

    # Reasignar los slots a 2 materiales limpios para UE5: Mat_Hero_Hellhound + Mat_Zombie_Eye
    bu.PALETTE["Mat_Hero_Hellhound"] = {"color": (0.45, 0.35, 0.30, 1.0), "metallic": 0.0, "roughness": 0.84}
    hero_mat = bu.get_or_create_material("Mat_Hero_Hellhound")
    eye_mat = bu.get_or_create_material("Mat_Zombie_Eye")
    mesh = mesh_obj.data
    old_names = [m.name if m else "" for m in mesh.materials]
    poly_old = [old_names[p.material_index] if p.material_index < len(old_names) else "" for p in mesh.polygons]
    mesh.materials.clear()
    mesh.materials.append(hero_mat)
    mesh.materials.append(eye_mat)
    for poly, oname in zip(mesh.polygons, poly_old):
        poly.material_index = 1 if oname == "Mat_Zombie_Eye" else 0

    arm_obj, bone_defs = _create_hellhound_armature()
    _assign_anatomical_skin_weights(mesh_obj, arm_obj, bone_defs)

    # Exportar SkeletalMesh en pose neutra + las 5 animaciones reales!
    _clear_action(arm_obj)
    _export_hellhound_fbx(arm_obj, mesh_obj, os.path.join(HELLHOUND_OUT, "SK_Beast_Hellhound.fbx"), bake_anim=False)
    _author_and_export_hellhound_anims(arm_obj, HELLHOUND_OUT)
    print("=== HELLHOUND ESQUELETAL (22 HUESOS + 5 ANIMACIONES + ATLAS 2K) EXPORTADO ===")


# =============================================================================
# 2. CASQUILLOS BALISTICOS 3D (LATON + ESCOPETA CALIBRE 12) + GUANTES FPS KEVLAR
# =============================================================================
def build_weapon_shell_casings():
    # A. Casquillo de laton mecanizado (SM_FX_BrassCasing.fbx)
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_FX_BrassCasing")
    b.add_cylinder_hd((-0.022, 0.0, 0.0), 0.0068, 0.0068, 0.0032, "Mat_Brass_Aged", segments=16, rot_deg=(0.0, 90.0, 0.0))
    b.add_cylinder_hd((-0.018, 0.0, 0.0), 0.0056, 0.0056, 0.0036, "Mat_Brass_Aged", segments=16, rot_deg=(0.0, 90.0, 0.0))
    b.add_cylinder_hd(( 0.002, 0.0, 0.0), 0.0066, 0.0058, 0.036,  "Mat_Brass_Aged", segments=16, rot_deg=(0.0, 90.0, 0.0))
    b.add_cylinder_hd(( 0.023, 0.0, 0.0), 0.0046, 0.0045, 0.009,  "Mat_Brass_Aged", segments=16, rot_deg=(0.0, 90.0, 0.0))
    b.finish_and_export(OUTPUT_DIR, uniform_scale=100.0, uv_mode="box", uv_box_cm=8.0, sharp_angle_deg=35.0, material_loader=bu.get_or_create_material, also_staging_dir=STAGING_DIR)

    # B. Cartucho rojo calibre 12 de escopeta (SM_FX_ShotgunShell.fbx)
    hd.clear_scene()
    b2 = hd.HDMeshBuilder("SM_FX_ShotgunShell")
    b2.add_cylinder_hd((-0.032, 0.0, 0.0), 0.0112, 0.0112, 0.0032, "Mat_Brass_Aged", segments=18, rot_deg=(0.0, 90.0, 0.0))
    b2.add_cylinder_hd((-0.022, 0.0, 0.0), 0.0102, 0.0102, 0.018,  "Mat_Brass_Aged", segments=18, rot_deg=(0.0, 90.0, 0.0))
    b2.add_cylinder_hd(( 0.010, 0.0, 0.0), 0.0098, 0.0096, 0.048,  "Mat_Lamp_Red",   segments=18, rot_deg=(0.0, 90.0, 0.0))
    b2.finish_and_export(OUTPUT_DIR, uniform_scale=100.0, uv_mode="box", uv_box_cm=10.0, sharp_angle_deg=35.0, material_loader=bu.get_or_create_material, also_staging_dir=STAGING_DIR)
    print("=== CASQUILLOS 3D (SM_FX_BrassCasing + SM_FX_ShotgunShell) EXPORTADOS ===")


def main():
    build_rigged_hellhound()
    build_weapon_shell_casings()


if __name__ == "__main__":
    main()
