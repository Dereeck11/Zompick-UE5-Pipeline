# -*- coding: utf-8 -*-
"""
gen_15_aaa_zombies_and_dogs.py
Esculpido Organico Continuo tipo ZBrush (Desplazamiento Radial Suave C2 sobre Mallas Subdivididas de Alta Densidad)
+ Texturizado PBR 2K Mate (Cero Brillo Plastico, Cero Hombros de Muñeco, Cero Labios Rojos):
1. SM_Zombie_*      — Ref 1 Centro: Caminante demacrado con camisa de cuello rasgada, jeans rotos y pies descalzos.
2. SM_ZombieLab_*   — Ref 1 Izq/Der: Caminante con chaqueta abierta sobre camiseta ensangrentada y ojos asimetricos.
3. SM_ZombieGuard_* — Ref 2: Acechador feral encorvado con capucha oscura, visceras abdominales y garrote de hueso.
4. SM_ZombieFat_*   — Ref 4 y 5: Abominacion obesa con enorme panza desnuda cicatrizada/crateres, abrigo abierto y puas oseas.
5. SM_ZombieDwarf_* — Ref 3: Zombi verde necrotico cabezón de enormes ojos naranja intenso, camiseta sucia y shorts rotos.
"""
import os
import sys
import json
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler, noise

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
STAGING_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_utils as bu
import hd_aaa_builder as hd


def _register_manifest_entries(entries_dict):
    man_path = os.path.join(TEX_OUT_DIR, "textures_v3_polish_manifest.json")
    data = {}
    if os.path.exists(man_path):
        try:
            with open(man_path, "r", encoding="utf-8") as rf:
                data.update(json.load(rf))
        except Exception:
            pass
    data.update(entries_dict)
    os.makedirs(TEX_OUT_DIR, exist_ok=True)
    with open(man_path, "w", encoding="utf-8") as wf:
        json.dump(data, wf, indent=2)


def _create_flat_or_emissive_mat(name, color_rgba, roughness=0.82, emission_strength=0.0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    out_n.name = "MatOut"
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "MainBSDF"
    bsdf.inputs["Base Color"].default_value = color_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if emission_strength > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = color_rgba
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    comb_orm = nt.nodes.new("ShaderNodeCombineColor")
    comb_orm.name = "_BakeORM"
    comb_orm.inputs["Red"].default_value = 1.0
    comb_orm.inputs["Green"].default_value = roughness
    comb_orm.inputs["Blue"].default_value = 0.0

    emit_bake = nt.nodes.new("ShaderNodeEmission")
    emit_bake.name = "_BakeEmit"
    return mat


def _force_min_roughness_on_mat(mat, min_rough=0.78, min_ao=0.78):
    """Evita brillo plastico en ORM.G y evita que ORM.R (AO) oscurezca a negro las caras en Unreal Engine!"""
    if not mat or not mat.use_nodes:
        return mat
    nt = mat.node_tree
    bsdf = nt.nodes.get("MainBSDF")
    orm = nt.nodes.get("_BakeORM")
    if not bsdf or not orm:
        return mat
    for n in nt.nodes:
        if n.bl_idname == "ShaderNodeAmbientOcclusion":
            n.inputs["Distance"].default_value = 2.2
    if orm.inputs["Red"].is_linked:
        ao_src = orm.inputs["Red"].links[0].from_socket
        mx_ao = nt.nodes.new("ShaderNodeMath")
        mx_ao.operation = 'MAXIMUM'
        mx_ao.inputs[1].default_value = min_ao
        nt.links.new(ao_src, mx_ao.inputs[0])
        nt.links.new(mx_ao.outputs["Value"], orm.inputs["Red"])
    else:
        orm.inputs["Red"].default_value = max(min_ao, orm.inputs["Red"].default_value)
    if bsdf.inputs["Roughness"].is_linked:
        src = bsdf.inputs["Roughness"].links[0].from_socket
        mx = nt.nodes.new("ShaderNodeMath")
        mx.operation = 'MAXIMUM'
        mx.inputs[1].default_value = min_rough
        nt.links.new(src, mx.inputs[0])
        nt.links.new(mx.outputs["Value"], bsdf.inputs["Roughness"])
        nt.links.new(mx.outputs["Value"], orm.inputs["Green"])
    else:
        bsdf.inputs["Roughness"].default_value = max(min_rough, bsdf.inputs["Roughness"].default_value)
        orm.inputs["Green"].default_value = bsdf.inputs["Roughness"].default_value
    return mat


# =============================================================================
# MOTOR DE PINCELES DE ESCULPIDO RADIAL C2 (TIPO ZBRUSH GRAB / CARVE / INFLATE)
# =============================================================================
def _apply_sculpt_strokes(verts, strokes):
    """
    Aplica pinceles suaves C2 w = (1 - (d/R)^2)^2 sobre una malla de alta densidad:
    Cada stroke es (center_xyz, radius_xyz_or_float, delta_xyz).
    Permite tallar cuencas oculares, mejillas demacradas hundidas, bocas abiertas oscuras,
    arcos superciliares furiosos, pliegues de panza y crateres de carne reales!
    """
    for center, rad, delta in strokes:
        cx, cy, cz = center
        if isinstance(rad, (int, float)):
            rx = ry = rz = float(rad)
        else:
            rx, ry, rz = float(rad[0]), float(rad[1]), float(rad[2])
        dx, dy, dz = delta
        inv_rx, inv_ry, inv_rz = 1.0 / max(1e-5, rx), 1.0 / max(1e-5, ry), 1.0 / max(1e-5, rz)
        for v in verts:
            ux = (v.co.x - cx) * inv_rx
            uy = (v.co.y - cy) * inv_ry
            uz = (v.co.z - cz) * inv_rz
            d2 = ux * ux + uy * uy + uz * uz
            if d2 < 1.0:
                w = (1.0 - d2)
                w = w * w
                v.co.x += dx * w
                v.co.y += dy * w
                v.co.z += dz * w


def _paint_cavity_faces(bm, verts, box_center, box_radii, mat_idx):
    """Pinta el fondo profundo de una cavidad tallada (boca interna, cuencas, crateres) con material oscuro/gore."""
    cx, cy, cz = box_center
    rx, ry, rz = box_radii
    vset = set(verts)
    for f in bm.faces:
        if not all(v in vset for v in f.verts):
            continue
        fc = f.calc_center_median()
        u2 = ((fc.x - cx) / rx) ** 2 + ((fc.y - cy) / ry) ** 2 + ((fc.z - cz) / rz) ** 2
        if u2 <= 1.0:
            f.material_index = mat_idx


def _catmull_scalar(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def _interp_body_sections(sections, segs_v):
    n = len(sections)
    norm_sec = [tuple(list(s) + ([0.0] if len(s) == 5 else [])) for s in sections]
    def _get(idx):
        if idx < 0:
            s0, s1 = norm_sec[0], norm_sec[1]
            return tuple(s0[k] + (s0[k] - s1[k]) if k < 3 else s0[k] for k in range(6))
        if idx >= n:
            s0, s1 = norm_sec[-1], norm_sec[-2]
            return tuple(s0[k] + (s0[k] - s1[k]) if k < 3 else s0[k] for k in range(6))
        return norm_sec[idx]

    out = []
    for iv in range(segs_v):
        ug = (iv / max(1, segs_v - 1)) * (n - 1)
        seg = min(n - 2, int(math.floor(ug)))
        t = ug - seg
        a, b0, c, d = _get(seg - 1), _get(seg), _get(seg + 1), _get(seg + 2)
        vals = [_catmull_scalar(a[k], b0[k], c[k], d[k], t) for k in range(6)]
        out.append((vals[0], vals[1], vals[2], max(0.002, vals[3]), max(0.002, vals[4]), vals[5]))
    return out


def _add_body_loft(
    b,
    sections,
    mat_name,
    segs_u=40,
    segs_v=26,
    muscle_lobes=0,
    muscle_amp=0.0,
    noise_amp=0.003,
    noise_freq=9.0,
    seed=11.0,
    cap_bottom=True,
    cap_top=True,
):
    stats = _interp_body_sections(sections, segs_v)
    mat_idx = b._get_mat_idx(mat_name)
    rings = []
    all_verts = []

    for iv, (cx, cy, cz, dx, wy, fasym) in enumerate(stats):
        vf = iv / max(1, segs_v - 1)
        efade = math.sin(vf * math.pi)
        ring = []
        for iu in range(segs_u):
            ang = (2.0 * math.pi * iu) / segs_u
            ca, sa = math.cos(ang), math.sin(ang)
            mod = 1.0
            if muscle_lobes > 0 and abs(muscle_amp) > 1e-5:
                mod += muscle_amp * efade * math.cos(muscle_lobes * ang + vf * 1.4)
            dx_use = dx * (1.0 + fasym * max(0.0, ca) - fasym * 0.35 * max(0.0, -ca))
            pt = Vector((cx + ca * dx_use * mod, cy + sa * wy * mod, cz))
            if noise_amp > 1e-5:
                nv = noise.fractal((pt + Vector((seed, seed * 1.3, seed * 0.7))) * noise_freq, 0.85, 2.0, 3)
                pt += Vector((ca, sa, 0.0)) * (nv * noise_amp * (0.35 + 0.65 * efade))
            v = b.bm.verts.new(pt)
            ring.append(v)
            all_verts.append(v)
        rings.append(ring)

    for iv in range(segs_v - 1):
        r0, r1 = rings[iv], rings[iv + 1]
        for iu in range(segs_u):
            iun = (iu + 1) % segs_u
            try:
                f = b.bm.faces.new((r0[iu], r0[iun], r1[iun], r1[iu]))
                f.material_index = mat_idx
                f.smooth = True
            except ValueError:
                pass

    if cap_bottom:
        cx0, cy0, cz0, dx0, wy0, _ = stats[0]
        vp = b.bm.verts.new((cx0, cy0, cz0 - min(dx0, wy0) * 0.28))
        all_verts.append(vp)
        for iu in range(segs_u):
            iun = (iu + 1) % segs_u
            try:
                f = b.bm.faces.new((vp, rings[0][iun], rings[0][iu]))
                f.material_index = mat_idx
                f.smooth = True
            except ValueError:
                pass

    if cap_top:
        cx1, cy1, cz1, dx1, wy1, _ = stats[-1]
        vp = b.bm.verts.new((cx1, cy1, cz1 + min(dx1, wy1) * 0.28))
        all_verts.append(vp)
        for iu in range(segs_u):
            iun = (iu + 1) % segs_u
            try:
                f = b.bm.faces.new((rings[-1][iu], rings[-1][iun], vp))
                f.material_index = mat_idx
                f.smooth = True
            except ValueError:
                pass
    return all_verts


def _add_open_garment(
    b,
    sections,
    mat_name,
    open_front_deg=0.0,
    thickness=0.007,
    folds=11,
    fold_amp=0.008,
    tear_bottom=0.055,
    tear_top=0.0,
    segs_u=44,
    segs_v=20,
    seed=23,
):
    stats = _interp_body_sections(sections, segs_v)
    rng = random.Random(seed)
    t_phases = [(rng.uniform(0.0, math.tau), rng.uniform(0.45, 1.0)) for _ in range(6)]

    def _tear_val(ang):
        s = 0.0
        for k, (ph, w) in enumerate(t_phases, start=2):
            s += math.sin(ang * (k + 1) + ph) * w
        return s / 3.4

    half_open = math.radians(open_front_deg)
    valid_angles = []
    if open_front_deg > 1.0:
        span = 2.0 * math.pi - 2.0 * half_open
        for j in range(segs_u):
            valid_angles.append(half_open + span * (j / max(1, segs_u - 1)))
        wrap_closed = False
    else:
        for j in range(segs_u):
            valid_angles.append((2.0 * math.pi * j) / segs_u)
        wrap_closed = True

    nu = len(valid_angles)
    outer_g, inner_g = [], []
    for iv, (cx, cy, cz, dx, wy, fasym) in enumerate(stats):
        vf = iv / max(1, segs_v - 1)
        r_out, r_in = [], []
        for ang in valid_angles:
            ca, sa = math.cos(ang), math.sin(ang)
            fw = math.sin(folds * ang + vf * 2.1) * fold_amp * (0.35 + 0.65 * (1.0 - vf))
            z_tear = 0.0
            if tear_bottom > 1e-4 and vf < 0.42:
                z_tear -= ((0.42 - vf) / 0.42) * tear_bottom * max(0.0, _tear_val(ang) + 0.45)
            if tear_top > 1e-4 and vf > 0.68:
                z_tear += ((vf - 0.68) / 0.32) * tear_top * max(0.0, _tear_val(ang + 1.9) + 0.40)

            dx_use = dx * (1.0 + fasym * max(0.0, ca) - fasym * 0.30 * max(0.0, -ca))
            rx_v = ca * dx_use
            ry_v = sa * wy
            rlen = max(1e-6, math.hypot(rx_v, ry_v))
            ux, uy = rx_v / rlen, ry_v / rlen

            ox = cx + rx_v + ux * fw
            oy = cy + ry_v + uy * fw
            oz = cz + z_tear
            r_out.append(b.bm.verts.new((ox, oy, oz)))
            r_in.append(b.bm.verts.new((ox - ux * thickness, oy - uy * thickness, oz)))
        outer_g.append(r_out)
        inner_g.append(r_in)

    mat_idx = b._get_mat_idx(mat_name)
    def _qf(va, vb, vc, vd):
        try:
            f = b.bm.faces.new((va, vb, vc, vd))
            f.material_index = mat_idx
            f.smooth = True
        except ValueError:
            pass

    max_j = nu if wrap_closed else (nu - 1)
    for iv in range(segs_v - 1):
        for j in range(max_j):
            jn = (j + 1) % nu
            _qf(outer_g[iv][j], outer_g[iv][jn], outer_g[iv + 1][jn], outer_g[iv + 1][j])
            _qf(inner_g[iv + 1][j], inner_g[iv + 1][jn], inner_g[iv][jn], inner_g[iv][j])
    for j in range(max_j):
        jn = (j + 1) % nu
        _qf(inner_g[0][j], inner_g[0][jn], outer_g[0][jn], outer_g[0][j])
        _qf(outer_g[-1][j], outer_g[-1][jn], inner_g[-1][jn], inner_g[-1][j])
    if not wrap_closed:
        for iv in range(segs_v - 1):
            _qf(inner_g[iv][0], outer_g[iv][0], outer_g[iv + 1][0], inner_g[iv + 1][0])
            _qf(outer_g[iv][-1], inner_g[iv][-1], inner_g[iv + 1][-1], inner_g[iv + 1][-1])


def _add_zombie_bare_foot(b, ankle_xy, z_ground, side, scale=1.0, clawed=False):
    ax, ay = ankle_xy
    sc = scale
    b.add_lofted_tube(
        [
            ((ax - 0.036 * sc, ay, z_ground + 0.028 * sc), 0.028 * sc, 0.032 * sc),
            ((ax + 0.015 * sc, ay, z_ground + 0.030 * sc), 0.026 * sc, 0.036 * sc),
            ((ax + 0.076 * sc, ay + side * 0.004 * sc, z_ground + 0.022 * sc), 0.020 * sc, 0.046 * sc),
            ((ax + 0.114 * sc, ay + side * 0.006 * sc, z_ground + 0.016 * sc), 0.015 * sc, 0.048 * sc),
        ],
        "_Src_ZSkin", segs_u=18, segs_v=12
    )
    toe_specs = [
        (-0.032, 0.044, 0.0125, -5.0),
        (-0.013, 0.040, 0.0090,  2.0),
        ( 0.004, 0.037, 0.0085,  6.0),
        ( 0.020, 0.032, 0.0080, 10.0),
        ( 0.035, 0.026, 0.0072, 15.0),
    ]
    for ty_rel, tlen, trad, splay_deg in toe_specs:
        ty0 = ay + side * ty_rel * sc
        tx0 = ax + (0.114 - abs(ty_rel) * 0.22) * sc
        ang_y = math.radians(side * splay_deg)
        tx1 = tx0 + math.cos(ang_y) * tlen * sc
        ty1 = ty0 + math.sin(ang_y) * tlen * sc
        b.add_lofted_tube(
            [
                ((tx0, ty0, z_ground + 0.015 * sc), trad * sc, trad * 1.05 * sc),
                ((tx1, ty1, z_ground + 0.010 * sc), trad * 0.72 * sc, trad * 0.78 * sc),
            ],
            "_Src_ZSkin", segs_u=10, segs_v=6
        )
        if clawed:
            nlen = 0.018 * sc
            b.add_lofted_tube(
                [
                    ((tx1, ty1, z_ground + 0.010 * sc), trad * 0.52 * sc, trad * 0.42 * sc),
                    ((tx1 + math.cos(ang_y) * nlen, ty1 + math.sin(ang_y) * nlen, z_ground + 0.003 * sc), 0.0014 * sc, 0.0014 * sc),
                ],
                "_Src_ZBone", segs_u=8, segs_v=5
            )


def _pick_pbr_set(candidates):
    pbr_root = os.path.join(SCRIPT_DIR, "pbr_library")
    for c in candidates:
        d = os.path.join(pbr_root, c)
        if os.path.isdir(d) and any(f.lower().endswith((".png", ".jpg")) for f in os.listdir(d)):
            return c
    return candidates[-1]


def _make_zombie_shader_loader(
    tag,
    skin_tint=(0.95, 1.12, 0.78),
    cloth_tint=(0.68, 0.84, 0.96),
    inner_tint=(0.96, 0.92, 0.84),
    pants_tint=(0.42, 0.56, 0.78),
    belt_tint=(0.38, 0.26, 0.18),
    blood_lvl=0.22,
):
    if tag in ("stalkerC", "boomerFat"):
        skin_set = _pick_pbr_set(["PH_MonsterBark", "Bark014", "Bark012", "Leather037", "Rock035"])
    elif tag == "creepyImp":
        skin_set = _pick_pbr_set(["Ground068", "Leather037", "Bark014", "Ground054", "Rock035"])
    else:
        skin_set = _pick_pbr_set(["Leather037", "Bark014", "Ground068", "Leather034D", "Rock035"])

    if tag == "stalkerC":
        cloth_set = _pick_pbr_set(["PH_Burlap", "Fabric026", "Fabric061", "Fabric030"])
    elif tag == "boomerFat":
        cloth_set = _pick_pbr_set(["Leather037", "Leather034D", "Fabric061", "Fabric030"])
    else:
        cloth_set = _pick_pbr_set(["Fabric061", "Fabric051", "PH_Denim", "Fabric030"])

    inner_set = _pick_pbr_set(["PH_Burlap", "Fabric048", "Fabric030"])
    pants_set = _pick_pbr_set(["PH_Denim", "Fabric026", "Fabric061", "Fabric030"])
    belt_set  = _pick_pbr_set(["Leather037", "Leather026", "Leather034D"])
    gore_set  = _pick_pbr_set(["Ground068", "Rock035"])

    def _loader(mname):
        if mname == "_Src_ZSkin":
            m = hd.build_hybrid_cycles_material(
                f"_Src_ZSkin_{tag}", skin_set,
                base_tint=skin_tint,
                edge_wear_color=(min(1.35, skin_tint[0] * 1.24), min(1.35, skin_tint[1] * 1.24), min(1.35, skin_tint[2] * 1.20)),
                edge_wear_amount=0.40,
                crevice_color=(skin_tint[0] * 0.24, skin_tint[1] * 0.22, skin_tint[2] * 0.20), crevice_amount=0.34,
                blood_stain_amount=blood_lvl * 0.50, roughness_mult=1.22, metallic_override=0.0, box_scale=0.052, bump_strength=0.68,
            )
            return _force_min_roughness_on_mat(m, 0.82, 0.82)
        if mname == "_Src_ZBruise":
            m = hd.build_hybrid_cycles_material(
                f"_Src_ZBruise_{tag}", gore_set,
                base_tint=(0.48, 0.15, 0.19),
                edge_wear_color=(0.66, 0.26, 0.28), edge_wear_amount=0.30,
                crevice_color=(0.12, 0.03, 0.04), crevice_amount=0.38,
                blood_stain_amount=0.38, roughness_mult=1.10, metallic_override=0.0, box_scale=0.055, bump_strength=0.58,
            )
            return _force_min_roughness_on_mat(m, 0.78, 0.82)
        if mname == "_Src_ZGore":
            m = hd.build_hybrid_cycles_material(
                f"_Src_ZGore_{tag}", gore_set,
                base_tint=(0.72, 0.10, 0.09),
                edge_wear_color=(0.92, 0.22, 0.18), edge_wear_amount=0.35,
                crevice_color=(0.16, 0.02, 0.02), crevice_amount=0.42,
                blood_stain_amount=0.48, roughness_mult=0.58, metallic_override=0.0, box_scale=0.055, bump_strength=0.64,
            )
            return _force_min_roughness_on_mat(m, 0.54, 0.82)
        if mname == "_Src_ZCloth":
            m = hd.build_hybrid_cycles_material(
                f"_Src_ZCloth_{tag}", cloth_set,
                base_tint=cloth_tint,
                edge_wear_color=(min(1.35, cloth_tint[0] * 1.26), min(1.35, cloth_tint[1] * 1.26), min(1.35, cloth_tint[2] * 1.22)),
                edge_wear_amount=0.38,
                crevice_color=(cloth_tint[0] * 0.26, cloth_tint[1] * 0.24, cloth_tint[2] * 0.22), crevice_amount=0.32,
                blood_stain_amount=blood_lvl * 0.58, roughness_mult=1.20, metallic_override=0.0, box_scale=0.056, bump_strength=0.64,
            )
            return _force_min_roughness_on_mat(m, 0.85, 0.84)
        if mname == "_Src_ZInner":
            m = hd.build_hybrid_cycles_material(
                f"_Src_ZInner_{tag}", inner_set,
                base_tint=inner_tint,
                edge_wear_color=(min(1.35, inner_tint[0] * 1.18), min(1.35, inner_tint[1] * 1.18), min(1.35, inner_tint[2] * 1.16)),
                edge_wear_amount=0.32,
                crevice_color=(inner_tint[0] * 0.28, inner_tint[1] * 0.26, inner_tint[2] * 0.24), crevice_amount=0.30,
                blood_stain_amount=blood_lvl * 0.85, roughness_mult=1.20, metallic_override=0.0, box_scale=0.058, bump_strength=0.58,
            )
            return _force_min_roughness_on_mat(m, 0.85, 0.84)
        if mname == "_Src_ZPants":
            m = hd.build_hybrid_cycles_material(
                f"_Src_ZPants_{tag}", pants_set,
                base_tint=pants_tint,
                edge_wear_color=(min(1.35, pants_tint[0] * 1.25), min(1.35, pants_tint[1] * 1.25), min(1.35, pants_tint[2] * 1.25)),
                edge_wear_amount=0.36,
                crevice_color=(pants_tint[0] * 0.26, pants_tint[1] * 0.24, pants_tint[2] * 0.24), crevice_amount=0.32,
                blood_stain_amount=blood_lvl * 0.48, roughness_mult=1.20, metallic_override=0.0, box_scale=0.056, bump_strength=0.64,
            )
            return _force_min_roughness_on_mat(m, 0.85, 0.84)
        if mname == "_Src_ZBelt":
            m = hd.build_hybrid_cycles_material(
                f"_Src_ZBelt_{tag}", belt_set,
                base_tint=belt_tint,
                edge_wear_color=(0.60, 0.45, 0.32), edge_wear_amount=0.38,
                crevice_color=(0.10, 0.07, 0.05), crevice_amount=0.34,
                blood_stain_amount=0.12, roughness_mult=1.15, metallic_override=0.0, box_scale=0.055, bump_strength=0.55,
            )
            return _force_min_roughness_on_mat(m, 0.78, 0.82)
        if mname == "_Src_ZBone":
            m = hd.build_hybrid_cycles_material(
                f"_Src_ZBone_{tag}", "Rock035",
                base_tint=(1.12, 1.04, 0.82),
                edge_wear_color=(1.22, 1.18, 1.02), edge_wear_amount=0.42,
                crevice_color=(0.32, 0.18, 0.12), crevice_amount=0.30,
                blood_stain_amount=0.12, roughness_mult=0.95, metallic_override=0.0, box_scale=0.05, bump_strength=0.28,
            )
            return _force_min_roughness_on_mat(m, 0.68, 0.84)
        if mname == "_Src_ZHair":
            return _create_flat_or_emissive_mat(f"_Src_ZHair_{tag}", (0.14, 0.10, 0.08, 1.0), roughness=0.90)
        if mname == "_Src_ZSocket":
            return _create_flat_or_emissive_mat(f"_Src_ZSocket_{tag}", (0.05, 0.02, 0.025, 1.0), roughness=0.92)
        if mname == "_Src_ZEyeMilky":
            return _create_flat_or_emissive_mat(f"_Src_ZEyeMilky_{tag}", (0.92, 0.90, 0.74, 1.0), roughness=0.22)
        if mname == "_Src_ZEyeOrange":
            return _create_flat_or_emissive_mat(f"_Src_ZEyeOrange_{tag}", (0.98, 0.46, 0.05, 1.0), roughness=0.18)
        if mname == "_Src_ZPupil":
            return _create_flat_or_emissive_mat(f"_Src_ZPupil_{tag}", (0.015, 0.015, 0.018, 1.0), roughness=0.14)
        return _create_flat_or_emissive_mat(mname, (1.0, 0.78, 0.36, 1.0), roughness=0.20, emission_strength=3.2)
    return _loader


def _bake_and_export_articulated_rig(
    parts_with_cm_offsets,
    hero_tex_name,
    hero_mat_name,
    emissive_mat_name,
    staging_dir=STAGING_DIR,
    statue_export_name=None,
):
    os.makedirs(staging_dir, exist_ok=True)
    bu.PALETTE[hero_mat_name] = {"color": (0.5, 0.5, 0.5, 1.0), "metallic": 0.0, "roughness": 0.85}
    objs = []
    for o, loc_cm in parts_with_cm_offsets:
        o.location = Vector(loc_cm)
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
        objs.append(o)

    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.006, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')

    bpy.ops.object.select_all(action='DESELECT')
    dups = []
    for o in objs:
        d = o.copy()
        d.data = o.data.copy()
        bpy.context.collection.objects.link(d)
        d.select_set(True)
        dups.append(d)
    bpy.context.view_layer.objects.active = dups[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = statue_export_name or f"_Joined_{hero_tex_name}"
    joined.data.name = joined.name

    for o in objs:
        o.hide_render = True
        o.hide_viewport = True

    hd.bake_object_pbr_maps(joined, hero_tex_name, out_dir=TEX_OUT_DIR, resolution=2048, samples=20)
    _register_manifest_entries({
        f"{hero_tex_name}_D.png": "tiling_albedo",
        f"{hero_tex_name}_N.png": "tiling_normal",
        f"{hero_tex_name}_ORM.png": "tiling_orm",
    })

    for o in objs:
        o.hide_render = False
        o.hide_viewport = False

    hero_mat = bu.get_or_create_material(hero_mat_name)
    emis_mat = bu.get_or_create_material(emissive_mat_name) if emissive_mat_name else None

    for target_obj in objs + ([joined] if statue_export_name else []):
        mesh = target_obj.data
        old_names = [m.name if m else "" for m in mesh.materials]
        poly_old_names = [old_names[p.material_index] if p.material_index < len(old_names) else "" for p in mesh.polygons]
        has_emis = (emissive_mat_name in poly_old_names) if emissive_mat_name else False
        mesh.materials.clear()
        mesh.materials.append(hero_mat)
        if has_emis and emis_mat:
            mesh.materials.append(emis_mat)
        for poly, oname in zip(mesh.polygons, poly_old_names):
            poly.material_index = 1 if (has_emis and oname == emissive_mat_name) else 0

    if statue_export_name:
        hd.export_object_fbx(joined, staging_dir, statue_export_name)

    for o in objs:
        o.location = Vector((0.0, 0.0, 0.0))
        hd.export_object_fbx(o, staging_dir, o.name)


# =============================================================================
# ESCULPIDO CRANEAL ZBRUSH (subdivisions=5 -> 5120 triangulos continuos sin esferas de muppet!)
# =============================================================================
def _build_zbrush_zombie_head(name, style="shambler_shirt"):
    b = hd.HDMeshBuilder(name)
    sock_idx = b._get_mat_idx("_Src_ZSocket")
    bruise_idx = b._get_mat_idx("_Src_ZBruise")

    if style == "creepy_imp":
        # REF 3: Cabezón verde necrótico esculpido de una sola pieza continua con ENORMES ojos naranja-fuego!
        _add_body_loft(
            b,
            [
                (0.00, 0.0, -0.025, 0.032, 0.034, 0.0),
                (0.01, 0.0,  0.045, 0.030, 0.032, 0.0),
                (0.02, 0.0,  0.105, 0.045, 0.048, 0.0),
            ],
            "_Src_ZSkin", segs_u=22, segs_v=10
        )
        skull_v = b.add_sculpted_sphere((0.028, 0.0, 0.228), (0.142, 0.136, 0.156), "_Src_ZSkin", subdivisions=5, taper_z=0.22, noise_amp=0.002)
        _apply_sculpt_strokes(skull_v, [
            # Estrechar mejillas/mandibula inferior (forma de pera invertida exacta de Ref 3!)
            ((0.05, -0.12, 0.11), (0.12, 0.09, 0.09), (0.01,  0.034, 0.0)),
            ((0.05,  0.12, 0.11), (0.12, 0.09, 0.09), (0.01, -0.034, 0.0)),
            ((0.12,  0.00, 0.09), (0.09, 0.08, 0.06), (0.022, 0.0, -0.015)),
            # Tallar profundas cuencas oculares gigantes!
            ((0.155, -0.052, 0.205), (0.065, 0.055, 0.058), (-0.042, 0.0, 0.0)),
            ((0.155,  0.052, 0.205), (0.065, 0.055, 0.058), (-0.042, 0.0, 0.0)),
            # Ceño fruncido hacia el centro
            ((0.158,  0.000, 0.252), (0.045, 0.065, 0.028), ( 0.016, 0.0, -0.010)),
            # Tallar cavidad bucal oscura hacia adentro (CERO labios rojos salientes!)
            ((0.152,  0.000, 0.122), (0.055, 0.058, 0.032), (-0.042, 0.0, 0.0)),
        ])
        bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
        _paint_cavity_faces(b.bm, skull_v, (0.135, -0.052, 0.205), (0.042, 0.048, 0.048), bruise_idx)
        _paint_cavity_faces(b.bm, skull_v, (0.135,  0.052, 0.205), (0.042, 0.048, 0.048), bruise_idx)
        _paint_cavity_faces(b.bm, skull_v, (0.128,  0.000, 0.122), (0.038, 0.048, 0.022), sock_idx)
        _paint_cavity_faces(b.bm, skull_v, (0.065,  0.055, 0.345), (0.068, 0.058, 0.042), bruise_idx)

        # Orejas puntiagudas/redondas a los lados + fosas nasales
        for side in (-1.0, 1.0):
            b.add_sculpted_sphere((0.022, side * 0.140, 0.192), (0.018, 0.028, 0.036), "_Src_ZSkin", subdivisions=3, rot_deg=(side * 16.0, -8.0, 0.0))
            b.add_sculpted_sphere((0.154, side * 0.008, 0.162), (0.006, 0.006, 0.009), "_Src_ZSocket", subdivisions=2)
            # ENORMES ojos naranja intenso encajados dentro de las cuencas oscuras con gran pupila negra!
            ey = side * 0.050
            b.add_sculpted_sphere((0.128, ey, 0.205), (0.030, 0.038, 0.038), "_Src_ZEyeOrange", subdivisions=4)
            b.add_sculpted_sphere((0.153, ey * 0.96, 0.205), (0.008, 0.019, 0.019), "_Src_ZPupil", subdivisions=3)

        # Dientes blancos dentro de la boca tallada
        for ti in range(-3, 4):
            ty = ti * 0.0105
            tx = 0.136 - (ti * ti) * 0.0012
            b.add_beveled_box((tx, ty, 0.132), (0.006, 0.0085, 0.010), "_Src_ZBone", bevel_width=0.0012)
            b.add_beveled_box((tx - 0.002, ty, 0.112), (0.006, 0.0080, 0.008), "_Src_ZBone", bevel_width=0.0012)
        return b

    if style == "bloated_boomer":
        # REF 4 y 5: Cabeza gorda furiosa esculpida con triple papada, ceño pesado en V y rugido cavernoso oscuro!
        skull_v = b.add_sculpted_sphere((0.045, 0.0, 0.155), (0.138, 0.136, 0.145), "_Src_ZSkin", subdivisions=5, noise_amp=0.0035)
        _apply_sculpt_strokes(skull_v, [
            # Ensanchar papada/cuello inferior (triple chin Ref 4!) y estrechar coronilla
            ((0.05,  0.00, 0.04), (0.14, 0.16, 0.09), ( 0.038, 0.0, -0.020)),
            ((0.04, -0.12, 0.26), (0.12, 0.10, 0.09), ( 0.00,  0.026, 0.0)),
            ((0.04,  0.12, 0.26), (0.12, 0.10, 0.09), ( 0.00, -0.026, 0.0)),
            # Ceño furioso pesado inclinado HACIA ABAJO al centro!
            ((0.165,  0.00, 0.205), (0.055, 0.048, 0.032), ( 0.028, 0.0, -0.018)),
            ((0.155, -0.045, 0.222), (0.045, 0.042, 0.025), ( 0.020, 0.0,  0.008)),
            ((0.155,  0.045, 0.222), (0.045, 0.042, 0.025), ( 0.020, 0.0,  0.008)),
            # Cuencas oculares hundidas bajo el ceño
            ((0.168, -0.040, 0.195), (0.045, 0.035, 0.030), (-0.036, 0.0, 0.0)),
            ((0.168,  0.040, 0.195), (0.045, 0.035, 0.030), (-0.036, 0.0, 0.0)),
            # Cavidad de boca abierta rugiendo tallada HACIA ADENTRO (cero labios rojos!)
            ((0.172,  0.00, 0.122), (0.068, 0.056, 0.046), (-0.065, 0.0, 0.0)),
            # Barbilla pesada proyectada abajo
            ((0.155,  0.00, 0.068), (0.065, 0.075, 0.038), ( 0.028, 0.0, -0.012)),
        ])
        bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
        _paint_cavity_faces(b.bm, skull_v, (0.145, -0.040, 0.195), (0.032, 0.028, 0.024), sock_idx)
        _paint_cavity_faces(b.bm, skull_v, (0.145,  0.040, 0.195), (0.032, 0.028, 0.024), sock_idx)
        _paint_cavity_faces(b.bm, skull_v, (0.135,  0.000, 0.122), (0.048, 0.046, 0.036), sock_idx)

        # Pliegues de papada + ojos brillantes hundidos + dientes afilados dentro de las fauces
        b.add_lofted_tube(
            [((0.08, -0.09, 0.045), 0.020, 0.024), ((0.145, 0.0, 0.032), 0.024, 0.028), ((0.08, 0.09, 0.045), 0.020, 0.024)],
            "_Src_ZSkin", segs_u=16, segs_v=12
        )
        for side in (-1.0, 1.0):
            b.add_sculpted_sphere((0.148, side * 0.038, 0.195), (0.011, 0.013, 0.010), "Mat_Zombie_Eye", subdivisions=3)
        for ti in range(-2, 3):
            ty = ti * 0.014
            tx = 0.148 - abs(ti) * 0.005
            b.add_beveled_box((tx, ty, 0.146), (0.006, 0.009, 0.014), "_Src_ZBone", bevel_width=0.0012)
            b.add_beveled_box((tx - 0.003, ty, 0.098), (0.006, 0.009, 0.013), "_Src_ZBone", bevel_width=0.0012)
        return b

    # --- CRANEO DEMACRADO ESCULPIDO ZBRUSH (Ref 1 Centro, Ref 1 Izq/Der y Ref 2 Capucha) ---
    is_hooded = (style == "hooded_stalker")
    is_asym = (style == "shambler_jacket")
    sc = 1.16 if not is_hooded else 1.08

    # Cuello demacrado con esternocleidomastoideos tensos
    _add_body_loft(
        b,
        [
            (0.00, 0.0, -0.030, 0.048 * sc, 0.050 * sc, 0.0),
            (0.022 * sc, 0.0, 0.040 * sc, 0.042 * sc, 0.044 * sc, 0.0),
            (0.042 * sc, 0.0, 0.105 * sc, 0.052 * sc, 0.054 * sc, 0.0),
        ],
        "_Src_ZSkin", segs_u=24, segs_v=12, muscle_lobes=4, muscle_amp=0.12
    )

    # Malla craneal + facial + mandibular continua de 5120 triangulos esculpida con pinceles ZBrush!
    skull_v = b.add_sculpted_sphere((0.048 * sc, 0.0, 0.192 * sc), (0.112 * sc, 0.092 * sc, 0.132 * sc), "_Src_ZSkin", subdivisions=5, noise_amp=0.0025)
    _apply_sculpt_strokes(skull_v, [
        # 1. Hundir sienes laterales y ensanchar boveda craneal superior
        ((0.06 * sc, -0.095 * sc, 0.235 * sc), 0.065 * sc, (0.0,  0.018 * sc, 0.0)),
        ((0.06 * sc,  0.095 * sc, 0.235 * sc), 0.065 * sc, (0.0, -0.018 * sc, 0.0)),
        # 2. Arco superciliar amenazante (fruncido hacia abajo en la glabela, CERO cejas tristes!)
        ((0.152 * sc,  0.000,      0.228 * sc), (0.045 * sc, 0.042 * sc, 0.026 * sc), (0.024 * sc, 0.0, -0.014 * sc)),
        ((0.142 * sc, -0.044 * sc, 0.242 * sc), (0.042 * sc, 0.038 * sc, 0.024 * sc), (0.018 * sc, 0.0,  0.008 * sc)),
        ((0.142 * sc,  0.044 * sc, 0.242 * sc), (0.042 * sc, 0.038 * sc, 0.024 * sc), (0.018 * sc, 0.0,  0.008 * sc)),
        # 3. Tallar cuencas oculares profundas
        ((0.155 * sc, -0.036 * sc, 0.212 * sc), (0.046 * sc, 0.034 * sc, 0.034 * sc), (-0.038 * sc, 0.0, 0.0)),
        ((0.155 * sc,  0.036 * sc, 0.212 * sc), (0.046 * sc, 0.034 * sc, 0.034 * sc), (-0.038 * sc, 0.0, 0.0)),
        # 4. Pomulos oseos marcados ARRIBA y MEJILLAS CHUPADAS / DEMACRADAS HUNDIDAS ABAJO (firma Ref 1!)
        ((0.125 * sc, -0.072 * sc, 0.184 * sc), (0.048 * sc, 0.036 * sc, 0.026 * sc), (0.014 * sc, -0.012 * sc, 0.0)),
        ((0.125 * sc,  0.072 * sc, 0.184 * sc), (0.048 * sc, 0.036 * sc, 0.026 * sc), (0.014 * sc,  0.012 * sc, 0.0)),
        ((0.115 * sc, -0.078 * sc, 0.132 * sc), (0.068 * sc, 0.048 * sc, 0.052 * sc), (-0.012 * sc,  0.032 * sc, 0.0)),
        ((0.115 * sc,  0.078 * sc, 0.132 * sc), (0.068 * sc, 0.048 * sc, 0.052 * sc), (-0.012 * sc, -0.032 * sc, 0.0)),
        # 5. Estirar mandibula inferior hacia abajo (grito desencajado Ref 1!) y tallar GARGANTA OSCURA PROFUNDA!
        ((0.112 * sc,  0.000,      0.072 * sc), (0.075 * sc, 0.058 * sc, 0.055 * sc), (0.026 * sc, 0.0, -0.038 * sc)),
        ((0.162 * sc,  0.000,      0.118 * sc), (0.068 * sc, 0.046 * sc, 0.052 * sc), (-0.068 * sc, 0.0, 0.0)),
        # 6. Recoger nuca trasera para silueta craneal limpia
        ((-0.055 * sc, 0.000,      0.105 * sc), (0.075 * sc, 0.085 * sc, 0.075 * sc), (0.035 * sc, 0.0, 0.025 * sc)),
    ])
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
    _paint_cavity_faces(b.bm, skull_v, (0.132 * sc, -0.036 * sc, 0.212 * sc), (0.034 * sc, 0.028 * sc, 0.028 * sc), sock_idx)
    _paint_cavity_faces(b.bm, skull_v, (0.132 * sc,  0.036 * sc, 0.212 * sc), (0.034 * sc, 0.028 * sc, 0.028 * sc), sock_idx)
    _paint_cavity_faces(b.bm, skull_v, (0.122 * sc,  0.000,      0.118 * sc), (0.048 * sc, 0.036 * sc, 0.040 * sc), sock_idx)

    # Fosa nasal hundida calaverica
    for side in (-1.0, 1.0):
        b.add_sculpted_sphere((0.148 * sc, side * 0.008 * sc, 0.178 * sc), (0.007 * sc, 0.006 * sc, 0.012 * sc), "_Src_ZSocket", subdivisions=2)

    # Globos oculares dentro de las cuencas oscuras (saltones lechosos en Ref 1, ambar hundidos en Ref 2)
    for side in (-1.0, 1.0):
        ey = side * 0.035 * sc
        if is_hooded:
            b.add_sculpted_sphere((0.132 * sc, ey, 0.212 * sc), (0.011 * sc, 0.012 * sc, 0.010 * sc), "Mat_Zombie_Eye", subdivisions=3)
        else:
            r_eye = (0.020 if (not is_asym or side > 0) else 0.015) * sc
            b.add_sculpted_sphere((0.132 * sc, ey, 0.212 * sc), (r_eye, r_eye * 1.04, r_eye * 1.04), "_Src_ZEyeMilky", subdivisions=3)
            b.add_sculpted_sphere((0.150 * sc if r_eye > 0.018 * sc else 0.145 * sc, ey * 0.96, 0.212 * sc), (0.004 * sc, 0.0055 * sc, 0.0055 * sc), "_Src_ZPupil", subdivisions=2)

    # Arcadas dentales superior e inferior DENTRO de la cavidad oscura de la boca (firma exacta de Ref 1!)
    for ti in range(-2, 3):
        ty = ti * 0.011 * sc
        tx = (0.138 - (ti * ti) * 0.0022) * sc
        t_h = (0.019 if (is_hooded and abs(ti) == 2) else 0.015) * sc
        b.add_beveled_box((tx, ty, 0.148 * sc), (0.006 * sc, 0.009 * sc, t_h), "_Src_ZBone", bevel_width=0.0012)
        b.add_beveled_box((tx - 0.004 * sc, ty, 0.084 * sc), (0.006 * sc, 0.0085 * sc, 0.014 * sc), "_Src_ZBone", rot_deg=(0.0, -10.0, 0.0), bevel_width=0.0012)

    if is_hooded:
        # REF 2: Capucha oscura puntiaguda desgarrada proyectando sombra sobre el craneo!
        _add_open_garment(
            b,
            [
                (0.015 * sc, 0.0, 0.00 * sc, 0.082 * sc, 0.088 * sc, 0.0),
                (0.035 * sc, 0.0, 0.14 * sc, 0.116 * sc, 0.106 * sc, 0.06),
                (0.035 * sc, 0.0, 0.26 * sc, 0.126 * sc, 0.104 * sc, 0.10),
                (-0.042 * sc, 0.0, 0.35 * sc, 0.048 * sc, 0.042 * sc, 0.0),
            ],
            "_Src_ZCloth", open_front_deg=50.0, thickness=0.009, folds=9, fold_amp=0.007, tear_bottom=0.025, segs_u=38, segs_v=16, seed=71
        )
    else:
        # Orejas grandes expresivas + cabello ralo pegado al craneo (CERO cuernitos!)
        for side in (-1.0, 1.0):
            b.add_sculpted_sphere((0.038 * sc, side * 0.095 * sc, 0.202 * sc), (0.016 * sc, 0.018 * sc, 0.036 * sc), "_Src_ZSkin", subdivisions=3, rot_deg=(side * 24.0, -10.0, side * 8.0))
        _paint_cavity_faces(b.bm, skull_v, (0.025 * sc, 0.0, 0.295 * sc), (0.095 * sc, 0.085 * sc, 0.048 * sc), b._get_mat_idx("_Src_ZHair"))
    return b


def _build_hanging_zombie_arm(
    name,
    side,
    length_sc=1.0,
    thick_sc=1.0,
    sleeve_mode="short_torn",
    outward_hang=0.024,
    hand_scale=1.10,
    claw_len=0.014,
    bone_club=False,
):
    """Brazo colgante natural SIN bolas de muñeco en los hombros (cabeza humeral rebajada dentro de la manga/trapecio!)."""
    b = hd.HDMeshBuilder(name)
    ls = length_sc
    ts = thick_sc
    elbow = Vector((0.030 * ls, side * outward_hang * 0.7, -0.235 * ls))
    wrist = Vector((0.145 * ls, side * outward_hang, -0.455 * ls))

    # Tubo continuo desde adentro de la axila/clavicula (-side*0.035, z=-0.01) -> CERO esfera sobresaliendo arriba!
    b.add_lofted_tube(
        [
            ((-0.005, -side * 0.038 * ts, -0.008), 0.046 * ts, 0.048 * ts),
            ((0.005,  -side * 0.010 * ts, -0.045 * ls), 0.048 * ts, 0.050 * ts),
            ((elbow.x * 0.60, elbow.y * 0.55, elbow.z * 0.56), 0.042 * ts, 0.044 * ts),
            ((elbow.x, elbow.y, elbow.z), 0.037 * ts, 0.039 * ts),
            (((elbow.x + wrist.x) * 0.52, (elbow.y + wrist.y) * 0.52, (elbow.z + wrist.z) * 0.52), 0.035 * ts, 0.038 * ts),
            ((wrist.x, wrist.y, wrist.z), 0.025 * ts, 0.030 * ts),
        ],
        "_Src_ZSkin", segs_u=22, segs_v=20, lobe_freq=3, lobe_amp=0.08, noise_amp=0.0025, seed_offset=side * 3.0
    )

    if sleeve_mode == "short_torn":
        b.add_torn_drape(
            [
                ((elbow.x * 0.80, elbow.y * 0.75, elbow.z * 0.76), 0.050 * ts, 0.052 * ts),
                ((0.01 * ls, 0.0, -0.08 * ls), 0.055 * ts, 0.057 * ts),
                ((-0.005, -side * 0.030 * ts, -0.005), 0.052 * ts, 0.054 * ts),
            ],
            "_Src_ZCloth", thickness=0.005, folds=8, fold_amp=0.006, tear_bottom=0.048, segs_u=26, segs_v=12, seed=int(31 + side * 7)
        )
    elif sleeve_mode == "rolled_elbow":
        b.add_torn_drape(
            [
                ((elbow.x * 1.04, elbow.y, elbow.z * 1.02), 0.049 * ts, 0.051 * ts),
                ((0.015 * ls, 0.0, -0.11 * ls), 0.054 * ts, 0.056 * ts),
                ((-0.005, -side * 0.030 * ts, -0.005), 0.052 * ts, 0.054 * ts),
            ],
            "_Src_ZCloth", thickness=0.006, folds=8, fold_amp=0.006, tear_bottom=0.028, segs_u=28, segs_v=14, seed=int(45 + side * 9)
        )
        b.add_sculpted_sphere((elbow.x, elbow.y, elbow.z), (0.051 * ts, 0.053 * ts, 0.022 * ls), "_Src_ZCloth", subdivisions=3)
    elif sleeve_mode == "coat_full":
        b.add_torn_drape(
            [
                ((wrist.x * 0.88, wrist.y * 0.90, wrist.z * 0.88), 0.046 * ts, 0.048 * ts),
                ((elbow.x, elbow.y, elbow.z), 0.058 * ts, 0.060 * ts),
                ((-0.005, -side * 0.035 * ts, -0.005), 0.058 * ts, 0.060 * ts),
            ],
            "_Src_ZCloth", thickness=0.007, folds=9, fold_amp=0.008, tear_bottom=0.040, segs_u=28, segs_v=16, seed=int(61 + side * 5)
        )

    b.add_anatomical_hand(
        wrist_loc=(wrist.x, wrist.y, wrist.z),
        rot_deg=(-side * 32.0, 68.0, 0.0),
        scale=hand_scale,
        side=side,
        mat_skin="_Src_ZSkin",
        mat_claw="_Src_ZBone",
        curl=0.72 if bone_club else 0.42,
        claw_len=claw_len,
    )

    if bone_club:
        c_pos = wrist + Vector((0.035 * ls, -side * 0.015, -0.045 * ls))
        b.add_lofted_tube(
            [
                ((c_pos.x - 0.09, c_pos.y + side * 0.05, c_pos.z + 0.03), 0.018, 0.020),
                ((c_pos.x + 0.04, c_pos.y, c_pos.z - 0.01), 0.022, 0.024),
                ((c_pos.x + 0.21, c_pos.y - side * 0.05, c_pos.z - 0.06), 0.031, 0.033),
                ((c_pos.x + 0.32, c_pos.y - side * 0.08, c_pos.z - 0.09), 0.045, 0.040),
            ],
            "_Src_ZBone", segs_u=18, segs_v=14, lobe_freq=3, lobe_amp=0.08, noise_amp=0.004
        )
        for dy_k in (-0.024, 0.024):
            b.add_sculpted_sphere((c_pos.x + 0.34, c_pos.y - side * 0.08 + dy_k, c_pos.z - 0.095), (0.030, 0.028, 0.030), "_Src_ZBone", subdivisions=3)
        b.add_sculpted_sphere((c_pos.x + 0.27, c_pos.y - side * 0.065, c_pos.z - 0.075), (0.036, 0.034, 0.032), "_Src_ZGore", subdivisions=3, noise_amp=0.005)
    return b


def _build_bent_zombie_leg(
    name,
    side,
    hip_z=0.86,
    thick_sc=1.0,
    knee_fwd=0.068,
    pants_mode="torn_jeans",
    ripped_knee=True,
    foot_scale=1.0,
    clawed_foot=False,
):
    b = hd.HDMeshBuilder(name)
    ts = thick_sc
    z_g = -hip_z
    knee_z = -hip_z * 0.48
    ankle_z = z_g + 0.060 * foot_scale
    ankle_x = 0.012

    b.add_lofted_tube(
        [
            ((0.00, -side * 0.012 * ts, 0.015), 0.068 * ts, 0.066 * ts),
            ((knee_fwd * 0.55, 0.0, knee_z * 0.52), 0.060 * ts, 0.058 * ts),
            ((knee_fwd, 0.0, knee_z), 0.046 * ts, 0.046 * ts),
            ((knee_fwd * 0.42, 0.0, (knee_z + ankle_z) * 0.52), 0.048 * ts, 0.044 * ts),
            ((ankle_x, 0.0, ankle_z), 0.032 * ts, 0.034 * ts),
        ],
        "_Src_ZSkin", segs_u=22, segs_v=20, lobe_freq=3, lobe_amp=0.07, noise_amp=0.002
    )

    if pants_mode == "torn_jeans":
        cuff_z = z_g + 0.24
        if ripped_knee:
            # Pantalon en 2 tramos dejando un HUECO REAL en la rodilla mostrando la piel/rotula (CERO bolas rojas!)
            b.add_torn_drape(
                [
                    ((knee_fwd * 0.88, 0.0, knee_z + 0.038), 0.058 * ts, 0.056 * ts),
                    ((knee_fwd * 0.48, 0.0, knee_z * 0.45), 0.070 * ts, 0.068 * ts),
                    ((0.00, 0.0, 0.02), 0.078 * ts, 0.076 * ts),
                ],
                "_Src_ZPants", thickness=0.006, folds=8, fold_amp=0.006, tear_bottom=0.032, segs_u=26, segs_v=12, seed=int(53 + side * 11)
            )
            b.add_torn_drape(
                [
                    ((knee_fwd * 0.48, 0.0, cuff_z), 0.055 * ts, 0.053 * ts),
                    ((knee_fwd * 0.92, 0.0, knee_z - 0.032), 0.056 * ts, 0.054 * ts),
                ],
                "_Src_ZPants", thickness=0.006, folds=7, fold_amp=0.006, tear_bottom=0.065, tear_top=0.024, segs_u=26, segs_v=10, seed=int(71 + side * 5)
            )
            b.add_sculpted_sphere((knee_fwd + 0.038 * ts, 0.0, knee_z), (0.012, 0.026 * ts, 0.030), "_Src_ZBruise", subdivisions=2)
        else:
            b.add_torn_drape(
                [
                    ((knee_fwd * 0.48, 0.0, cuff_z), 0.056 * ts, 0.054 * ts),
                    ((knee_fwd, 0.0, knee_z), 0.058 * ts, 0.056 * ts),
                    ((knee_fwd * 0.52, 0.0, knee_z * 0.48), 0.072 * ts, 0.070 * ts),
                    ((0.00, 0.0, 0.02), 0.078 * ts, 0.076 * ts),
                ],
                "_Src_ZPants", thickness=0.006, folds=8, fold_amp=0.007, tear_bottom=0.068, segs_u=28, segs_v=16, seed=int(53 + side * 11)
            )
    elif pants_mode == "shorts":
        b.add_torn_drape(
            [
                ((knee_fwd * 0.72, 0.0, knee_z + 0.050), 0.054 * ts, 0.053 * ts),
                ((knee_fwd * 0.35, 0.0, knee_z * 0.45), 0.062 * ts, 0.060 * ts),
                ((0.00, 0.0, 0.02), 0.066 * ts, 0.064 * ts),
            ],
            "_Src_ZPants", thickness=0.005, folds=6, fold_amp=0.005, tear_bottom=0.032, segs_u=24, segs_v=12, seed=int(27 + side * 5)
        )
    elif pants_mode == "stalker_wraps":
        b.add_torn_drape(
            [
                ((knee_fwd * 0.85, 0.0, knee_z - 0.04), 0.058 * ts, 0.056 * ts),
                ((knee_fwd * 0.50, 0.0, knee_z * 0.48), 0.074 * ts, 0.072 * ts),
                ((0.00, 0.0, 0.02), 0.080 * ts, 0.078 * ts),
            ],
            "_Src_ZPants", thickness=0.007, folds=9, fold_amp=0.009, tear_bottom=0.065, segs_u=28, segs_v=14, seed=int(79 + side * 7)
        )
    elif pants_mode == "baggy_full":
        b.add_torn_drape(
            [
                ((ankle_x + 0.01, 0.0, z_g + 0.092), 0.066 * ts, 0.066 * ts),
                ((knee_fwd, 0.0, knee_z), 0.080 * ts, 0.080 * ts),
                ((knee_fwd * 0.45, 0.0, knee_z * 0.45), 0.094 * ts, 0.094 * ts),
                ((0.00, 0.0, 0.03), 0.102 * ts, 0.102 * ts),
            ],
            "_Src_ZPants", thickness=0.008, folds=11, fold_amp=0.011, tear_bottom=0.038, segs_u=32, segs_v=18, seed=int(91 + side * 9)
        )

    _add_zombie_bare_foot(b, (ankle_x, 0.0), z_g, side, scale=foot_scale, clawed=clawed_foot)
    return b


# =============================================================================
# 1. SM_Zombie_* — CAMINANTE CLASICO EN CAMISA DE CUELLO Y JEANS ROTOS (REF 1 CENTRO)
# =============================================================================
def build_standard_mechanic_zombie():
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_Zombie_Body")

    # Torso anatomico con trapecios cubriendo limpiamente las articulaciones de los hombros!
    _add_body_loft(
        b,
        [
            (0.015, 0.0, 0.80, 0.106, 0.162, 0.05),
            (0.025, 0.0, 0.93, 0.100, 0.154, 0.06),
            (0.048, 0.0, 1.07, 0.104, 0.148, 0.10),
            (0.078, 0.0, 1.22, 0.120, 0.192, 0.14),
            (0.095, 0.0, 1.35, 0.112, 0.232, 0.08),
            (0.118, 0.0, 1.39, 0.082, 0.135, 0.04),
            (0.128, 0.0, 1.42, 0.052, 0.062, 0.00),
        ],
        "_Src_ZSkin", segs_u=36, segs_v=24, muscle_lobes=4, muscle_amp=0.04, noise_amp=0.003
    )

    _add_open_garment(
        b,
        [(0.015, 0.0, 0.78, 0.114, 0.172, 0.05), (0.025, 0.0, 0.92, 0.108, 0.162, 0.06)],
        "_Src_ZPants", open_front_deg=0.0, thickness=0.006, folds=8, fold_amp=0.004, tear_bottom=0.0, segs_u=34, segs_v=8, seed=12
    )
    _add_open_garment(
        b,
        [(0.024, 0.0, 0.895, 0.113, 0.165, 0.06), (0.028, 0.0, 0.940, 0.112, 0.163, 0.06)],
        "_Src_ZBelt", open_front_deg=0.0, thickness=0.006, folds=4, fold_amp=0.001, tear_bottom=0.0, segs_u=32, segs_v=5, seed=14
    )
    b.add_beveled_box((0.143, 0.0, 0.918), (0.010, 0.040, 0.044), "_Src_ZBone", bevel_width=0.002)

    # Camisa desgastada cubriendo hombros hasta Y=+-0.24 (cero hombros de muñeco!)
    _add_open_garment(
        b,
        [
            (0.030, 0.0, 0.90, 0.116, 0.170, 0.08),
            (0.050, 0.0, 1.08, 0.114, 0.162, 0.12),
            (0.078, 0.0, 1.23, 0.130, 0.204, 0.14),
            (0.098, 0.0, 1.36, 0.118, 0.242, 0.08),
            (0.118, 0.0, 1.395, 0.088, 0.148, 0.04),
        ],
        "_Src_ZCloth", open_front_deg=9.0, thickness=0.007, folds=12, fold_amp=0.008, tear_bottom=0.038, segs_u=42, segs_v=18, seed=33
    )
    for side in (-1.0, 1.0):
        b.add_beveled_box((0.162, side * 0.052, 1.368), (0.052, 0.032, 0.009), "_Src_ZCloth", rot_deg=(side * 28.0, 26.0, side * -22.0), bevel_width=0.0025)
    b.add_beveled_box((0.208, -0.072, 1.215), (0.008, 0.056, 0.066), "_Src_ZCloth", rot_deg=(0.0, 10.0, 14.0), bevel_width=0.002)

    loader = _make_zombie_shader_loader(
        "shamblerA",
        skin_tint=(0.86, 1.14, 0.72),   # Verde pantano putrefacto super nitido!
        cloth_tint=(0.68, 0.86, 1.04),  # Camisa azul trabajo clara y legible
        pants_tint=(0.38, 0.52, 0.76),  # Jeans azul desgastado
        blood_lvl=0.22,
    )
    o_body = b.build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_head = _build_zbrush_zombie_head("SM_Zombie_Head", style="shambler_shirt").build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_arml = _build_hanging_zombie_arm("SM_Zombie_ArmL", -1.0, 1.02, 0.96, sleeve_mode="short_torn", hand_scale=1.12).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_armr = _build_hanging_zombie_arm("SM_Zombie_ArmR",  1.0, 1.02, 0.96, sleeve_mode="short_torn", hand_scale=1.12).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_legl = _build_bent_zombie_leg("SM_Zombie_LegL", -1.0, hip_z=0.86, knee_fwd=0.068, pants_mode="torn_jeans", ripped_knee=True).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_legr = _build_bent_zombie_leg("SM_Zombie_LegR",  1.0, hip_z=0.86, knee_fwd=0.062, pants_mode="torn_jeans", ripped_knee=False).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)

    _bake_and_export_articulated_rig(
        [
            (o_body, ( 0.0,   0.0,   0.0)),
            (o_head, (13.0,   0.0, 140.0)),
            (o_arml, ( 9.0, -21.0, 133.0)),
            (o_armr, ( 9.0,  21.0, 133.0)),
            (o_legl, ( 2.0, -11.0,  86.0)),
            (o_legr, ( 2.0,  11.0,  86.0)),
        ],
        hero_tex_name="T_Hero_Zombie",
        hero_mat_name="Mat_Hero_Zombie",
        emissive_mat_name="Mat_Zombie_Eye",
        statue_export_name="SM_ZombieSlow",
    )


# =============================================================================
# 2. SM_ZombieLab_* — CAMINANTE CON CHAQUETA ABIERTA Y CAMISETA INTERIOR (REF 1 IZQ/DER)
# =============================================================================
def build_standard_hazmat_zombie():
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_ZombieLab_Body")

    _add_body_loft(
        b,
        [
            (0.015, 0.0, 0.80, 0.104, 0.160, 0.05),
            (0.028, 0.0, 0.94, 0.098, 0.150, 0.05),
            (0.052, 0.0, 1.08, 0.102, 0.146, 0.08),
            (0.082, 0.0, 1.23, 0.118, 0.190, 0.12),
            (0.102, 0.0, 1.35, 0.110, 0.230, 0.08),
            (0.124, 0.0, 1.39, 0.080, 0.132, 0.04),
            (0.138, 0.0, 1.41, 0.052, 0.062, 0.00),
        ],
        "_Src_ZSkin", segs_u=36, segs_v=24, muscle_lobes=4, muscle_amp=0.05, noise_amp=0.003
    )

    _add_open_garment(
        b,
        [
            (0.025, 0.0, 0.89, 0.108, 0.156, 0.06),
            (0.052, 0.0, 1.08, 0.108, 0.152, 0.09),
            (0.082, 0.0, 1.25, 0.122, 0.188, 0.12),
        ],
        "_Src_ZInner", open_front_deg=0.0, thickness=0.005, folds=9, fold_amp=0.005, tear_bottom=0.025, segs_u=34, segs_v=14, seed=41
    )
    _add_open_garment(
        b,
        [(0.020, 0.0, 0.885, 0.113, 0.164, 0.06), (0.026, 0.0, 0.930, 0.112, 0.162, 0.06)],
        "_Src_ZBelt", open_front_deg=0.0, thickness=0.006, folds=4, fold_amp=0.001, tear_bottom=0.0, segs_u=30, segs_v=5, seed=19
    )
    _add_open_garment(
        b,
        [
            (0.022, 0.0, 0.79, 0.130, 0.190, 0.08),
            (0.048, 0.0, 1.04, 0.126, 0.180, 0.10),
            (0.080, 0.0, 1.22, 0.136, 0.208, 0.12),
            (0.102, 0.0, 1.35, 0.122, 0.244, 0.08),
            (0.122, 0.0, 1.39, 0.090, 0.152, 0.04),
        ],
        "_Src_ZCloth", open_front_deg=36.0, thickness=0.008, folds=11, fold_amp=0.009, tear_bottom=0.055, segs_u=42, segs_v=18, seed=58
    )

    loader = _make_zombie_shader_loader(
        "shamblerB",
        skin_tint=(1.08, 0.84, 0.62),   # Cafe tierra / piel momificada podrida bien clara!
        cloth_tint=(0.82, 0.66, 0.44),  # Chaqueta cafe/caqui gastada muy legible
        inner_tint=(1.06, 1.00, 0.88),  # Camiseta interior crema sucia
        pants_tint=(0.44, 0.38, 0.32),  # Pantalon marron ceniza
        blood_lvl=0.26,
    )
    o_body = b.build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_head = _build_zbrush_zombie_head("SM_ZombieLab_Head", style="shambler_jacket").build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_arml = _build_hanging_zombie_arm("SM_ZombieLab_ArmL", -1.0, 1.03, 0.95, sleeve_mode="rolled_elbow", hand_scale=1.12).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_armr = _build_hanging_zombie_arm("SM_ZombieLab_ArmR",  1.0, 1.03, 0.95, sleeve_mode="rolled_elbow", hand_scale=1.12).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_legl = _build_bent_zombie_leg("SM_ZombieLab_LegL", -1.0, hip_z=0.86, knee_fwd=0.072, pants_mode="torn_jeans", ripped_knee=False).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_legr = _build_bent_zombie_leg("SM_ZombieLab_LegR",  1.0, hip_z=0.86, knee_fwd=0.065, pants_mode="torn_jeans", ripped_knee=True).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)

    _bake_and_export_articulated_rig(
        [
            (o_body, ( 0.0,   0.0,   0.0)),
            (o_head, (14.0,   0.0, 139.0)),
            (o_arml, ( 9.5, -21.0, 132.0)),
            (o_armr, ( 9.5,  21.0, 132.0)),
            (o_legl, ( 2.0, -11.0,  86.0)),
            (o_legr, ( 2.0,  11.0,  86.0)),
        ],
        hero_tex_name="T_Hero_ZombieLab",
        hero_mat_name="Mat_Hero_ZombieLab",
        emissive_mat_name="Mat_Zombie_Eye",
    )


# =============================================================================
# 3. SM_ZombieGuard_* — ACECHADOR FERAL ENCORVADO CON CAPUCHA, TRIPAS Y GARROTE DE HUESO (REF 2)
# =============================================================================
def build_standard_guard_zombie():
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_ZombieGuard_Body")

    torso_v = _add_body_loft(
        b,
        [
            (-0.02, 0.0, 0.76, 0.112, 0.162, 0.05),
            ( 0.03, 0.0, 0.94, 0.106, 0.150, 0.06),
            ( 0.10, 0.0, 1.10, 0.130, 0.204, 0.14),
            ( 0.15, 0.0, 1.24, 0.138, 0.248, 0.10),
            ( 0.19, 0.0, 1.29, 0.102, 0.165, 0.05),
            ( 0.22, 0.0, 1.32, 0.062, 0.072, 0.00),
        ],
        "_Src_ZSkin", segs_u=38, segs_v=26, muscle_lobes=4, muscle_amp=0.08, noise_amp=0.004
    )
    # Tallar cavidad abdominal desgarrada hacia adentro para alojar las visceras oscuras!
    _apply_sculpt_strokes(torso_v, [
        ((0.14, 0.0, 0.96), (0.08, 0.09, 0.09), (-0.045, 0.0, 0.0)),
    ])
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
    _paint_cavity_faces(b.bm, torso_v, (0.11, 0.0, 0.96), (0.055, 0.085, 0.085), b._get_mat_idx("_Src_ZSocket"))

    for vi in range(7):
        t_v = vi / 6.0
        b.add_sculpted_sphere((-0.11 + t_v * 0.20, 0.0, 0.89 + t_v * 0.36), (0.022, 0.020, 0.016), "_Src_ZBone", subdivisions=2)

    _add_open_garment(
        b,
        [
            (0.08, 0.0, 1.04, 0.134, 0.200, 0.12),
            (0.15, 0.0, 1.22, 0.144, 0.252, 0.10),
            (0.20, 0.0, 1.31, 0.104, 0.168, 0.05),
        ],
        "_Src_ZCloth", open_front_deg=24.0, thickness=0.008, folds=9, fold_amp=0.009, tear_bottom=0.065, segs_u=38, segs_v=14, seed=84
    )
    _add_open_garment(
        b,
        [(-0.02, 0.0, 0.72, 0.126, 0.176, 0.06), (0.02, 0.0, 0.88, 0.118, 0.166, 0.06)],
        "_Src_ZPants", open_front_deg=0.0, thickness=0.008, folds=9, fold_amp=0.009, tear_bottom=0.045, tear_top=0.025, segs_u=34, segs_v=10, seed=86
    )

    # Visceras oscuras coaguladas dentro de la cavidad abdominal tallada (Ref 2!)
    for iz, iy_s in ((0.91, 1.0), (0.95, -1.0), (0.99, 1.0)):
        b.add_lofted_tube(
            [
                ((0.105, -0.052 * iy_s, iz), 0.013, 0.013),
                ((0.138,  0.004 * iy_s, iz - 0.014), 0.015, 0.015),
                ((0.108,  0.052 * iy_s, iz + 0.010), 0.013, 0.013),
            ],
            "_Src_ZGore", segs_u=14, segs_v=12
        )

    loader = _make_zombie_shader_loader(
        "stalkerC",
        skin_tint=(0.94, 0.92, 0.74),   # Piel ceniza-ocre tensa muy clara y definida (cero negro!)
        cloth_tint=(0.46, 0.38, 0.32),  # Capucha marron-carbon desgastada con pliegues visibles
        pants_tint=(0.56, 0.46, 0.34),  # Vendas y harapos terrosos
        blood_lvl=0.30,
    )
    o_body = b.build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_head = _build_zbrush_zombie_head("SM_ZombieGuard_Head", style="hooded_stalker").build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_arml = _build_hanging_zombie_arm("SM_ZombieGuard_ArmL", -1.0, 1.08, 1.12, sleeve_mode="none", hand_scale=1.18, claw_len=0.022).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_armr = _build_hanging_zombie_arm("SM_ZombieGuard_ArmR",  1.0, 1.08, 1.14, sleeve_mode="none", hand_scale=1.18, claw_len=0.020, bone_club=True).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_legl = _build_bent_zombie_leg("SM_ZombieGuard_LegL", -1.0, hip_z=0.82, thick_sc=1.06, knee_fwd=0.095, pants_mode="stalker_wraps", foot_scale=1.08, clawed_foot=True).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_legr = _build_bent_zombie_leg("SM_ZombieGuard_LegR",  1.0, hip_z=0.82, thick_sc=1.06, knee_fwd=0.095, pants_mode="stalker_wraps", foot_scale=1.08, clawed_foot=True).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)

    _bake_and_export_articulated_rig(
        [
            (o_body, ( 0.0,   0.0,   0.0)),
            (o_head, (22.0,   0.0, 129.0)),
            (o_arml, (15.0, -23.0, 126.0)),
            (o_armr, (15.0,  23.0, 126.0)),
            (o_legl, (-2.0, -12.0,  82.0)),
            (o_legr, (-2.0,  12.0,  82.0)),
        ],
        hero_tex_name="T_Hero_ZombieGuard",
        hero_mat_name="Mat_Hero_ZombieGuard",
        emissive_mat_name="Mat_Zombie_Eye",
    )


# =============================================================================
# 4. SM_ZombieFat_* — ABOMINACION OBESA ESCULPIDA CON CRATERES CONCAVOS Y ABRIGO ABIERTO (REF 4 Y 5)
# =============================================================================
def build_fat_zombie_family():
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_ZombieFat_Body")
    gore_idx = b._get_mat_idx("_Src_ZGore")
    bruise_idx = b._get_mat_idx("_Src_ZBruise")

    # Torso continuo de alta densidad SIN cuello de tortuga cilindrico: trapecios confluyen directo en la papada!
    fat_v = _add_body_loft(
        b,
        [
            (0.02, 0.0, 0.72, 0.22, 0.28, 0.16),
            (0.09, 0.0, 0.90, 0.34, 0.38, 0.42),
            (0.10, 0.0, 1.06, 0.35, 0.39, 0.40),
            (0.08, 0.0, 1.24, 0.27, 0.36, 0.22),
            (0.09, 0.0, 1.38, 0.20, 0.35, 0.12),
            (0.13, 0.0, 1.44, 0.14, 0.21, 0.10),
            (0.15, 0.0, 1.47, 0.11, 0.13, 0.08),
        ],
        "_Src_ZSkin", segs_u=56, segs_v=38, noise_amp=0.005, seed=29.0
    )
    # Pinceles ZBrush: pliegue colgante de panza, pectorales flacidos, ombligo profundo y 3 CRATERES CONCAVOS!
    _apply_sculpt_strokes(fat_v, [
        # Caida gravitatoria del faldón abdominal inferior (Ref 4!)
        ((0.36,  0.00, 0.88), (0.22, 0.28, 0.14), ( 0.045, 0.0, -0.055)),
        # Pectorales pesados caidos a ambos lados y hendidura central del esternon
        ((0.28, -0.14, 1.25), (0.14, 0.13, 0.10), ( 0.038, 0.0, -0.028)),
        ((0.28,  0.14, 1.25), (0.14, 0.13, 0.10), ( 0.038, 0.0, -0.028)),
        ((0.32,  0.00, 1.24), (0.10, 0.06, 0.14), (-0.032, 0.0,  0.0)),
        # Ombligo profundo hundido
        ((0.46,  0.00, 0.94), (0.06, 0.05, 0.05), (-0.048, 0.0,  0.0)),
        # 3 Crateres / heridas redondas TALLADAS HACIA ADENTRO en la panza (Ref 5 — cero botones pegados!)
        ((0.44, -0.11, 1.07), (0.08, 0.065, 0.065), (-0.058, 0.0, 0.0)),
        ((0.45,  0.10, 0.89), (0.08, 0.070, 0.068), (-0.062, 0.0, 0.0)),
        ((0.38, -0.17, 1.20), (0.07, 0.055, 0.055), (-0.048, 0.0, 0.0)),
    ])
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
    _paint_cavity_faces(b.bm, fat_v, (0.42,  0.00, 0.94), (0.045, 0.032, 0.032), bruise_idx)
    _paint_cavity_faces(b.bm, fat_v, (0.30,  0.00, 1.22), (0.045, 0.035, 0.120), bruise_idx)
    for cx, cy, cz, cr in ((0.40, -0.11, 1.07, 0.052), (0.41, 0.10, 0.89, 0.056), (0.35, -0.17, 1.20, 0.044)):
        _paint_cavity_faces(b.bm, fat_v, (cx, cy, cz), (0.055, cr, cr), bruise_idx)
        _paint_cavity_faces(b.bm, fat_v, (cx - 0.01, cy, cz), (0.045, cr * 0.72, cr * 0.72), gore_idx)

    # Puas oseas / costillas rotas brotando de los hombros (Ref 5!)
    for side in (-1.0, 1.0):
        for bx, by, bz, lean_y in ((0.06, 0.19, 1.43, 26.0), (0.03, 0.26, 1.39, 38.0), (0.08, 0.31, 1.34, 50.0)):
            ang_r = math.radians(lean_y)
            b.add_lofted_tube(
                [
                    ((bx, side * by, bz - 0.02), 0.017, 0.015),
                    ((bx - 0.02, side * (by + math.sin(ang_r) * 0.09), bz + math.cos(ang_r) * 0.09), 0.004, 0.004),
                ],
                "_Src_ZBone", segs_u=10, segs_v=8
            )

    _add_open_garment(
        b,
        [(0.02, 0.0, 0.68, 0.24, 0.30, 0.14), (0.06, 0.0, 0.83, 0.28, 0.34, 0.18)],
        "_Src_ZPants", open_front_deg=0.0, thickness=0.009, folds=10, fold_amp=0.009, tear_bottom=0.04, segs_u=38, segs_v=10, seed=93
    )
    # Abrigo marron oscuro desgarrado MUY ABIERTO AL FRENTE (68 deg) dejando toda la panza expuesta!
    _add_open_garment(
        b,
        [
            (0.03, 0.0, 0.72, 0.29, 0.38, 0.18),
            (0.08, 0.0, 1.02, 0.35, 0.42, 0.28),
            (0.07, 0.0, 1.26, 0.28, 0.39, 0.16),
            (0.09, 0.0, 1.40, 0.22, 0.37, 0.10),
        ],
        "_Src_ZCloth", open_front_deg=68.0, thickness=0.011, folds=10, fold_amp=0.012, tear_bottom=0.065, segs_u=44, segs_v=20, seed=99
    )

    loader = _make_zombie_shader_loader(
        "boomerFat",
        skin_tint=(0.88, 1.02, 0.78),   # Piel hinchada verde-grisacea palida bien iluminada!
        cloth_tint=(0.64, 0.42, 0.28),  # Abrigo cuero/tela cafe oxidado muy claro
        pants_tint=(0.42, 0.44, 0.48),  # Pantalon gris desgastado con arrugas nitidas
        blood_lvl=0.28,
    )
    o_body = b.build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_head = _build_zbrush_zombie_head("SM_ZombieFat_Head", style="bloated_boomer").build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_arml = _build_hanging_zombie_arm("SM_ZombieFat_ArmL", -1.0, 1.04, 1.34, sleeve_mode="coat_full", outward_hang=0.075, hand_scale=1.22, claw_len=0.016).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_armr = _build_hanging_zombie_arm("SM_ZombieFat_ArmR",  1.0, 1.04, 1.34, sleeve_mode="rolled_elbow", outward_hang=0.075, hand_scale=1.22, claw_len=0.016).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_legl = _build_bent_zombie_leg("SM_ZombieFat_LegL", -1.0, hip_z=0.78, thick_sc=1.40, knee_fwd=0.055, pants_mode="baggy_full", foot_scale=1.24).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_legr = _build_bent_zombie_leg("SM_ZombieFat_LegR",  1.0, hip_z=0.78, thick_sc=1.40, knee_fwd=0.055, pants_mode="baggy_full", foot_scale=1.24).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)

    _bake_and_export_articulated_rig(
        [
            (o_body, ( 0.0,   0.0,   0.0)),
            (o_head, (15.0,   0.0, 145.0)),
            (o_arml, ( 8.0, -33.0, 136.0)),
            (o_armr, ( 8.0,  33.0, 136.0)),
            (o_legl, ( 2.0, -17.5,  78.0)),
            (o_legr, ( 2.0,  17.5,  78.0)),
        ],
        hero_tex_name="T_Hero_ZombieFat",
        hero_mat_name="Mat_Hero_ZombieFat",
        emissive_mat_name="Mat_Zombie_Eye",
    )


# =============================================================================
# 5. SM_ZombieDwarf_* — ZOMBI VERDE CABEZÓN DE ENORMES OJOS NARANJAS, CAMISETA Y SHORTS (REF 3)
# =============================================================================
def build_dwarf_zombie_family():
    hd.clear_scene()
    b = hd.HDMeshBuilder("SM_ZombieDwarf_Body")

    _add_body_loft(
        b,
        [
            (0.010, 0.0, 0.44, 0.064, 0.095, 0.04),
            (0.015, 0.0, 0.56, 0.058, 0.084, 0.05),
            (0.024, 0.0, 0.69, 0.064, 0.102, 0.08),
            (0.032, 0.0, 0.78, 0.060, 0.142, 0.05),
            (0.042, 0.0, 0.81, 0.046, 0.086, 0.02),
            (0.048, 0.0, 0.84, 0.034, 0.038, 0.00),
        ],
        "_Src_ZSkin", segs_u=32, segs_v=20, muscle_lobes=4, muscle_amp=0.05, noise_amp=0.002
    )

    _add_open_garment(
        b,
        [(0.010, 0.0, 0.43, 0.070, 0.102, 0.04), (0.016, 0.0, 0.54, 0.066, 0.094, 0.05)],
        "_Src_ZPants", open_front_deg=0.0, thickness=0.005, folds=7, fold_amp=0.004, tear_bottom=0.015, segs_u=30, segs_v=8, seed=21
    )
    _add_open_garment(
        b,
        [
            (0.016, 0.0, 0.52, 0.070, 0.098, 0.06),
            (0.025, 0.0, 0.66, 0.071, 0.106, 0.08),
            (0.032, 0.0, 0.75, 0.066, 0.114, 0.06),
        ],
        "_Src_ZInner", open_front_deg=0.0, thickness=0.005, folds=8, fold_amp=0.006, tear_bottom=0.032, segs_u=32, segs_v=14, seed=25
    )
    for side in (-1.0, 1.0):
        b.add_lofted_tube(
            [
                ((0.082, side * 0.066, 0.73), 0.007, 0.018),
                ((0.032, side * 0.082, 0.798), 0.007, 0.016),
                ((-0.022, side * 0.066, 0.73), 0.007, 0.018),
            ],
            "_Src_ZInner", segs_u=12, segs_v=10
        )

    loader = _make_zombie_shader_loader(
        "creepyImp",
        skin_tint=(0.78, 1.18, 0.34),   # Verde toxico necrotico brillante y nitido!
        cloth_tint=(1.05, 1.02, 0.94),
        inner_tint=(1.08, 1.04, 0.95),  # Camiseta blanca sucia con salpicaduras
        pants_tint=(0.58, 0.40, 0.26),  # Shorts cafe claro rasgados
        blood_lvl=0.28,
    )
    o_body = b.build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_head = _build_zbrush_zombie_head("SM_ZombieDwarf_Head", style="creepy_imp").build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_arml = _build_hanging_zombie_arm("SM_ZombieDwarf_ArmL", -1.0, 0.68, 0.54, sleeve_mode="none", outward_hang=0.020, hand_scale=0.76, claw_len=0.012).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_armr = _build_hanging_zombie_arm("SM_ZombieDwarf_ArmR",  1.0, 0.68, 0.54, sleeve_mode="none", outward_hang=0.020, hand_scale=0.76, claw_len=0.012).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_legl = _build_bent_zombie_leg("SM_ZombieDwarf_LegL", -1.0, hip_z=0.48, thick_sc=0.56, knee_fwd=0.036, pants_mode="shorts", ripped_knee=False, foot_scale=0.68).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)
    o_legr = _build_bent_zombie_leg("SM_ZombieDwarf_LegR",  1.0, hip_z=0.48, thick_sc=0.56, knee_fwd=0.036, pants_mode="shorts", ripped_knee=False, foot_scale=0.68).build_blender_object(uniform_scale=100.0, uv_mode="none", sharp_angle_deg=48.0, material_loader=loader)

    _bake_and_export_articulated_rig(
        [
            (o_body, (0.0,   0.0,  0.0)),
            (o_head, (5.0,   0.0, 82.0)),
            (o_arml, (3.5, -13.5, 78.0)),
            (o_armr, (3.5,  13.5, 78.0)),
            (o_legl, (1.0,  -7.5, 48.0)),
            (o_legr, (1.0,   7.5, 48.0)),
        ],
        hero_tex_name="T_Hero_ZombieDwarf",
        hero_mat_name="Mat_Hero_ZombieDwarf",
        emissive_mat_name="Mat_Zombie_Eye",
    )


def main():
    hd.setup_cycles_gpu(samples=20)
    print("=== ESCULPIENDO EN MODO ZBRUSH Y HORNEANDO EN 2K GPU LOS 5 ZOMBIS MATE ===")
    build_standard_mechanic_zombie()
    build_standard_hazmat_zombie()
    build_standard_guard_zombie()
    build_fat_zombie_family()
    build_dwarf_zombie_family()
    print("=== LOS 5 ARQUETIPOS ZBRUSH 2K FUERON EXPORTADOS EXITOSAMENTE ===")


if __name__ == "__main__":
    main()
