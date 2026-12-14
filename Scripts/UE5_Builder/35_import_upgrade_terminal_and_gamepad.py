# -*- coding: utf-8 -*-
"""
35_import_upgrade_terminal_and_gamepad.py
1. Importa Terminal_01.fbx (Sci-Fi Upgrade Terminal, 4.4k tris) y sus 5 texturas PBR (BaseColor, Normal DX, Metallic, Roughness, AO)
   en /Game/Models/UpgradeTerminal/.
2. Crea M_UpgradeTerminal_SciFi con PBR completo + brillo emisivo cian/oro Fresnel para que destaque en Sala 3 y Sala 4.
3. Reemplaza UpgradeMachine_S3 y UpgradeMachine_S4 en Lvl_FirstPerson con SM_UpgradeTerminal_SciFi (~186cm altura, mirando hacia la sala)
   y etiqueta UpgradeLight_S3 / UpgradeLight_S4 como ZompickUpgradeLight para pulsar su luz durante la forja!
4. Verifica los mapeos de mando (Gamepad_Left2D, Gamepad_Right2D, Gamepad_FaceButton_Bottom) en IMC_Default.
"""
import os
import sys
import unreal

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
TERM_DIR = os.path.join(PROJECT_DIR, "Mixamo_Assets", "SciFi_UpgradeTerminal")
DEST_ROOT = "/Game/Models/UpgradeTerminal"

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

OUT = []
def log(msg):
    s = f"[STEP35] {msg}"
    OUT.append(s)
    unreal.log(s)

try:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
except Exception:
    pass

bu.ensure_directory(DEST_ROOT)

# 1. Importar 5 texturas PBR del Terminal Sci-Fi
tex_specs = [
    ("T_UpgradeTerm_D",  "Material__27_Base_color.png",     "albedo"),
    ("T_UpgradeTerm_N",  "Material__27_Normal_DirectX.png", "normal"),
    ("T_UpgradeTerm_M",  "Material__27_Metallic.png",       "linear"),
    ("T_UpgradeTerm_R",  "Material__27_Roughness.png",      "linear"),
    ("T_UpgradeTerm_AO", "Material__27_Mixed_AO.png",       "linear"),
]
ttasks = []
for aname, fname, kind in tex_specs:
    fp = os.path.join(TERM_DIR, "textures", fname).replace("\\", "/")
    if os.path.exists(fp):
        t = unreal.AssetImportTask()
        t.filename = fp
        t.destination_path = DEST_ROOT
        t.destination_name = aname
        t.replace_existing = True
        t.automated = True
        t.save = False
        ttasks.append(t)
if ttasks:
    asset_tools.import_asset_tasks(ttasks)

ttex = {}
for aname, fname, kind in tex_specs:
    tx = eal.load_asset(f"{DEST_ROOT}/{aname}")
    if not tx:
        continue
    if kind == "normal":
        tx.set_editor_property("srgb", False)
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    elif kind == "linear":
        tx.set_editor_property("srgb", False)
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    else:
        tx.set_editor_property("srgb", True)
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    try:
        tx.post_edit_change()
    except Exception:
        pass
    eal.save_loaded_asset(tx)
    ttex[aname] = tx
log(f"Texturas PBR UpgradeTerminal importadas: {len(ttex)}/5")

# 2. Construir material M_UpgradeTerminal_SciFi con PBR completo + pulso emisivo Fresnel
mat_term = eal.load_asset(f"{DEST_ROOT}/M_UpgradeTerminal_SciFi")
if not mat_term:
    mat_term = asset_tools.create_asset("M_UpgradeTerminal_SciFi", DEST_ROOT, unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(mat_term)
mat_term.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
mat_term.set_editor_property("two_sided", True)

if ttex.get("T_UpgradeTerm_D"):
    sd = mel.create_material_expression(mat_term, unreal.MaterialExpressionTextureSample, -560, -280)
    sd.set_editor_property("texture", ttex["T_UpgradeTerm_D"])
    sd.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    mel.connect_material_property(sd, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
if ttex.get("T_UpgradeTerm_N"):
    sn = mel.create_material_expression(mat_term, unreal.MaterialExpressionTextureSample, -560, -40)
    sn.set_editor_property("texture", ttex["T_UpgradeTerm_N"])
    sn.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_property(sn, "RGB", unreal.MaterialProperty.MP_NORMAL)
if ttex.get("T_UpgradeTerm_M"):
    sm_n = mel.create_material_expression(mat_term, unreal.MaterialExpressionTextureSample, -560, 180)
    sm_n.set_editor_property("texture", ttex["T_UpgradeTerm_M"])
    sm_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    mel.connect_material_property(sm_n, "R", unreal.MaterialProperty.MP_METALLIC)
if ttex.get("T_UpgradeTerm_R"):
    sr_n = mel.create_material_expression(mat_term, unreal.MaterialExpressionTextureSample, -560, 380)
    sr_n.set_editor_property("texture", ttex["T_UpgradeTerm_R"])
    sr_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    mel.connect_material_property(sr_n, "R", unreal.MaterialProperty.MP_ROUGHNESS)
if ttex.get("T_UpgradeTerm_AO"):
    sao = mel.create_material_expression(mat_term, unreal.MaterialExpressionTextureSample, -560, 580)
    sao.set_editor_property("texture", ttex["T_UpgradeTerm_AO"])
    sao.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    mel.connect_material_property(sao, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)

# Emisivo sutil Fresnel cian/oro (controlable en runtime con ForgeGlowColor y ForgePulse!)
fres = mel.create_material_expression(mat_term, unreal.MaterialExpressionFresnel, -420, 780)
fres.set_editor_property("exponent", 3.2)
p_col = mel.create_material_expression(mat_term, unreal.MaterialExpressionVectorParameter, -420, 920)
p_col.set_editor_property("parameter_name", "ForgeGlowColor")
p_col.set_editor_property("default_value", unreal.LinearColor(0.15, 0.85, 1.0, 1.0))
p_int = mel.create_material_expression(mat_term, unreal.MaterialExpressionScalarParameter, -420, 1080)
p_int.set_editor_property("parameter_name", "ForgePulse")
p_int.set_editor_property("default_value", 0.55)
m1 = mel.create_material_expression(mat_term, unreal.MaterialExpressionMultiply, -180, 820)
mel.connect_material_expressions(fres, "", m1, "A")
mel.connect_material_expressions(p_int, "", m1, "B")
m2 = mel.create_material_expression(mat_term, unreal.MaterialExpressionMultiply, 20, 860)
mel.connect_material_expressions(p_col, "RGB", m2, "A")
mel.connect_material_expressions(m1, "", m2, "B")
mel.connect_material_property(m2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

mel.recompile_material(mat_term)
eal.save_loaded_asset(mat_term)
log("Material M_UpgradeTerminal_SciFi compilado y guardado.")

# 3. Importar Terminal_01.fbx como StaticMesh combinado
term_fbx = os.path.join(TERM_DIR, "source", "Terminal_01.fbx").replace("\\", "/")
sopts = unreal.FbxImportUI()
sopts.set_editor_property("import_mesh", True)
sopts.set_editor_property("import_as_skeletal", False)
sopts.set_editor_property("import_animations", False)
sopts.set_editor_property("import_materials", False)
sopts.set_editor_property("import_textures", False)
sopts.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
smd = sopts.get_editor_property("static_mesh_import_data")
smd.set_editor_property("combine_meshes", True)
smd.set_editor_property("convert_scene", True)

tt = unreal.AssetImportTask()
tt.set_editor_property("filename", term_fbx)
tt.set_editor_property("destination_path", DEST_ROOT)
tt.set_editor_property("destination_name", "SM_UpgradeTerminal_SciFi")
tt.set_editor_property("automated", True)
tt.set_editor_property("replace_existing", True)
tt.set_editor_property("save", False)
tt.set_editor_property("options", sopts)
asset_tools.import_asset_tasks([tt])

sm_term = eal.load_asset(f"{DEST_ROOT}/SM_UpgradeTerminal_SciFi")
sc_val = 1.0
z_off = 0.0
yaw_add = 0.0
if sm_term:
    smats = list(sm_term.get_editor_property("static_materials"))
    for sm in smats:
        sm.set_editor_property("material_interface", mat_term)
    sm_term.set_editor_property("static_materials", smats)
    eal.save_loaded_asset(sm_term)
    bb = sm_term.get_bounds()
    bx, by, bz = float(bb.box_extent.x) * 2.0, float(bb.box_extent.y) * 2.0, float(bb.box_extent.z) * 2.0
    bmin_z = float(bb.origin.z) - float(bb.box_extent.z)
    # Normalizar altura a ~186 cm (kiosko sci-fi imponente!)
    sc_val = 186.0 / max(1.0, bz)
    if bx > by * 1.15:
        yaw_add = 90.0
    z_off = -bmin_z * sc_val
    log(f"SM_UpgradeTerminal_SciFi OK: raw=({bx:.1f}x{by:.1f}x{bz:.1f}) sc={sc_val:.4f} z_off={z_off:.1f} yaw_add={yaw_add}")

# 4. Actualizar UpgradeMachine_S3 y UpgradeMachine_S4 + etiquetar luces UpgradeLight_S3/S4
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/FirstPerson/Lvl_FirstPerson")

upd_m = 0
upd_l = 0
for act in list(actor_sub.get_all_level_actors()):
    if not act:
        continue
    lbl = str(act.get_actor_label())
    tags = [str(t) for t in act.get_editor_property("tags")]
    loc = act.get_actor_location()

    if sm_term and ("ZompickUpgradeMachine" in tags or lbl.startswith("UpgradeMachine_S")):
        smc = act.get_editor_property("static_mesh_component") if hasattr(act, "get_editor_property") else None
        if smc:
            smc.set_static_mesh(sm_term)
            for mi_i in range(smc.get_num_materials()):
                smc.set_material(mi_i, mat_term)
            act.set_actor_scale3d(unreal.Vector(sc_val, sc_val, sc_val))
            base_yaw = -90.0 if loc.y > 0 else 90.0
            act.set_actor_rotation(unreal.Rotator(0.0, 0.0, base_yaw + yaw_add), False)
            act.set_actor_location(unreal.Vector(loc.x, loc.y, z_off), False, False)
            upd_m += 1
    elif lbl.startswith("UpgradeLight_S"):
        t_names = list(act.get_editor_property("tags"))
        if unreal.Name("ZompickUpgradeLight") not in t_names:
            t_names.append(unreal.Name("ZompickUpgradeLight"))
            act.set_editor_property("tags", t_names)
        upd_l += 1

# 5. Verificar IMC_Default para soporte de control (Xbox/PS4/PS5)
imc = eal.load_asset("/Game/Input/IMC_Default")
if imc:
    mappings = list(imc.get_editor_property("mappings"))
    mapped_keys = [str(m.get_editor_property("key").get_editor_property("key_name")) for m in mappings]
    log(f"IMC_Default keys ({len(mapped_keys)}): {mapped_keys}")

unreal.EditorLoadingAndSavingUtils.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log(f"Lvl_FirstPerson actualizado: {upd_m} Maquinas Mejoradoras -> SM_UpgradeTerminal_SciFi | {upd_l} luces etiquetadas.")

with open("C:/Users/MSI STEALTH/.gemini/antigravity/brain/428e18af-f247-405d-8c93-2abd51e771ff/scratch/step35_out.txt", "w", encoding="utf-8") as wf:
    wf.write("\n".join(OUT))
