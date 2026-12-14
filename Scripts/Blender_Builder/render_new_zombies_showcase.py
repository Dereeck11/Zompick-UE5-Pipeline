# -*- coding: utf-8 -*-
"""
render_new_zombies_showcase.py
Renderiza en GPU Cycles (RTX OptiX) una lamina de estudio HD (1920x1080) mostrando los 5 nuevos arquetipos de zombis
en sus poses asimetricas expresivas inspiradas en las 5 referencias del jugador:
1. Caminante Clasico con Camisa de Cuello y Jeans Rotos (Ref 1 Centro)
2. Caminante con Chaqueta Abierta y Camiseta Manchada (Ref 1 Izq/Der)
3. Acechador Feral Encorvado con Capucha, Visceras Expuestas y Garrote de Hueso (Ref 2)
4. Zombi Cabezón Verde Necrotico de Enormes Ojos Naranjas (Ref 3)
5. Abominacion Obesa con Enorme Panza Desnuda Cicatrizada, Abrigo Abierto y Puas Oseas (Ref 4 y 5)
"""
import os
import sys
import math
import bpy
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
FBX_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")
TEX_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
ART_DIR = r"C:\Users\MSI STEALTH\.gemini\antigravity\brain\0dce181c-b613-4fe6-b569-d165982eaa32"

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import hd_aaa_builder as hd


MAT_TEX_MAP = {
    "Mat_Hero_Zombie":      "T_Hero_Zombie",
    "Mat_Hero_ZombieLab":   "T_Hero_ZombieLab",
    "Mat_Hero_ZombieGuard": "T_Hero_ZombieGuard",
    "Mat_Hero_ZombieFat":   "T_Hero_ZombieFat",
    "Mat_Hero_ZombieDwarf": "T_Hero_ZombieDwarf",
}


def _apply_pbr_mat(mat):
    base = mat.name.split(".")[0]
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if base == "Mat_Zombie_Eye":
        col = (1.0, 0.78, 0.36, 1.0)
        bsdf.inputs["Base Color"].default_value = col
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = col
            bsdf.inputs["Emission Strength"].default_value = 3.2
        return

    tpref = MAT_TEX_MAP.get(base)
    if not tpref:
        return
    d_p = os.path.join(TEX_DIR, f"{tpref}_D.png")
    n_p = os.path.join(TEX_DIR, f"{tpref}_N.png")
    o_p = os.path.join(TEX_DIR, f"{tpref}_ORM.png")
    if not os.path.exists(d_p):
        return

    tc = nt.nodes.new("ShaderNodeTexCoord")
    nd = nt.nodes.new("ShaderNodeTexImage")
    nd.image = bpy.data.images.load(d_p, check_existing=True)
    nt.links.new(tc.outputs["UV"], nd.inputs["Vector"])
    nt.links.new(nd.outputs["Color"], bsdf.inputs["Base Color"])

    if os.path.exists(o_p):
        no = nt.nodes.new("ShaderNodeTexImage")
        no.image = bpy.data.images.load(o_p, check_existing=True)
        no.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(tc.outputs["UV"], no.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(no.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    if os.path.exists(n_p):
        nn = nt.nodes.new("ShaderNodeTexImage")
        nn.image = bpy.data.images.load(n_p, check_existing=True)
        nn.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(tc.outputs["UV"], nn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


def _imp(fbx_name, loc=(0, 0, 0), rot_deg=(0, 0, 0), scale=1.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(FBX_DIR, f"{fbx_name}.fbx"))
    new_objs = [o for o in (set(bpy.data.objects) - before) if o.type == 'MESH']
    root = bpy.data.objects.new(f"Grp_{fbx_name}", None)
    bpy.context.collection.objects.link(root)
    for o in new_objs:
        o.parent = root
        o.location = Vector((0.0, 0.0, 0.0))
        o.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
        o.scale = Vector((1.0, 1.0, 1.0))
        for m in o.data.materials:
            if m:
                _apply_pbr_mat(m)
    root.location = Vector(loc)
    root.rotation_euler = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), 'XYZ')
    s_m = 0.01 * scale
    root.scale = Vector((s_m, s_m, s_m))
    return root


def _assemble_posed_rig(parts_m, base_loc, body_tilt=(0.0, 0.0, 0.0), yaw_deg=-90.0):
    grp = bpy.data.objects.new("Rig", None)
    bpy.context.collection.objects.link(grp)
    body_grp = bpy.data.objects.new("BodyTilt", None)
    bpy.context.collection.objects.link(body_grp)
    body_grp.parent = grp
    body_grp.rotation_euler = Euler((math.radians(body_tilt[0]), math.radians(body_tilt[1]), math.radians(body_tilt[2])), 'XYZ')
    for fname, off_m, rot_d in parts_m:
        sub = _imp(fname, off_m, rot_d, scale=1.0)
        sub.parent = body_grp
    grp.location = Vector(base_loc)
    grp.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), 'XYZ')
    return grp


def main():
    hd.clear_scene()
    hd.setup_cycles_gpu(samples=48)
    scene = bpy.context.scene
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.view_settings.view_transform = 'AgX' if 'AgX' in ('Standard', 'AgX') else 'Standard'
    try:
        scene.view_settings.view_transform = 'Standard'
    except Exception:
        pass

    # Suelo mate oscuro de estudio (cero espejo!)
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fmat = bpy.data.materials.new("StudioFloor")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.045, 0.048, 0.055, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.85
    fl.data.materials.append(fmat)

    world = bpy.data.worlds.new("Studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.032, 0.036, 0.044, 1.0)
        bg.inputs[1].default_value = 1.0

    aim_center = Vector((0.0, 0.0, 0.92))
    for lname, lloc, energy, col in (
        ("Key", (-0.6, -4.4, 3.4), 1050.0, (1.0, 0.96, 0.90)),
        ("Fill", (3.8, -3.4, 2.2), 520.0, (0.78, 0.88, 1.0)),
        ("Rim", (0.0, 3.6, 3.2), 780.0, (0.85, 0.92, 1.0)),
    ):
        ld = bpy.data.lights.new(lname, type='AREA')
        ld.energy = energy
        ld.size = 3.4
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(lloc)
        lo.rotation_euler = (aim_center - Vector(lloc)).normalized().to_track_quat('-Z', 'Y').to_euler()

    # 1. Caminante Chaqueta Abierta (Ref 1 Izq) — ladeado, cabeza torcida expresiva!
    _assemble_posed_rig(
        [
            ("SM_ZombieLab_Body", (0.0, 0.0, 0.0), (0, 0, 0)),
            ("SM_ZombieLab_Head", (0.14, 0.0, 1.39), (-16, 6, 8)),
            ("SM_ZombieLab_ArmL", (0.095, -0.21, 1.32), (0, -14, 0)),
            ("SM_ZombieLab_ArmR", (0.095,  0.21, 1.32), (0,  10, 0)),
            ("SM_ZombieLab_LegL", (0.02,  -0.11, 0.86), (0, -14, 0)),
            ("SM_ZombieLab_LegR", (0.02,   0.11, 0.86), (0,  16, 0)),
        ],
        base_loc=(-2.05, 0.15, 0.0), body_tilt=(5.0, 7.0, 0.0), yaw_deg=-76.0,
    )

    # 2. Caminante Clasico Camisa de Cuello y Jeans Rotos (Ref 1 Centro)
    _assemble_posed_rig(
        [
            ("SM_Zombie_Body", (0.0, 0.0, 0.0), (0, 0, 0)),
            ("SM_Zombie_Head", (0.13, 0.0, 1.40), (18, 4, -6)),
            ("SM_Zombie_ArmL", (0.09, -0.21, 1.33), (0, 14, 0)),
            ("SM_Zombie_ArmR", (0.09,  0.21, 1.33), (0, -10, 0)),
            ("SM_Zombie_LegL", (0.02, -0.11, 0.86), (0, 16, 0)),
            ("SM_Zombie_LegR", (0.02,  0.11, 0.86), (0, -14, 0)),
        ],
        base_loc=(-1.05, -0.15, 0.0), body_tilt=(-5.0, 8.0, 0.0), yaw_deg=-85.0,
    )

    # 3. Acechador Feral Encorvado con Capucha, Tripas y Garrote de Hueso (Ref 2)
    _assemble_posed_rig(
        [
            ("SM_ZombieGuard_Body", ( 0.00,  0.00, 0.00), (0, 0, 0)),
            ("SM_ZombieGuard_Head", ( 0.22,  0.00, 1.29), (-8, -10, 6)),
            ("SM_ZombieGuard_ArmL", ( 0.15, -0.23, 1.26), (12, -26, -12)),
            ("SM_ZombieGuard_ArmR", ( 0.15,  0.23, 1.26), (-8, 18, 8)),
            ("SM_ZombieGuard_LegL", (-0.02, -0.12, 0.82), (0, -22, 0)),
            ("SM_ZombieGuard_LegR", (-0.02,  0.12, 0.82), (0,  24, 0)),
        ],
        base_loc=(-0.02, 0.05, 0.0), body_tilt=(4.0, 16.0, 0.0), yaw_deg=-102.0,
    )

    # 4. Zombi Verde Cabezón de Enormes Ojos Naranjas (Ref 3)
    _assemble_posed_rig(
        [
            ("SM_ZombieDwarf_Body", (0.00,  0.00, 0.00), (0, 0, 0)),
            ("SM_ZombieDwarf_Head", (0.05,  0.00, 0.82), (10, -4, 0)),
            ("SM_ZombieDwarf_ArmL", (0.035, -0.135, 0.78), (0, -8, 0)),
            ("SM_ZombieDwarf_ArmR", (0.035,  0.135, 0.78), (0,  8, 0)),
            ("SM_ZombieDwarf_LegL", (0.01, -0.075, 0.48), (0, 10, 0)),
            ("SM_ZombieDwarf_LegR", (0.01,  0.075, 0.48), (0, -10, 0)),
        ],
        base_loc=(0.92, -0.20, 0.0), body_tilt=(-3.0, 5.0, 0.0), yaw_deg=-92.0,
    )

    # 5. Abominacion Obesa con Panza Desnuda Cicatrizada, Abrigo Abierto y Puas Oseas (Ref 4 y 5)
    _assemble_posed_rig(
        [
            ("SM_ZombieFat_Body", (0.00,  0.00, 0.00), (0, 0, 0)),
            ("SM_ZombieFat_Head", (0.15,  0.00, 1.45), (-6, -4, -8)),
            ("SM_ZombieFat_ArmL", (0.08, -0.33, 1.36), (10, -12, 0)),
            ("SM_ZombieFat_ArmR", (0.08,  0.33, 1.36), (-10, 14, 0)),
            ("SM_ZombieFat_LegL", (0.02, -0.175, 0.78), (0, -12, 0)),
            ("SM_ZombieFat_LegR", (0.02,  0.175, 0.78), (0,  12, 0)),
        ],
        base_loc=(2.02, 0.12, 0.0), body_tilt=(5.0, 5.0, 0.0), yaw_deg=-106.0,
    )

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 38.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_loc = Vector((0.0, -5.85, 1.38))
    cam_o.location = cam_loc
    cam_o.rotation_euler = (aim_center - cam_loc).normalized().to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_o

    os.makedirs(ART_DIR, exist_ok=True)
    out_png = os.path.join(ART_DIR, "aaa_new_zombies_overhaul.png")
    scene.render.filepath = out_png
    scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    print(f"[Showcase Render OK] {out_png}")


if __name__ == "__main__":
    main()
