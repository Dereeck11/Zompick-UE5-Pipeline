# -*- coding: utf-8 -*-
"""
render_aaa_previews.py
Renderiza 3 laminas Studio PBR en Cycles GPU (OptiX) de 1600x900 en escala metrica real (1 unidad Blender = 1 m)
para verificar visualmente la geometria organica/hard-surface, normales suaves y mapas PBR 2K bakeados de:
1. Jefe Final OMEGA-09 + Orbe de Plasma + Bomba de Mortero Termobarica
2. Las 3 Variantes de Zombis (Estandar, Gordo/Bloater, Enano/Feral) + Perro Zombi (Hellhound)
3. Arsenal Realista AAA (Armas representativas + Brazos Tacticos FPS)
"""
import os
import sys
import math
import bpy
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
MODELS_DIR = os.path.join(PROJECT_DIR, "Content", "Models")
PREVIEWS_DIR = os.path.join(SCRIPT_DIR, "previews")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_utils as bu
import hd_aaa_builder as hd


def _setup_studio_scene(res_x=1600, res_y=900, samples=48, dark_mood=True):
    hd.clear_scene()
    hd.setup_cycles_gpu(samples=samples)
    scene = bpy.context.scene
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'

    world = scene.world
    if world and world.use_nodes:
        wn = world.node_tree.nodes
        wl = world.node_tree.links
        wn.clear()
        w_out = wn.new("ShaderNodeOutputWorld")
        w_bg = wn.new("ShaderNodeBackground")
        w_tex = wn.new("ShaderNodeTexCoord")
        w_sep = wn.new("ShaderNodeSeparateXYZ")
        w_ramp = wn.new("ShaderNodeValToRGB")
        w_ramp.color_ramp.elements[0].position = 0.0
        w_ramp.color_ramp.elements[0].color = (0.06, 0.07, 0.09, 1.0) if dark_mood else (0.14, 0.16, 0.20, 1.0)
        w_ramp.color_ramp.elements[1].position = 1.0
        w_ramp.color_ramp.elements[1].color = (0.24, 0.28, 0.34, 1.0) if dark_mood else (0.50, 0.54, 0.62, 1.0)
        w_bg.inputs["Strength"].default_value = 1.35
        wl.new(w_tex.outputs["Generated"], w_sep.inputs["Vector"])
        wl.new(w_sep.outputs["Z"], w_ramp.inputs["Fac"])
        wl.new(w_ramp.outputs["Color"], w_bg.inputs["Color"])
        wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    # Piso de estudio oscuro satinado en metros
    bpy.ops.mesh.primitive_plane_add(size=30.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("StudioFloor")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.050, 0.058, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.32
    floor.data.materials.append(fmat)
    return scene


def _import_fbx_meters(fbx_name, loc=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.0):
    """Importa un FBX exportado en cm (vertices 100x) escalandolo por 0.01 para trabajar en metros reales."""
    fpath = os.path.join(MODELS_DIR, f"{fbx_name}.fbx")
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=fpath)
    imported = [o for o in bpy.context.scene.objects if o not in before]
    s_m = 0.01 * scale
    for obj in imported:
        if obj.type == 'MESH':
            for idx, slot in enumerate(obj.material_slots):
                if slot.material:
                    mname = slot.material.name.split(".")[0]
                    m = bu.get_or_create_material(mname)
                    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
                    # Para los sets Hero bakeados 0..1 UV, fijar escala UV=1.0 en la vista previa
                    if mname.startswith("Mat_Hero_") and m.use_nodes:
                        for nd in m.node_tree.nodes:
                            if nd.type == 'MAPPING':
                                nd.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
                    if bsdf and "Emission Color" in bsdf.inputs:
                        if mname == "Mat_Boss_Core":
                            bsdf.inputs["Emission Color"].default_value = (1.0, 0.22, 0.06, 1.0)
                            bsdf.inputs["Emission Strength"].default_value = 10.0
                        elif mname == "Mat_Boss_Visor":
                            bsdf.inputs["Emission Color"].default_value = (1.0, 0.35, 0.08, 1.0)
                            bsdf.inputs["Emission Strength"].default_value = 12.0
                        elif mname == "Mat_Zombie_Eye":
                            bsdf.inputs["Emission Color"].default_value = (0.95, 1.0, 0.28, 1.0)
                            bsdf.inputs["Emission Strength"].default_value = 5.0
                        elif mname == "Mat_Lamp_Red":
                            bsdf.inputs["Emission Color"].default_value = (1.0, 0.14, 0.08, 1.0)
                            bsdf.inputs["Emission Strength"].default_value = 5.0
                    obj.material_slots[idx].material = m
        if obj.parent is None:
            obj.location = Vector(loc)
            obj.rotation_euler = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), 'XYZ')
            obj.scale = Vector((s_m, s_m, s_m))
    return imported


def _add_area_light(scene, name, loc, target, energy, color=(1.0, 1.0, 1.0), size=2.2):
    ld = bpy.data.lights.new(name=name, type='AREA')
    ld.energy = energy
    ld.color = color
    ld.size = size
    lo = bpy.data.objects.new(name=name, object_data=ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def _set_camera(scene, eye, target, lens=42.0):
    cd = bpy.data.cameras.new("ShowcaseCam")
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 200.0
    co = bpy.data.objects.new("ShowcaseCam", cd)
    scene.collection.objects.link(co)
    scene.camera = co
    co.location = Vector(eye)
    co.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()


def render_boss_and_projectiles():
    scene = _setup_studio_scene(1600, 900, samples=48, dark_mood=True)
    # Jefe OMEGA-09 (~3.1m de altura) mirando 3/4 hacia camara (-Y) -> +X rotado -72 deg alrededor de Z
    _import_fbx_meters("SM_FinalBoss", loc=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, -72.0), scale=1.0)
    # Orbe de Plasma con anillos giroscopicos a la izquierda
    _import_fbx_meters("SM_Boss_OrbProjectile", loc=(-1.75, -0.35, 1.55), rot_deg=(18.0, -14.0, -45.0), scale=1.55)
    # Bomba de Mortero Termobarica con aletas a la derecha
    _import_fbx_meters("SM_Boss_MortarBomb", loc=(1.75, -0.35, 1.50), rot_deg=(0.0, 26.0, -120.0), scale=1.85)
    # Anillo de choque al pie
    _import_fbx_meters("SM_FX_ShockwaveRing", loc=(0.0, 0.0, 0.02), rot_deg=(0.0, 0.0, 0.0), scale=1.40)

    _add_area_light(scene, "Key",  (-3.2, -4.0, 3.8), (0.0, 0.0, 1.6), 420.0, (1.0, 0.96, 0.90), size=2.8)
    _add_area_light(scene, "Fill", ( 3.5, -3.6, 2.2), (0.0, 0.0, 1.5), 240.0, (0.78, 0.88, 1.00), size=3.2)
    _add_area_light(scene, "Rim",  ( 0.4,  3.4, 3.6), (0.0, 0.0, 1.8), 360.0, (1.0, 0.45, 0.18), size=2.6)

    _set_camera(scene, eye=(0.0, -5.3, 1.85), target=(0.0, 0.0, 1.52), lens=38.0)
    out = os.path.join(PREVIEWS_DIR, "aaa_boss_and_projectiles.png")
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"[Preview OK] {out}")


def _assemble_rig_m(prefix_body, prefix_head, head_off_cm, prefix_arml, arml_off_cm, prefix_armr, armr_off_cm, root_loc_m, yaw_deg):
    root = bpy.data.objects.new(f"Rig_{prefix_body}", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(root_loc_m)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), 'XYZ')

    parts = [(prefix_body, (0.0, 0.0, 0.0)), (prefix_head, head_off_cm)]
    if prefix_arml:
        parts.append((prefix_arml, arml_off_cm))
    if prefix_armr:
        parts.append((prefix_armr, armr_off_cm))

    for sm_name, rel_cm in parts:
        objs = _import_fbx_meters(sm_name, loc=(0.0, 0.0, 0.0), scale=1.0)
        for o in objs:
            if o.parent is None:
                o.parent = root
                o.location = Vector((rel_cm[0] * 0.01, rel_cm[1] * 0.01, rel_cm[2] * 0.01))


def render_zombies_and_dogs():
    scene = _setup_studio_scene(1600, 900, samples=48, dark_mood=True)
    _assemble_rig_m(
        "SM_Zombie_Body", "SM_Zombie_Head", (10.0, 0.0, 144.0),
        "SM_Zombie_ArmL", (8.0, -23.0, 136.0), "SM_Zombie_ArmR", (8.0, 23.0, 136.0),
        root_loc_m=(-1.75, 0.10, 0.0), yaw_deg=-68.0
    )
    _assemble_rig_m(
        "SM_ZombieFat_Body", "SM_ZombieFat_Head", (12.0, 0.0, 146.0),
        "SM_ZombieFat_ArmL", (8.0, -33.0, 138.0), "SM_ZombieFat_ArmR", (8.0, 33.0, 138.0),
        root_loc_m=(-0.50, -0.05, 0.0), yaw_deg=-76.0
    )
    _assemble_rig_m(
        "SM_ZombieDwarf_Body", "SM_ZombieDwarf_Head", (9.0, 0.0, 82.0),
        "SM_ZombieDwarf_ArmL", (6.0, -18.0, 78.0), "SM_ZombieDwarf_ArmR", (6.0, 18.0, 78.0),
        root_loc_m=(0.58, -0.18, 0.0), yaw_deg=-82.0
    )
    _assemble_rig_m(
        "SM_Beast_Body", "SM_Beast_Head", (38.0, 0.0, 62.0),
        None, None, None, None,
        root_loc_m=(1.62, -0.15, 0.0), yaw_deg=-118.0
    )

    _add_area_light(scene, "Key",  (-2.8, -3.6, 3.1), (0.0, 0.0, 0.9), 340.0, (1.0, 0.96, 0.90), size=2.6)
    _add_area_light(scene, "Fill", ( 3.0, -3.2, 1.9), (0.0, 0.0, 0.9), 220.0, (0.80, 0.90, 1.00), size=3.0)
    _add_area_light(scene, "Rim",  ( 0.0,  2.8, 2.8), (0.0, 0.0, 1.0), 280.0, (1.0, 0.72, 0.50), size=2.5)

    _set_camera(scene, eye=(-0.05, -4.15, 1.25), target=(-0.05, 0.0, 0.88), lens=38.0)
    out = os.path.join(PREVIEWS_DIR, "aaa_zombies_and_dogs.png")
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"[Preview OK] {out}")


def render_weapons_showcase():
    scene = _setup_studio_scene(1600, 900, samples=48, dark_mood=False)
    for o in list(scene.objects):
        if o.name == "Plane":
            o.location.z = -1.2

    showcase = [
        ("SM_AK47",         (-0.82, 0.0, 1.15), (12.0, -5.0, -16.0), 1.15),
        ("SM_HeavySniper",  ( 0.45, 0.0, 1.15), (12.0, -5.0, -16.0), 0.95),
        ("SM_Shotgun",      (-0.85, 0.0, 0.68), (12.0, -5.0, -16.0), 1.15),
        ("SM_SCAR_H",       ( 0.55, 0.0, 0.68), (12.0, -5.0, -16.0), 1.15),
        ("SM_Revolver",     (-0.95, 0.0, 0.24), (14.0, -5.0, -18.0), 1.55),
        ("SM_RayGun",       (-0.12, 0.0, 0.24), (14.0, -5.0, -18.0), 1.40),
        ("SM_GaussGatling", ( 0.72, 0.0, 0.24), (12.0, -5.0, -16.0), 1.10),
    ]
    for fname, loc, rot, sc in showcase:
        _import_fbx_meters(fname, loc=loc, rot_deg=rot, scale=sc)

    _add_area_light(scene, "Key",  (-2.0, -2.8, 2.4), (0.0, 0.0, 0.7), 220.0, (1.0, 0.97, 0.92), size=2.4)
    _add_area_light(scene, "Fill", ( 2.2, -2.5, 1.1), (0.0, 0.0, 0.7), 150.0, (0.82, 0.90, 1.00), size=2.6)
    _add_area_light(scene, "Rim",  ( 0.0,  2.2, 2.2), (0.0, 0.0, 0.7), 190.0, (1.0, 0.86, 0.70), size=2.2)

    _set_camera(scene, eye=(0.0, -2.85, 0.72), target=(0.0, 0.0, 0.70), lens=40.0)
    out = os.path.join(PREVIEWS_DIR, "aaa_weapons_showcase.png")
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"[Preview OK] {out}")


if __name__ == "__main__":
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    render_boss_and_projectiles()
    render_zombies_and_dogs()
    render_weapons_showcase()
