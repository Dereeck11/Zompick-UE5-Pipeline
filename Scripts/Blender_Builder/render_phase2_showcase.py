# -*- coding: utf-8 -*-
"""
render_phase2_showcase.py
Renderiza en GPU Cycles (RTX OptiX) dos laminas de verificacion visual AAA:
1. aaa_phase2_diversity_and_items.png: Los 5 arquetipos distintos de Zombis con piernas articuladas + Perro Zombi de 4 patas + Llave y Power-Ups PBR 2K.
2. aaa_phase2_fp_grips_and_bullets.png: Agarre anatomico exacto de manos FPS sobre Rifle y Pistola + Bala 3D, Casquillo y Fogonazo.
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
    "Mat_Hero_Zombie":      ("T_Hero_Zombie", False),
    "Mat_Hero_ZombieLab":   ("T_Hero_ZombieLab", False),
    "Mat_Hero_ZombieGuard": ("T_Hero_ZombieGuard", False),
    "Mat_Hero_ZombieFat":   ("T_Hero_ZombieFat", False),
    "Mat_Hero_ZombieDwarf": ("T_Hero_ZombieDwarf", False),
    "Mat_Hero_Beast":       ("T_Hero_Beast", False),
    "Mat_Steel_Worn":       ("T_Wpn_SteelWorn", True),
    "Mat_Steel_Dark":       ("T_Wpn_SteelDark", True),
    "Mat_Black_Matte":      ("T_Wpn_Polymer", True),
    "Mat_Olive_Drab":       ("T_Wpn_Olive", True),
    "Mat_Wood_Dark":        ("T_Wpn_Wood", True),
    "Mat_Brass_Aged":       ("T_Wpn_Brass", True),
    "Mat_Skin_Tactical":    ("T_Skin_Glove", True),
    "Mat_Gold_Coin":        ("T_Gold_Bullion", True),
    "Mat_Plate_White":      ("T_Med_Polymer", True),
    "Mat_Cross_Green":      ("T_Med_Polymer", True),
    "Mat_Shield_Blue":      ("T_Shield_Hex", True),
    "Mat_Shield_Rim":       ("T_Wpn_SteelWorn", True),
    "Mat_Ammo_Label":       ("T_Gold_Bullion", True),
    "Mat_Scope_Lens":       ("T_Shield_Hex", True),
    "Mat_BioTank_Glow":     ("T_Shield_Hex", True),
    "Mat_FX_BulletTracer":  ("T_FX_Ballistic", True),
    "Mat_FX_MuzzleFlash":   ("T_FX_Ballistic", True),
}


def _apply_pbr_mat(mat):
    base = mat.name.split(".")[0]
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if base in ("Mat_Zombie_Eye", "Mat_Lamp_Red", "Mat_FX_MuzzleFlash", "Mat_FX_BulletTracer", "Mat_BioTank_Glow"):
        col = (0.88, 0.98, 0.25, 1.0) if base == "Mat_Zombie_Eye" else (
            (0.96, 0.14, 0.08, 1.0) if base == "Mat_Lamp_Red" else (
                (0.22, 0.96, 0.72, 1.0) if base == "Mat_BioTank_Glow" else (1.0, 0.72, 0.22, 1.0)
            )
        )
        bsdf.inputs["Base Color"].default_value = col
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = col
            bsdf.inputs["Emission Strength"].default_value = 3.5
        return

    if base not in MAT_TEX_MAP:
        return
    tpref, tiled = MAT_TEX_MAP[base]
    d_p = os.path.join(TEX_DIR, f"{tpref}_D.png")
    n_p = os.path.join(TEX_DIR, f"{tpref}_N.png")
    o_p = os.path.join(TEX_DIR, f"{tpref}_ORM.png")
    if not os.path.exists(d_p):
        return

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    if tiled:
        mp.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    nd = nt.nodes.new("ShaderNodeTexImage")
    nd.image = bpy.data.images.load(d_p, check_existing=True)
    nt.links.new(mp.outputs["Vector"], nd.inputs["Vector"])

    if base == "Mat_Cross_Green":
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs[0].default_value = 1.0
        rgb_in = [s for s in mul.inputs if s.type == 'RGBA']
        rgb_out = [s for s in mul.outputs if s.type == 'RGBA'][0]
        nt.links.new(nd.outputs["Color"], rgb_in[0])
        rgb_in[1].default_value = (0.18, 0.95, 0.38, 1.0)
        nt.links.new(rgb_out, bsdf.inputs["Base Color"])
        bsdf.inputs["Emission Color"].default_value = (0.15, 0.85, 0.32, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.2
    else:
        nt.links.new(nd.outputs["Color"], bsdf.inputs["Base Color"])

    if os.path.exists(o_p):
        no = nt.nodes.new("ShaderNodeTexImage")
        no.image = bpy.data.images.load(o_p, check_existing=True)
        no.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs["Vector"], no.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(no.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    if os.path.exists(n_p):
        nn = nt.nodes.new("ShaderNodeTexImage")
        nn.image = bpy.data.images.load(n_p, check_existing=True)
        nn.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs["Vector"], nn.inputs["Vector"])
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


def _assemble_rig(parts_m, base_loc, yaw_deg=-90.0):
    grp = bpy.data.objects.new("Rig", None)
    bpy.context.collection.objects.link(grp)
    for fname, off_m, rot_d in parts_m:
        sub = _imp(fname, off_m, rot_d, scale=1.0)
        sub.parent = grp
    grp.location = Vector(base_loc)
    grp.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), 'XYZ')
    return grp


def _setup_studio_lights_and_cam(cam_loc, aim_loc, lens=45.0):
    world = bpy.data.worlds.new("Studio")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.052, 0.068, 1.0)
        bg.inputs[1].default_value = 1.15

    for lname, lloc, energy, col in (
        ("Key", (0.0, -4.5, 3.6), 950.0, (1.0, 0.96, 0.90)),
        ("Fill", (-4.2, -3.2, 2.2), 450.0, (0.76, 0.88, 1.0)),
        ("Rim", (3.8, 3.2, 3.0), 650.0, (0.85, 0.92, 1.0)),
    ):
        ld = bpy.data.lights.new(lname, type='AREA')
        ld.energy = energy
        ld.size = 3.2
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(lloc)
        d = (Vector(aim_loc) - Vector(lloc)).normalized()
        lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    co = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(co)
    co.location = Vector(cam_loc)
    d = (Vector(aim_loc) - Vector(cam_loc)).normalized()
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = co


def render_diversity_and_items():
    hd.clear_scene()
    hd.setup_cycles_gpu(samples=36)
    bpy.context.scene.cycles.use_denoising = False
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0, 0, 0))
    fl = bpy.context.active_object
    fmat = bpy.data.materials.new("Floor")
    fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.065, 0.075, 1.0)
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.35
    fl.data.materials.append(fmat)

    # Fila trasera: 5 variantes distintas de Zombis con piernas en zancada + Sabueso galopando!
    _assemble_rig([
        ("SM_Zombie_Body", (0, 0, 0), (0, 0, 0)), ("SM_Zombie_Head", (0.10, 0, 1.44), (0, 0, 0)),
        ("SM_Zombie_ArmL", (0.08, -0.23, 1.36), (0, -18, 0)), ("SM_Zombie_ArmR", (0.08, 0.23, 1.36), (0, 12, 0)),
        ("SM_Zombie_LegL", (0.02, -0.13, 0.88), (0, -22, 0)), ("SM_Zombie_LegR", (0.02, 0.13, 0.88), (0, 22, 0)),
    ], (-2.75, 0.35, 0.0), yaw_deg=-76.0)

    _assemble_rig([
        ("SM_ZombieLab_Body", (0, 0, 0), (0, 0, 0)), ("SM_ZombieLab_Head", (0.10, 0, 1.44), (0, 0, 0)),
        ("SM_ZombieLab_ArmL", (0.08, -0.23, 1.36), (0, 14, 0)), ("SM_ZombieLab_ArmR", (0.08, 0.23, 1.36), (0, -20, 0)),
        ("SM_ZombieLab_LegL", (0.02, -0.13, 0.88), (0, 20, 0)), ("SM_ZombieLab_LegR", (0.02, 0.13, 0.88), (0, -20, 0)),
    ], (-1.65, 0.35, 0.0), yaw_deg=-84.0)

    _assemble_rig([
        ("SM_ZombieGuard_Body", (0, 0, 0), (0, 0, 0)), ("SM_ZombieGuard_Head", (0.10, 0, 1.44), (0, 0, 0)),
        ("SM_ZombieGuard_ArmL", (0.08, -0.23, 1.36), (0, -16, 0)), ("SM_ZombieGuard_ArmR", (0.08, 0.23, 1.36), (0, 16, 0)),
        ("SM_ZombieGuard_LegL", (0.02, -0.13, 0.88), (0, -18, 0)), ("SM_ZombieGuard_LegR", (0.02, 0.13, 0.88), (0, 18, 0)),
    ], (-0.55, 0.35, 0.0), yaw_deg=-90.0)

    _assemble_rig([
        ("SM_ZombieFat_Body", (0, 0, 0), (0, 0, 0)), ("SM_ZombieFat_Head", (0.12, 0, 1.46), (0, 0, 0)),
        ("SM_ZombieFat_ArmL", (0.08, -0.33, 1.38), (0, -10, 0)), ("SM_ZombieFat_ArmR", (0.08, 0.33, 1.38), (0, 18, 0)),
        ("SM_ZombieFat_LegL", (0.02, -0.195, 0.86), (0, -16, 0)), ("SM_ZombieFat_LegR", (0.02, 0.195, 0.86), (0, 16, 0)),
    ], (0.72, 0.35, 0.0), yaw_deg=-96.0)

    _assemble_rig([
        ("SM_ZombieDwarf_Body", (0, 0, 0), (0, 0, 0)), ("SM_ZombieDwarf_Head", (0.09, 0, 0.82), (0, 0, 0)),
        ("SM_ZombieDwarf_ArmL", (0.06, -0.18, 0.78), (0, -24, 0)), ("SM_ZombieDwarf_ArmR", (0.06, 0.18, 0.78), (0, 18, 0)),
        ("SM_ZombieDwarf_LegL", (0.015, -0.105, 0.48), (0, 22, 0)), ("SM_ZombieDwarf_LegR", (0.015, 0.105, 0.48), (0, -22, 0)),
    ], (1.82, 0.25, 0.0), yaw_deg=-102.0)

    _assemble_rig([
        ("SM_Beast_Body", (0, 0, 0), (0, -6, 0)), ("SM_Beast_Head", (0.38, 0, 0.62), (0, 8, 0)),
        ("SM_Beast_LegFL", (0.26, -0.155, 0.54), (0, -28, 0)), ("SM_Beast_LegFR", (0.26, 0.155, 0.54), (0, 16, 0)),
        ("SM_Beast_LegBL", (-0.28, -0.148, 0.52), (0, 26, 0)), ("SM_Beast_LegBR", (-0.28, 0.148, 0.52), (0, -18, 0)),
    ], (2.82, 0.15, 0.04), yaw_deg=-118.0)

    # Fila delantera: Llave Maestra + 4 Power-Ups PBR 2K
    _imp("SM_RoomKey", (-1.80, -1.15, 0.08), (0, 0, -90), scale=1.15)
    _imp("SM_Drop_Points", (-0.90, -1.15, 0.32), (0, 0, -75), scale=1.10)
    _imp("SM_Drop_Medkit", (0.00, -1.15, 0.28), (0, 0, -90), scale=1.10)
    _imp("SM_Drop_Shield", (0.90, -1.15, 0.32), (0, 0, -90), scale=1.10)
    _imp("SM_Drop_Ammo", (1.85, -1.15, 0.18), (0, 0, -65), scale=1.15)

    _setup_studio_lights_and_cam((0.0, -6.5, 1.55), (0.0, 0.0, 0.80), lens=31.0)
    sc = bpy.context.scene
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 900
    sc.render.filepath = os.path.join(ART_DIR, "aaa_phase2_diversity_and_items.png")
    bpy.ops.render.render(write_still=True)


def render_fp_grips_and_bullets():
    hd.clear_scene()
    hd.setup_cycles_gpu(samples=36)
    bpy.context.scene.cycles.use_denoising = False

    # Izquierda: SM_FirstPersonArms + SM_Rifle en exactamente la MISMA coordenada (0,0,0)!
    g1 = bpy.data.objects.new("RifleGripPair", None)
    bpy.context.collection.objects.link(g1)
    r_arms = _imp("SM_FirstPersonArms", (0, 0, 0), (0, 0, 0))
    r_gun = _imp("SM_Rifle", (0, 0, 0), (0, 0, 0))
    r_muz = _imp("SM_FX_MuzzleFlash", (0.64, 0, 0.056), (25, 0, 0), scale=0.65)
    for o in (r_arms, r_gun, r_muz):
        o.parent = g1
    g1.location = Vector((-0.48, 0.0, 0.55))
    g1.rotation_euler = Euler((math.radians(8.0), math.radians(-6.0), math.radians(-58.0)), 'XYZ')

    # Derecha: SM_FirstPersonArms_Pistol + SM_Pistol en exactamente la MISMA coordenada (0,0,0)!
    g2 = bpy.data.objects.new("PistolGripPair", None)
    bpy.context.collection.objects.link(g2)
    p_arms = _imp("SM_FirstPersonArms_Pistol", (0, 0, 0), (0, 0, 0))
    p_gun = _imp("SM_Pistol", (0, 0, 0), (0, 0, 0))
    for o in (p_arms, p_gun):
        o.parent = g2
    g2.location = Vector((0.52, -0.15, 0.52))
    g2.rotation_euler = Euler((math.radians(6.0), math.radians(-8.0), math.radians(-115.0)), 'XYZ')

    # Centro abajo: Bala supersonica 3D + Casquillos de laton
    _imp("SM_FX_BulletTracer", (0.02, -0.45, 0.24), (0, -8, -35), scale=0.45)
    _imp("SM_FX_ShellCasing", (-0.18, -0.55, 0.22), (24, 35, -50), scale=2.2)
    _imp("SM_FX_ShellCasing", (0.20, -0.55, 0.26), (-18, -28, 40), scale=2.2)

    _setup_studio_lights_and_cam((0.02, -1.65, 0.68), (0.02, 0.0, 0.46), lens=44.0)
    sc = bpy.context.scene
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 900
    sc.render.filepath = os.path.join(ART_DIR, "aaa_phase2_fp_grips_and_bullets.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render_diversity_and_items()
    render_fp_grips_and_bullets()
