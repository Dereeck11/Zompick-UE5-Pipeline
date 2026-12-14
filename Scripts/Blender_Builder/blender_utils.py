# -*- coding: utf-8 -*-
"""
blender_utils.py - Utilidades PBR de Alta Definicion y exportacion FBX para Unreal Engine 5.7.
Actualizado a calidad AAA: biseles suaves, cilindros de alta resolucion, sombreado Smooth con
normales limpias y conexion completa a texturas PBR 2K (_D, _N, _ORM).
"""
import os
import math
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

PALETTE = {
    "Mat_Steel_Worn":       {"color": (0.28, 0.30, 0.33, 1.0), "metallic": 0.82, "roughness": 0.42},
    "Mat_Steel_Dark":       {"color": (0.13, 0.14, 0.16, 1.0), "metallic": 0.86, "roughness": 0.38},
    "Mat_Black_Matte":      {"color": (0.06, 0.06, 0.07, 1.0), "metallic": 0.08, "roughness": 0.78},
    "Mat_Wood_Dark":        {"color": (0.22, 0.13, 0.07, 1.0), "metallic": 0.04, "roughness": 0.68},
    "Mat_Leather_Brown":    {"color": (0.18, 0.11, 0.06, 1.0), "metallic": 0.06, "roughness": 0.66},
    "Mat_Olive_Drab":       {"color": (0.16, 0.21, 0.13, 1.0), "metallic": 0.10, "roughness": 0.70},
    "Mat_Charcoal_Cloth":   {"color": (0.11, 0.12, 0.13, 1.0), "metallic": 0.04, "roughness": 0.80},
    "Mat_Concrete_Stone":   {"color": (0.28, 0.29, 0.30, 1.0), "metallic": 0.04, "roughness": 0.86},
    "Mat_Earth_Muted":      {"color": (0.22, 0.18, 0.14, 1.0), "metallic": 0.04, "roughness": 0.82},
    "Mat_Zombie_Skin":      {"color": (0.30, 0.34, 0.26, 1.0), "metallic": 0.03, "roughness": 0.68},
    "Mat_Zombie_Rags":      {"color": (0.20, 0.18, 0.15, 1.0), "metallic": 0.03, "roughness": 0.86},
    "Mat_Beast_FurDark":    {"color": (0.13, 0.10, 0.09, 1.0), "metallic": 0.04, "roughness": 0.76},
    "Mat_Beast_Flesh":      {"color": (0.42, 0.05, 0.05, 1.0), "metallic": 0.06, "roughness": 0.24},
    "Mat_Bone_Fangs":       {"color": (0.78, 0.72, 0.56, 1.0), "metallic": 0.03, "roughness": 0.48},
    "Mat_Boss_Iron":        {"color": (0.13, 0.12, 0.15, 1.0), "metallic": 0.86, "roughness": 0.42},
    "Mat_Boss_RustRed":     {"color": (0.32, 0.10, 0.08, 1.0), "metallic": 0.48, "roughness": 0.56},
    "Mat_Brass_Aged":       {"color": (0.52, 0.40, 0.18, 1.0), "metallic": 0.86, "roughness": 0.38},
    "Mat_Skin_Tactical":    {"color": (0.44, 0.33, 0.26, 1.0), "metallic": 0.03, "roughness": 0.65},
    # Materiales Hero 2K horneados en Cycles GPU (RTX OptiX)
    "Mat_Hero_Boss":        {"color": (0.85, 0.85, 0.88, 1.0), "metallic": 1.00, "roughness": 1.00},
    "Mat_Hero_BossOrb":     {"color": (0.95, 0.90, 0.88, 1.0), "metallic": 1.00, "roughness": 1.00},
    "Mat_Hero_BossBomb":    {"color": (0.92, 0.90, 0.88, 1.0), "metallic": 1.00, "roughness": 1.00},
    "Mat_Hero_Zombie":      {"color": (0.95, 0.95, 0.95, 1.0), "metallic": 1.00, "roughness": 1.00},
    "Mat_Hero_ZombieFat":   {"color": (0.95, 0.95, 0.95, 1.0), "metallic": 1.00, "roughness": 1.00},
    "Mat_Hero_ZombieDwarf": {"color": (0.95, 0.95, 0.95, 1.0), "metallic": 1.00, "roughness": 1.00},
    "Mat_Hero_Beast":       {"color": (0.95, 0.95, 0.95, 1.0), "metallic": 1.00, "roughness": 1.00},
}


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0


MAT_TEX_MAP = {
    "Mat_Beast_FurDark":    ("T_Beast_Fur_D.png",        "T_Beast_Fur_N.png",        "T_Beast_Fur_ORM.png"),
    "Mat_Beast_Flesh":      ("T_Beast_Flesh_D.png",      "T_Beast_Flesh_N.png",      "T_Beast_Flesh_ORM.png"),
    "Mat_Bone_Fangs":       ("T_Bone_D.png",             "T_Bone_N.png",             "T_Bone_ORM.png"),
    "Mat_Steel_Worn":       ("T_Wpn_SteelWorn_D.png",    "T_Wpn_SteelWorn_N.png",    "T_Wpn_SteelWorn_ORM.png"),
    "Mat_Steel_Dark":       ("T_Wpn_SteelDark_D.png",    "T_Wpn_SteelDark_N.png",    "T_Wpn_SteelDark_ORM.png"),
    "Mat_Black_Matte":      ("T_Wpn_Polymer_D.png",      "T_Wpn_Polymer_N.png",      "T_Wpn_Polymer_ORM.png"),
    "Mat_Charcoal_Cloth":   ("T_Zombie_Cloth_D.png",     "T_Zombie_Cloth_N.png",     "T_Zombie_Cloth_ORM.png"),
    "Mat_Wood_Dark":        ("T_Wpn_Wood_D.png",         "T_Wpn_Wood_N.png",         "T_Wpn_Wood_ORM.png"),
    "Mat_Leather_Brown":    ("T_Leather_Tactical_D.png", "T_Leather_Tactical_N.png", "T_Leather_Tactical_ORM.png"),
    "Mat_Olive_Drab":       ("T_Wpn_Olive_D.png",        "T_Wpn_Olive_N.png",        "T_Wpn_Olive_ORM.png"),
    "Mat_Brass_Aged":       ("T_Wpn_Brass_D.png",        "T_Wpn_Brass_N.png",        "T_Wpn_Brass_ORM.png"),
    "Mat_Zombie_Skin":      ("T_Zombie_Skin_D.png",      "T_Zombie_Skin_N.png",      "T_Zombie_Skin_ORM.png"),
    "Mat_Zombie_Rags":      ("T_Zombie_Cloth_D.png",     "T_Zombie_Cloth_N.png",     "T_Zombie_Cloth_ORM.png"),
    "Mat_Earth_Muted":      ("T_Zombie_Cloth_D.png",     "T_Zombie_Cloth_N.png",     "T_Zombie_Cloth_ORM.png"),
    "Mat_Boss_Iron":        ("T_Boss_Armor_D.png",       "T_Boss_Armor_N.png",       "T_Boss_Armor_ORM.png"),
    "Mat_Boss_RustRed":     ("T_Boss_Rust_D.png",        "T_Boss_Rust_N.png",        "T_Boss_Rust_ORM.png"),
    "Mat_Hero_Boss":        ("T_Hero_Boss_D.png",        "T_Hero_Boss_N.png",        "T_Hero_Boss_ORM.png"),
    "Mat_Hero_BossOrb":     ("T_Hero_BossOrb_D.png",     "T_Hero_BossOrb_N.png",     "T_Hero_BossOrb_ORM.png"),
    "Mat_Hero_BossBomb":    ("T_Hero_BossBomb_D.png",    "T_Hero_BossBomb_N.png",    "T_Hero_BossBomb_ORM.png"),
    "Mat_Hero_Zombie":      ("T_Hero_Zombie_D.png",      "T_Hero_Zombie_N.png",      "T_Hero_Zombie_ORM.png"),
    "Mat_Hero_ZombieFat":   ("T_Hero_ZombieFat_D.png",   "T_Hero_ZombieFat_N.png",   "T_Hero_ZombieFat_ORM.png"),
    "Mat_Hero_ZombieDwarf": ("T_Hero_ZombieDwarf_D.png", "T_Hero_ZombieDwarf_N.png", "T_Hero_ZombieDwarf_ORM.png"),
    "Mat_Hero_Beast":       ("T_Hero_Beast_D.png",       "T_Hero_Beast_N.png",       "T_Hero_Beast_ORM.png"),
}


def get_or_create_material(mat_name):
    if mat_name in bpy.data.materials:
        return bpy.data.materials[mat_name]
    spec = PALETTE.get(mat_name, PALETTE["Mat_Steel_Worn"])
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = spec["color"]
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = spec["metallic"]
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = spec["roughness"]
        tex_set = MAT_TEX_MAP.get(mat_name)
        if tex_set:
            tex_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Texture_Builder", "out"))
            d_path = os.path.join(tex_dir, tex_set[0])
            if os.path.exists(d_path):
                tex_node = nt.nodes.new("ShaderNodeTexImage")
                tex_node.location = (-480, 220)
                tex_node.image = bpy.data.images.load(d_path, check_existing=True)
                nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
            if len(tex_set) >= 2:
                n_path = os.path.join(tex_dir, tex_set[1])
                if os.path.exists(n_path):
                    n_tex = nt.nodes.new("ShaderNodeTexImage")
                    n_tex.location = (-520, -220)
                    img_n = bpy.data.images.load(n_path, check_existing=True)
                    img_n.colorspace_settings.name = 'Non-Color'
                    n_tex.image = img_n
                    nmap = nt.nodes.new("ShaderNodeNormalMap")
                    nmap.location = (-240, -220)
                    nt.links.new(n_tex.outputs["Color"], nmap.inputs["Color"])
                    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
            if len(tex_set) >= 3:
                orm_path = os.path.join(tex_dir, tex_set[2])
                if os.path.exists(orm_path):
                    o_tex = nt.nodes.new("ShaderNodeTexImage")
                    o_tex.location = (-520, -20)
                    img_o = bpy.data.images.load(orm_path, check_existing=True)
                    img_o.colorspace_settings.name = 'Non-Color'
                    o_tex.image = img_o
                    sep = nt.nodes.new("ShaderNodeSeparateColor")
                    sep.location = (-260, -20)
                    nt.links.new(o_tex.outputs["Color"], sep.inputs["Color"])
                    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
                    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    mat.diffuse_color = spec["color"]
    return mat


class LowPolyBuilder:
    """
    Compatibilidad mejorada a Alta Definicion para props/estructuras existentes:
    aplica biseles reales automaticos a las cajas, triplica la resolucion cilindrica
    y activa sombreado Smooth por angulo con tangentes MikkTSpace.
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

    def _append_sub(self, bm_sub, loc, rot_deg, mat_name):
        m_rot = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), 'XYZ').to_matrix().to_4x4()
        m_loc = Matrix.Translation(Vector(loc))
        bmesh.ops.transform(bm_sub, matrix=(m_loc @ m_rot), verts=bm_sub.verts)
        bmesh.ops.recalc_face_normals(bm_sub, faces=bm_sub.faces)
        mat_idx = self._get_mat_idx(mat_name)
        vmap = {v: self.bm.verts.new(v.co) for v in bm_sub.verts}
        for f in bm_sub.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = mat_idx
                nf.smooth = True
            except ValueError:
                pass
        bm_sub.free()

    def _transform_and_assign(self, geom_verts, loc, rot_deg, scale, mat_name):
        m_scale = Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        m_rot = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), 'XYZ').to_matrix().to_4x4()
        m_loc = Matrix.Translation(Vector(loc))
        bmesh.ops.transform(self.bm, matrix=(m_loc @ m_rot @ m_scale), verts=geom_verts)
        mat_idx = self._get_mat_idx(mat_name)
        vert_set = set(geom_verts)
        for f in self.bm.faces:
            if all(v in vert_set for v in f.verts):
                f.material_index = mat_idx
                f.smooth = True

    def add_box(self, loc, scale, mat_name, rot_deg=(0.0, 0.0, 0.0)):
        bm_sub = bmesh.new()
        bmesh.ops.create_cube(bm_sub, size=1.0)
        sx, sy, sz = scale
        for v in bm_sub.verts:
            v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        bw = min(min(sx, sy, sz) * 0.22, 0.008)
        if bw > 0.0002:
            bmesh.ops.bevel(bm_sub, geom=list(bm_sub.edges), offset=bw, offset_type='OFFSET', segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
        self._append_sub(bm_sub, loc, rot_deg, mat_name)

    def add_cylinder(self, loc, radius, depth, mat_name, segments=8, rot_deg=(0.0, 0.0, 0.0), scale_xy=(1.0, 1.0)):
        hd_segs = max(24, segments * 3)
        bm_sub = bmesh.new()
        bmesh.ops.create_cone(bm_sub, cap_ends=True, cap_tris=False, segments=hd_segs, radius1=radius, radius2=radius, depth=depth)
        for v in bm_sub.verts:
            v.co.x *= scale_xy[0]
            v.co.y *= scale_xy[1]
        self._append_sub(bm_sub, loc, rot_deg, mat_name)

    def add_tapered(self, loc, radius1, radius2, depth, mat_name, segments=6, rot_deg=(0.0, 0.0, 0.0), scale_xy=(1.0, 1.0)):
        hd_segs = max(24, segments * 3)
        bm_sub = bmesh.new()
        bmesh.ops.create_cone(bm_sub, cap_ends=True, cap_tris=False, segments=hd_segs, radius1=radius1, radius2=radius2, depth=depth)
        for v in bm_sub.verts:
            v.co.x *= scale_xy[0]
            v.co.y *= scale_xy[1]
        self._append_sub(bm_sub, loc, rot_deg, mat_name)

    def finish_and_export(self, output_dir, uniform_scale=100.0):
        if uniform_scale != 1.0:
            bmesh.ops.scale(self.bm, vec=Vector((uniform_scale, uniform_scale, uniform_scale)), verts=self.bm.verts)
        ngons = [f for f in self.bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(self.bm, faces=ngons)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)

        uv_layer = self.bm.loops.layers.uv.verify()
        uv_scale = 1.0 / 40.0
        for f in self.bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for loop in f.loops:
                co = loop.vert.co
                if az >= ax and az >= ay:
                    u, v = co.x * uv_scale, co.y * uv_scale
                elif ax >= ay and ax >= az:
                    u, v = co.y * uv_scale, co.z * uv_scale
                else:
                    u, v = co.x * uv_scale, co.z * uv_scale
                loop[uv_layer].uv = (u, v)

        mesh_data = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh_data)
        self.bm.free()

        for mname in self.mat_names:
            mat = get_or_create_material(mname)
            mesh_data.materials.append(mat)

        obj = bpy.data.objects.new(self.name, mesh_data)
        bpy.context.collection.objects.link(obj)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40.0), keep_sharp_edges=False)
        except Exception:
            bpy.ops.object.shade_smooth()

        os.makedirs(output_dir, exist_ok=True)
        fbx_path = os.path.join(output_dir, f"{self.name}.fbx")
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
            path_mode='AUTO'
        )
        poly_count = len(mesh_data.polygons)
        print(f"[FBX Exportado] {fbx_path} ({poly_count} poligonos, {len(self.mat_names)} materiales)")
        return fbx_path
