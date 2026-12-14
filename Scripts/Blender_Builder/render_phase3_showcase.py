# -*- coding: utf-8 -*-
"""
render_phase3_showcase.py
Renderiza en GPU Cycles (OptiX RTX 5070) una vitrina fotorrealista de los nuevos assets 3D de Fase 3:
Props de Narrativa Ambiental de las 5 Salas (CryoPod BioLab, Pilon Termico Reactor, Generador de Turbina,
Estanteria de Almacen, Mesa Volcada) + Cargadores Desmontables con Municion de Laton!
"""
import os
import sys
import math
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STAGING_DIR = os.path.join(SCRIPT_DIR, "ExportedFBX")
OUT_PNG = r"C:\Users\MSI STEALTH\.gemini\antigravity\brain\0dce181c-b613-4fe6-b569-d165982eaa32\aaa_phase3_story_props_and_fx.png"

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import hd_aaa_builder as hd

hd.clear_scene()
scn = bpy.context.scene
scn.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scn.cycles.device = "GPU"
except Exception:
    pass
scn.cycles.samples = 96
scn.cycles.use_denoising = True
scn.render.resolution_x = 1600
scn.render.resolution_y = 900
scn.render.filepath = OUT_PNG

# Piso oscuro reflectante de estudio
bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
fl = bpy.context.active_object
m_fl = bpy.data.materials.new("StudioFloor")
m_fl.use_nodes = True
bsdf_f = m_fl.node_tree.nodes.get("Principled BSDF")
bsdf_f.inputs["Base Color"].default_value = (0.025, 0.028, 0.035, 1.0)
bsdf_f.inputs["Roughness"].default_value = 0.24
bsdf_f.inputs["Metallic"].default_value = 0.35
fl.data.materials.append(m_fl)

items = [
    ("SM_Story_WarehouseRack",    (-3.3, 0.4, 0.0), (0, 0, -68), 0.01),
    ("SM_Story_BioCryoPod",       (-1.3, 0.2, 0.0), (0, 0, -18), 0.01),
    ("SM_Story_ReactorPylon",     ( 0.6, 0.5, 0.0), (0, 0,  22), 0.01),
    ("SM_Story_TurbineGenerator", ( 2.5, 0.2, 0.0), (0, 0, -35), 0.01),
    ("SM_Story_OverturnedTable",  (-2.1, -1.6, 0.0), (0, 0, -52), 0.01),
    ("SM_Story_MedGurney",        ( 0.8, -1.6, 0.0), (0, 0,  55), 0.01),
    ("SM_ReloadMag_Curved",       (-0.45, -2.35, 0.22), (18, -15, 35), 0.035),
    ("SM_ReloadMag_Pistol",       (-0.05, -2.35, 0.26), (14,  10, -25), 0.038),
    ("SM_ReloadShell_12G",        ( 0.30, -2.35, 0.16), (0,  -25,  40), 0.045),
]

mat_tints = {
    "Mat_BioTank_Glow": ((0.14, 0.98, 0.68, 1.0), 4.2),
    "Mat_Boss_Core":    ((1.00, 0.22, 0.08, 1.0), 5.0),
    "Mat_Crate_Glow":   ((1.00, 0.72, 0.18, 1.0), 3.4),
    "Mat_Brass_Aged":   ((0.88, 0.68, 0.26, 1.0), 0.0),
    "Mat_Lamp_Red":     ((0.92, 0.14, 0.10, 1.0), 0.0),
    "Mat_Hazard_Yellow":((0.95, 0.74, 0.12, 1.0), 0.0),
    "Mat_Wood_Dark":    ((0.30, 0.19, 0.11, 1.0), 0.0),
    "Mat_Olive_Drab":   ((0.22, 0.28, 0.18, 1.0), 0.0),
    "Mat_Barrel_Rust":  ((0.42, 0.18, 0.12, 1.0), 0.0),
    "Mat_Plate_White":  ((0.86, 0.90, 0.90, 1.0), 0.0),
    "Mat_Blood_Dark":   ((0.42, 0.02, 0.02, 1.0), 0.0),
}

for mname, loc, rot_d, sc in items:
    fpath = os.path.join(STAGING_DIR, f"{mname}.fbx")
    if not os.path.exists(fpath):
        continue
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fpath)
    imp = [o for o in bpy.data.objects if o not in before]
    for o in imp:
        o.location = loc
        o.rotation_euler = tuple(math.radians(a) for a in rot_d)
        o.scale = (sc, sc, sc)
        if o.type == "MESH":
            for m in o.data.materials:
                if not m or not m.use_nodes:
                    continue
                bsdf = m.node_tree.nodes.get("Principled BSDF")
                if not bsdf:
                    continue
                for k_m, (col_v, em_s) in mat_tints.items():
                    if k_m in m.name:
                        bsdf.inputs["Base Color"].default_value = col_v
                        if em_s > 0.0 and "Emission Color" in bsdf.inputs:
                            bsdf.inputs["Emission Color"].default_value = col_v
                            bsdf.inputs["Emission Strength"].default_value = em_s

for lname, lloc, lcol, lpow, lsz in [
    ("KeyLight",  (-4.5, -5.8, 5.2), (1.0, 0.95, 0.88), 850.0, 2.5),
    ("FillCyan",  ( 5.2, -4.5, 3.6), (0.55, 0.85, 1.0), 480.0, 2.2),
    ("RimWarm",   ( 0.5,  4.8, 4.2), (1.0, 0.42, 0.26), 620.0, 2.0),
]:
    bpy.ops.object.light_add(type="AREA", location=lloc)
    lt = bpy.context.active_object
    lt.data.energy = lpow
    lt.data.color = lcol
    lt.data.size = lsz

bpy.ops.object.camera_add(location=(0.0, -6.2, 2.35), rotation=(math.radians(74.0), 0.0, 0.0))
cam = bpy.context.active_object
cam.data.lens = 36.0
scn.camera = cam

w = bpy.data.worlds.new("StudioWorld")
scn.world = w
w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.018, 0.024, 0.034, 1.0)
    bg.inputs[1].default_value = 0.65

bpy.ops.render.render(write_still=True)
print("[Render Fase 3 OK]", OUT_PNG)
