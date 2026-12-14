# -*- coding: utf-8 -*-
"""
hd_aaa_builder.py - Motor 3D de Alta Definicion (SubD / Sculpt / Bevel CAD) y Baking GPU Cycles 2K
para el proyecto Zompick (Unreal Engine 5.7).

Elimina por completo las primitivas cuadradas low-poly:
- Anatomia organica por splines Catmull-Rom, armonicos musculares, manos de 5 dedos con garras,
  mandibulas con dientes individuales, costillas curvas, pliegues de ropa rasgada y desplazamiento 3D.
- Superficies duras (armas y blindaje) con biseles reales multi-segmento, canones torneados con anima
  hueca estriada, rieles Picatinny MIL-STD-1913, empunaduras ergonomicas y opticas multicapa.
- Integracion hibrida de texturas PBR escaneadas 2K (Box-Blended sin costuras) + nodos procedurales
  Cycles (Ambient Occlusion + Pointiness Curvature) y Bake GPU (RTX OptiX/CUDA) a 2048x2048 (_D, _N, _ORM).
"""
import os
import math
import random
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix, Quaternion, noise

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PBR_LIB_DIR = os.path.join(SCRIPT_DIR, "pbr_library")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")


# =============================================================================
# CONFIGURACION DE ESCENA Y GPU CYCLES (RTX OPTIX / CUDA)
# =============================================================================
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0


def setup_cycles_gpu(samples=32):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    chosen_backend = 'NONE'
    for backend in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            gpu_devs = [d for d in prefs.devices if d.type != 'CPU']
            if gpu_devs:
                for d in prefs.devices:
                    d.use = (d.type != 'CPU')
                chosen_backend = backend
                break
        except Exception:
            continue
    if chosen_backend != 'NONE':
        scene.cycles.device = 'GPU'
    else:
        scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    return chosen_backend


# =============================================================================
# UTILIDADES MATEMATICAS Y CURVAS CATMULL-ROM
# =============================================================================
def _catmull_rom(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def sample_spline_stations(stations, num_samples):
    """
    stations: lista de tuplas (pos_xyz, rx, ry, roll_deg)
    Devuelve num_samples estaciones suavemente interpoladas con marco tangente estable (Bishop frame).
    """
    n = len(stations)
    if n < 2:
        raise ValueError("Se requieren al menos 2 estaciones para interpolar.")
    pts = [Vector(s[0]) for s in stations]
    rxs = [float(s[1]) for s in stations]
    rys = [float(s[2]) for s in stations]
    rolls = [float(s[3]) if len(s) > 3 else 0.0 for s in stations]

    def get_ext(arr, idx):
        if idx < 0:
            return arr[0] + (arr[0] - arr[1])
        if idx >= n:
            return arr[-1] + (arr[-1] - arr[-2])
        return arr[idx]

    def get_scalar(arr, idx):
        return arr[max(0, min(n - 1, idx))]

    sampled = []
    for k in range(num_samples):
        u_global = (k / max(1, num_samples - 1)) * (n - 1)
        seg = min(n - 2, int(math.floor(u_global)))
        t = u_global - seg
        pos = _catmull_rom(get_ext(pts, seg - 1), pts[seg], pts[seg + 1], get_ext(pts, seg + 2), t)
        rx = _catmull_rom(get_scalar(rxs, seg - 1), rxs[seg], rxs[seg + 1], get_scalar(rxs, seg + 2), t)
        ry = _catmull_rom(get_scalar(rys, seg - 1), rys[seg], rys[seg + 1], get_scalar(rys, seg + 2), t)
        rl = _catmull_rom(get_scalar(rolls, seg - 1), rolls[seg], rolls[seg + 1], get_scalar(rolls, seg + 2), t)
        sampled.append((pos, max(0.0005, rx), max(0.0005, ry), rl))

    # Construir marcos ortonormales suaves sin giros bruscos (Parallel Transport)
    frames = []
    prev_t = None
    prev_n = None
    for k in range(num_samples):
        if k == 0:
            tang = (sampled[1][0] - sampled[0][0])
        elif k == num_samples - 1:
            tang = (sampled[-1][0] - sampled[-2][0])
        else:
            tang = (sampled[k + 1][0] - sampled[k - 1][0])
        if tang.length < 1e-7:
            tang = prev_t if prev_t is not None else Vector((0.0, 0.0, 1.0))
        else:
            tang.normalize()

        if prev_t is None:
            up_ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
            norm_v = tang.cross(up_ref).normalized()
        else:
            rot_q = prev_t.rotation_difference(tang)
            norm_v = (rot_q @ prev_n)
            norm_v = (norm_v - tang * norm_v.dot(tang))
            if norm_v.length < 1e-6:
                up_ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
                norm_v = tang.cross(up_ref)
            norm_v.normalize()

        binorm_v = tang.cross(norm_v).normalized()
        prev_t = tang
        prev_n = norm_v

        rl_rad = math.radians(sampled[k][3])
        if abs(rl_rad) > 1e-5:
            q_roll = Quaternion(tang, rl_rad)
            n_use = q_roll @ norm_v
            b_use = q_roll @ binorm_v
        else:
            n_use = norm_v
            b_use = binorm_v
        frames.append((sampled[k][0], sampled[k][1], sampled[k][2], tang, n_use, b_use))
    return frames


# =============================================================================
# CONSTRUCTOR DE MALLAS DE ALTA DEFINICION (HDMeshBuilder)
# =============================================================================
class HDMeshBuilder:
    """
    Constructor hibrido organico y hard-surface en metros (1.0 = 100cm en UE5).
    Produce geometria suave de alta resolucion con normales ponderadas/auto-smooth,
    UVs limpias y exportacion FBX con tangentes MikkTSpace para Unreal Engine 5.7.
    """
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mat_names = []
        self.mat_index_map = {}

    def _get_mat_idx(self, mat_name):
        if mat_name not in self.mat_index_map:
            self.mat_index_map[mat_name] = len(self.mat_names)
            self.mat_names.append(mat_name)
        return self.mat_index_map[mat_name]

    def _make_xform(self, loc, rot_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
        m_scale = Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        m_rot = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), 'XYZ').to_matrix().to_4x4()
        m_loc = Matrix.Translation(Vector(loc))
        return m_loc @ m_rot @ m_scale

    def _assign_faces(self, verts, mat_name, smooth=True):
        mat_idx = self._get_mat_idx(mat_name)
        vset = set(verts)
        faces = [f for f in self.bm.faces if all(v in vset for v in f.verts)]
        for f in faces:
            f.material_index = mat_idx
            f.smooth = smooth
        return faces

    # -------------------------------------------------------------------------
    # 1. PRIMITIVAS ORGANICAS Y ANATOMICAS DE ALTA DENSIDAD
    # -------------------------------------------------------------------------
    def add_lofted_tube(
        self,
        stations,
        mat_name,
        segs_u=28,
        segs_v=22,
        lobe_freq=0,
        lobe_amp=0.0,
        noise_amp=0.0,
        noise_freq=8.0,
        cap_start=True,
        cap_end=True,
        seed_offset=0.0,
    ):
        """
        Genera extremidades, torsos, musculos, colas, cuernos o costillas suaves.
        stations: [(pos_xyz, rx, ry[, roll_deg]), ...]
        """
        frames = sample_spline_stations(stations, segs_v)
        rings = []
        created_verts = []

        for iv, (pos, rx, ry, tang, n_vec, b_vec) in enumerate(frames):
            v_frac = iv / max(1, segs_v - 1)
            end_fade = math.sin(v_frac * math.pi)
            ring = []
            for iu in range(segs_u):
                ang = (2.0 * math.pi * iu) / segs_u
                mod = 1.0
                if lobe_freq > 0 and abs(lobe_amp) > 1e-5:
                    mod += lobe_amp * end_fade * math.cos(lobe_freq * ang + v_frac * 1.6)
                local_pt = n_vec * (math.cos(ang) * rx * mod) + b_vec * (math.sin(ang) * ry * mod)
                world_pt = pos + local_pt
                if noise_amp > 1e-5:
                    nv = noise.turbulence_vector(
                        (world_pt + Vector((seed_offset, seed_offset * 0.7, seed_offset * 1.3))) * noise_freq,
                        3, False
                    )
                    world_pt = world_pt + local_pt.normalized() * (nv.x * noise_amp * (0.35 + 0.65 * end_fade))
                v = self.bm.verts.new(world_pt)
                ring.append(v)
                created_verts.append(v)
            rings.append(ring)

        mat_idx = self._get_mat_idx(mat_name)
        for iv in range(segs_v - 1):
            r0 = rings[iv]
            r1 = rings[iv + 1]
            for iu in range(segs_u):
                iu_next = (iu + 1) % segs_u
                try:
                    f = self.bm.faces.new((r0[iu], r0[iu_next], r1[iu_next], r1[iu]))
                    f.material_index = mat_idx
                    f.smooth = True
                except ValueError:
                    pass

        # Tapas redondeadas (domo suave de 2 anillos + polo) para evitar cortes planos
        if cap_start:
            pos0, rx0, ry0, tang0, n0, b0 = frames[0]
            r_mid = []
            for iu in range(segs_u):
                ang = (2.0 * math.pi * iu) / segs_u
                pt = pos0 - tang0 * (min(rx0, ry0) * 0.32) + n0 * (math.cos(ang) * rx0 * 0.55) + b0 * (math.sin(ang) * ry0 * 0.55)
                v = self.bm.verts.new(pt)
                r_mid.append(v)
                created_verts.append(v)
            v_pole = self.bm.verts.new(pos0 - tang0 * (min(rx0, ry0) * 0.48))
            created_verts.append(v_pole)
            for iu in range(segs_u):
                iu_next = (iu + 1) % segs_u
                for quad_or_tri in (
                    (r_mid[iu], r_mid[iu_next], rings[0][iu_next], rings[0][iu]),
                    (v_pole, r_mid[iu_next], r_mid[iu]),
                ):
                    try:
                        f = self.bm.faces.new(quad_or_tri)
                        f.material_index = mat_idx
                        f.smooth = True
                    except ValueError:
                        pass

        if cap_end:
            pos1, rx1, ry1, tang1, n1, b1 = frames[-1]
            r_mid = []
            for iu in range(segs_u):
                ang = (2.0 * math.pi * iu) / segs_u
                pt = pos1 + tang1 * (min(rx1, ry1) * 0.32) + n1 * (math.cos(ang) * rx1 * 0.55) + b1 * (math.sin(ang) * ry1 * 0.55)
                v = self.bm.verts.new(pt)
                r_mid.append(v)
                created_verts.append(v)
            v_pole = self.bm.verts.new(pos1 + tang1 * (min(rx1, ry1) * 0.48))
            created_verts.append(v_pole)
            for iu in range(segs_u):
                iu_next = (iu + 1) % segs_u
                for quad_or_tri in (
                    (rings[-1][iu], rings[-1][iu_next], r_mid[iu_next], r_mid[iu]),
                    (r_mid[iu], r_mid[iu_next], v_pole),
                ):
                    try:
                        f = self.bm.faces.new(quad_or_tri)
                        f.material_index = mat_idx
                        f.smooth = True
                    except ValueError:
                        pass

        return created_verts

    def add_sculpted_sphere(
        self,
        loc,
        radii,
        mat_name,
        subdivisions=4,
        rot_deg=(0.0, 0.0, 0.0),
        noise_amp=0.0,
        noise_freq=7.0,
        taper_z=0.0,
        flatten_bottom=0.0,
        seed_offset=0.0,
    ):
        """Icosphere subdividida de alta resolucion con deformacion anatomica y ruido 3D."""
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=subdivisions, radius=1.0)
        verts = res["verts"]
        m_rot = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), 'XYZ').to_matrix()
        center = Vector(loc)
        rx, ry, rz = radii

        for v in verts:
            p = Vector(v.co)
            if abs(taper_z) > 1e-4:
                tz = 1.0 + taper_z * p.z
                p.x *= max(0.15, tz)
                p.y *= max(0.15, tz)
            if flatten_bottom > 1e-4 and p.z < -0.2:
                p.z = -0.2 + (p.z + 0.2) * (1.0 - flatten_bottom)
            p_scaled = Vector((p.x * rx, p.y * ry, p.z * rz))
            if noise_amp > 1e-5:
                n_val = noise.fractal(
                    (p_scaled + Vector((seed_offset, seed_offset * 1.7, seed_offset * 2.3))) * noise_freq,
                    0.85, 2.1, 4
                )
                nrm = p.normalized() if p.length > 1e-6 else Vector((0, 0, 1))
                p_scaled += nrm * (n_val * noise_amp)
            v.co = center + (m_rot @ p_scaled)

        self._assign_faces(verts, mat_name, smooth=True)
        return verts

    def add_torn_drape(
        self,
        stations,
        mat_name,
        thickness=0.008,
        folds=8,
        fold_amp=0.009,
        tear_bottom=0.035,
        tear_top=0.0,
        open_arc=None,
        segs_u=40,
        segs_v=22,
        seed=13,
    ):
        """
        Genera ropa rasgada (camisas rotas, pantalones deshilachados, faldones) con pliegues reales,
        dobladillo desgarrado irregular y espesor real de doble cara.
        open_arc: tupla opcional (ang_min_rad, ang_max_rad) donde la tela esta abierta/rota.
        """
        frames = sample_spline_stations(stations, segs_v)
        rng = random.Random(seed)
        tear_phases = [(rng.uniform(0, math.tau), rng.uniform(0.4, 1.0)) for _ in range(5)]

        def _tear_offset(ang):
            s = 0.0
            for idx_p, (ph, w) in enumerate(tear_phases, start=2):
                s += math.sin(ang * idx_p * 2 + ph) * w
            return s / 3.2

        # Determinar columnas activas segun open_arc
        valid_u = []
        for iu in range(segs_u):
            ang = (2.0 * math.pi * iu) / segs_u - math.pi  # [-pi, pi]
            if open_arc is not None:
                a0, a1 = open_arc
                if a0 <= ang <= a1:
                    continue
            valid_u.append((iu, ang))

        wrap_closed = (open_arc is None) and (len(valid_u) == segs_u)
        nu = len(valid_u)
        if nu < 3:
            return []

        outer_grid = []
        inner_grid = []
        all_verts = []
        for iv, (pos, rx, ry, tang, n_vec, b_vec) in enumerate(frames):
            v_frac = iv / max(1, segs_v - 1)
            row_out = []
            row_in = []
            for _, ang in valid_u:
                fold_w = math.sin(folds * ang + v_frac * 2.4) * fold_amp * (0.35 + 0.65 * v_frac)
                t_off = 0.0
                if tear_bottom > 1e-4 and v_frac < 0.38:
                    t_off += ((0.38 - v_frac) / 0.38) * tear_bottom * max(0.0, _tear_offset(ang) + 0.35)
                if tear_top > 1e-4 and v_frac > 0.65:
                    t_off -= ((v_frac - 0.65) / 0.35) * tear_top * max(0.0, _tear_offset(ang + 1.7) + 0.35)

                radial_dir = (n_vec * (math.cos(ang) * rx) + b_vec * (math.sin(ang) * ry))
                r_len = radial_dir.length
                r_unit = radial_dir / max(1e-6, r_len)
                pt_out = pos + radial_dir + r_unit * fold_w + tang * t_off
                pt_in = pt_out - r_unit * thickness
                vo = self.bm.verts.new(pt_out)
                vi = self.bm.verts.new(pt_in)
                row_out.append(vo)
                row_in.append(vi)
                all_verts.extend((vo, vi))
            outer_grid.append(row_out)
            inner_grid.append(row_in)

        mat_idx = self._get_mat_idx(mat_name)

        def _qface(va, vb, vc, vd):
            try:
                f = self.bm.faces.new((va, vb, vc, vd))
                f.material_index = mat_idx
                f.smooth = True
            except ValueError:
                pass

        max_j = nu if wrap_closed else (nu - 1)
        for iv in range(segs_v - 1):
            for j in range(max_j):
                jn = (j + 1) % nu
                _qface(outer_grid[iv][j], outer_grid[iv][jn], outer_grid[iv + 1][jn], outer_grid[iv + 1][j])
                _qface(inner_grid[iv + 1][j], inner_grid[iv + 1][jn], inner_grid[iv][jn], inner_grid[iv][j])

        # Cerrar cantos superior, inferior y bordes rasgados laterales
        for j in range(max_j):
            jn = (j + 1) % nu
            _qface(inner_grid[0][j], inner_grid[0][jn], outer_grid[0][jn], outer_grid[0][j])
            _qface(outer_grid[-1][j], outer_grid[-1][jn], inner_grid[-1][jn], inner_grid[-1][j])
        if not wrap_closed:
            for iv in range(segs_v - 1):
                _qface(inner_grid[iv][0], outer_grid[iv][0], outer_grid[iv + 1][0], inner_grid[iv + 1][0])
                _qface(outer_grid[iv][-1], inner_grid[iv][-1], inner_grid[iv + 1][-1], outer_grid[iv + 1][-1])

        return all_verts

    def add_anatomical_hand(
        self,
        wrist_loc,
        rot_deg,
        scale,
        side,
        mat_skin,
        mat_claw=None,
        curl=0.45,
        claw_len=0.016,
    ):
        """
        Mano anatomica de 5 dedos articulados (palma, nudillos, pulgar oponible y 4 dedos con falanges y garras/unas).
        side: -1.0 para mano izquierda, +1.0 para mano derecha.
        En espacio local de la mano: +X apunta hacia los dedos, +Y hacia el pulgar (adentro), +Z dorso de la mano.
        """
        mat_claw = mat_claw or mat_skin
        xf = self._make_xform(wrist_loc, rot_deg, (scale, scale, scale))
        s_y = -side  # Pulgar mira hacia adentro (hacia Y=0 del cuerpo)

        temp = HDMeshBuilder("_hand_tmp")
        # Palma metacarpiana esculpida
        temp.add_lofted_tube(
            [
                ((-0.010, 0.0, 0.0), 0.024, 0.034, 0.0),
                (( 0.032, 0.0, 0.002), 0.022, 0.044, 0.0),
                (( 0.072, 0.0, 0.000), 0.018, 0.045, 0.0),
            ],
            mat_skin, segs_u=20, segs_v=10, lobe_freq=4, lobe_amp=0.05
        )
        # 4 dedos largos (indice, medio, anular, menique)
        finger_specs = [
            ( 0.032 * s_y, 0.074, 0.0105),  # Indice
            ( 0.011 * s_y, 0.082, 0.0112),  # Medio
            (-0.011 * s_y, 0.076, 0.0105),  # Anular
            (-0.031 * s_y, 0.062, 0.0092),  # Menique
        ]
        for fy, flen, frad in finger_specs:
            # Nudillo prominente
            temp.add_sculpted_sphere((0.068, fy, 0.008), (0.013, 0.012, 0.011), mat_skin, subdivisions=2)
            p0 = Vector((0.068, fy, 0.002))
            a1 = curl * 0.65
            a2 = curl * 1.45
            a3 = curl * 2.15
            p1 = p0 + Vector((math.cos(a1) * flen * 0.44, 0.0, -math.sin(a1) * flen * 0.44))
            p2 = p1 + Vector((math.cos(a2) * flen * 0.33, 0.0, -math.sin(a2) * flen * 0.33))
            p3 = p2 + Vector((math.cos(a3) * flen * 0.25, 0.0, -math.sin(a3) * flen * 0.25))
            temp.add_lofted_tube(
                [
                    (p0, frad, frad * 1.05),
                    (p1, frad * 0.88, frad * 0.92),
                    (p2, frad * 0.76, frad * 0.80),
                    (p3, frad * 0.58, frad * 0.62),
                ],
                mat_skin, segs_u=14, segs_v=12
            )
            if claw_len > 0.002:
                c_dir = Vector((math.cos(a3 + 0.35), 0.0, -math.sin(a3 + 0.35)))
                temp.add_lofted_tube(
                    [
                        (p3 - c_dir * 0.003, frad * 0.48, frad * 0.36),
                        (p3 + c_dir * (claw_len * 0.55), frad * 0.30, frad * 0.22),
                        (p3 + c_dir * claw_len, 0.0012, 0.0010),
                    ],
                    mat_claw, segs_u=10, segs_v=8
                )

        # Pulgar oponible
        t0 = Vector((0.024, 0.036 * s_y, -0.006))
        t1 = t0 + Vector((0.026, 0.022 * s_y, -0.012 - curl * 0.010))
        t2 = t1 + Vector((0.024, 0.008 * s_y, -0.014 - curl * 0.014))
        temp.add_lofted_tube(
            [
                (t0, 0.014, 0.015),
                (t1, 0.0115, 0.012),
                (t2, 0.0085, 0.009),
            ],
            mat_skin, segs_u=14, segs_v=10
        )
        if claw_len > 0.002:
            tc_dir = (t2 - t1).normalized()
            temp.add_lofted_tube(
                [
                    (t2, 0.006, 0.005),
                    (t2 + tc_dir * (claw_len * 0.85), 0.0012, 0.0010),
                ],
                mat_claw, segs_u=10, segs_v=6
            )

        self.merge_from(temp, xf)
        temp.free()

    # -------------------------------------------------------------------------
    # 2. PRIMITIVAS HARD-SURFACE / CAD DE PRECISION (ARMAS Y BLINDAJE)
    # -------------------------------------------------------------------------
    def add_beveled_box(
        self,
        loc,
        scale,
        mat_name,
        rot_deg=(0.0, 0.0, 0.0),
        bevel_width=0.0035,
        bevel_segments=3,
        taper_top_y=1.0,
        taper_front_z=1.0,
    ):
        """
        Caja mecanica con bisel real uniforme en espacio métrico (sin distorsion por escala no uniforme).
        Soporta ahusamiento opcional superior (correderas de pistola/receptores) o frontal.
        """
        bm_sub = bmesh.new()
        bmesh.ops.create_cube(bm_sub, size=1.0)
        sx, sy, sz = scale
        for v in bm_sub.verts:
            vx, vy, vz = v.co.x * sx, v.co.y * sy, v.co.z * sz
            if abs(taper_top_y - 1.0) > 1e-4 and v.co.z > 0.0:
                vy *= taper_top_y
            if abs(taper_front_z - 1.0) > 1e-4 and v.co.x > 0.0:
                vz *= taper_front_z
            v.co = Vector((vx, vy, vz))

        max_bw = min(sx, sy, sz) * 0.34
        bw = min(bevel_width, max_bw)
        if bw > 0.00015 and bevel_segments >= 1:
            bmesh.ops.bevel(
                bm_sub,
                geom=list(bm_sub.edges),
                offset=bw,
                offset_type='OFFSET',
                segments=bevel_segments,
                profile=0.5,
                affect='EDGES',
                clamp_overlap=True,
            )

        xf = self._make_xform(loc, rot_deg, (1.0, 1.0, 1.0))
        bmesh.ops.transform(bm_sub, matrix=xf, verts=bm_sub.verts)
        bmesh.ops.recalc_face_normals(bm_sub, faces=bm_sub.faces)
        self._append_bmesh(bm_sub, mat_name, smooth=True)
        bm_sub.free()

    def add_cylinder_hd(
        self,
        loc,
        radius1,
        radius2,
        depth,
        mat_name,
        segments=32,
        rot_deg=(0.0, 0.0, 0.0),
        scale_xy=(1.0, 1.0),
        bevel_caps=0.002,
    ):
        """Cilindro/cono de alta resolucion con bordes biselados en las tapas."""
        bm_sub = bmesh.new()
        bmesh.ops.create_cone(
            bm_sub,
            cap_ends=True,
            cap_tris=False,
            segments=segments,
            radius1=radius1,
            radius2=radius2,
            depth=depth,
        )
        for v in bm_sub.verts:
            v.co.x *= scale_xy[0]
            v.co.y *= scale_xy[1]

        if bevel_caps > 0.00015:
            cap_edges = [e for e in bm_sub.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
            bw = min(bevel_caps, min(radius1, radius2) * 0.35, depth * 0.28)
            if cap_edges and bw > 0.0001:
                bmesh.ops.bevel(
                    bm_sub,
                    geom=cap_edges,
                    offset=bw,
                    offset_type='OFFSET',
                    segments=2,
                    profile=0.5,
                    affect='EDGES',
                    clamp_overlap=True,
                )

        xf = self._make_xform(loc, rot_deg, (1.0, 1.0, 1.0))
        bmesh.ops.transform(bm_sub, matrix=xf, verts=bm_sub.verts)
        bmesh.ops.recalc_face_normals(bm_sub, faces=bm_sub.faces)
        self._append_bmesh(bm_sub, mat_name, smooth=True)
        bm_sub.free()

    def add_lathe_x(self, origin, profile_xr, mat_name, segments=36, rot_deg=(0.0, 0.0, 0.0)):
        """
        Revoluciona un perfil exacto [(x0, r0), (x1, r1), ...] alrededor del eje +X local.
        Permite modelar canones torneados con escalones, frenos de boca y animas huecas reales (volviendo hacia adentro con r interno!).
        Si r == 0 en el primer o ultimo punto, suelda el polo limpiamente.
        """
        bm_sub = bmesh.new()
        rings = []
        for x_val, r_val in profile_xr:
            if r_val <= 1e-6:
                v_pole = bm_sub.verts.new((x_val, 0.0, 0.0))
                rings.append([v_pole])
            else:
                ring = []
                for i in range(segments):
                    ang = (2.0 * math.pi * i) / segments
                    ring.append(bm_sub.verts.new((x_val, math.cos(ang) * r_val, math.sin(ang) * r_val)))
                rings.append(ring)

        for k in range(len(rings) - 1):
            r0 = rings[k]
            r1 = rings[k + 1]
            if len(r0) == 1 and len(r1) > 1:
                vp = r0[0]
                for i in range(segments):
                    inext = (i + 1) % segments
                    try:
                        bm_sub.faces.new((vp, r1[inext], r1[i]))
                    except ValueError:
                        pass
            elif len(r0) > 1 and len(r1) == 1:
                vp = r1[0]
                for i in range(segments):
                    inext = (i + 1) % segments
                    try:
                        bm_sub.faces.new((r0[i], r0[inext], vp))
                    except ValueError:
                        pass
            elif len(r0) > 1 and len(r1) > 1:
                for i in range(segments):
                    inext = (i + 1) % segments
                    try:
                        bm_sub.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
                    except ValueError:
                        pass

        bmesh.ops.recalc_face_normals(bm_sub, faces=bm_sub.faces)
        xf = self._make_xform(origin, rot_deg, (1.0, 1.0, 1.0))
        bmesh.ops.transform(bm_sub, matrix=xf, verts=bm_sub.verts)
        self._append_bmesh(bm_sub, mat_name, smooth=True)
        bm_sub.free()

    def add_gun_barrel_with_bore(
        self,
        start_x,
        length,
        y,
        z,
        outer_r,
        bore_r,
        mat_barrel,
        mat_bore="Mat_Black_Matte",
        muzzle_brake_len=0.0,
        muzzle_brake_r=0.0,
        flutes=0,
        segments=36,
    ):
        """Canon realista torneado con recamara, boca coronada y anima hueca oscura real."""
        end_x = start_x + length
        bore_depth = min(length * 0.45, 0.085)
        # Exterior del canon + corona biselada hacia el interior
        prof = [
            (start_x, 0.0),
            (start_x, outer_r * 1.12),
            (start_x + min(0.035, length * 0.22), outer_r * 1.12),
            (start_x + min(0.048, length * 0.30), outer_r),
            (end_x - 0.004, outer_r),
            (end_x, outer_r * 0.90),
            (end_x - 0.003, bore_r * 1.06),
            (end_x - bore_depth, bore_r),
        ]
        self.add_lathe_x((0.0, y, z), prof, mat_barrel, segments=segments)
        # Fondo oscuro del anima estriada
        self.add_cylinder_hd(
            (end_x - bore_depth * 0.55, y, z),
            bore_r * 0.98, bore_r * 0.98, bore_depth * 0.88,
            mat_bore, segments=20, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0
        )
        # Freno de boca / compensador detallado con ranuras laterales
        if muzzle_brake_len > 0.005 and muzzle_brake_r > outer_r:
            mb_x0 = end_x - 0.004
            mb_x1 = mb_x0 + muzzle_brake_len
            mb_prof = [
                (mb_x0, outer_r * 0.96),
                (mb_x0 + 0.004, muzzle_brake_r),
                (mb_x1 - 0.004, muzzle_brake_r),
                (mb_x1, muzzle_brake_r * 0.86),
                (mb_x1 - 0.003, bore_r * 1.12),
                (mb_x0 + 0.004, bore_r * 1.12),
            ]
            self.add_lathe_x((0.0, y, z), mb_prof, mat_bore if flutes < 0 else mat_barrel, segments=segments)
            # Puertos laterales oscuros simulando camaras del freno de boca
            n_ports = max(2, int(muzzle_brake_len / 0.016))
            for ip in range(n_ports):
                px = mb_x0 + muzzle_brake_len * ((ip + 0.5) / n_ports)
                self.add_beveled_box(
                    (px, y, z),
                    (muzzle_brake_len * 0.24 / max(1, n_ports / 2), muzzle_brake_r * 2.04, bore_r * 1.25),
                    mat_bore, bevel_width=0.0008, bevel_segments=2
                )

    def add_picatinny_rail(self, x_center, length, y, z_base, width=0.021, mat_name="Mat_Steel_Dark"):
        """Riel tactico MIL-STD-1913 Picatinny real con base cola de milano y dientes espaciados."""
        # Base prismatica biselada
        self.add_beveled_box(
            (x_center, y, z_base + 0.0035),
            (length, width, 0.007),
            mat_name, bevel_width=0.0012, bevel_segments=2, taper_top_y=1.14
        )
        pitch = 0.010
        n_teeth = max(2, int((length - 0.006) / pitch))
        x0 = x_center - (n_teeth - 1) * pitch * 0.5
        for i in range(n_teeth):
            tx = x0 + i * pitch
            self.add_beveled_box(
                (tx, y, z_base + 0.0088),
                (0.0052, width * 1.06, 0.0042),
                mat_name, bevel_width=0.0008, bevel_segments=2, taper_top_y=0.88
            )

    def add_ergonomic_pistol_grip(
        self,
        top_loc,
        height=0.105,
        chord=0.050,
        width=0.033,
        rake_deg=-17.0,
        mat_grip="Mat_Black_Matte",
        mat_baseplate="Mat_Steel_Dark",
        finger_grooves=3,
    ):
        """Empunadura anatomica redondeada con palm-swell, hendiduras de dedos y baseplate metalico."""
        rake_rad = math.radians(-rake_deg)  # rot_y negativo inclina la base hacia -X
        dx_per_z = math.sin(rake_rad)
        dz_per_z = math.cos(rake_rad)
        tx, ty, tz = top_loc
        stations = []
        n_st = 14
        for i in range(n_st):
            f = i / (n_st - 1)
            dist = f * height
            cx = tx - dx_per_z * dist
            cz = tz - dz_per_z * dist
            swell = 1.0 + 0.12 * math.sin(f * math.pi)
            groove = 0.0
            if finger_grooves > 0 and 0.18 < f < 0.85:
                gf = (f - 0.18) / 0.67
                groove = 0.0035 * math.sin(gf * finger_grooves * math.pi * 2.0)
                cx += groove * 0.55
            rx = (chord * 0.5) * (0.94 + 0.10 * f) + groove * 0.45
            ry = (width * 0.5) * swell
            stations.append(((cx, ty, cz), ry, rx, 0.0))

        self.add_lofted_tube(stations, mat_grip, segs_u=24, segs_v=18, lobe_freq=2, lobe_amp=0.06)
        if mat_baseplate:
            bx = tx - dx_per_z * (height + 0.005)
            bz = tz - dz_per_z * (height + 0.005)
            self.add_beveled_box(
                (bx, ty, bz),
                (chord * 1.12, width * 1.10, 0.012),
                mat_baseplate, rot_deg=(0.0, rake_deg, 0.0), bevel_width=0.0022, bevel_segments=2
            )

    def add_trigger_and_guard(self, grip_top_x, y, z, length=0.048, height=0.030, mat_guard="Mat_Steel_Dark", mat_trig="Mat_Steel_Worn"):
        """Guardamonte curvado continuo + gatillo curvo real."""
        x0 = grip_top_x + 0.012
        x1 = x0 + length
        pts = [
            ((x0, y, z - 0.004), 0.0045, 0.0032),
            ((x0 + length * 0.18, y, z - height), 0.0045, 0.0032),
            ((x0 + length * 0.78, y, z - height * 0.92), 0.0045, 0.0032),
            ((x1, y, z + 0.004), 0.0045, 0.0032),
        ]
        self.add_lofted_tube(pts, mat_guard, segs_u=14, segs_v=14)
        # Gatillo curvo
        tx = x0 + length * 0.44
        self.add_lofted_tube(
            [
                ((tx + 0.003, y, z + 0.004), 0.0032, 0.0030),
                ((tx - 0.003, y, z - height * 0.42), 0.0030, 0.0028),
                ((tx + 0.004, y, z - height * 0.72), 0.0022, 0.0022),
            ],
            mat_trig, segs_u=12, segs_v=10
        )

    def add_curved_magazine(
        self,
        well_loc,
        length=0.155,
        chord=0.062,
        width=0.026,
        curve_deg=18.0,
        mat_body="Mat_Steel_Dark",
        mat_plate="Mat_Black_Matte",
        ribs=3,
    ):
        """Cargador curvo STANAG / AK / SMG con nervaduras estampadas y zapata inferior."""
        wx, wy, wz = well_loc
        stations = []
        n_st = 14
        max_rad = math.radians(curve_deg)
        cur_x, cur_z = wx, wz
        step = length / (n_st - 1)
        for i in range(n_st):
            f = i / (n_st - 1)
            ang = f * max_rad
            if i > 0:
                cur_x += math.sin(ang) * step
                cur_z -= math.cos(ang) * step
            stations.append(((cur_x, wy, cur_z), width * 0.5, chord * 0.5, 0.0))
        self.add_lofted_tube(stations, mat_body, segs_u=20, segs_v=16, lobe_freq=4, lobe_amp=0.06)

        # Nervaduras laterales estampadas al ras del cuerpo curvo
        for r_i in range(ribs):
            rf = 0.25 + 0.58 * (r_i / max(1, ribs - 1)) if ribs > 1 else 0.5
            idx_s = min(n_st - 1, int(rf * (n_st - 1)))
            px, py, pz = stations[idx_s][0]
            ang_d = -rf * curve_deg
            self.add_beveled_box(
                (px, py, pz),
                (chord * 0.86, width * 1.16, 0.007),
                mat_body, rot_deg=(0.0, -ang_d, 0.0), bevel_width=0.0015, bevel_segments=2
            )

        # Zapata inferior reforzada
        bx, by, bz = stations[-1][0]
        self.add_beveled_box(
            (bx, by, bz - 0.004),
            (chord * 1.10, width * 1.14, 0.013),
            mat_plate, rot_deg=(0.0, -curve_deg, 0.0), bevel_width=0.002, bevel_segments=2
        )

    def add_tactical_optic(
        self,
        loc,
        kind="reflex",
        length=0.08,
        radius=0.020,
        mat_body="Mat_Black_Matte",
        mat_mount="Mat_Steel_Dark",
        mat_lens="Mat_Scope_Lens",
    ):
        """Miras opticas detalladas: 'reflex' (EOTech/Holo), 'red_dot' (Aimpoint), o 'sniper' (telescopica multicapa)."""
        ox, oy, oz = loc
        if kind == "sniper":
            # Anillas de montaje dobles con pernos laterales
            for mx in (ox - length * 0.28, ox + length * 0.24):
                self.add_beveled_box((mx, oy, oz - radius * 0.85), (0.022, radius * 1.55, radius * 1.1), mat_mount, bevel_width=0.002)
                self.add_cylinder_hd((mx, oy, oz), radius * 1.22, radius * 1.22, 0.022, mat_mount, segments=28, rot_deg=(0.0, 90.0, 0.0))
            # Tubo central + campana objetiva delantera y ocular trasero torneados
            x_rear = ox - length * 0.50
            x_front = ox + length * 0.50
            prof = [
                (x_rear, radius * 1.18),
                (x_rear + 0.004, radius * 1.28),
                (x_rear + length * 0.18, radius * 1.24),
                (x_rear + length * 0.24, radius * 0.92),
                (x_front - length * 0.28, radius * 0.92),
                (x_front - length * 0.18, radius * 1.45),
                (x_front, radius * 1.48),
                (x_front - 0.006, radius * 1.32),
            ]
            self.add_lathe_x((0.0, oy, oz), prof, mat_body, segments=32)
            # Torretas de ajuste superior y lateral
            self.add_cylinder_hd((ox - 0.005, oy, oz + radius * 1.25), radius * 0.52, radius * 0.52, 0.018, mat_mount, segments=20)
            self.add_cylinder_hd((ox - 0.005, oy + radius * 1.25, oz), radius * 0.48, radius * 0.48, 0.016, mat_mount, segments=20, rot_deg=(90.0, 0.0, 0.0))
            # Lentes delantero y trasero hundidos
            self.add_cylinder_hd((x_front - 0.006, oy, oz), radius * 1.30, radius * 1.30, 0.005, mat_lens, segments=28, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0)
            self.add_cylinder_hd((x_rear + 0.004, oy, oz), radius * 1.14, radius * 1.14, 0.005, mat_lens, segments=28, rot_deg=(0.0, 90.0, 0.0), bevel_caps=0.0)
        else:
            # Carcasa holografica / reflex con ventana de cristal biselada
            self.add_beveled_box((ox, oy, oz - 0.011), (length, 0.034, 0.012), mat_mount, bevel_width=0.002)
            # Marco arqueado protector (paredes izquierda, derecha y techo, dejando hueco real para el cristal!)
            for sy in (-0.0155, 0.0155):
                self.add_beveled_box((ox, oy + sy, oz + 0.006), (length * 0.88, 0.005, 0.026), mat_body, bevel_width=0.0012)
            self.add_beveled_box((ox, oy, oz + 0.019), (length * 0.86, 0.036, 0.005), mat_body, bevel_width=0.0012)
            # Cristal reflectivo inclinado en el interior
            self.add_beveled_box((ox + 0.004, oy, oz + 0.006), (0.003, 0.026, 0.021), mat_lens, rot_deg=(0.0, -10.0, 0.0), bevel_width=0.0005)

    def add_bolt_row(self, coords, axis='Y', radius=0.0032, depth=0.004, mat_name="Mat_Steel_Worn"):
        rot = (90.0, 0.0, 0.0) if axis == 'Y' else ((0.0, 90.0, 0.0) if axis == 'X' else (0.0, 0.0, 0.0))
        for c in coords:
            self.add_cylinder_hd(c, radius, radius, depth, mat_name, segments=6, rot_deg=rot, bevel_caps=0.0006)

    # -------------------------------------------------------------------------
    # COMBINACION DE MALLAS Y EXPORTACION
    # -------------------------------------------------------------------------
    def _append_bmesh(self, bm_src, mat_name, smooth=True):
        mat_idx = self._get_mat_idx(mat_name)
        vmap = {}
        for v in bm_src.verts:
            vmap[v] = self.bm.verts.new(v.co)
        for f in bm_src.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = mat_idx
                nf.smooth = smooth
            except ValueError:
                pass

    def merge_from(self, other_builder, xform=None):
        vmap = {}
        for v in other_builder.bm.verts:
            co = (xform @ v.co) if xform is not None else Vector(v.co)
            vmap[v] = self.bm.verts.new(co)
        for f in other_builder.bm.faces:
            src_mat_name = other_builder.mat_names[f.material_index] if f.material_index < len(other_builder.mat_names) else "Mat_Steel_Worn"
            dst_idx = self._get_mat_idx(src_mat_name)
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = dst_idx
                nf.smooth = f.smooth
            except ValueError:
                pass

    def free(self):
        if self.bm.is_valid:
            self.bm.free()

    def build_blender_object(self, uniform_scale=100.0, uv_mode="box", uv_box_cm=28.0, sharp_angle_deg=42.0, material_loader=None):
        """
        Convierte el BMesh acumulado en un Object de Blender con UVs (box metrico o Smart UV atlas sin solapamiento)
        y normales suavizadas de alta calidad.
        """
        if uniform_scale != 1.0:
            bmesh.ops.scale(self.bm, vec=Vector((uniform_scale, uniform_scale, uniform_scale)), verts=self.bm.verts)

        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=0.008)
        ngons = [f for f in self.bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(self.bm, faces=ngons)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)

        if uv_mode == "box":
            uv_layer = self.bm.loops.layers.uv.verify()
            inv_sc = 1.0 / max(1.0, uv_box_cm)
            for f in self.bm.faces:
                n = f.normal
                ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
                for loop in f.loops:
                    co = loop.vert.co
                    if az >= ax and az >= ay:
                        u, v = co.x * inv_sc, co.y * inv_sc
                    elif ax >= ay and ax >= az:
                        u, v = co.y * inv_sc, co.z * inv_sc
                    else:
                        u, v = co.x * inv_sc, co.z * inv_sc
                    loop[uv_layer].uv = (u, v)

        mesh_data = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh_data)
        self.bm.free()

        for mname in self.mat_names:
            if material_loader is not None:
                mat = material_loader(mname)
            else:
                mat = bpy.data.materials.get(mname) or bpy.data.materials.new(name=mname)
            mesh_data.materials.append(mat)

        obj = bpy.data.objects.new(self.name, mesh_data)
        bpy.context.collection.objects.link(obj)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        # Suavizado por angulo limpio en Blender 4.2+
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(sharp_angle_deg), keep_sharp_edges=False)
        except Exception:
            bpy.ops.object.shade_smooth()

        if uv_mode == "smart_atlas":
            if not mesh_data.uv_layers:
                mesh_data.uv_layers.new(name="UVMap")
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.010, correct_aspect=True, scale_to_bounds=False)
            bpy.ops.object.mode_set(mode='OBJECT')

        return obj

    def finish_and_export(
        self,
        output_dir,
        uniform_scale=100.0,
        uv_mode="box",
        uv_box_cm=28.0,
        sharp_angle_deg=42.0,
        material_loader=None,
        also_staging_dir=None,
    ):
        obj = self.build_blender_object(
            uniform_scale=uniform_scale,
            uv_mode=uv_mode,
            uv_box_cm=uv_box_cm,
            sharp_angle_deg=sharp_angle_deg,
            material_loader=material_loader,
        )
        return export_object_fbx(obj, output_dir, self.name, also_staging_dir=also_staging_dir)


def export_object_fbx(obj, output_dir, asset_name, also_staging_dir=None):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    os.makedirs(output_dir, exist_ok=True)
    fbx_path = os.path.join(output_dir, f"{asset_name}.fbx")
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        object_types={'MESH'},
        use_mesh_modifiers=True,
        mesh_smooth_type='OFF',
        use_tspace=True,
        bake_space_transform=False,
        path_mode='AUTO',
    )
    if also_staging_dir:
        os.makedirs(also_staging_dir, exist_ok=True)
        import shutil
        staged = os.path.join(also_staging_dir, f"{asset_name}.fbx")
        if os.path.abspath(staged) != os.path.abspath(fbx_path):
            shutil.copy2(fbx_path, staged)

    poly_count = len(obj.data.polygons)
    print(f"[HD FBX Exportado] {fbx_path} ({poly_count} poligonos suaves, {len(obj.data.materials)} slots)")
    return fbx_path


# =============================================================================
# SHADERS HIBRIDOS PBR ESCANEADOS + BAKING GPU CYCLES 2048x2048 (_D, _N, _ORM)
# =============================================================================
def find_pbr_set_files(set_name):
    """Localiza mapas Color, NormalGL, Roughness, Metalness, AmbientOcclusion descargados en pbr_library/<set_name>."""
    folder = os.path.join(PBR_LIB_DIR, set_name)
    if not os.path.isdir(folder):
        return {}
    out = {}
    for fname in os.listdir(folder):
        low = fname.lower()
        if not (low.endswith(".png") or low.endswith(".jpg")):
            continue
        full = os.path.join(folder, fname)
        if "color" in low or "diff" in low or "albedo" in low:
            out["color"] = full
        elif "normalgl" in low or ("normal" in low and "dx" not in low):
            out["normal"] = full
        elif "normaldx" in low and "normal" not in out:
            out["normal_dx"] = full
        elif "rough" in low:
            out["roughness"] = full
        elif "metal" in low:
            out["metalness"] = full
        elif "ambientocclusion" in low or "_ao" in low:
            out["ao"] = full
        elif "disp" in low or "height" in low:
            out["displacement"] = full
    return out


def _add_box_projected_tex(nt, img_path, non_color=False, scale=0.025, loc_xy=(-800, 0)):
    """Agrega un nodo de textura escaneada 2K proyectada en Box 3D (cero costuras UV!) sobre coordenadas Object."""
    tex_coord = nt.nodes.get("_ObjCoord")
    if not tex_coord:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        tex_coord.name = "_ObjCoord"
        tex_coord.location = (-1350, 0)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (loc_xy[0] - 240, loc_xy[1])
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    img_node = nt.nodes.new("ShaderNodeTexImage")
    img_node.location = loc_xy
    img = bpy.data.images.load(img_path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    img_node.image = img
    img_node.projection = 'BOX'
    img_node.projection_blend = 0.28
    nt.links.new(mapping.outputs["Vector"], img_node.inputs["Vector"])
    return img_node


def build_hybrid_cycles_material(
    mat_name,
    pbr_set_name,
    base_tint=(1.0, 1.0, 1.0),
    edge_wear_color=(0.55, 0.58, 0.62),
    edge_wear_amount=0.35,
    crevice_color=(0.04, 0.02, 0.02),
    crevice_amount=0.55,
    blood_stain_amount=0.0,
    roughness_mult=1.0,
    metallic_override=None,
    box_scale=0.025,
    bump_strength=0.35,
):
    """
    Construye en Blender Cycles un shader AAA hibrido:
    Texturas PBR reales escaneadas 2K (proyeccion Box sin costuras) +
    Raytraced Ambient Occlusion (suciedad/sangre coagulada en pliegues) +
    Geometry Pointiness (desgaste en bordes y crestas oseas/metalicas) +
    Manchas viscerales procedurales 3D.
    Guarda en el node_tree los sockets listos para bakear BaseColor, Roughness, Metallic, AO y Normal!
    """
    mat = bpy.data.materials.get(mat_name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_node = nt.nodes.new("ShaderNodeOutputMaterial")
    out_node.name = "MatOut"
    out_node.location = (700, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "MainBSDF"
    bsdf.location = (380, 0)
    nt.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

    files = find_pbr_set_files(pbr_set_name)

    # 1. Geometria: AO raytraced + Pointiness (curvatura de aristas)
    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.inputs["Distance"].default_value = 14.0  # Escala en cm (malla ya escalada x100)
    ao_node.location = (-680, 420)

    geom_node = nt.nodes.new("ShaderNodeNewGeometry")
    geom_node.location = (-920, 260)
    wear_ramp = nt.nodes.new("ShaderNodeValToRGB")
    wear_ramp.location = (-660, 240)
    wear_ramp.color_ramp.elements[0].position = 0.495
    wear_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    wear_ramp.color_ramp.elements[1].position = 0.565
    wear_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(geom_node.outputs["Pointiness"], wear_ramp.inputs["Fac"])

    # Ruido 3D organico para modular desgaste y manchas de sangre/oxido
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.name = "_ObjCoord"
    tex_coord.location = (-1350, 0)

    noise_mask = nt.nodes.new("ShaderNodeTexNoise")
    noise_mask.location = (-920, 520)
    noise_mask.inputs["Scale"].default_value = 0.045
    noise_mask.inputs["Detail"].default_value = 8.0
    noise_mask.inputs["Roughness"].default_value = 0.62
    nt.links.new(tex_coord.outputs["Object"], noise_mask.inputs["Vector"])

    def _rgba_mix(blend_type, loc_xy):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = 'RGBA'
        n.blend_type = blend_type
        n.location = loc_xy
        in_fac = [s for s in n.inputs if s.name == "Factor" and s.type == 'VALUE'][0]
        in_a = [s for s in n.inputs if s.name == "A" and s.type == 'RGBA'][0]
        in_b = [s for s in n.inputs if s.name == "B" and s.type == 'RGBA'][0]
        out_res = [s for s in n.outputs if s.name == "Result" and s.type == 'RGBA'][0]
        return n, in_fac, in_a, in_b, out_res

    def _float_mix(loc_xy):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = 'FLOAT'
        n.location = loc_xy
        in_fac = [s for s in n.inputs if s.name == "Factor" and s.type == 'VALUE'][0]
        in_a = [s for s in n.inputs if s.name == "A" and s.type == 'VALUE'][0]
        in_b = [s for s in n.inputs if s.name == "B" and s.type == 'VALUE'][0]
        out_res = [s for s in n.outputs if s.name == "Result" and s.type == 'VALUE'][0]
        return n, in_fac, in_a, in_b, out_res

    # 2. Albedo Base (escaneado 2K * tinte)
    if "color" in files:
        col_tex = _add_box_projected_tex(nt, files["color"], non_color=False, scale=box_scale, loc_xy=(-820, -40))
        _, m_fac, m_a, m_b, m_res = _rgba_mix('MULTIPLY', (-500, -20))
        m_fac.default_value = 1.0
        m_b.default_value = (base_tint[0], base_tint[1], base_tint[2], 1.0)
        nt.links.new(col_tex.outputs["Color"], m_a)
        cur_col_socket = m_res
    else:
        rgb_n = nt.nodes.new("ShaderNodeRGB")
        rgb_n.outputs[0].default_value = (base_tint[0], base_tint[1], base_tint[2], 1.0)
        rgb_n.location = (-500, -20)
        cur_col_socket = rgb_n.outputs[0]

    # Mezclar desgaste en bordes por Pointiness
    if edge_wear_amount > 0.01:
        mul_wear = nt.nodes.new("ShaderNodeMath")
        mul_wear.operation = 'MULTIPLY'
        mul_wear.inputs[1].default_value = edge_wear_amount
        mul_wear.location = (-420, 220)
        nt.links.new(wear_ramp.outputs["Color"], mul_wear.inputs[0])

        _, e_fac, e_a, e_b, e_res = _rgba_mix('MIX', (-260, 40))
        e_b.default_value = (edge_wear_color[0], edge_wear_color[1], edge_wear_color[2], 1.0)
        nt.links.new(mul_wear.outputs["Value"], e_fac)
        nt.links.new(cur_col_socket, e_a)
        cur_col_socket = e_res

    # Mezclar suciedad/necrosis en cavidades por Ambient Occlusion invertido
    inv_ao = nt.nodes.new("ShaderNodeMath")
    inv_ao.operation = 'SUBTRACT'
    inv_ao.inputs[0].default_value = 1.0
    inv_ao.location = (-440, 420)
    nt.links.new(ao_node.outputs["AO"], inv_ao.inputs[1])

    if crevice_amount > 0.01:
        mul_crev = nt.nodes.new("ShaderNodeMath")
        mul_crev.operation = 'MULTIPLY'
        mul_crev.inputs[1].default_value = crevice_amount
        mul_crev.location = (-280, 420)
        nt.links.new(inv_ao.outputs["Value"], mul_crev.inputs[0])

        _, c_fac, c_a, c_b, c_res = _rgba_mix('MIX', (-80, 80))
        c_b.default_value = (crevice_color[0], crevice_color[1], crevice_color[2], 1.0)
        nt.links.new(mul_crev.outputs["Value"], c_fac)
        nt.links.new(cur_col_socket, c_a)
        cur_col_socket = c_res

    # Manchas de sangre visceral / coagulada opcionales
    blood_mask_socket = None
    if blood_stain_amount > 0.01:
        b_ramp = nt.nodes.new("ShaderNodeValToRGB")
        b_ramp.location = (-640, 560)
        b_ramp.color_ramp.elements[0].position = max(0.32, 0.68 - blood_stain_amount * 0.30)
        b_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        b_ramp.color_ramp.elements[1].position = min(0.88, 0.78 - blood_stain_amount * 0.15)
        b_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(noise_mask.outputs["Fac"], b_ramp.inputs["Fac"])
        blood_mask_socket = b_ramp.outputs["Color"]

        _, bl_fac, bl_a, bl_b, bl_res = _rgba_mix('MIX', (110, 120))
        bl_b.default_value = (0.16, 0.012, 0.010, 1.0)
        nt.links.new(blood_mask_socket, bl_fac)
        nt.links.new(cur_col_socket, bl_a)
        cur_col_socket = bl_res

    nt.links.new(cur_col_socket, bsdf.inputs["Base Color"])

    # 3. Roughness (escaneado 2K * mult, mas brillante en sangre humeda y desgaste metalico)
    if "roughness" in files:
        rgh_tex = _add_box_projected_tex(nt, files["roughness"], non_color=True, scale=box_scale, loc_xy=(-820, -320))
        rgh_mul = nt.nodes.new("ShaderNodeMath")
        rgh_mul.operation = 'MULTIPLY'
        rgh_mul.use_clamp = True
        rgh_mul.inputs[1].default_value = roughness_mult
        rgh_mul.location = (-460, -300)
        nt.links.new(rgh_tex.outputs["Color"], rgh_mul.inputs[0])
        cur_rgh_socket = rgh_mul.outputs["Value"]
    else:
        rgh_v = nt.nodes.new("ShaderNodeValue")
        rgh_v.outputs[0].default_value = max(0.08, min(0.95, 0.65 * roughness_mult))
        rgh_v.location = (-460, -300)
        cur_rgh_socket = rgh_v.outputs[0]

    if blood_mask_socket is not None:
        # Sangre fresca reduce roughness (brillo humedo realista!)
        _, rb_fac, rb_a, rb_b, rb_res = _float_mix((-180, -260))
        rb_b.default_value = 0.16
        nt.links.new(blood_mask_socket, rb_fac)
        nt.links.new(cur_rgh_socket, rb_a)
        cur_rgh_socket = rb_res

    nt.links.new(cur_rgh_socket, bsdf.inputs["Roughness"])

    # 4. Metallic
    if metallic_override is not None:
        met_v = nt.nodes.new("ShaderNodeValue")
        met_v.outputs[0].default_value = float(metallic_override)
        met_v.location = (-460, -480)
        cur_met_socket = met_v.outputs[0]
    elif "metalness" in files:
        met_tex = _add_box_projected_tex(nt, files["metalness"], non_color=True, scale=box_scale, loc_xy=(-820, -560))
        cur_met_socket = met_tex.outputs["Color"]
    else:
        met_v = nt.nodes.new("ShaderNodeValue")
        met_v.outputs[0].default_value = 0.04
        met_v.location = (-460, -480)
        cur_met_socket = met_v.outputs[0]
    nt.links.new(cur_met_socket, bsdf.inputs["Metallic"])

    # 5. Bump / Micro-relieve real desde Displacement 2K escaneado (o Roughness/Color antes de clampear!)
    bump_node = nt.nodes.new("ShaderNodeBump")
    bump_node.inputs["Strength"].default_value = bump_strength
    bump_node.inputs["Distance"].default_value = 0.45
    bump_node.location = (120, -340)

    _, bm_fac, bm_a, bm_b, bm_res = _float_mix((-160, -440))
    if "displacement" in files:
        disp_tex = _add_box_projected_tex(nt, files["displacement"], non_color=True, scale=box_scale, loc_xy=(-820, -440))
        bm_fac.default_value = 0.25
        nt.links.new(disp_tex.outputs["Color"], bm_a)
    else:
        bm_fac.default_value = 0.40
        nt.links.new(cur_rgh_socket, bm_a)
    nt.links.new(noise_mask.outputs["Fac"], bm_b)
    nt.links.new(bm_res, bump_node.inputs["Height"])
    nt.links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])

    # Guardar nodo compuesto ORM (R=AO, G=Roughness, B=Metallic) y Emit auxiliar para bake ultra-rapido
    comb_orm = nt.nodes.new("ShaderNodeCombineColor")
    comb_orm.name = "_BakeORM"
    comb_orm.location = (380, 340)
    nt.links.new(ao_node.outputs["AO"], comb_orm.inputs["Red"])
    nt.links.new(cur_rgh_socket, comb_orm.inputs["Green"])
    nt.links.new(cur_met_socket, comb_orm.inputs["Blue"])

    emit_bake = nt.nodes.new("ShaderNodeEmission")
    emit_bake.name = "_BakeEmit"
    emit_bake.location = (540, 260)

    mat["_bake_col_node"] = cur_col_socket.node.name
    mat["_bake_col_sock"] = cur_col_socket.identifier
    return mat


def bake_object_pbr_maps(obj, tex_base_name, out_dir=TEX_OUT_DIR, resolution=2048, samples=24):
    """
    Hornea en GPU (Cycles OptiX/CUDA) un set completo 2K para Unreal Engine 5.7:
    - <tex_base_name>_D.png   (Albedo con AO de cavidad, desgaste de aristas y sangre/suciedad, sRGB)
    - <tex_base_name>_N.png   (Normal Map Tangent-Space compatible con UE5)
    - <tex_base_name>_ORM.png (R=AO, G=Roughness, B=Metallic, Linear Non-Color)
    Funciona incluso con multiples materiales asignados al mismo objeto!
    """
    os.makedirs(out_dir, exist_ok=True)
    setup_cycles_gpu(samples=samples)
    scene = bpy.context.scene
    scene.render.bake.margin = 12
    scene.render.bake.margin_type = 'EXTEND'

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    mats = [slot.material for slot in obj.material_slots if slot.material and slot.material.use_nodes]

    def _prepare_bake_target(img_name, is_srgb):
        img = bpy.data.images.get(img_name)
        if img:
            bpy.data.images.remove(img)
        img = bpy.data.images.new(img_name, width=resolution, height=resolution, alpha=False, float_buffer=False)
        img.colorspace_settings.name = 'sRGB' if is_srgb else 'Non-Color'
        for m in mats:
            nt = m.node_tree
            t_node = nt.nodes.get("_ActiveBakeTarget")
            if not t_node:
                t_node = nt.nodes.new("ShaderNodeTexImage")
                t_node.name = "_ActiveBakeTarget"
                t_node.location = (700, 320)
            t_node.image = img
            for n in nt.nodes:
                n.select = False
            t_node.select = True
            nt.nodes.active = t_node
        return img

    def _save_img(img, filepath, is_srgb):
        scene.view_settings.view_transform = 'Standard'
        scene.view_settings.look = 'None'
        img.filepath_raw = filepath
        img.file_format = 'PNG'
        if is_srgb:
            img.save()
        else:
            img.save_render(filepath, scene=scene) if False else img.save()

    # 1. Bake NORMAL (usando MainBSDF conectado a MatOut)
    for m in mats:
        nt = m.node_tree
        bsdf = nt.nodes.get("MainBSDF") or nt.nodes.get("Principled BSDF")
        out_n = nt.nodes.get("MatOut") or nt.nodes.get("Material Output")
        if bsdf and out_n:
            nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    img_n = _prepare_bake_target(f"{tex_base_name}_N", is_srgb=False)
    # Nota: gen_textures.py y v3_setup.py usan convencion OpenGL (+Y) sin flip green en UE5
    bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', normal_r='POS_X', normal_g='POS_Y', normal_b='POS_Z')
    n_path = os.path.join(out_dir, f"{tex_base_name}_N.png")
    _save_img(img_n, n_path, is_srgb=False)

    # 2. Bake ALBEDO (_D) via EMIT (cero ruido de iluminacion, 100% puro BaseColor + AO crevice + Pointiness!)
    scene.cycles.samples = 12
    for m in mats:
        nt = m.node_tree
        out_n = nt.nodes.get("MatOut") or nt.nodes.get("Material Output")
        emit_n = nt.nodes.get("_BakeEmit")
        bsdf = nt.nodes.get("MainBSDF") or nt.nodes.get("Principled BSDF")
        if not emit_n:
            emit_n = nt.nodes.new("ShaderNodeEmission")
            emit_n.name = "_BakeEmit"
        if bsdf and bsdf.inputs["Base Color"].is_linked:
            src_sock = bsdf.inputs["Base Color"].links[0].from_socket
            nt.links.new(src_sock, emit_n.inputs["Color"])
        elif bsdf:
            emit_n.inputs["Color"].default_value = bsdf.inputs["Base Color"].default_value
        if out_n:
            nt.links.new(emit_n.outputs["Emission"], out_n.inputs["Surface"])

    img_d = _prepare_bake_target(f"{tex_base_name}_D", is_srgb=True)
    bpy.ops.object.bake(type='EMIT')
    d_path = os.path.join(out_dir, f"{tex_base_name}_D.png")
    _save_img(img_d, d_path, is_srgb=True)

    # 3. Bake ORM (_ORM: R=AO, G=Roughness, B=Metallic) via EMIT lineal Non-Color
    for m in mats:
        nt = m.node_tree
        out_n = nt.nodes.get("MatOut") or nt.nodes.get("Material Output")
        emit_n = nt.nodes.get("_BakeEmit")
        orm_n = nt.nodes.get("_BakeORM")
        if orm_n and emit_n and out_n:
            nt.links.new(orm_n.outputs["Color"], emit_n.inputs["Color"])
            nt.links.new(emit_n.outputs["Emission"], out_n.inputs["Surface"])
        elif emit_n and out_n:
            bsdf = nt.nodes.get("MainBSDF") or nt.nodes.get("Principled BSDF")
            r_val = bsdf.inputs["Roughness"].default_value if bsdf else 0.5
            m_val = bsdf.inputs["Metallic"].default_value if bsdf else 0.0
            emit_n.inputs["Color"].default_value = (1.0, r_val, m_val, 1.0)
            nt.links.new(emit_n.outputs["Emission"], out_n.inputs["Surface"])

    img_orm = _prepare_bake_target(f"{tex_base_name}_ORM", is_srgb=False)
    bpy.ops.object.bake(type='EMIT')
    orm_path = os.path.join(out_dir, f"{tex_base_name}_ORM.png")
    _save_img(img_orm, orm_path, is_srgb=False)

    # Restaurar conexion BSDF -> Output
    for m in mats:
        nt = m.node_tree
        bsdf = nt.nodes.get("MainBSDF") or nt.nodes.get("Principled BSDF")
        out_n = nt.nodes.get("MatOut") or nt.nodes.get("Material Output")
        if bsdf and out_n:
            nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    print(f"[Cycles GPU 2K Bake OK] {tex_base_name} -> D, N, ORM en {out_dir}")
    return d_path, n_path, orm_path
