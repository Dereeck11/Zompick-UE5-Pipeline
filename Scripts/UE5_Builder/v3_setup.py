# -*- coding: utf-8 -*-
"""
v3_setup.py
Ejecuta la actualizacion v3 de Zompick en Unreal Engine 5.7 por pasos modulares (anti-TDR):
1. step_v3_textures_and_audio(): Importa texturas UI/armas nuevas y fuerza reimportacion 44.1kHz WAV.
2. step_v3_materials(): Crea materiales v3 PBR + instancias tematicas WorldTextured para cada sala.
3. step_v3_models(): Importa los 16 FBX v3 (5 nuevas armas, piezas articuladas de zombi/bestia, 5 props).
4. step_v3_zombie_blueprints(): Reconstruye BP_ZombieSlow y BP_BeastFast con extremidades articuladas.
5. step_v3_level(): Reconstruye las 5 salas de Lvl_FirstPerson con arquitectura, tamaños, colores y props unicos.
"""
import os
import sys
import glob
import json
import math
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
TEX_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")
AUDIO_DIR = os.path.join(BUILDER_DIR, "GeneratedAudio")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import ue_blueprint_utils as bu
import v2_setup
importlib.reload(bu)
importlib.reload(v2_setup)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

V5_WEAPON_MODELS = [
    "SM_DesertEagle", "SM_MP7", "SM_AA12", "SM_AK47", "SM_SCAR_H",
    "SM_Railgun", "SM_SawedOff", "SM_RayGun", "SM_GaussGatling",
]
V3_WEAPON_MODELS = [
    "SM_Knife", "SM_Pistol", "SM_HeavyPistol", "SM_SMG", "SM_Shotgun", "SM_Rifle",
    "SM_DoubleBarrel", "SM_LMG", "SM_SniperDMR", "SM_PDW", "SM_GrenadeLauncher",
    "SM_Revolver", "SM_VectorSMG", "SM_CombatShotgun", "SM_BurstRifle", "SM_TacticalCarbine",
    "SM_HeavySniper", "SM_Minigun", "SM_Crossbow", "SM_PlasmaRifle", "SM_RocketLauncher",
] + V5_WEAPON_MODELS
V3_ENEMY_MODELS  = ["SM_Zombie_Body", "SM_Zombie_Head", "SM_Zombie_ArmL", "SM_Zombie_ArmR", "SM_Beast_Body", "SM_Beast_Head"]
V3_PROP_MODELS   = ["SM_Prop_Barricade", "SM_Prop_Shelf", "SM_Prop_BioTank", "SM_Prop_ServerRack", "SM_Prop_Generator"]
V4_FX_ARENA_MODELS = [
    "SM_Boss_OrbProjectile", "SM_Boss_MortarBomb",
    "SM_FX_Fireball", "SM_FX_ShockwaveRing", "SM_FX_Debris", "SM_FX_WarningRing", "SM_FX_LaserBeam",
    "SM_Prop_ReactorCore", "SM_Prop_BlastBastion", "SM_Prop_WallConduit",
    "SM_SignFrame_Locker", "SM_SignFrame_Door",
]
V6_VARIANT_BOSS_ARCH_MODELS = [
    "SM_ZombieFat_Body", "SM_ZombieFat_Head", "SM_ZombieFat_ArmL", "SM_ZombieFat_ArmR",
    "SM_ZombieDwarf_Body", "SM_ZombieDwarf_Head", "SM_ZombieDwarf_ArmL", "SM_ZombieDwarf_ArmR",
    "SM_Boss_Body", "SM_Boss_Head", "SM_Boss_ArmL", "SM_Boss_ArmR", "SM_Boss_FrenzyAura",
    "SM_Arch_CornerChamfer", "SM_Arch_CeilingBeam", "SM_Arch_WallRib", "SM_Arch_CoverLow",
]
V7_ROOM_SHAPE_MODELS = [
    "SM_Prop_SofaRuined", "SM_Prop_DiningTable", "SM_Prop_Bookshelf",
    "SM_Prop_BoardedWindow", "SM_Arch_HouseRafter",
    "SM_Arch_OverheadCrane",
    "SM_Prop_LabTable", "SM_Arch_LabSkylight",
    "SM_Arch_TunnelRib",
    "SM_Arch_ArenaDomeRing", "SM_Arch_BossPedestal",
]
V8_HORROR_PROP_MODELS = [
    "SM_Prop_BloodDecal", "SM_Prop_WallChains", "SM_Prop_MedStretcher",
    "SM_Prop_OldTV", "SM_Prop_HorrorCage", "SM_Prop_HazardBarrels",
    "SM_Prop_WarningSign3D", "SM_Prop_BrokenPipeSteam",
    "SM_Prop_ContainmentPod", "SM_Prop_DebrisPile",
]

# 5 Salas verdaderamente distintas en FORMA GEOMETRICA, dimensiones, iluminacion de terror, paleta y props
# Sala 1: Casa Abandonada (techo a dos aguas) | Sala 2: Almacen en Cruz | Sala 3: BioLab Octogonal
# Sala 4: Tunel Hexagonal de Turbinas         | Sala 5: Rotonda Circular del Reactor OMEGA-09
V3_ROOMS_LAYOUT = [
    {
        "idx": 1, "name": "Casa_Abandonada", "shape": "RectangleGable",
        "x_min": -1100.0, "x_max": 1100.0, "y_half": 640.0, "z_h": 430.0,
        "floor_mi": "/Game/Materials/MI_Floor_HouseWood",
        "wall_mi":  "/Game/Materials/MI_Wall_HousePlaster",
        "ceil_mi":  "/Game/Materials/MI_Ceiling_HouseWood",
        "light_col": (162, 184, 158), "light_int": 2.8, "light_rad": 1320.0,
        "lamp_rows": 2,
    },
    {
        "idx": 2, "name": "Almacen_En_Cruz", "shape": "CrossAlcove",
        "x_min": 1100.0, "x_max": 3300.0, "y_half": 740.0, "z_h": 560.0,
        "floor_mi": "/Game/Materials/MI_Floor_Warehouse",
        "wall_mi":  "/Game/Materials/MI_Wall_Warehouse",
        "ceil_mi":  "/Game/Materials/MI_Zompick_Ceiling",
        "light_col": (248, 162, 78), "light_int": 5.8, "light_rad": 1560.0,
        "lamp_rows": 2,
    },
    {
        "idx": 3, "name": "BioLab_Octogonal", "shape": "OctagonDome",
        "x_min": 3300.0, "x_max": 5700.0, "y_half": 840.0, "z_h": 540.0,
        "floor_mi": "/Game/Materials/MI_Floor_LabClean",
        "wall_mi":  "/Game/Materials/MI_Wall_LabClean",
        "ceil_mi":  "/Game/Materials/MI_Ceiling_Lab",
        "light_col": (98, 238, 206), "light_int": 5.2, "light_rad": 1580.0,
        "lamp_rows": 3,
    },
    {
        "idx": 4, "name": "Tunel_Turbinas_Hex", "shape": "HexTunnel",
        "x_min": 5700.0, "x_max": 7700.0, "y_half": 700.0, "z_h": 580.0,
        "floor_mi": "/Game/Materials/MI_Floor_Turbine",
        "wall_mi":  "/Game/Materials/MI_Wall_Turbine",
        "ceil_mi":  "/Game/Materials/MI_Ceiling_Turbine",
        "light_col": (250, 108, 44), "light_int": 5.8, "light_rad": 1580.0,
        "lamp_rows": 2,
    },
    {
        "idx": 5, "name": "Rotonda_Nucleo_Omega09", "shape": "CircleRotunda",
        "x_min": 7700.0, "x_max": 10500.0, "y_half": 1160.0, "z_h": 680.0,
        "floor_mi": "/Game/Materials/MI_Floor_BossReactor",
        "wall_mi":  "/Game/Materials/MI_Wall_BossReactor",
        "ceil_mi":  "/Game/Materials/MI_Ceiling_BossReactor",
        "light_col": (255, 68, 52), "light_int": 7.8, "light_rad": 2250.0,
        "lamp_rows": 3,
    },
]


def step_v3_textures_and_audio(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    bu.ensure_directory("/Game/Textures")
    bu.ensure_directory("/Game/Audio")

    # 1. Texturas UI + 21 iconos de armas texturizados
    ui_tex_names = [
        "T_Weapon_Knife", "T_Weapon_SmallPistol", "T_Weapon_HeavyPistol",
        "T_Weapon_SMG", "T_Weapon_Shotgun", "T_Weapon_AssaultRifle",
        "T_Weapon_DoubleBarrel", "T_Weapon_LMG", "T_Weapon_SniperDMR",
        "T_Weapon_PDW", "T_Weapon_GrenadeLauncher",
        "T_Weapon_Revolver", "T_Weapon_VectorSMG", "T_Weapon_CombatShotgun",
        "T_Weapon_BurstRifle", "T_Weapon_TacticalCarbine", "T_Weapon_HeavySniper",
        "T_Weapon_Minigun", "T_Weapon_Crossbow", "T_Weapon_PlasmaRifle",
        "T_Weapon_RocketLauncher",
        "T_Weapon_DesertEagle", "T_Weapon_MP7", "T_Weapon_AA12", "T_Weapon_AK47",
        "T_Weapon_SCAR_H", "T_Weapon_Railgun", "T_Weapon_SawedOff", "T_Weapon_RayGun",
        "T_Weapon_GaussGatling",
        "T_UI_MenuBg", "T_UI_PanelBg", "T_UI_BtnBg", "T_UI_BiohazardEmblem",
        "T_UI_HPFrame", "T_UI_BarSegmented", "T_UI_ShieldBarHex", "T_UI_ToastFrame", "T_UI_AlertRedBanner",
        "T_UI_PauseBackdrop", "T_UI_BioMonitorIcon", "T_UI_ShieldHexIcon",
        "T_UI_BtnTactical_Hero", "T_UI_BtnTactical_Steel", "T_UI_BtnTactical_Amber", "T_UI_BtnTactical_Crimson",
        "T_UI_MenuVignette", "T_UI_MenuGlassRail", "T_UI_PauseCommand", "T_UI_WeaponSlotCard",
        "T_UI_LockerCard_Spin", "T_UI_LockerCard_Offer", "T_UI_WeaponSpotlight",
        "T_UI_GameOverCard", "T_UI_GameOverVignette", "T_UI_DeathSkullIcon",
        "T_UI_ShieldScreenHex", "T_UI_CrosshairPip", "T_UI_CrosshairPipV",
        "T_UI_CrosshairDot", "T_UI_ShotgunReticle", "T_UI_ScopeOverlay",
    ]
    tasks = []
    for tname in ui_tex_names:
        fpath = os.path.join(TEX_DIR, f"{tname}.png").replace("\\", "/")
        if not os.path.exists(fpath):
            zlog_fn(f"[WARN] Falta textura {fpath}")
            continue
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", fpath)
        t.set_editor_property("destination_path", "/Game/Textures")
        t.set_editor_property("destination_name", tname)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        tasks.append(t)

    # 1b. Texturas PBR de Sabuesos, Armas, Casa Abandonada, BioLab y Sector 5 Reactor
    pbr_manifest = {}
    for m_fname in ("textures_v3_polish_manifest.json", "textures_v4_manifest.json", "textures_v7_manifest.json"):
        man_file = os.path.join(TEX_DIR, m_fname)
        if os.path.exists(man_file):
            with open(man_file, "r", encoding="utf-8") as mf:
                pbr_manifest.update(json.load(mf))
    for fname in pbr_manifest.keys():
        tname = os.path.splitext(fname)[0]
        fpath = os.path.join(TEX_DIR, fname).replace("\\", "/")
        if not os.path.exists(fpath):
            continue
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", fpath)
        t.set_editor_property("destination_path", "/Game/Textures")
        t.set_editor_property("destination_name", tname)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        tasks.append(t)

    if tasks:
        asset_tools.import_asset_tasks(tasks)

    for tname in ui_tex_names:
        tex = eal.load_asset(f"/Game/Textures/{tname}")
        if tex:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    for fname, kind in pbr_manifest.items():
        tname = os.path.splitext(fname)[0]
        tex = eal.load_asset(f"/Game/Textures/{tname}")
        if tex:
            if kind == "tiling_normal":
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                tex.set_editor_property("srgb", False)
            elif kind == "tiling_orm":
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
                tex.set_editor_property("srgb", False)
            else:
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
                tex.set_editor_property("srgb", True)
            addr_mode = unreal.TextureAddress.TA_CLAMP if tname.startswith(("T_Hero_", "T_Decal_")) else unreal.TextureAddress.TA_WRAP
            tex.set_editor_property("address_x", addr_mode)
            tex.set_editor_property("address_y", addr_mode)

    # 2. Audio balistico 44.1kHz + SFX_GameOver/Victory (forzar reemplazo de todos los WAV!)
    wavs = sorted(glob.glob(os.path.join(AUDIO_DIR, "*.wav")))
    atasks = []
    for wf in wavs:
        sname = os.path.splitext(os.path.basename(wf))[0]
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", wf.replace("\\", "/"))
        t.set_editor_property("destination_path", "/Game/Audio")
        t.set_editor_property("destination_name", sname)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        atasks.append(t)
    if atasks:
        asset_tools.import_asset_tasks(atasks)

    # 2b. Asset nativo SoundAttenuation para audio espacial 3D (brechas, explosiones, rugidos y muertes)
    sa_path = "/Game/Audio/SA_Zompick_3D"
    sa = eal.load_asset(sa_path)
    if not sa:
        try:
            sa = asset_tools.create_asset("SA_Zompick_3D", "/Game/Audio", unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
        except Exception:
            sa = None
    if sa:
        try:
            att = sa.get_editor_property("attenuation")
            att.set_editor_property("attenuate", True)
            att.set_editor_property("spatialize", True)
            att.set_editor_property("attenuation_shape", unreal.AttenuationShape.SPHERE)
            att.set_editor_property("attenuation_shape_extents", unreal.Vector(340.0, 0.0, 0.0))
            att.set_editor_property("falloff_distance", 2600.0)
            sa.set_editor_property("attenuation", att)
            eal.save_loaded_asset(sa)
        except Exception:
            pass

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn(f"[step_v3_textures_and_audio] {len(tasks)} texturas, {len(atasks)} audios 44.1kHz y SA_Zompick_3D guardados.")


def _build_textured_actor_master():
    """Maestro PBR con UVs, Albedo, NormalMap, ORM (R=AO, G=Roughness, B=Metallic) y HitFlash para armas, zombis, sabuesos y Jefe."""
    mat_path = "/Game/Materials/M_Zompick_TexturedActor"
    mat = eal.load_asset(mat_path)
    if not mat:
        mat = asset_tools.create_asset("M_Zompick_TexturedActor", "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(mat)

    tc = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -920, -180)
    uv_scale = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -920, -60)
    uv_scale.set_editor_property("parameter_name", "UVScale")
    uv_scale.set_editor_property("default_value", 1.8)
    mul_uv = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -740, -140)
    mel.connect_material_expressions(tc, "", mul_uv, "A")
    mel.connect_material_expressions(uv_scale, "", mul_uv, "B")

    def_d = eal.load_asset("/Game/Textures/T_Wpn_SteelWorn_D")
    def_n = eal.load_asset("/Game/Textures/T_Wpn_SteelWorn_N")
    def_orm = eal.load_asset("/Game/Textures/T_Wpn_SteelWorn_ORM")

    sam_d = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -520, -320)
    sam_d.set_editor_property("parameter_name", "AlbedoTex")
    if def_d:
        sam_d.set_editor_property("texture", def_d)
    mel.connect_material_expressions(mul_uv, "", sam_d, "UVs")

    sam_n = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -520, 220)
    sam_n.set_editor_property("parameter_name", "NormalTex")
    sam_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    if def_n:
        sam_n.set_editor_property("texture", def_n)
    mel.connect_material_expressions(mul_uv, "", sam_n, "UVs")
    mel.connect_material_property(sam_n, "RGB", unreal.MaterialProperty.MP_NORMAL)

    sam_orm = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -520, -60)
    sam_orm.set_editor_property("parameter_name", "ORMTex")
    sam_orm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    if def_orm:
        sam_orm.set_editor_property("texture", def_orm)
    mel.connect_material_expressions(mul_uv, "", sam_orm, "UVs")

    tint = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -520, -520)
    tint.set_editor_property("parameter_name", "BaseColor")
    tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

    mul_tint = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -280, -380)
    mel.connect_material_expressions(sam_d, "RGB", mul_tint, "A")
    mel.connect_material_expressions(tint, "RGB", mul_tint, "B")

    # AO seguro (piso minimo 0.72 para que ninguna malla con cavidad u oclusion interna se vea jamas negra!)
    c_ao_min = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -280, -260)
    c_ao_min.set_editor_property("r", 0.72)
    c_ao_one = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -280, -210)
    c_ao_one.set_editor_property("r", 1.0)
    safe_ao = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -180, -260)
    mel.connect_material_expressions(c_ao_min, "", safe_ao, "A")
    mel.connect_material_expressions(c_ao_one, "", safe_ao, "B")
    mel.connect_material_expressions(sam_orm, "R", safe_ao, "Alpha")

    mul_ao = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -90, -340)
    mel.connect_material_expressions(mul_tint, "", mul_ao, "A")
    mel.connect_material_expressions(safe_ao, "", mul_ao, "B")

    # Metallic = clamp(ORMTex.B * MetallicScale, 0.0, 1.0)
    exp_met = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -280, -100)
    exp_met.set_editor_property("parameter_name", "Metallic")
    exp_met.set_editor_property("default_value", 1.0)
    mul_met = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -120, -100)
    mel.connect_material_expressions(sam_orm, "B", mul_met, "A")
    mel.connect_material_expressions(exp_met, "", mul_met, "B")
    clp_met = mel.create_material_expression(mat, unreal.MaterialExpressionClamp, 40, -100)
    clp_met.set_editor_property("min_default", 0.0)
    clp_met.set_editor_property("max_default", 1.0)
    mel.connect_material_expressions(mul_met, "", clp_met, "")
    mel.connect_material_property(clp_met, "", unreal.MaterialProperty.MP_METALLIC)

    # Roughness = clamp(ORMTex.G * RoughnessScale, 0.08, 0.98)
    exp_rough = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -280, 40)
    exp_rough.set_editor_property("parameter_name", "Roughness")
    exp_rough.set_editor_property("default_value", 1.0)
    mul_rgh = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -120, 40)
    mel.connect_material_expressions(sam_orm, "G", mul_rgh, "A")
    mel.connect_material_expressions(exp_rough, "", mul_rgh, "B")
    clp_rgh = mel.create_material_expression(mat, unreal.MaterialExpressionClamp, 40, 40)
    clp_rgh.set_editor_property("min_default", 0.08)
    clp_rgh.set_editor_property("max_default", 0.98)
    mel.connect_material_expressions(mul_rgh, "", clp_rgh, "")
    mel.connect_material_property(clp_rgh, "", unreal.MaterialProperty.MP_ROUGHNESS)

    exp_emis = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -480, 420)
    exp_emis.set_editor_property("parameter_name", "EmissiveColor")
    exp_emis.set_editor_property("default_value", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))

    exp_flash = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -480, 560)
    exp_flash.set_editor_property("parameter_name", "HitFlash")
    exp_flash.set_editor_property("default_value", 0.0)

    exp_fcol = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -480, 660)
    exp_fcol.set_editor_property("parameter_name", "HitFlashColor")
    exp_fcol.set_editor_property("default_value", unreal.LinearColor(1.0, 0.22, 0.08, 1.0))

    mul_b = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -240, -220)
    c07 = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -380, -200)
    c07.set_editor_property("r", 0.7)
    mel.connect_material_expressions(exp_flash, "", mul_b, "A")
    mel.connect_material_expressions(c07, "", mul_b, "B")
    clp_b = mel.create_material_expression(mat, unreal.MaterialExpressionClamp, -100, -220)
    mel.connect_material_expressions(mul_b, "", clp_b, "")
    lerp_base = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 80, -280)
    mel.connect_material_expressions(mul_ao, "", lerp_base, "A")
    mel.connect_material_expressions(exp_fcol, "RGB", lerp_base, "B")
    mel.connect_material_expressions(clp_b, "", lerp_base, "Alpha")
    mel.connect_material_property(lerp_base, "", unreal.MaterialProperty.MP_BASE_COLOR)

    mul_f = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -240, 540)
    c38 = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -380, 570)
    c38.set_editor_property("r", 3.8)
    mel.connect_material_expressions(exp_flash, "", mul_f, "A")
    mel.connect_material_expressions(c38, "", mul_f, "B")

    mul_fc = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -100, 540)
    mel.connect_material_expressions(exp_fcol, "RGB", mul_fc, "A")
    mel.connect_material_expressions(mul_f, "", mul_fc, "B")

    add_em = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, 80, 420)
    mel.connect_material_expressions(exp_emis, "RGB", add_em, "A")
    mel.connect_material_expressions(mul_fc, "", add_em, "B")
    mel.connect_material_property(add_em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    st = mel.get_statistics(mat)
    return mat, st


def _set_mi_parent_if_needed(mi, target_parent):
    try:
        if mi.get_editor_property("parent") != target_parent:
            mel.set_material_instance_parent(mi, target_parent)
    except Exception:
        mel.set_material_instance_parent(mi, target_parent)


def step_v3_materials(zlog_fn=None, only_v7_room_mis=False):
    zlog_fn = zlog_fn or unreal.log
    pbr_mat = eal.load_asset("/Game/Materials/M_Zompick_PBR_Master")
    w_mat = eal.load_asset("/Game/Materials/M_Zompick_WorldTextured")
    if not only_v7_room_mis:
        ta_mat, ta_st = _build_textured_actor_master()
        zlog_fn(f"[M_Zompick_TexturedActor] pixel={ta_st.num_pixel_shader_instructions} samplers={ta_st.num_samplers}")
    else:
        ta_mat = eal.load_asset("/Game/Materials/M_Zompick_TexturedActor")

    # Upgrade de MIs de Sabuesos, Armas, Zombis y Jefe con mapas PBR 2K Albedo + Normal + ORM (AO/Roughness/Metallic)
    textured_actor_mis = {
        "MI_Mat_Beast_FurDark":     ("T_Beast_Fur_D",          "T_Beast_Fur_N",          "T_Beast_Fur_ORM",          2.0, (0.85, 0.78, 0.74), 0.00, 1.18, (0.0, 0.0, 0.0)),
        "MI_Mat_Beast_Flesh":       ("T_Beast_Flesh_D",        "T_Beast_Flesh_N",        "T_Beast_Flesh_ORM",        2.2, (1.10, 0.96, 0.96), 0.00, 1.05, (0.08, 0.01, 0.008)),
        "MI_Mat_Bone_Fangs":        ("T_Bone_D",               "T_Bone_N",               "T_Bone_ORM",               2.2, (1.06, 1.04, 0.98), 0.00, 1.08, (0.0, 0.0, 0.0)),
        "MI_Mat_Steel_Worn":        ("T_Wpn_SteelWorn_D",      "T_Wpn_SteelWorn_N",      "T_Wpn_SteelWorn_ORM",      1.35, (0.98, 1.00, 1.04), 0.78, 1.05, (0.0, 0.0, 0.0)),
        "MI_Mat_Steel_Dark":        ("T_Wpn_SteelDark_D",      "T_Wpn_SteelDark_N",      "T_Wpn_SteelDark_ORM",      1.35, (0.92, 0.94, 0.98), 0.72, 1.08, (0.0, 0.0, 0.0)),
        "MI_Mat_Black_Matte":       ("T_Wpn_Polymer_D",        "T_Wpn_Polymer_N",        "T_Wpn_Polymer_ORM",        1.8, (0.88, 0.88, 0.92), 0.00, 1.22, (0.0, 0.0, 0.0)),
        "MI_Mat_Charcoal_Cloth":    ("T_Zombie_Cloth_D",       "T_Zombie_Cloth_N",       "T_Zombie_Cloth_ORM",       1.8, (0.68, 0.70, 0.76), 0.00, 1.22, (0.0, 0.0, 0.0)),
        "MI_Mat_Wood_Dark":         ("T_Wpn_Wood_D",           "T_Wpn_Wood_N",           "T_Wpn_Wood_ORM",           1.25, (0.95, 0.88, 0.80), 0.00, 1.18, (0.0, 0.0, 0.0)),
        "MI_Mat_Olive_Drab":        ("T_Wpn_Olive_D",          "T_Wpn_Olive_N",          "T_Wpn_Olive_ORM",          1.6, (0.96, 1.00, 0.92), 0.00, 1.22, (0.0, 0.0, 0.0)),
        "MI_Mat_Brass_Aged":        ("T_Wpn_Brass_D",          "T_Wpn_Brass_N",          "T_Wpn_Brass_ORM",          1.6, (1.06, 1.00, 0.92), 0.85, 1.02, (0.0, 0.0, 0.0)),
        "MI_Mat_Zombie_Skin":       ("T_Zombie_Skin_D",        "T_Zombie_Skin_N",        "T_Zombie_Skin_ORM",        1.8, (1.02, 1.06, 0.96), 0.00, 1.18, (0.0, 0.0, 0.0)),
        "MI_Mat_Zombie_Rags":       ("T_Zombie_Cloth_D",       "T_Zombie_Cloth_N",       "T_Zombie_Cloth_ORM",       1.8, (0.94, 0.86, 0.76), 0.00, 1.24, (0.0, 0.0, 0.0)),
        "MI_Mat_Earth_Muted":       ("T_Zombie_Cloth_D",       "T_Zombie_Cloth_N",       "T_Zombie_Cloth_ORM",       1.8, (0.76, 0.68, 0.56), 0.00, 1.24, (0.0, 0.0, 0.0)),
        "MI_Mat_Leather_Brown":     ("T_Leather_Tactical_D",   "T_Leather_Tactical_N",   "T_Leather_Tactical_ORM",   1.8, (0.92, 0.84, 0.78), 0.00, 1.16, (0.0, 0.0, 0.0)),
        "MI_Mat_Boss_Iron":         ("T_Boss_Armor_D",         "T_Boss_Armor_N",         "T_Boss_Armor_ORM",         1.6, (1.06, 1.08, 1.14), 0.88, 0.98, (0.0, 0.0, 0.0)),
        "MI_Mat_Boss_RustRed":      ("T_Boss_Rust_D",          "T_Boss_Rust_N",          "T_Boss_Rust_ORM",          1.7, (1.10, 0.92, 0.88), 0.45, 1.08, (0.0, 0.0, 0.0)),
        # 9 Atlases 2048x2048 PBR horneados en GPU Cycles (Zombis y Sabuesos con Metallic=0.0 para cero brillo de mercurio!)
        "MI_Mat_Hero_Boss":         ("T_Hero_Boss_D",          "T_Hero_Boss_N",          "T_Hero_Boss_ORM",          1.0, (1.06, 1.05, 1.08), 0.95, 1.00, (0.0, 0.0, 0.0)),
        "MI_Mat_Hero_BossOrb":      ("T_Hero_BossOrb_D",       "T_Hero_BossOrb_N",       "T_Hero_BossOrb_ORM",       1.0, (1.10, 1.05, 1.02), 0.85, 0.92, (0.42, 0.08, 0.02)),
        "MI_Mat_Hero_BossBomb":     ("T_Hero_BossBomb_D",      "T_Hero_BossBomb_N",      "T_Hero_BossBomb_ORM",       1.0, (1.08, 1.06, 1.06), 0.85, 0.94, (0.28, 0.05, 0.015)),
        "MI_Mat_Hero_Zombie":       ("T_Hero_Zombie_D",        "T_Hero_Zombie_N",        "T_Hero_Zombie_ORM",        1.0, (1.18, 1.18, 1.14), 0.00, 1.24, (0.02, 0.025, 0.02)),
        "MI_Mat_Hero_ZombieLab":    ("T_Hero_ZombieLab_D",     "T_Hero_ZombieLab_N",     "T_Hero_ZombieLab_ORM",     1.0, (1.18, 1.16, 1.12), 0.00, 1.24, (0.025, 0.02, 0.015)),
        "MI_Mat_Hero_ZombieGuard":  ("T_Hero_ZombieGuard_D",   "T_Hero_ZombieGuard_N",   "T_Hero_ZombieGuard_ORM",   1.0, (1.18, 1.16, 1.12), 0.00, 1.22, (0.02, 0.02, 0.018)),
        "MI_Mat_Hero_ZombieFat":    ("T_Hero_ZombieFat_D",     "T_Hero_ZombieFat_N",     "T_Hero_ZombieFat_ORM",     1.0, (1.18, 1.18, 1.14), 0.00, 1.22, (0.02, 0.022, 0.02)),
        "MI_Mat_Hero_ZombieDwarf":  ("T_Hero_ZombieDwarf_D",   "T_Hero_ZombieDwarf_N",   "T_Hero_ZombieDwarf_ORM",   1.0, (1.12, 1.14, 1.08), 0.00, 1.20, (0.02, 0.03, 0.01)),
        "MI_BossDoor_BloodSteel":   ("T_Boss_Rust_D",          "T_Boss_Rust_N",          "T_Boss_Rust_ORM",          1.4, (0.95, 0.24, 0.20), 0.65, 0.92, (0.14, 0.015, 0.01)),
        "MI_BossDoor_HazardGlow":   ("T_Hazard_Stripe_D",      "T_Hazard_Stripe_N",      "T_Hazard_Stripe_ORM",      1.2, (1.00, 0.22, 0.16), 0.20, 0.78, (2.20, 0.18, 0.10)),
        "MI_Weapon_PackAPunch_Body":("T_Wpn_PackAPunch_D",     "T_Wpn_PackAPunch_N",     "T_Wpn_PackAPunch_ORM",     2.2, (1.10, 1.12, 1.18), 0.90, 0.72, (0.14, 0.62, 1.05)),
        "MI_Weapon_PackAPunch_Gold":("T_Wpn_PackAPunchGold_D", "T_Wpn_PackAPunchGold_N", "T_Wpn_PackAPunchGold_ORM", 2.0, (1.16, 1.02, 0.72), 0.94, 0.68, (0.68, 0.44, 0.08)),
        "MI_Mat_Hero_Beast":        ("T_Hero_Beast_D",         "T_Hero_Beast_N",         "T_Hero_Beast_ORM",         1.0, (1.04, 1.00, 0.98), 0.00, 1.16, (0.03, 0.004, 0.003)),
        # Fase 2: Llave, Power-Ups, Guantes FPS mate, Lentes ahumadas oscuras y Sangre coagulada sin reflejo espejo!
        "MI_Mat_Concrete_Stone":    ("T_Concrete_Stone_D",     "T_Concrete_Stone_N",     "T_Concrete_Stone_ORM",     1.4, (1.00, 0.98, 0.96), 0.00, 1.22, (0.0, 0.0, 0.0)),
        "MI_Mat_Gold_Coin":         ("T_Gold_Bullion_D",       "T_Gold_Bullion_N",       "T_Gold_Bullion_ORM",       1.4, (1.18, 1.04, 0.72), 0.92, 0.90, (0.55, 0.40, 0.06)),
        "MI_Mat_Sign_EmblemGold":   ("T_Gold_Bullion_D",       "T_Gold_Bullion_N",       "T_Gold_Bullion_ORM",       1.4, (1.12, 1.00, 0.72), 0.85, 0.92, (0.18, 0.12, 0.02)),
        "MI_Mat_Crate_Emblem":      ("T_Gold_Bullion_D",       "T_Gold_Bullion_N",       "T_Gold_Bullion_ORM",       1.4, (1.18, 1.02, 0.55), 0.85, 0.88, (0.85, 0.62, 0.08)),
        "MI_Mat_Ammo_Label":        ("T_Gold_Bullion_D",       "T_Gold_Bullion_N",       "T_Gold_Bullion_ORM",       1.6, (1.12, 0.96, 0.45), 0.55, 0.95, (0.38, 0.28, 0.04)),
        "MI_Mat_Plate_White":       ("T_Med_Polymer_D",        "T_Med_Polymer_N",        "T_Med_Polymer_ORM",        1.6, (1.02, 1.04, 1.03), 0.00, 1.08, (0.10, 0.12, 0.11)),
        "MI_Mat_Cross_Green":       ("T_Med_Polymer_D",        "T_Med_Polymer_N",        "T_Med_Polymer_ORM",        1.8, (0.18, 0.96, 0.36), 0.00, 0.92, (0.28, 1.65, 0.48)),
        "MI_Mat_Shield_Blue":       ("T_Shield_Hex_D",         "T_Shield_Hex_N",         "T_Shield_Hex_ORM",         1.2, (0.85, 1.08, 1.20), 0.65, 0.90, (0.18, 0.88, 1.55)),
        "MI_Mat_Shield_Rim":        ("T_Wpn_SteelWorn_D",      "T_Wpn_SteelWorn_N",      "T_Wpn_SteelWorn_ORM",      1.4, (1.05, 1.08, 1.14), 0.82, 0.94, (0.0, 0.0, 0.0)),
        "MI_Mat_Scope_Lens":        ("T_Med_Polymer_D",        "T_Med_Polymer_N",        "T_Med_Polymer_ORM",        1.6, (0.08, 0.14, 0.18), 0.15, 0.45, (0.02, 0.06, 0.09)),
        "MI_Mat_BioTank_Glow":      ("T_Shield_Hex_D",         "T_Shield_Hex_N",         "T_Shield_Hex_ORM",         1.4, (0.28, 1.15, 0.85), 0.35, 0.82, (0.22, 1.65, 0.95)),
        "MI_Mat_Skin_Tactical":     ("T_Skin_Glove_D",         "T_Skin_Glove_N",         "T_Skin_Glove_ORM",         2.2, (0.68, 0.68, 0.74), 0.00, 1.32, (0.0, 0.0, 0.0)),
        "MI_Mat_Barrel_Rust":       ("T_Boss_Rust_D",          "T_Boss_Rust_N",          "T_Boss_Rust_ORM",          1.4, (0.95, 0.82, 0.78), 0.35, 1.14, (0.0, 0.0, 0.0)),
        "MI_Mat_Hazard_Yellow":     ("T_Hazard_Stripe_D",      "T_Hazard_Stripe_N",      "T_Hazard_Stripe_ORM",      1.0, (1.04, 1.00, 0.92), 0.10, 1.12, (0.0, 0.0, 0.0)),
        "MI_Mat_Hazard_Black":      ("T_Wpn_Polymer_D",        "T_Wpn_Polymer_N",        "T_Wpn_Polymer_ORM",        1.8, (0.42, 0.42, 0.45), 0.00, 1.22, (0.0, 0.0, 0.0)),
        "MI_Mat_Door_Bolt":         ("T_Wpn_SteelWorn_D",      "T_Wpn_SteelWorn_N",      "T_Wpn_SteelWorn_ORM",      1.6, (1.05, 1.06, 1.10), 0.80, 0.95, (0.0, 0.0, 0.0)),
        "MI_Mat_Door_Stencil":      ("T_Hazard_Stripe_D",      "T_Hazard_Stripe_N",      "T_Hazard_Stripe_ORM",      1.2, (1.00, 0.96, 0.86), 0.05, 1.15, (0.0, 0.0, 0.0)),
        "MI_Mat_Crate_Pad":         ("T_Leather_Tactical_D",   "T_Leather_Tactical_N",   "T_Leather_Tactical_ORM",   2.0, (0.32, 0.30, 0.34), 0.00, 1.35, (0.0, 0.0, 0.0)),
        "MI_Mat_Blood_Dark":        ("T_Blood_Visceral_D",     "T_Blood_Visceral_N",     "T_Blood_Visceral_ORM",     1.6, (0.78, 0.18, 0.18), 0.00, 2.45, (0.0, 0.0, 0.0)),
        "MI_Mat_FX_BulletTracer":   ("T_FX_Ballistic_D",       "T_FX_Ballistic_N",       "T_FX_Ballistic_ORM",       1.2, (1.15, 1.02, 0.78), 1.00, 0.65, (3.40, 2.20, 0.68)),
        "MI_Mat_FX_MuzzleFlash":    ("T_FX_Ballistic_D",       "T_FX_Ballistic_N",       "T_FX_Ballistic_ORM",       1.2, (1.20, 0.95, 0.55), 0.40, 0.60, (5.20, 2.60, 0.60)),
        "MI_Mat_FX_ImpactSpark":    ("T_FX_Ballistic_D",       "T_FX_Ballistic_N",       "T_FX_Ballistic_ORM",       1.4, (1.20, 1.00, 0.60), 0.80, 0.55, (4.40, 2.75, 0.72)),
        "MI_FX_HealthBar":          ("T_UI_EnemyBar_D",        "T_UI_EnemyBar_N",        "T_UI_EnemyBar_ORM",        1.0, (0.18, 0.98, 0.42), 0.50, 0.75, (0.28, 1.75, 0.58)),
        "MI_Mat_FX_HealthBar":      ("T_UI_EnemyBar_D",        "T_UI_EnemyBar_N",        "T_UI_EnemyBar_ORM",        1.0, (0.18, 0.98, 0.42), 0.50, 0.75, (0.28, 1.75, 0.58)),
        # Fase 3: Decals 2K (balas, hollin), Humo/Vapor volumetrico, Brasas de Reactor y Props Narrativos
        "MI_Mat_Decal_BulletHole":  ("T_Decal_BulletHole_D",   "T_Decal_BulletHole_N",   "T_Decal_BulletHole_ORM",   1.0, (1.00, 1.00, 1.00), 1.00, 1.00, (0.0, 0.0, 0.0)),
        "MI_Mat_Decal_Scorch":      ("T_Decal_Scorch_D",       "T_Decal_Scorch_N",       "T_Decal_Scorch_ORM",       1.0, (1.00, 1.00, 1.00), 1.00, 1.00, (0.10, 0.02, 0.005)),
        "MI_Mat_FX_Smoke":          ("T_FX_SmokeWisp_D",       "T_FX_SmokeWisp_N",       "T_FX_SmokeWisp_ORM",       1.2, (0.78, 0.82, 0.86), 0.08, 1.05, (0.04, 0.045, 0.05)),
        "MI_Mat_FX_Ember":          ("T_FX_Ballistic_D",       "T_FX_Ballistic_N",       "T_FX_Ballistic_ORM",       1.4, (1.18, 0.46, 0.12), 0.20, 0.55, (4.80, 1.45, 0.22)),
        "MI_Mat_Lamp_Red":          ("T_Med_Polymer_D",        "T_Med_Polymer_N",        "T_Med_Polymer_ORM",        1.6, (0.94, 0.14, 0.10), 0.25, 0.72, (0.35, 0.03, 0.02)),
        "MI_Mat_Crate_Glow":        ("T_Shield_Hex_D",         "T_Shield_Hex_N",         "T_Shield_Hex_ORM",         1.4, (1.10, 0.76, 0.20), 0.50, 0.68, (1.85, 1.05, 0.18)),
    }

    if not only_v7_room_mis:
        # Crear solo MIs faltantes de Blender v3 (sin recompilar MIs ya existentes innecesariamente)
        mat_specs = v2_setup._load_blender_mat_specs()
        for mkey, spec in mat_specs.items():
            mi_name = f"MI_{mkey}"
            if mi_name in textured_actor_mis:
                continue
            if eal.does_asset_exist(f"/Game/Materials/{mi_name}"):
                continue
            col = tuple(spec["color"])
            em = tuple(spec.get("emissive", [0.0, 0.0, 0.0]))
            es = float(spec.get("emissive_strength", 0.0))
            em_final = (em[0] * es, em[1] * es, em[2] * es) if es > 0.0 else (0.0, 0.0, 0.0)
            mi_new = v2_setup._get_or_update_mi_fast("/Game/Materials", mi_name, pbr_mat, col, spec["metallic"], spec["roughness"], em_final)
            if mi_new:
                eal.save_loaded_asset(mi_new)

        for mi_name, (td_k, tn_k, torm_k, uvs, tint_v, met_v, rgh_v, em_v) in textured_actor_mis.items():
            mi = eal.load_asset(f"/Game/Materials/{mi_name}")
            if not mi:
                mi = asset_tools.create_asset(mi_name, "/Game/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            _set_mi_parent_if_needed(mi, ta_mat)
            td = eal.load_asset(f"/Game/Textures/{td_k}")
            tn = eal.load_asset(f"/Game/Textures/{tn_k}")
            to = eal.load_asset(f"/Game/Textures/{torm_k}")
            if td:
                mel.set_material_instance_texture_parameter_value(mi, "AlbedoTex", td)
            if tn:
                mel.set_material_instance_texture_parameter_value(mi, "NormalTex", tn)
            if to:
                mel.set_material_instance_texture_parameter_value(mi, "ORMTex", to)
            mel.set_material_instance_scalar_parameter_value(mi, "UVScale", float(uvs))
            mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(tint_v[0], tint_v[1], tint_v[2], 1.0))
            mel.set_material_instance_scalar_parameter_value(mi, "Metallic", float(met_v))
            mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(rgh_v))
            mel.set_material_instance_vector_parameter_value(mi, "EmissiveColor", unreal.LinearColor(em_v[0], em_v[1], em_v[2], 1.0))
            eal.save_loaded_asset(mi)

        # Acentos emisivos sutiles de enemigos (ojos brillantes en oscuridad + nucleo/visera del Jefe modulables por fase)
        for em_mi_name, em_bc, em_met, em_rgh, em_glow in [
            ("MI_Mat_Zombie_Eye", (1.00, 0.78, 0.36, 1.0), 0.02, 0.24, (1.65, 1.12, 0.42)),
            ("MI_Mat_Boss_Core",  (1.00, 0.18, 0.08, 1.0), 0.08, 0.20, (2.40, 0.32, 0.12)),
            ("MI_Mat_Boss_Visor", (1.00, 0.32, 0.12, 1.0), 0.10, 0.18, (2.80, 0.55, 0.16)),
        ]:
            emi = v2_setup._get_or_update_mi_fast("/Game/Materials", em_mi_name, pbr_mat, em_bc, em_met, em_rgh, em_glow)
            if emi:
                eal.save_loaded_asset(emi)

    # Instancias tematicas por sala con mapas PBR escaneados 2048x2048 (Albedo + Normal + ORM triplanar)
    themed_world = {
        "MI_Floor_HouseWood":     ("T_House_WoodFloor_D",   "T_House_WoodFloor_N",   "T_House_WoodFloor_ORM",   260.0, (0.86, 0.80, 0.74), 1.00, 0.95),
        "MI_Wall_HousePlaster":   ("T_House_WallPlaster_D", "T_House_WallPlaster_N", "T_House_WallPlaster_ORM", 300.0, (0.82, 0.80, 0.74), 1.00, 1.00),
        "MI_Ceiling_HouseWood":   ("T_House_WoodRoof_D",    "T_House_WoodRoof_N",    "T_House_WoodRoof_ORM",    280.0, (0.76, 0.70, 0.64), 1.00, 1.00),
        "MI_Floor_Warehouse":     ("T_Floor_Concrete_D",    "T_Floor_Concrete_N",    "T_Floor_Concrete_ORM",    340.0, (0.94, 0.90, 0.84), 1.00, 0.95),
        "MI_Wall_Warehouse":      ("T_Wall_Concrete_D",     "T_Wall_Concrete_N",     "T_Wall_Concrete_ORM",     360.0, (0.98, 0.92, 0.84), 1.00, 1.00),
        "MI_Floor_BioLab":        ("T_Lab_CleanFloor_D",    "T_Lab_CleanFloor_N",    "T_Lab_CleanFloor_ORM",    280.0, (0.94, 1.06, 1.02), 1.00, 0.88),
        "MI_Wall_BioLab":         ("T_Lab_PanelWall_D",     "T_Lab_PanelWall_N",     "T_Lab_PanelWall_ORM",     320.0, (0.88, 1.06, 1.02), 1.00, 0.92),
        "MI_Floor_LabClean":      ("T_Lab_CleanFloor_D",    "T_Lab_CleanFloor_N",    "T_Lab_CleanFloor_ORM",    280.0, (1.00, 1.08, 1.06), 1.00, 0.85),
        "MI_Wall_LabClean":       ("T_Lab_PanelWall_D",     "T_Lab_PanelWall_N",     "T_Lab_PanelWall_ORM",     320.0, (0.98, 1.06, 1.04), 1.00, 0.90),
        "MI_Ceiling_Lab":         ("T_Ceiling_Panel_D",     "T_Ceiling_Panel_N",     "T_Ceiling_Panel_ORM",     340.0, (0.92, 1.06, 1.04), 0.85, 0.95),
        "MI_Floor_Turbine":       ("T_Floor_Metal_D",       "T_Floor_Metal_N",       "T_Floor_Metal_ORM",       300.0, (0.92, 0.95, 1.00), 1.00, 0.92),
        "MI_Wall_Turbine":        ("T_Wall_Concrete_D",     "T_Wall_Concrete_N",     "T_Wall_Concrete_ORM",     360.0, (0.88, 0.82, 0.78), 1.00, 0.98),
        "MI_Ceiling_Turbine":     ("T_Ceiling_Panel_D",     "T_Ceiling_Panel_N",     "T_Ceiling_Panel_ORM",     360.0, (0.84, 0.86, 0.90), 0.95, 0.95),
        "MI_Wall_BossArena":      ("T_Reactor_Wall_D",      "T_Reactor_Wall_N",      "T_Reactor_Wall_ORM",      360.0, (1.02, 0.88, 0.86), 1.00, 0.95),
        "MI_Floor_BossReactor":   ("T_Reactor_Floor_D",     "T_Reactor_Floor_N",     "T_Reactor_Floor_ORM",     340.0, (1.08, 0.98, 0.98), 1.00, 0.90),
        "MI_Wall_BossReactor":    ("T_Reactor_Wall_D",      "T_Reactor_Wall_N",      "T_Reactor_Wall_ORM",      360.0, (1.06, 0.96, 0.96), 1.00, 0.92),
        "MI_Ceiling_BossReactor": ("T_Ceiling_Panel_D",     "T_Ceiling_Panel_N",     "T_Ceiling_Panel_ORM",     380.0, (0.72, 0.66, 0.72), 1.00, 0.92),
        "MI_BossArena_Pillar":    ("T_Reactor_Wall_D",      "T_Reactor_Wall_N",      "T_Reactor_Wall_ORM",      280.0, (1.08, 0.90, 0.90), 1.00, 0.90),
    }
    v7_only_keys = {"MI_Floor_HouseWood", "MI_Wall_HousePlaster", "MI_Ceiling_HouseWood", "MI_Floor_LabClean", "MI_Wall_LabClean"}
    for mi_name, (td_k, tn_k, to_k, tile_v, tint_v, met_v, rgh_v) in themed_world.items():
        if only_v7_room_mis and mi_name not in v7_only_keys:
            continue
        mi = eal.load_asset(f"/Game/Materials/{mi_name}")
        if not mi:
            mi = asset_tools.create_asset(mi_name, "/Game/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        _set_mi_parent_if_needed(mi, w_mat)
        td = eal.load_asset(f"/Game/Textures/{td_k}")
        tn = eal.load_asset(f"/Game/Textures/{tn_k}")
        to = eal.load_asset(f"/Game/Textures/{to_k}")
        if td:
            mel.set_material_instance_texture_parameter_value(mi, "AlbedoTex", td)
        if tn:
            mel.set_material_instance_texture_parameter_value(mi, "NormalTex", tn)
        if to:
            mel.set_material_instance_texture_parameter_value(mi, "ORMTex", to)
        mel.set_material_instance_scalar_parameter_value(mi, "TileSizeCM", float(tile_v))
        mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(tint_v[0], tint_v[1], tint_v[2], 1.0))
        mel.set_material_instance_scalar_parameter_value(mi, "Metallic", float(met_v))
        mel.set_material_instance_scalar_parameter_value(mi, "Roughness", float(rgh_v))
        eal.save_loaded_asset(mi)

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn(f"[step_v3_materials] {len(themed_world)} materiales 2K PBR de sala + {len(textured_actor_mis)} slots texturizados guardados.")


def step_v3_models(batch_idx=0, zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    importlib.reload(v2_setup)
    if batch_idx == 1:
        v2_setup.step_models(V3_WEAPON_MODELS + V3_ENEMY_MODELS, zlog_fn=zlog_fn)
    elif batch_idx == 2:
        v2_setup.step_models(V3_PROP_MODELS + V4_FX_ARENA_MODELS, zlog_fn=zlog_fn)
    elif batch_idx == 3:
        v2_setup.step_models(V4_FX_ARENA_MODELS, zlog_fn=zlog_fn)
    elif batch_idx == 4:
        v2_setup.step_models(V5_WEAPON_MODELS, zlog_fn=zlog_fn)
    elif batch_idx == 5:
        v2_setup.step_models(V6_VARIANT_BOSS_ARCH_MODELS, zlog_fn=zlog_fn)
    elif batch_idx == 6:
        v2_setup.step_models(V7_ROOM_SHAPE_MODELS, zlog_fn=zlog_fn)
    elif batch_idx == 7:
        v2_setup.step_models(V8_HORROR_PROP_MODELS, zlog_fn=zlog_fn)
    else:
        v2_setup.step_models(V3_WEAPON_MODELS + V3_ENEMY_MODELS, zlog_fn=zlog_fn)
        v2_setup.step_models(V3_PROP_MODELS + V4_FX_ARENA_MODELS + V6_VARIANT_BOSS_ARCH_MODELS + V7_ROOM_SHAPE_MODELS + V8_HORROR_PROP_MODELS, zlog_fn=zlog_fn)


def step_v7_gameplay_blueprints(zlog_fn=None):
    """Crea Blueprints dedicados y explicables en el Editor: BP_FlickerLight, BP_MenuDioramaCamera y BP_RoomIdentityMarker."""
    zlog_fn = zlog_fn or unreal.log
    bu.ensure_directory("/Game/Blueprints/FX")
    bu.ensure_directory("/Game/Blueprints/Core")

    # 1. BP_FlickerLight: Lampara de terror con parpadeo sutil sin sombras (costo GPU minimo)
    bp_fl = v2_setup._recreate_clean_bp("/Game/Blueprints/FX", "BP_FlickerLight", unreal.Actor)
    r_fl = bu.get_root_handle(bp_fl)
    sm_lamp = eal.load_asset("/Game/Models/SM_Prop_CeilingLamp")
    _, m_fl = bu.add_component_to_blueprint(bp_fl, unreal.StaticMeshComponent, "LampHousingMesh", r_fl)
    if m_fl:
        m_fl.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        if sm_lamp:
            m_fl.set_editor_property("static_mesh", sm_lamp)
        m_fl.set_collision_profile_name("NoCollision")
        m_fl.set_editor_property("cast_shadow", False)
    _, p_fl = bu.add_component_to_blueprint(bp_fl, unreal.PointLightComponent, "FlickerPointLight", r_fl)
    if p_fl:
        p_fl.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        p_fl.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -55.0))
        p_fl.set_editor_property("intensity", 5.2)
        p_fl.set_editor_property("attenuation_radius", 1250.0)
        p_fl.set_editor_property("use_inverse_squared_falloff", False)
        p_fl.set_editor_property("light_falloff_exponent", 1.15)
        p_fl.set_editor_property("light_color", unreal.Color(r=255, g=196, b=120, a=255))
        p_fl.set_editor_property("cast_shadows", False)
    cdo_fl = unreal.get_default_object(bp_fl.generated_class())
    cdo_fl.set_editor_property("tags", [unreal.Name("ZompickFlickerLight")])
    bu.compile_and_save_bp(bp_fl)

    # 2. BP_MenuDioramaCamera: Camara 3D en vivo para el fondo del Menu Principal apuntando al Jefe Final OMEGA-09
    bp_mc = v2_setup._recreate_clean_bp("/Game/Blueprints/Core", "BP_MenuDioramaCamera", unreal.CameraActor)
    cdo_mc = unreal.get_default_object(bp_mc.generated_class())
    try:
        cam_c = cdo_mc.get_editor_property("camera_component")
        if cam_c:
            cam_c.set_editor_property("field_of_view", 66.0)
            cam_c.set_editor_property("constrain_aspect_ratio", False)
    except Exception:
        pass
    cdo_mc.set_editor_property("tags", [unreal.Name("ZompickMenuDioramaCamera")])
    bu.compile_and_save_bp(bp_mc)

    # 3. BP_RoomIdentityMarker: Marcador Blueprint por sala (visible en Editor para exposicion, oculto en juego)
    bp_rm = v2_setup._recreate_clean_bp("/Game/Blueprints/Core", "BP_RoomIdentityMarker", unreal.Actor)
    r_rm = bu.get_root_handle(bp_rm)
    _, tr_rm = bu.add_component_to_blueprint(bp_rm, unreal.TextRenderComponent, "RoomInfoLabel", r_rm)
    if tr_rm:
        tr_rm.set_text(unreal.Text("SECTOR"))
        tr_rm.set_editor_property("world_size", 28.0)
        tr_rm.set_editor_property("hidden_in_game", True)
        tr_rm.set_editor_property("cast_shadow", False)
    cdo_rm = unreal.get_default_object(bp_rm.generated_class())
    cdo_rm.set_editor_property("tags", [unreal.Name("ZompickRoomMarker")])
    bu.compile_and_save_bp(bp_rm)

    # 4. BP_HorrorAlarmBeacon: Baliza de emergencia roja pulsante de terror (sin sombras, explicable en Editor)
    bp_hb = v2_setup._recreate_clean_bp("/Game/Blueprints/FX", "BP_HorrorAlarmBeacon", unreal.Actor)
    r_hb = bu.get_root_handle(bp_hb)
    sm_panel = eal.load_asset("/Game/Models/SM_Prop_WallPanelLight")
    _, m_hb = bu.add_component_to_blueprint(bp_hb, unreal.StaticMeshComponent, "BeaconHousingMesh", r_hb)
    if m_hb:
        m_hb.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        if sm_panel:
            m_hb.set_editor_property("static_mesh", sm_panel)
        m_hb.set_collision_profile_name("NoCollision")
        m_hb.set_editor_property("cast_shadow", False)
    _, p_hb = bu.add_component_to_blueprint(bp_hb, unreal.PointLightComponent, "AlarmBeaconLight", r_hb)
    if p_hb:
        p_hb.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        p_hb.set_editor_property("relative_location", unreal.Vector(28.0, 0.0, 0.0))
        p_hb.set_editor_property("intensity", 4.6)
        p_hb.set_editor_property("attenuation_radius", 920.0)
        p_hb.set_editor_property("use_inverse_squared_falloff", False)
        p_hb.set_editor_property("light_falloff_exponent", 1.25)
        p_hb.set_editor_property("light_color", unreal.Color(r=255, g=34, b=24, a=255))
        p_hb.set_editor_property("cast_shadows", False)
    cdo_hb = unreal.get_default_object(bp_hb.generated_class())
    cdo_hb.set_editor_property("tags", [unreal.Name("ZompickHorrorBeacon")])
    bu.compile_and_save_bp(bp_hb)

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn("[step_v7_gameplay_blueprints] BP_FlickerLight, BP_MenuDioramaCamera, BP_RoomIdentityMarker y BP_HorrorAlarmBeacon compilados.")


def step_v4_fx_blueprint(zlog_fn=None):
    """Construye BP_ExplosionFX con nucleo volumetrico, anillo de choque, esquirlas y flash de luz."""
    zlog_fn = zlog_fn or unreal.log
    bu.ensure_directory("/Game/Blueprints/FX")
    bp_fx = v2_setup._recreate_clean_bp("/Game/Blueprints/FX", "BP_ExplosionFX", unreal.Actor)
    rx = bu.get_root_handle(bp_fx)
    sm_core = eal.load_asset("/Game/Models/SM_FX_Fireball")
    sm_ring = eal.load_asset("/Game/Models/SM_FX_ShockwaveRing")
    sm_deb  = eal.load_asset("/Game/Models/SM_FX_Debris")

    for cname, sm_obj in [
        ("FX_CoreMesh", sm_core),
        ("FX_RingMesh", sm_ring),
        ("FX_DebrisA",  sm_deb),
        ("FX_DebrisB",  sm_deb),
        ("FX_DebrisC",  sm_deb),
        ("FX_DebrisD",  sm_deb),
    ]:
        _, comp = bu.add_component_to_blueprint(bp_fx, unreal.StaticMeshComponent, cname, rx)
        if comp:
            comp.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            if sm_obj:
                comp.set_editor_property("static_mesh", sm_obj)
            comp.set_collision_profile_name("NoCollision")
            comp.set_editor_property("cast_shadow", False)

    _, fl = bu.add_component_to_blueprint(bp_fx, unreal.PointLightComponent, "FX_FlashLight", rx)
    if fl:
        fl.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        fl.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 40.0))
        fl.set_editor_property("intensity", 0.0)
        fl.set_editor_property("attenuation_radius", 680.0)
        fl.set_editor_property("use_inverse_squared_falloff", False)
        fl.set_editor_property("light_falloff_exponent", 1.2)
        fl.set_editor_property("light_color", unreal.Color(r=255, g=150, b=52, a=255))
        fl.set_editor_property("cast_shadows", False)

    cdo_fx = unreal.get_default_object(bp_fx.generated_class())
    cdo_fx.set_editor_property("initial_life_span", 0.0)
    bu.compile_and_save_bp(bp_fx)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn("[step_v4_fx_blueprint] /Game/Blueprints/FX/BP_ExplosionFX compilado y guardado.")


def _attach_enemy_hp_bar(bp_enemy, root_h, z_height):
    cube_sm = eal.load_asset("/Engine/BasicShapes/Cube")
    mi_blk = eal.load_asset("/Game/Materials/MI_Mat_Black_Matte")
    mi_hp = eal.load_asset("/Game/Materials/MI_FX_HealthBar") or eal.load_asset("/Game/Materials/MI_Door_Lamp_Green")
    bb_h, bb_c = bu.add_component_to_blueprint(bp_enemy, unreal.SceneComponent, "EnemyHPBillboard", root_h)
    if bb_c:
        bb_c.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, z_height))
    parent_h = bb_h if bb_h is not None else root_h
    _, bg_c = bu.add_component_to_blueprint(bp_enemy, unreal.StaticMeshComponent, "EnemyHPBarBg", parent_h)
    if bg_c:
        bg_c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        if cube_sm:
            bg_c.set_editor_property("static_mesh", cube_sm)
        if mi_blk:
            bg_c.set_material(0, mi_blk)
        bg_c.set_editor_property("relative_scale3d", unreal.Vector(0.012, 0.44, 0.048))
        bg_c.set_collision_profile_name("NoCollision")
        bg_c.set_editor_property("cast_shadow", False)
    _, fl_c = bu.add_component_to_blueprint(bp_enemy, unreal.StaticMeshComponent, "EnemyHPBarFill", parent_h)
    if fl_c:
        fl_c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        if cube_sm:
            fl_c.set_editor_property("static_mesh", cube_sm)
        if mi_hp:
            fl_c.set_material(0, mi_hp)
        fl_c.set_editor_property("relative_location", unreal.Vector(0.9, 0.0, 0.0))
        fl_c.set_editor_property("relative_scale3d", unreal.Vector(0.016, 0.40, 0.030))
        fl_c.set_collision_profile_name("NoCollision")
        fl_c.set_editor_property("cast_shadow", False)
    _, tx_c = bu.add_component_to_blueprint(bp_enemy, unreal.TextRenderComponent, "EnemyHPText", parent_h)
    if tx_c:
        tx_c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        tx_c.set_editor_property("relative_location", unreal.Vector(2.2, 0.0, 4.5))
        tx_c.set_text(unreal.Text("100 HP"))
        tx_c.set_editor_property("world_size", 10.5)
        try:
            tx_c.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER)
            tx_c.set_editor_property("vertical_alignment", unreal.VerticalTextAligment.EVRTA_TEXT_BOTTOM)
        except Exception:
            pass
        tx_c.set_text_render_color(unreal.Color(r=255, g=248, b=170, a=255))
        tx_c.set_editor_property("cast_shadow", False)


def step_v3_zombie_blueprints(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    def lm(n):
        return eal.load_asset(f"/Game/Models/{n}")

    def _build_zombie_variant_bp(bp_name, cap_r, cap_hh, body_sm, head_sm, head_loc, arml_sm, arml_loc, armr_sm, armr_loc, hp_z):
        bp_z = v2_setup._recreate_clean_bp("/Game/Blueprints/Enemies", bp_name, unreal.Character)
        zr = bu.get_root_handle(bp_z)
        cdo_z = unreal.get_default_object(bp_z.generated_class())
        cap = cdo_z.get_editor_property("capsule_component")
        if cap:
            cap.set_editor_property("capsule_radius", float(cap_r))
            cap.set_editor_property("capsule_half_height", float(cap_hh))
            cap.set_collision_profile_name("OverlapAllDynamic")
        cmc = cdo_z.get_editor_property("character_movement")
        if cmc:
            cmc.set_editor_property("gravity_scale", 0.0)
            cmc.set_editor_property("max_walk_speed", 220.0)
            cmc.set_editor_property("default_land_movement_mode", unreal.MovementMode.MOVE_NONE)
            cmc.set_editor_property("default_water_movement_mode", unreal.MovementMode.MOVE_NONE)
        skm = cdo_z.get_editor_property("mesh")
        if skm:
            skm.set_editor_property("skeletal_mesh_asset", None)
            skm.set_editor_property("visible", False)
            skm.set_editor_property("hidden_in_game", True)

        body_h, body_c = bu.add_component_to_blueprint(bp_z, unreal.StaticMeshComponent, "EnemyVisualMesh_BlenderReady", zr)
        if body_c:
            body_c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            body_c.set_editor_property("static_mesh", lm(body_sm))
            body_c.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -float(cap_hh)))
            body_c.set_collision_profile_name("NoCollision")
            body_c.set_editor_property("cast_shadow", True)

        parent_for_limbs = body_h if body_h is not None else zr
        for cname, smname, cloc in [
            ("ZombieHeadMesh", head_sm, head_loc),
            ("ZombieArmL",     arml_sm, arml_loc),
            ("ZombieArmR",     armr_sm, armr_loc),
        ]:
            _, limb = bu.add_component_to_blueprint(bp_z, unreal.StaticMeshComponent, cname, parent_for_limbs)
            if limb:
                limb.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
                limb.set_editor_property("static_mesh", lm(smname))
                limb.set_editor_property("relative_location", unreal.Vector(*cloc))
                limb.set_collision_profile_name("NoCollision")
                limb.set_editor_property("cast_shadow", True)
        _attach_enemy_hp_bar(bp_z, zr, float(hp_z))
        unreal.BlueprintEditorLibrary.compile_blueprint(bp_z)
        return bp_z

    # 1. Variantes de Zombis articulados con la MISMA MaxWalkSpeed base (220.0)
    _build_zombie_variant_bp(
        "BP_ZombieSlow", 34.0, 88.0,
        "SM_Zombie_Body", "SM_Zombie_Head", (10.0, 0.0, 144.0),
        "SM_Zombie_ArmL", (8.0, -23.0, 136.0),
        "SM_Zombie_ArmR", (8.0,  23.0, 136.0), 124.0,
    )
    _build_zombie_variant_bp(
        "BP_ZombieFat", 48.0, 92.0,
        "SM_ZombieFat_Body", "SM_ZombieFat_Head", (12.0, 0.0, 146.0),
        "SM_ZombieFat_ArmL", (8.0, -33.0, 138.0),
        "SM_ZombieFat_ArmR", (8.0,  33.0, 138.0), 132.0,
    )
    _build_zombie_variant_bp(
        "BP_ZombieDwarf", 26.0, 56.0,
        "SM_ZombieDwarf_Body", "SM_ZombieDwarf_Head", (9.0, 0.0, 82.0),
        "SM_ZombieDwarf_ArmL", (6.0, -18.0, 78.0),
        "SM_ZombieDwarf_ArmR", (6.0,  18.0, 78.0), 78.0,
    )

    # 2. BP_BeastFast articulado (Body + Head!)
    bp_b = v2_setup._recreate_clean_bp("/Game/Blueprints/Enemies", "BP_BeastFast", unreal.Character)
    br = bu.get_root_handle(bp_b)
    cdo_b = unreal.get_default_object(bp_b.generated_class())
    bcap = cdo_b.get_editor_property("capsule_component")
    if bcap:
        bcap.set_editor_property("capsule_radius", 34.0)
        bcap.set_editor_property("capsule_half_height", 88.0)
        bcap.set_collision_profile_name("OverlapAllDynamic")
    bcmc = cdo_b.get_editor_property("character_movement")
    if bcmc:
        bcmc.set_editor_property("gravity_scale", 0.0)
        bcmc.set_editor_property("default_land_movement_mode", unreal.MovementMode.MOVE_NONE)
        bcmc.set_editor_property("default_water_movement_mode", unreal.MovementMode.MOVE_NONE)
    bskm = cdo_b.get_editor_property("mesh")
    if bskm:
        bskm.set_editor_property("skeletal_mesh_asset", None)
        bskm.set_editor_property("visible", False)
        bskm.set_editor_property("hidden_in_game", True)

    bbody_h, bbody_c = bu.add_component_to_blueprint(bp_b, unreal.StaticMeshComponent, "EnemyVisualMesh_BlenderReady", br)
    if bbody_c:
        bbody_c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        bbody_c.set_editor_property("static_mesh", lm("SM_Beast_Body"))
        bbody_c.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -88.0))
        bbody_c.set_collision_profile_name("NoCollision")
        bbody_c.set_editor_property("cast_shadow", True)

    _, bhead = bu.add_component_to_blueprint(bp_b, unreal.StaticMeshComponent, "BeastHeadMesh", bbody_h if bbody_h else br)
    if bhead:
        bhead.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        bhead.set_editor_property("static_mesh", lm("SM_Beast_Head"))
        bhead.set_editor_property("relative_location", unreal.Vector(38.0, 0.0, 62.0))
        bhead.set_collision_profile_name("NoCollision")
        bhead.set_editor_property("cast_shadow", True)
    _attach_enemy_hp_bar(bp_b, br, 78.0)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp_b)

    # 3. BP_FinalBoss OMEGA-09 articulado en 4 piezas + Aura de Frenesi Fase 3 + Luz de Aura
    bp_boss = v2_setup._recreate_clean_bp("/Game/Blueprints/Enemies", "BP_FinalBoss", unreal.Character)
    boss_r = bu.get_root_handle(bp_boss)
    cdo_boss = unreal.get_default_object(bp_boss.generated_class())
    boss_cap = cdo_boss.get_editor_property("capsule_component")
    if boss_cap:
        boss_cap.set_editor_property("capsule_radius", 62.0)
        boss_cap.set_editor_property("capsule_half_height", 150.0)
        boss_cap.set_collision_profile_name("OverlapAllDynamic")
    boss_cmc = cdo_boss.get_editor_property("character_movement")
    if boss_cmc:
        boss_cmc.set_editor_property("gravity_scale", 0.0)
        boss_cmc.set_editor_property("max_walk_speed", 390.0)
        boss_cmc.set_editor_property("default_land_movement_mode", unreal.MovementMode.MOVE_NONE)
        boss_cmc.set_editor_property("default_water_movement_mode", unreal.MovementMode.MOVE_NONE)
    boss_skm = cdo_boss.get_editor_property("mesh")
    if boss_skm:
        boss_skm.set_editor_property("skeletal_mesh_asset", None)
        boss_skm.set_editor_property("visible", False)
        boss_skm.set_editor_property("hidden_in_game", True)

    boss_body_h, boss_body_c = bu.add_component_to_blueprint(bp_boss, unreal.StaticMeshComponent, "BossVisualMesh_BlenderReady", boss_r)
    if boss_body_c:
        boss_body_c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        boss_body_c.set_editor_property("static_mesh", lm("SM_Boss_Body") or lm("SM_FinalBoss"))
        boss_body_c.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -150.0))
        boss_body_c.set_collision_profile_name("NoCollision")
        boss_body_c.set_editor_property("cast_shadow", True)

    boss_parent = boss_body_h if boss_body_h is not None else boss_r
    for b_cname, b_smname, b_loc in [
        ("BossHeadMesh", "SM_Boss_Head", (6.0, 0.0, 238.0)),
        ("BossArmL",     "SM_Boss_ArmL", (2.0, -56.0, 222.0)),
        ("BossArmR",     "SM_Boss_ArmR", (2.0,  56.0, 222.0)),
    ]:
        _, blimb = bu.add_component_to_blueprint(bp_boss, unreal.StaticMeshComponent, b_cname, boss_parent)
        if blimb:
            blimb.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            blimb.set_editor_property("static_mesh", lm(b_smname))
            blimb.set_editor_property("relative_location", unreal.Vector(*b_loc))
            blimb.set_collision_profile_name("NoCollision")
            blimb.set_editor_property("cast_shadow", True)

    _, baura = bu.add_component_to_blueprint(bp_boss, unreal.StaticMeshComponent, "BossFrenzyAuraMesh", boss_parent)
    if baura:
        baura.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        baura.set_editor_property("static_mesh", lm("SM_Boss_FrenzyAura"))
        baura.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 165.0))
        baura.set_collision_profile_name("NoCollision")
        baura.set_editor_property("cast_shadow", False)
        baura.set_editor_property("visible", False)
        baura.set_editor_property("hidden_in_game", True)

    _, cba = bu.add_component_to_blueprint(bp_boss, unreal.PointLightComponent, "BossAuraLight", boss_r)
    if cba:
        cba.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        cba.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, 130.0))
        cba.set_editor_property("intensity", 1200.0)
        cba.set_editor_property("attenuation_radius", 560.0)
        cba.set_editor_property("light_color", unreal.Color(r=255, g=65, b=45, a=255))
        cba.set_editor_property("cast_shadows", False)

    unreal.BlueprintEditorLibrary.compile_blueprint(bp_boss)

    step_aaa_boss_projectile_blueprints(zlog_fn=zlog_fn)

    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn("[step_v3_zombie_blueprints] BP_ZombieSlow, BP_ZombieFat, BP_ZombieDwarf, BP_BeastFast, BP_FinalBoss y proyectiles AAA compilados.")


def step_aaa_boss_projectile_blueprints(zlog_fn=None):
    """Reconstruye BP_BossProjectile (SM_Boss_OrbProjectile) y crea BP_BossMortarBomb (SM_Boss_MortarBomb) con PBR 2K."""
    zlog_fn = zlog_fn or unreal.log
    bu.ensure_directory("/Game/Blueprints/Enemies")
    sm_orb = eal.load_asset("/Game/Models/SM_Boss_OrbProjectile")
    sm_bomb = eal.load_asset("/Game/Models/SM_Boss_MortarBomb")

    # 1. Orbe de Plasma Fundido con Anillos Giroscopicos (BP_BossProjectile)
    bp_orb = v2_setup._recreate_clean_bp("/Game/Blueprints/Enemies", "BP_BossProjectile", unreal.Actor)
    r_orb = bu.get_root_handle(bp_orb)
    h_sph, c_sph = bu.add_component_to_blueprint(bp_orb, unreal.SphereComponent, "BossProjectileCollision", r_orb)
    if c_sph:
        c_sph.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        c_sph.set_editor_property("sphere_radius", 24.0)
        c_sph.set_collision_profile_name("NoCollision")
    _, c_omesh = bu.add_component_to_blueprint(bp_orb, unreal.StaticMeshComponent, "BossProjectileMesh_BlenderReady", h_sph if h_sph else r_orb)
    if c_omesh:
        c_omesh.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        if sm_orb:
            c_omesh.set_editor_property("static_mesh", sm_orb)
        c_omesh.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
        c_omesh.set_collision_profile_name("NoCollision")
        c_omesh.set_editor_property("cast_shadow", False)
    _, c_olight = bu.add_component_to_blueprint(bp_orb, unreal.PointLightComponent, "BossProjectileLight", h_sph if h_sph else r_orb)
    if c_olight:
        c_olight.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        c_olight.set_editor_property("intensity", 2800.0)
        c_olight.set_editor_property("attenuation_radius", 360.0)
        c_olight.set_editor_property("light_color", unreal.Color(r=255, g=88, b=28, a=255))
        c_olight.set_editor_property("cast_shadows", False)
    cdo_orb = unreal.get_default_object(bp_orb.generated_class())
    cdo_orb.set_editor_property("initial_life_span", 0.0)
    cdo_orb.set_editor_property("tags", [unreal.Name("ZompickBossProjectile"), unreal.Name("Damage:22")])
    bu.compile_and_save_bp(bp_orb)

    # 2. Ojiva Termobarica Acorazada con Aletas Estabilizadoras (BP_BossMortarBomb)
    bp_bmb = v2_setup._recreate_clean_bp("/Game/Blueprints/Enemies", "BP_BossMortarBomb", unreal.Actor)
    r_bmb = bu.get_root_handle(bp_bmb)
    _, c_bmesh = bu.add_component_to_blueprint(bp_bmb, unreal.StaticMeshComponent, "BossMortarMesh_BlenderReady", r_bmb)
    if c_bmesh:
        c_bmesh.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        if sm_bomb:
            c_bmesh.set_editor_property("static_mesh", sm_bomb)
        c_bmesh.set_editor_property("relative_scale3d", unreal.Vector(1.30, 1.30, 1.30))
        c_bmesh.set_collision_profile_name("NoCollision")
        c_bmesh.set_editor_property("cast_shadow", False)
    _, c_blight = bu.add_component_to_blueprint(bp_bmb, unreal.PointLightComponent, "BossMortarLight", r_bmb)
    if c_blight:
        c_blight.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        c_blight.set_editor_property("intensity", 3000.0)
        c_blight.set_editor_property("attenuation_radius", 380.0)
        c_blight.set_editor_property("light_color", unreal.Color(r=255, g=64, b=22, a=255))
        c_blight.set_editor_property("cast_shadows", False)
    cdo_bmb = unreal.get_default_object(bp_bmb.generated_class())
    cdo_bmb.set_editor_property("initial_life_span", 0.0)
    cdo_bmb.set_editor_property("tags", [unreal.Name("ZompickBossMortarBomb"), unreal.Name("Damage:32")])
    bu.compile_and_save_bp(bp_bmb)
    zlog_fn("[step_aaa_boss_projectile_blueprints] BP_BossProjectile y BP_BossMortarBomb compilados.")


def step_v3_player_flashlight(zlog_fn=None):
    """Agrega o actualiza la linterna tactica SpotLightComponent en BP_ZompickCharacter."""
    zlog_fn = zlog_fn or unreal.log
    bp_char = eal.load_asset("/Game/Blueprints/Core/BP_ZompickCharacter")
    if not bp_char:
        zlog_fn("[step_v3_player_flashlight] ERROR: no se encontro BP_ZompickCharacter")
        return False

    root_h = bu.get_root_handle(bp_char)
    cam_h, _ = bu.find_subobject_by_class(bp_char, unreal.CameraComponent)
    parent_cam = cam_h if cam_h is not None else root_h

    _, fl = bu.add_component_to_blueprint(bp_char, unreal.SpotLightComponent, "PlayerFlashlight", parent_cam)
    if not fl:
        zlog_fn("[step_v3_player_flashlight] ERROR: no se pudo agregar PlayerFlashlight")
        return False

    fl.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    fl.set_editor_property("relative_location", unreal.Vector(24.0, 12.0, -8.0))
    fl.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=-1.0, yaw=0.0))
    fl.set_editor_property("intensity", 16.0)
    fl.set_editor_property("attenuation_radius", 2500.0)
    fl.set_editor_property("inner_cone_angle", 19.0)
    fl.set_editor_property("outer_cone_angle", 38.0)
    fl.set_editor_property("use_inverse_squared_falloff", False)
    fl.set_editor_property("light_falloff_exponent", 1.0)
    fl.set_editor_property("cast_shadows", False)
    fl.set_editor_property("light_color", unreal.Color(r=232, g=242, b=255, a=255))

    bu.compile_and_save_bp(bp_char)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn("[step_v3_player_flashlight] SpotLightComponent PlayerFlashlight configurada en BP_ZompickCharacter.")
    return True


def _spawn_box(mesh, label, folder, loc, scale, mat, collision="BlockAll", rot=(0.0, 0.0, 0.0)):
    a = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    if not a:
        return None
    a.set_actor_label(label)
    a.set_folder_path(folder)
    smc = a.get_editor_property("static_mesh_component")
    smc.set_editor_property("static_mesh", mesh)
    if mat:
        smc.set_material(0, mat)
    smc.set_collision_profile_name(collision)
    a.set_actor_scale3d(unreal.Vector(*scale))
    return a


def step_v3_level(zlog_fn=None):
    zlog_fn = zlog_fn or unreal.log
    centered_cube = eal.load_asset("/Engine/BasicShapes/Cube")
    mi_pillar = eal.load_asset("/Game/Materials/MI_BossArena_Pillar")

    all_mesh_names = (
        v2_setup.V2_STRUCT_MODELS + v2_setup.V2_ITEM_MODELS + v2_setup.V2_PROP_MODELS
        + V3_PROP_MODELS + V4_FX_ARENA_MODELS + V6_VARIANT_BOSS_ARCH_MODELS + V7_ROOM_SHAPE_MODELS + V8_HORROR_PROP_MODELS
    )
    meshes = {n: eal.load_asset(f"/Game/Models/{n}") for n in all_mesh_names}

    # Limpiar todas las estructuras de salas previas para recrear las 5 formas arquitectonicas unicas
    destroy_prefixes = (
        "Sala1_", "Sala2_", "Sala3_", "Sala4_", "Sala5_",
        "Decor_", "Cartel3D_", "Pool_", "RoomLight_", "FinalBoss_Sala5",
        "FlickerLight_", "MenuDiorama_", "RoomMarker_", "AlarmBeacon_",
    )
    for act in list(actor_sub.get_all_level_actors()):
        lbl = act.get_actor_label()
        if lbl.startswith(destroy_prefixes) or lbl == "SM_SkySphere":
            actor_sub.destroy_actor(act)

    bp_door = eal.load_asset("/Game/Blueprints/Interactables/BP_RoomDoor")
    bp_win = eal.load_asset("/Game/Blueprints/Interactables/BP_SpawnWindow")
    bp_loc = eal.load_asset("/Game/Blueprints/Interactables/BP_WeaponLocker")
    bp_zslow = eal.load_asset("/Game/Blueprints/Enemies/BP_ZombieSlow")
    bp_zfat = eal.load_asset("/Game/Blueprints/Enemies/BP_ZombieFat")
    bp_zdwarf = eal.load_asset("/Game/Blueprints/Enemies/BP_ZombieDwarf")
    bp_bfast = eal.load_asset("/Game/Blueprints/Enemies/BP_BeastFast")
    bp_boss = eal.load_asset("/Game/Blueprints/Enemies/BP_FinalBoss")
    bp_flicker = eal.load_asset("/Game/Blueprints/FX/BP_FlickerLight")
    bp_beacon = eal.load_asset("/Game/Blueprints/FX/BP_HorrorAlarmBeacon")
    bp_menu_cam = eal.load_asset("/Game/Blueprints/Core/BP_MenuDioramaCamera")
    bp_rmarker = eal.load_asset("/Game/Blueprints/Core/BP_RoomIdentityMarker")
    bp_key = eal.load_asset("/Game/Blueprints/Interactables/BP_RoomKey")
    bp_drop_map = {
        "Medkit": eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Medkit"),
        "Shield": eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Shield"),
        "Ammo":   eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Ammo"),
        "Points": eal.load_asset("/Game/Blueprints/Interactables/BP_Drop_Points"),
    }
    bp_orb = eal.load_asset("/Game/Blueprints/Enemies/BP_BossProjectile")
    bp_bomb = eal.load_asset("/Game/Blueprints/Enemies/BP_BossMortarBomb")
    zero_rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0)

    def _spawn_flicker_lamp(lbl, folder_p, loc, color_rgb, base_int=5.6, speed=1.0):
        if not bp_flicker:
            return None
        fa = actor_sub.spawn_actor_from_class(bp_flicker.generated_class(), unreal.Vector(*loc), zero_rot)
        if fa:
            fa.set_actor_label(lbl)
            fa.set_folder_path(folder_p)
            fa.set_editor_property("tags", [unreal.Name("ZompickFlickerLight"), unreal.Name(f"FlickerSpeed:{speed:.2f}")])
            for plc in fa.get_components_by_class(unreal.PointLightComponent):
                plc.set_editor_property("intensity", float(base_int))
                plc.set_editor_property("light_color", unreal.Color(r=color_rgb[0], g=color_rgb[1], b=color_rgb[2], a=255))
                plc.set_editor_property("cast_shadows", False)
        return fa

    def _spawn_blood_decal(lbl, folder_p, loc, yaw_deg, sc=1.1):
        a = v2_setup._spawn_prop(meshes.get("SM_Prop_BloodDecal"), lbl, folder_p, loc, yaw=yaw_deg, scale=(sc, sc, 1.0), collision="NoCollision")
        mi_b = eal.load_asset("/Game/Materials/MI_Mat_Blood_Dark")
        if a and mi_b:
            smc = a.get_editor_property("static_mesh_component")
            if smc:
                smc.set_material(0, mi_b)
        return a

    def _spawn_horror_beacon(lbl, folder_p, loc, yaw_deg, color_rgb=(255, 34, 24), base_int=4.4, speed=1.0):
        if not bp_beacon:
            return None
        ba = actor_sub.spawn_actor_from_class(bp_beacon.generated_class(), unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_deg))
        if ba:
            ba.set_actor_label(lbl)
            ba.set_folder_path(folder_p)
            ba.set_editor_property("tags", [unreal.Name("ZompickHorrorBeacon"), unreal.Name(f"BeaconSpeed:{speed:.2f}")])
            for plc in ba.get_components_by_class(unreal.PointLightComponent):
                plc.set_editor_property("intensity", float(base_int))
                plc.set_editor_property("light_color", unreal.Color(r=color_rgb[0], g=color_rgb[1], b=color_rgb[2], a=255))
                plc.set_editor_property("cast_shadows", False)
        return ba

    # Muro oeste sellado Sala 1 (alto hasta la cumbrera 570cm) + Puerta de entrada sellada
    mi_wall_1 = eal.load_asset(V3_ROOMS_LAYOUT[0]["wall_mi"])
    _spawn_box(centered_cube, "Sala1_MuroOeste", "Zompick_Map/Sala_1", (-1120.0, 0.0, 285.0), (0.45, 13.6, 5.8), mi_wall_1)
    ed = actor_sub.spawn_actor_from_class(bp_door.generated_class(), unreal.Vector(-1080.0, 0.0, 0.0), zero_rot)
    if ed:
        ed.set_actor_label("Sala1_PuertaEntrada_Sellada")
        ed.set_folder_path("Zompick_Map/Sala_1")
        ed.set_editor_property("tags", [unreal.Name("ZompickDoor"), unreal.Name("DoorType:EntrySealed"), unreal.Name("Room:1")])

    for i, r in enumerate(V3_ROOMS_LAYOUT):
        idx = r["idx"]
        shape = r["shape"]
        folder = f"Zompick_Map/Sala_{idx}"
        decor_folder = f"Zompick_Map/Decoracion_Sala_{idx}"
        x_min, x_max = r["x_min"], r["x_max"]
        x_center = (x_min + x_max) * 0.5
        x_len = x_max - x_min
        y_half = r["y_half"]
        z_h = r["z_h"]
        p_sz = z_h / 520.0

        mi_f = eal.load_asset(r["floor_mi"])
        mi_w = eal.load_asset(r["wall_mi"])
        mi_c = eal.load_asset(r["ceil_mi"])

        # Marcador Blueprint de identidad de la sala (solo visible en el Editor para exposicion)
        if bp_rmarker:
            rm_a = actor_sub.spawn_actor_from_class(bp_rmarker.generated_class(), unreal.Vector(x_center, 0.0, z_h - 60.0), zero_rot)
            if rm_a:
                rm_a.set_actor_label(f"RoomMarker_S{idx}_{r['name']}")
                rm_a.set_folder_path("Zompick_Map/RoomMarkers")
                rm_a.set_editor_property("tags", [unreal.Name("ZompickRoomMarker"), unreal.Name(f"Room:{idx}"), unreal.Name(f"Shape:{shape}")])
                for trc in rm_a.get_components_by_class(unreal.TextRenderComponent):
                    trc.set_text(unreal.Text(f"SALA {idx}: {r['name']} ({shape})"))

        # =====================================================================
        # GEOMETRIA DE ENVOLVENTE UNICA POR SALA
        # =====================================================================
        _spawn_box(centered_cube, f"Sala{idx}_Piso", folder, (x_center, 0.0, -20.0), ((x_len + 40.0) / 100.0, (y_half * 2.0 + 60.0) / 100.0, 0.40), mi_f)

        if idx == 1:
            # SALA 1: CASA ABANDONADA -> Techo a dos aguas con vigas de madera (cumbrera a Z=550)
            _spawn_box(centered_cube, "Sala1_MuroNorte", folder, (x_center, -y_half, z_h * 0.5), (x_len / 100.0, 0.40, z_h / 100.0), mi_w)
            _spawn_box(centered_cube, "Sala1_MuroSur",   folder, (x_center,  y_half, z_h * 0.5), (x_len / 100.0, 0.40, z_h / 100.0), mi_w)
            _spawn_box(centered_cube, "Sala1_TechoN", folder, (x_center, -330.0, 492.0), (x_len / 100.0, 7.10, 0.28), mi_c, rot=(-10.8, 0.0, 0.0))
            _spawn_box(centered_cube, "Sala1_TechoS", folder, (x_center,  330.0, 492.0), (x_len / 100.0, 7.10, 0.28), mi_c, rot=(+10.8, 0.0, 0.0))
            _spawn_box(centered_cube, "Sala1_Techo",  folder, (x_center,    0.0, 562.0), (x_len / 100.0, 13.4, 0.24), mi_c)
            for ri_r, rx_r in enumerate((-720.0, -240.0, 240.0, 720.0), start=1):
                v2_setup._spawn_prop(meshes.get("SM_Arch_HouseRafter"), f"Decor_S1_Rafter_{ri_r}", decor_folder, (rx_r, 0.0, 424.0), yaw=0.0, scale=(1.0, 1.0, 1.0), collision="NoCollision")
        elif idx == 2:
            # SALA 2: ALMACEN EN CRUZ -> 4 bloques estructurales de alcoba formando planta cruciforme (+)
            _spawn_box(centered_cube, "Sala2_Techo",     folder, (x_center, 0.0, z_h + 15.0), (x_len / 100.0, (y_half * 2.0 + 40.0) / 100.0, 0.30), mi_c)
            _spawn_box(centered_cube, "Sala2_MuroNorte", folder, (x_center, -y_half, z_h * 0.5), (x_len / 100.0, 0.40, z_h / 100.0), mi_w)
            _spawn_box(centered_cube, "Sala2_MuroSur",   folder, (x_center,  y_half, z_h * 0.5), (x_len / 100.0, 0.40, z_h / 100.0), mi_w)
            for a_lbl, ax, ay in [
                ("Sala2_Alcoba_WN", 1340.0, -600.0),
                ("Sala2_Alcoba_WS", 1340.0,  600.0),
                ("Sala2_Alcoba_EN", 3060.0, -600.0),
                ("Sala2_Alcoba_ES", 3060.0,  600.0),
            ]:
                _spawn_box(centered_cube, a_lbl, folder, (ax, ay, z_h * 0.5), (4.80, 2.80, z_h / 100.0), mi_w, collision="BlockAll")
            for ci_c, cx_c in enumerate((1920.0, 2480.0), start=1):
                v2_setup._spawn_prop(meshes.get("SM_Arch_OverheadCrane"), f"Decor_S2_Crane_{ci_c}", decor_folder, (cx_c, 0.0, z_h), yaw=0.0, scale=(1.0, 1.0, 1.0), collision="NoCollision")
        elif idx == 3:
            # SALA 3: BIOLAB OCTOGONAL -> 4 grandes muros diagonales de 45 deg + cupula luminosa octogonal
            _spawn_box(centered_cube, "Sala3_Techo",     folder, (x_center, 0.0, z_h + 15.0), (x_len / 100.0, (y_half * 2.0 + 40.0) / 100.0, 0.30), mi_c)
            _spawn_box(centered_cube, "Sala3_MuroNorte", folder, (x_center, -y_half, z_h * 0.5), (x_len / 100.0, 0.40, z_h / 100.0), mi_w)
            _spawn_box(centered_cube, "Sala3_MuroSur",   folder, (x_center,  y_half, z_h * 0.5), (x_len / 100.0, 0.40, z_h / 100.0), mi_w)
            for oi, (ox, oy, oyaw) in enumerate([
                (x_min + 220.0, -y_half + 220.0,   45.0),
                (x_min + 220.0,  y_half - 220.0,  -45.0),
                (x_max - 220.0, -y_half + 220.0,  135.0),
                (x_max - 220.0,  y_half - 220.0, -135.0),
            ], start=1):
                _spawn_box(centered_cube, f"Sala3_MuroOct_{oi}", folder, (ox, oy, z_h * 0.5), (0.50, 7.60, z_h / 100.0), mi_w, collision="BlockAll", rot=(0.0, 0.0, oyaw))
            v2_setup._spawn_prop(meshes.get("SM_Arch_LabSkylight"), "Decor_S3_LabSkylight", decor_folder, (x_center, 0.0, z_h), yaw=0.0, scale=(1.12, 1.12, 1.0), collision="NoCollision")
        elif idx == 4:
            # SALA 4: TUNEL HEXAGONAL DE TURBINAS -> Chaflanes superiores inclinados a 42 deg + 4 arcos costilla de tunel
            _spawn_box(centered_cube, "Sala4_Techo",     folder, (x_center, 0.0, z_h + 15.0), (x_len / 100.0, (y_half * 2.0 + 40.0) / 100.0, 0.30), mi_c)
            _spawn_box(centered_cube, "Sala4_MuroNorte", folder, (x_center, -y_half, z_h * 0.5), (x_len / 100.0, 0.40, z_h / 100.0), mi_w)
            _spawn_box(centered_cube, "Sala4_MuroSur",   folder, (x_center,  y_half, z_h * 0.5), (x_len / 100.0, 0.40, z_h / 100.0), mi_w)
            _spawn_box(centered_cube, "Sala4_BovedaN",   folder, (x_center, -575.0, 482.0), (x_len / 100.0, 3.40, 0.36), mi_c, collision="NoCollision", rot=(-42.0, 0.0, 0.0))
            _spawn_box(centered_cube, "Sala4_BovedaS",   folder, (x_center,  575.0, 482.0), (x_len / 100.0, 3.40, 0.36), mi_c, collision="NoCollision", rot=(+42.0, 0.0, 0.0))
            for ti_r, tx_r in enumerate((5980.0, 6460.0, 6940.0, 7420.0), start=1):
                v2_setup._spawn_prop(meshes.get("SM_Arch_TunnelRib"), f"Decor_S4_TunnelRib_{ti_r}", decor_folder, (tx_r, 0.0, 0.0), yaw=0.0, scale=(1.0, 1.0, 1.0), collision="NoCollision")
        elif idx == 5:
            # SALA 5: ROTONDA CIRCULAR DE 16 LADOS DEL REACTOR OMEGA-09 (sin muros cuadrados!)
            _spawn_box(centered_cube, "Sala5_Techo", folder, (x_center, 0.0, z_h + 15.0), ((x_len + 80.0) / 100.0, (y_half * 2.0 + 80.0) / 100.0, 0.30), mi_c)
            rx5, ry5 = 1400.0, 1160.0
            n_seg5 = 16
            for k in range(n_seg5):
                if k == 8:
                    # Segmento Oeste (180 deg) queda abierto para empalmar con la puerta blindada Sala 4 -> Sala 5!
                    continue
                th0 = (k - 0.5) * (2.0 * math.pi / n_seg5)
                th1 = (k + 0.5) * (2.0 * math.pi / n_seg5)
                x0, y0 = x_center + rx5 * math.cos(th0), ry5 * math.sin(th0)
                x1, y1 = x_center + rx5 * math.cos(th1), ry5 * math.sin(th1)
                mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
                seg_len = math.hypot(x1 - x0, y1 - y0) + 58.0
                yaw_wall = math.degrees(math.atan2(y1 - y0, x1 - x0)) - 90.0
                _spawn_box(
                    centered_cube, f"Sala5_MuroCirc_{k+1:02d}", folder,
                    (mx, my, z_h * 0.5), (0.55, seg_len / 100.0, z_h / 100.0),
                    mi_w, collision="BlockAll", rot=(0.0, 0.0, yaw_wall),
                )
            v2_setup._spawn_prop(meshes.get("SM_Arch_ArenaDomeRing"), "Decor_S5_DomeRing", decor_folder, (x_center, 0.0, z_h), yaw=0.0, scale=(1.12, 1.0, 1.0), collision="NoCollision")

        # Tabique divisor entre Sala i y Sala i+1 (conservando intactas las 4 puertas blindadas perfectas!)
        if idx < 5:
            r_next = V3_ROOMS_LAYOUT[i + 1]
            max_yh = max(y_half, r_next["y_half"]) + 20.0
            max_zh = max(z_h, r_next["z_h"], 565.0 if idx == 1 else 0.0)
            side_w = max_yh - 180.0
            side_cy = 180.0 + side_w * 0.5
            mi_wn = eal.load_asset(r_next["wall_mi"])

            for face_tag, x_off, use_mi, f_dest in [
                ("L", -11.25, mi_w, folder),
                ("R", +11.25, mi_wn, f"Zompick_Map/Sala_{idx+1}"),
            ]:
                _spawn_box(centered_cube, f"Sala{idx}_MuroDivN_{face_tag}", f_dest, (x_max + x_off, -side_cy, max_zh * 0.5), (0.225, side_w / 100.0, max_zh / 100.0), use_mi)
                _spawn_box(centered_cube, f"Sala{idx}_MuroDivS_{face_tag}", f_dest, (x_max + x_off,  side_cy, max_zh * 0.5), (0.225, side_w / 100.0, max_zh / 100.0), use_mi)
                if max_zh > 430.0:
                    dh = max_zh - 430.0
                    _spawn_box(centered_cube, f"Sala{idx}_Dintel_{face_tag}", f_dest, (x_max + x_off, 0.0, 430.0 + dh * 0.5), (0.225, 3.60, dh / 100.0), use_mi)

            exit_d = actor_sub.spawn_actor_from_class(bp_door.generated_class(), unreal.Vector(x_max, 0.0, 0.0), zero_rot)
            if exit_d:
                exit_d.set_actor_label(f"Sala{idx}_PuertaSalida_HaciaSala{idx+1}")
                exit_d.set_folder_path(folder)
                exit_d.set_editor_property("tags", [
                    unreal.Name("ZompickDoor"), unreal.Name("DoorType:ExitLocked"),
                    unreal.Name(f"FromRoom:{idx}"), unreal.Name(f"ToRoom:{idx+1}")
                ])
            sign_z_base = 442.0 if idx == 1 else 458.0
            v2_setup._spawn_prop(
                meshes.get("SM_SignFrame_Door"), f"Cartel3D_Sala{idx}_Puerta_Marco",
                "Zompick_Map/Carteles3D", (x_max - 36.0, 0.0, sign_z_base), yaw=180.0, scale=(1.0, 1.0, 1.0), collision="NoCollision"
            )
            door_titles = {
                1: "SECTOR 1 -> ALMACEN",
                2: "SECTOR 2 -> BIOLAB",
                3: "SECTOR 3 -> TURBINAS",
                4: "ACCESO JEFE OMEGA-09",
            }
            door_title = door_titles.get(idx, f"SECTOR {idx} -> SECTOR {idx+1}")
            door_color = (255, 68, 52) if idx == 4 else (255, 148, 72)
            v2_setup._spawn_3d_sign(
                f"Cartel3D_Sala{idx}_Puerta_Titulo", "Zompick_Map/Carteles3D",
                (x_max - 43.0, 0.0, sign_z_base + 14.0), 180.0,
                door_title, 19.0, door_color
            )
            v2_setup._spawn_3d_sign(
                f"Cartel3D_Sala{idx}_Puerta_Info", "Zompick_Map/Carteles3D",
                (x_max - 43.0, 0.0, sign_z_base - 16.0), 180.0,
                "Abate al ultimo -> Llave -> [E]", 12.5, (232, 240, 250)
            )
            v2_setup._spawn_prop(meshes.get("SM_Floor_Hazard"), f"Decor_S{idx}_DoorHazard", decor_folder, (x_max - 90.0, 0.0, 0.2), yaw=0.0, scale=(1.0, 0.9, 1.0), collision="NoCollision")
            v2_setup._spawn_prop(meshes.get("SM_Prop_WallPanelLight"), f"Decor_S{idx}_BeaconN", decor_folder, (x_max - 22.0, -210.0, 260.0), yaw=180.0, collision="NoCollision")
            v2_setup._spawn_prop(meshes.get("SM_Prop_WallPanelLight"), f"Decor_S{idx}_BeaconS", decor_folder, (x_max - 22.0,  210.0, 260.0), yaw=180.0, collision="NoCollision")

        # Brechas de enemigos adaptadas a la forma geometrica exacta de cada sala!
        if idx == 5:
            # Sala 5 Rotonda Circular: 4 brechas radiales en el perimetro curvo apuntando al centro (9100, 0)
            win_specs = []
            for w_num, deg_w in enumerate((-124.0, -56.0, 124.0, 56.0), start=1):
                rad_w = math.radians(deg_w)
                wx = x_center + 1350.0 * math.cos(rad_w)
                wy = 1120.0 * math.sin(rad_w)
                wyaw = math.degrees(math.atan2(-wy, x_center - wx))
                win_specs.append((w_num, wx, wy, wyaw))
            win_xs = []
        else:
            if idx == 2:
                win_xs = [1860.0, 2540.0]
            elif idx == 3:
                win_xs = [4080.0, 4920.0]
            elif idx == 4:
                win_xs = [6180.0, 7220.0]
            else:
                win_xs = [x_center - x_len * 0.27, x_center + x_len * 0.25]
            win_specs = [
                (1, win_xs[0], -y_half + 20.0,  90.0),
                (2, win_xs[1], -y_half + 20.0,  90.0),
                (3, win_xs[0],  y_half - 20.0, -90.0),
                (4, win_xs[1],  y_half - 20.0, -90.0),
            ]
        for w_num, wx, wy, wyaw in win_specs:
            wa = actor_sub.spawn_actor_from_class(bp_win.generated_class(), unreal.Vector(wx, wy, 0.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=wyaw))
            if wa:
                wa.set_actor_label(f"Sala{idx}_VentanaSpawn_{w_num}")
                wa.set_folder_path(folder)
                wa.set_editor_property("tags", [unreal.Name("ZompickSpawnWindow"), unreal.Name(f"Room:{idx}"), unreal.Name(f"WindowIndex:{w_num}")])
            rad_in = math.radians(wyaw)
            hx = wx + math.cos(rad_in) * 150.0
            hy = wy + math.sin(rad_in) * 150.0
            v2_setup._spawn_prop(meshes.get("SM_Floor_Hazard"), f"Decor_S{idx}_BreachHazard_{w_num}", decor_folder, (hx, hy, 0.2), yaw=wyaw, scale=(0.8, 0.65, 1.0), collision="NoCollision")

        # Caja militar de armas en Salas 1..4 (SIN caja en Sala 5 del Jefe Final)
        if idx < 5:
            loc_y = (-y_half + 85.0) if (idx in (1, 3)) else (y_half - 85.0)
            loc_x = x_center
            loc_yaw = 90.0 if loc_y < 0.0 else -90.0
            la = actor_sub.spawn_actor_from_class(bp_loc.generated_class(), unreal.Vector(loc_x, loc_y, 0.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=loc_yaw))
            if la:
                la.set_actor_label(f"Sala{idx}_ArmeroAleatorio_500pts")
                la.set_folder_path(folder)
                la.set_editor_property("tags", [unreal.Name("ZompickWeaponLocker"), unreal.Name(f"Room:{idx}"), unreal.Name("Cost:500")])
            inward_s = 1.0 if loc_y < 0.0 else -1.0
            wall_face_y = (-y_half + 20.0) if loc_y < 0.0 else (y_half - 20.0)
            frame_y = wall_face_y + inward_s * 38.0
            txt_y = frame_y + inward_s * 6.5
            v2_setup._spawn_prop(
                meshes.get("SM_SignFrame_Locker"), f"Cartel3D_Sala{idx}_Armero_Marco",
                "Zompick_Map/Carteles3D", (loc_x, frame_y, 252.0), yaw=loc_yaw, scale=(1.0, 1.0, 1.0), collision="NoCollision"
            )
            box_sub = "Max 2 giros" if idx in (1, 2) else "Ilimitado"
            v2_setup._spawn_3d_sign(f"Cartel3D_Sala{idx}_Armero_Titulo", "Zompick_Map/Carteles3D", (loc_x, txt_y, 266.0), loc_yaw, "CAJA DE ARMAS [500 PTS]", 16.0, (255, 214, 68))
            v2_setup._spawn_3d_sign(f"Cartel3D_Sala{idx}_Armero_Info", "Zompick_Map/Carteles3D", (loc_x, txt_y, 236.0), loc_yaw, f"[E] Sortear ({box_sub})", 11.0, (210, 238, 255))

        # Iluminacion tematica del techo (adaptada a cada silueta)
        rows = r["lamp_rows"]
        lamp_xs = [x_min + x_len * ((k + 0.5) / rows) for k in range(rows)]
        lamp_ys = [-y_half * 0.42, y_half * 0.42]
        l_idx = 0
        for lx in lamp_xs:
            for ly in lamp_ys:
                l_idx += 1
                lz_lamp = (z_h + 45.0) if idx == 1 else z_h
                v2_setup._spawn_prop(meshes.get("SM_Prop_CeilingLamp"), f"Decor_S{idx}_Lamp_{l_idx}", decor_folder, (lx, ly, lz_lamp), yaw=0.0, collision="NoCollision")
                la = v2_setup._spawn_light(
                    f"RoomLight_S{idx}_{l_idx}", decor_folder,
                    (lx, ly, z_h - 65.0),
                    intensity=r["light_int"], radius=r["light_rad"], color=r["light_col"]
                )
                if la:
                    if idx == 5:
                        la.set_editor_property("tags", [unreal.Name("Sector5Light"), unreal.Name("BaseCeilingLight")])
                    plc = la.get_editor_property("point_light_component")
                    if plc:
                        plc.set_editor_property("light_falloff_exponent", 1.15)
                        plc.set_editor_property("cast_shadows", (l_idx == 1 and idx in (1, 3, 5)))

        # Detalles estructurales especificos por estilo (evita repetir cajas iguales entre salas!)
        if idx in (2, 3, 4):
            pil_xs = [1600.0, 2200.0, 2800.0] if idx == 2 else ([3850.0, 4500.0, 5150.0] if idx == 3 else [5980.0, 6700.0, 7420.0])
            for pi, px in enumerate(pil_xs, start=1):
                v2_setup._spawn_prop(meshes.get("SM_Prop_Pilaster"), f"Decor_S{idx}_PilN_{pi}", decor_folder, (px, -y_half + 20.0, 0.0), yaw=90.0, scale=(1.0, 1.0, p_sz), collision="BlockAll")
                v2_setup._spawn_prop(meshes.get("SM_Prop_Pilaster"), f"Decor_S{idx}_PilS_{pi}", decor_folder, (px,  y_half - 20.0, 0.0), yaw=-90.0, scale=(1.0, 1.0, p_sz), collision="BlockAll")

            if idx == 2:
                # Vigas I-beam + tuberias en el Almacen en Cruz
                for bi_b, bx_b in enumerate((1620.0, 2200.0, 2780.0), start=1):
                    v2_setup._spawn_prop(meshes.get("SM_Arch_CeilingBeam"), f"Decor_S2_Beam_{bi_b}", decor_folder, (bx_b, 0.0, z_h), yaw=0.0, scale=(1.0, (y_half * 2.0) / 1400.0, 1.0), collision="NoCollision")
                for ti, tx in enumerate((1800.0, 2200.0, 2600.0), start=1):
                    v2_setup._spawn_prop(meshes.get("SM_Prop_PipeRun"), f"Decor_S2_PipeN_{ti}", decor_folder, (tx, -y_half + 20.0, z_h - 105.0), yaw=90.0, collision="NoCollision")
                    v2_setup._spawn_prop(meshes.get("SM_Prop_PipeRun"), f"Decor_S2_PipeS_{ti}", decor_folder, (tx,  y_half - 20.0, z_h - 105.0), yaw=-90.0, collision="NoCollision")
            elif idx == 4:
                # Esquinas biseladas y relieves murales en el Tunel Hexagonal de Turbinas
                for ci_c, (cx_c, cy_c, cyaw_c) in enumerate([
                    (x_min + 65.0, -y_half + 65.0,   45.0),
                    (x_min + 65.0,  y_half - 65.0,  -45.0),
                    (x_max - 65.0, -y_half + 65.0,  135.0),
                    (x_max - 65.0,  y_half - 65.0, -135.0),
                ], start=1):
                    v2_setup._spawn_prop(meshes.get("SM_Arch_CornerChamfer"), f"Decor_S4_Corner_{ci_c}", decor_folder, (cx_c, cy_c, 0.0), yaw=cyaw_c, scale=(1.0, 1.0, p_sz), collision="BlockAll")
                for ri_4, rx_4 in enumerate((6450.0, 6950.0), start=1):
                    v2_setup._spawn_prop(meshes.get("SM_Arch_WallRib"), f"Decor_S4_WallRib_{ri_4}", decor_folder, (rx_4, -y_half + 18.0, 0.0), yaw=90.0, scale=(1.0, 1.0, p_sz), collision="NoCollision")

        # =====================================================================
        # PROPS, COBERTURAS Y LUCES TEMATICAS UNICAS PARA CADA SALA
        # =====================================================================
        unique_props = []
        if idx == 1:
            # SALA 1: CASA ABANDONADA DE TERROR (madera podrida oscura, cadenas, jaula, TV estatica, baliza roja, 100% despejado en brechas!)
            unique_props = [
                ("SM_Prop_SofaRuined",    (-240.0, -180.0, 0.0),  16.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_DiningTable",   ( 250.0,  185.0, 0.0), -16.0, (1.0, 1.0, 1.0)),
                ("SM_Arch_CoverLow",      ( 240.0, -210.0, 0.0), -18.0, (0.95, 0.95, 0.95)),
                ("SM_Prop_Bookshelf",     (-850.0, -595.0, 0.0),  90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_Bookshelf",     (-850.0,  595.0, 0.0), -90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_Bookshelf",     ( 880.0,  595.0, 0.0), -90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_OldTV",         (-970.0, -430.0, 0.0),  38.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_HorrorCage",    (-950.0,  430.0, 0.0), -32.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_MedStretcher",  ( 940.0, -410.0, 0.0),  82.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_HazardBarrels", ( 930.0,  420.0, 0.0), -135.0,(1.0, 1.0, 1.0)),
            ]
            for dp_i, (dpx, dpy, dpyaw) in enumerate([(-940.0, 260.0, 22.0), (920.0, -230.0, -34.0)], start=1):
                v2_setup._spawn_prop(meshes.get("SM_Prop_DebrisPile"), f"Decor_S1_Debris_{dp_i}", decor_folder, (dpx, dpy, 0.0), yaw=dpyaw, collision="NoCollision")
            for ch_i, (chx, chy, chyaw) in enumerate([(-240.0, -290.0, 12.0), (240.0, 290.0, -18.0), (-720.0, 250.0, 42.0), (720.0, -250.0, -36.0)], start=1):
                v2_setup._spawn_prop(meshes.get("SM_Prop_WallChains"), f"Decor_S1_Chain_{ch_i}", decor_folder, (chx, chy, 444.0), yaw=chyaw, collision="NoCollision")
            for bd_i, (bdx, bdy, bdyaw, bdsc) in enumerate([(-510.0, -420.0, 18.0, 1.15), (460.0, 380.0, -42.0, 1.25), (30.0, -110.0, 74.0, 0.95), (-870.0, 360.0, 15.0, 1.10)], start=1):
                _spawn_blood_decal(f"Decor_S1_Blood_{bd_i}", decor_folder, (bdx, bdy, 0.6), bdyaw, sc=bdsc)
            for bw_i, (bwx, bwy, bwyaw) in enumerate([
                (-280.0, -622.0, 90.0), (280.0, -622.0, 90.0),
                (-280.0,  622.0, -90.0), (280.0,  622.0, -90.0),
                (-1096.0, -340.0, 0.0), (-1096.0,  340.0, 0.0),
            ], start=1):
                v2_setup._spawn_prop(meshes.get("SM_Prop_BoardedWindow"), f"Decor_S1_BoardWin_{bw_i}", decor_folder, (bwx, bwy, 118.0), yaw=bwyaw, scale=(1.0, 1.0, 1.0), collision="NoCollision")
            _spawn_flicker_lamp("FlickerLight_S1_1", decor_folder, (-420.0, 0.0, 422.0), (235, 168, 92), base_int=3.6, speed=1.15)
            _spawn_flicker_lamp("FlickerLight_S1_2", decor_folder, ( 420.0, 0.0, 422.0), (215, 148, 82), base_int=3.2, speed=1.50)
            _spawn_horror_beacon("AlarmBeacon_S1_1", decor_folder, (-1070.0, -230.0, 295.0), 0.0, color_rgb=(255, 24, 18), base_int=3.8, speed=0.95)
            v2_setup._spawn_light("RoomLight_S1_TVGlow", decor_folder, (-915.0, -400.0, 105.0), intensity=2.6, radius=420.0, color=(75, 215, 200))
            v2_setup._spawn_light("RoomLight_S1_MoonN", decor_folder, (-280.0, -555.0, 210.0), intensity=1.9, radius=460.0, color=(92, 138, 195))
            v2_setup._spawn_light("RoomLight_S1_MoonS", decor_folder, ( 280.0,  555.0, 210.0), intensity=1.9, radius=460.0, color=(92, 138, 195))
        elif idx == 2:
            # SALA 2: ALMACEN EN CRUZ (estanterias + jaula oxidada + bidones toxicos lejos de brechas + senal cuarentena + cadenas)
            unique_props = [
                ("SM_Prop_Shelf",         (1840.0, -240.0, 0.0),  90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_Shelf",         (1840.0,  240.0, 0.0),  90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_Shelf",         (2560.0, -240.0, 0.0),  90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_Shelf",         (2560.0,  240.0, 0.0),  90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_HorrorCage",    (2200.0, -560.0, 0.0),  84.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_HazardBarrels", (1490.0, -340.0, 0.0),  28.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_HazardBarrels", (2910.0,  340.0, 0.0), -140.0,(1.0, 1.0, 1.0)),
                ("SM_Prop_WarningSign3D", (1480.0,  220.0, 0.0), -25.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_Barrel",        (2200.0,    0.0, 0.0),   0.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_CrateSmall",    (2135.0,   62.0, 0.0),  32.0, (1.0, 1.0, 1.0)),
            ]
            for ch_i, (chx, chy) in enumerate([(1920.0, 350.0), (2480.0, -350.0)], start=1):
                v2_setup._spawn_prop(meshes.get("SM_Prop_WallChains"), f"Decor_S2_Chain_{ch_i}", decor_folder, (chx, chy, 518.0), yaw=ch_i * 35.0, collision="NoCollision")
            for bd_i, (bdx, bdy, bdyaw) in enumerate([(2200.0, -455.0, 12.0), (2540.0, 490.0, -64.0)], start=1):
                _spawn_blood_decal(f"Decor_S2_Blood_{bd_i}", decor_folder, (bdx, bdy, 0.6), bdyaw, sc=1.15)
            _spawn_flicker_lamp("FlickerLight_S2_1", decor_folder, (2200.0, 0.0, 520.0), (255, 165, 72), base_int=4.6, speed=1.25)
        elif idx == 3:
            # SALA 3: BIOLAB OCTOGONAL (4 tanques + 2 mesas cientificas + 2 capsulas rotas + camilla + TV + baliza roja)
            unique_props = [
                ("SM_Prop_BioTank",       (4240.0, -210.0, 0.0),   0.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_BioTank",       (4240.0,  210.0, 0.0),   0.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_BioTank",       (4760.0, -210.0, 0.0),   0.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_BioTank",       (4760.0,  210.0, 0.0),   0.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_LabTable",      (4500.0, -210.0, 0.0),  90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_LabTable",      (4500.0,  210.0, 0.0), -90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_ContainmentPod",(3680.0, -420.0, 0.0),  45.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_ContainmentPod",(5320.0,  420.0, 0.0), -135.0,(1.0, 1.0, 1.0)),
                ("SM_Prop_MedStretcher",  (5320.0, -420.0, 0.0), 135.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_OldTV",         (3680.0,  420.0, 0.0), -45.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_WarningSign3D", (3660.0,  210.0, 0.0), -20.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_ServerRack",    (4570.0,  730.0, 0.0), -90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_ServerRack",    (4430.0,  730.0, 0.0), -90.0, (1.0, 1.0, 1.0)),
                ("SM_Arch_CoverLow",      (4500.0,    0.0, 0.0),  90.0, (0.95, 0.95, 1.0)),
            ]
            for bd_i, (bdx, bdy, bdyaw) in enumerate([(3820.0, -390.0, 32.0), (5180.0, 390.0, -48.0), (4500.0, 560.0, 82.0)], start=1):
                _spawn_blood_decal(f"Decor_S3_Blood_{bd_i}", decor_folder, (bdx, bdy, 0.6), bdyaw, sc=1.15)
            for ti_b, (bx, by) in enumerate([(4240.0, -210.0), (4760.0, 210.0), (4500.0, 0.0)], start=1):
                v2_setup._spawn_light(f"RoomLight_S3_Bio_{ti_b}", decor_folder, (bx, by, 260.0 if ti_b == 3 else 210.0), intensity=3.8, radius=680.0, color=(82, 255, 198))
            _spawn_flicker_lamp("FlickerLight_S3_1", decor_folder, (4500.0, 0.0, 500.0), (96, 255, 224), base_int=4.2, speed=1.55)
            _spawn_horror_beacon("AlarmBeacon_S3_1", decor_folder, (5655.0, -240.0, 320.0), 180.0, color_rgb=(255, 42, 32), base_int=4.2, speed=1.15)
        elif idx == 4:
            # SALA 4: TUNEL HEXAGONAL DE TURBINAS (generadores + bidones toxicos lejos de brechas + jaula en muro norte lejos de la caja!)
            unique_props = [
                ("SM_Prop_Generator",     (6400.0, -240.0, 0.0),   0.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_Generator",     (7000.0,  240.0, 0.0), 180.0, (1.0, 1.0, 1.0)),
                ("SM_Arch_CoverLow",      (6700.0,    0.0, 0.0),  12.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_Barricade",     (6450.0,  180.0, 0.0),  25.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_Barricade",     (6950.0, -180.0, 0.0), -25.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_HazardBarrels", (5890.0, -220.0, 0.0),  40.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_HazardBarrels", (7510.0,  220.0, 0.0), -135.0,(1.0, 1.0, 1.0)),
                ("SM_Prop_HorrorCage",    (6700.0, -540.0, 0.0),  84.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_WarningSign3D", (5980.0, -195.0, 0.0),  18.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_Barrel",        (6560.0, -540.0, 0.0),   0.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_Barrel",        (6840.0, -540.0, 0.0),   0.0, (1.0, 1.0, 1.0)),
            ]
            for sp_i, (spx, spy, spyaw) in enumerate([
                (6450.0, -680.0, 90.0), (6950.0, -680.0, 90.0),
                (6450.0,  680.0, -90.0), (6950.0,  680.0, -90.0),
            ], start=1):
                v2_setup._spawn_prop(meshes.get("SM_Prop_BrokenPipeSteam"), f"Decor_S4_SteamPipe_{sp_i}", decor_folder, (spx, spy, 120.0), yaw=spyaw, collision="NoCollision")
            for ch_i, (chx, chy) in enumerate([(6460.0, 270.0), (6940.0, -270.0)], start=1):
                v2_setup._spawn_prop(meshes.get("SM_Prop_WallChains"), f"Decor_S4_Chain_{ch_i}", decor_folder, (chx, chy, 515.0), yaw=ch_i * 42.0, collision="NoCollision")
            v2_setup._spawn_prop(meshes.get("SM_Prop_DebrisPile"), "Decor_S4_Debris_1", decor_folder, (7500.0, -230.0, 0.0), yaw=28.0, collision="NoCollision")
            for bd_i, (bdx, bdy, bdyaw) in enumerate([(6220.0, 420.0, -24.0), (7180.0, -420.0, 52.0)], start=1):
                _spawn_blood_decal(f"Decor_S4_Blood_{bd_i}", decor_folder, (bdx, bdy, 0.6), bdyaw, sc=1.2)
            v2_setup._spawn_light("RoomLight_S4_Gen1", decor_folder, (6400.0, -260.0, 180.0), intensity=4.2, radius=680.0, color=(255, 110, 34))
            v2_setup._spawn_light("RoomLight_S4_Gen2", decor_folder, (7000.0,  260.0, 180.0), intensity=4.2, radius=680.0, color=(255, 110, 34))
            _spawn_flicker_lamp("FlickerLight_S4_1", decor_folder, (6700.0, 0.0, 520.0), (255, 102, 34), base_int=5.0, speed=1.85)
            _spawn_horror_beacon("AlarmBeacon_S4_1", decor_folder, (7655.0, 235.0, 320.0), 180.0, color_rgb=(255, 28, 20), base_int=4.8, speed=1.55)
        elif idx == 5:
            # SALA 5: ROTONDA CIRCULAR DEL REACTOR OMEGA-09 (pedestal + pilares + reactores + capsulas rotas + balizas rojas)
            v2_setup._spawn_prop(meshes.get("SM_Arch_BossPedestal"), "Sala5_PedestalBoss", folder, (9850.0, 0.0, 0.0), yaw=0.0, scale=(1.0, 1.0, 1.0), collision="NoCollision")
            for pi_a, (ax, ay) in enumerate([(8450.0, -540.0), (8450.0, 540.0), (9650.0, -540.0), (9650.0, 540.0)], start=1):
                _spawn_box(centered_cube, f"Sala5_PilarArena_{pi_a}", folder, (ax, ay, 340.0), (1.35, 1.35, 6.8), mi_pillar)
            unique_props = [
                ("SM_Prop_BlastBastion",   (8150.0, -260.0, 0.0),   24.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_BlastBastion",   (8150.0,  260.0, 0.0),  -24.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_BlastBastion",   (9100.0, -440.0, 0.0),   90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_BlastBastion",   (9100.0,  440.0, 0.0),  -90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_ReactorCore",    (8120.0, -720.0, 0.0),    0.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_ReactorCore",    (8120.0,  720.0, 0.0),    0.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_ReactorCore",    (10080.0, -720.0, 0.0),   0.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_ReactorCore",    (10080.0,  720.0, 0.0),   0.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_ContainmentPod", (9100.0, -950.0, 0.0),   90.0, (1.0, 1.0, 1.0)),
                ("SM_Prop_ContainmentPod", (9100.0,  950.0, 0.0),  -90.0, (1.0, 1.0, 1.0)),
            ]
            for bd_i, (bdx, bdy, bdyaw) in enumerate([(8280.0, 0.0, 15.0), (8820.0, -720.0, 44.0), (9450.0, 680.0, -52.0)], start=1):
                _spawn_blood_decal(f"Decor_S5_Blood_{bd_i}", decor_folder, (bdx, bdy, 0.6), bdyaw, sc=1.35)
            for ci, k_seg in enumerate((12, 4, 15, 1), start=1):
                th0_c = (k_seg - 0.5) * (2.0 * math.pi / 16)
                th1_c = (k_seg + 0.5) * (2.0 * math.pi / 16)
                wx0, wy0 = x_center + 1400.0 * math.cos(th0_c), 1160.0 * math.sin(th0_c)
                wx1, wy1 = x_center + 1400.0 * math.cos(th1_c), 1160.0 * math.sin(th1_c)
                mx_c, my_c = 0.5 * (wx0 + wx1), 0.5 * (wy0 + wy1)
                tang_rad = math.atan2(wy1 - wy0, wx1 - wx0)
                in_nx, in_ny = -math.sin(tang_rad), math.cos(tang_rad)
                cx5, cy5 = mx_c + in_nx * 30.0, my_c + in_ny * 30.0
                v2_setup._spawn_prop(meshes.get("SM_Prop_WallConduit"), f"Decor_S5_Conduit_{ci}", decor_folder, (cx5, cy5, 250.0), yaw=math.degrees(tang_rad) + 180.0, scale=(0.95, 1.0, 1.12), collision="NoCollision")
            for vi_5, k_v in enumerate((14, 2), start=1):
                th_v = k_v * (2.0 * math.pi / 16)
                vx5 = x_center + 1355.0 * math.cos(th_v)
                vy5 = 1118.0 * math.sin(th_v)
                vyaw = math.degrees(math.atan2(-vy5, x_center - vx5))
                v2_setup._spawn_prop(meshes.get("SM_Prop_BrokenPipeSteam"), f"Decor_S5_SteamPipe_{vi_5}", decor_folder, (vx5, vy5, 130.0), yaw=vyaw, collision="NoCollision")
            _spawn_horror_beacon("AlarmBeacon_S5_1", decor_folder, (7760.0, -340.0, 340.0), 0.0, color_rgb=(255, 24, 18), base_int=4.8, speed=1.40)
            _spawn_horror_beacon("AlarmBeacon_S5_2", decor_folder, (7760.0,  340.0, 340.0), 0.0, color_rgb=(255, 24, 18), base_int=4.8, speed=1.70)
            for sp_i, (spx, spy) in enumerate([(8750.0, -680.0), (8750.0, 680.0), (9350.0, -680.0), (9350.0, 680.0)], start=1):
                v2_setup._spawn_prop(meshes.get("SM_Floor_Hazard"), f"Decor_S5_SupplyPad_{sp_i}", decor_folder, (spx, spy, 0.4), yaw=0.0, scale=(0.75, 0.75, 1.0), collision="NoCollision")
            for si_5, (sx5, sy5) in enumerate([(8120.0, -720.0), (8120.0, 720.0), (10080.0, -720.0), (10080.0, 720.0)], start=1):
                la5 = v2_setup._spawn_light(f"RoomLight_S5_Accent_{si_5}", decor_folder, (sx5 * 0.99, sy5 * 0.78, 250.0), intensity=6.2, radius=1200.0, color=(255, 52, 38))
                if la5:
                    la5.set_editor_property("tags", [unreal.Name("Sector5Light"), unreal.Name("ReactorAccentLight")])
            la5_rim = v2_setup._spawn_light("RoomLight_S5_PedestalRim", decor_folder, (9740.0, -60.0, 390.0), intensity=5.2, radius=780.0, color=(255, 128, 92))
            if la5_rim:
                la5_rim.set_editor_property("tags", [unreal.Name("Sector5Light"), unreal.Name("BossRimLight")])
                plc_r = la5_rim.get_editor_property("point_light_component")
                if plc_r:
                    plc_r.set_editor_property("cast_shadows", False)
            # Camara Blueprint 3D del Diorama del Menu Principal mirando en vivo a OMEGA-09 en la Rotonda Circular!
            if bp_menu_cam:
                cam_loc_m = unreal.Vector(8930.0, -230.0, 195.0)
                cam_rot_m = unreal.MathLibrary.find_look_at_rotation(cam_loc_m, unreal.Vector(9850.0, -165.0, 215.0))
                mca = actor_sub.spawn_actor_from_class(bp_menu_cam.generated_class(), cam_loc_m, cam_rot_m)
                if mca:
                    mca.set_actor_label("MenuDiorama_BossCam")
                    mca.set_folder_path("Zompick_Map/Sala_5")
                    mca.set_editor_property("tags", [unreal.Name("ZompickMenuDioramaCamera")])

        for pi, (pmesh, ploc, pyaw, pscale) in enumerate(unique_props, start=1):
            v2_setup._spawn_prop(meshes.get(pmesh), f"Decor_S{idx}_Theme_{pi}", decor_folder, ploc, yaw=pyaw, scale=pscale, collision="BlockAll")

    # Pools de runtime ordenados bajo la losa de Sala 1 (sin ensuciar el espacio exterior en el Editor) + Jefe Final
    def _pool_park(p_idx):
        return unreal.Vector(-650.0 + (p_idx % 10) * 140.0, -360.0 + (p_idx // 10) * 110.0, -750.0)

    pool_folder = "Zompick_Map/RuntimePools"
    p_cursor = 0
    for i in range(24):
        e = actor_sub.spawn_actor_from_class(bp_zslow.generated_class(), _pool_park(p_cursor), zero_rot)
        p_cursor += 1
        if e:
            e.set_actor_label(f"Pool_Enemy_ZombieSlow_{i+1:02d}")
            e.set_folder_path(pool_folder)
            e.set_editor_property("tags", [unreal.Name("ZompickPooledEnemy"), unreal.Name("EnemyType:ZombieSlow"), unreal.Name(f"PoolIdx:{i}")])
    for i in range(16):
        e = actor_sub.spawn_actor_from_class(bp_bfast.generated_class(), _pool_park(p_cursor), zero_rot)
        p_cursor += 1
        if e:
            e.set_actor_label(f"Pool_Enemy_BeastFast_{i+1:02d}")
            e.set_folder_path(pool_folder)
            e.set_editor_property("tags", [unreal.Name("ZompickPooledEnemy"), unreal.Name("EnemyType:BeastFast"), unreal.Name(f"PoolIdx:{i}")])
    if bp_zfat:
        for i in range(10):
            e = actor_sub.spawn_actor_from_class(bp_zfat.generated_class(), _pool_park(p_cursor), zero_rot)
            p_cursor += 1
            if e:
                e.set_actor_label(f"Pool_Enemy_ZombieFat_{i+1:02d}")
                e.set_folder_path(pool_folder)
                e.set_editor_property("tags", [unreal.Name("ZompickPooledEnemy"), unreal.Name("EnemyType:ZombieFat"), unreal.Name(f"PoolIdx:{i}")])
    if bp_zdwarf:
        for i in range(10):
            e = actor_sub.spawn_actor_from_class(bp_zdwarf.generated_class(), _pool_park(p_cursor), zero_rot)
            p_cursor += 1
            if e:
                e.set_actor_label(f"Pool_Enemy_ZombieDwarf_{i+1:02d}")
                e.set_folder_path(pool_folder)
                e.set_editor_property("tags", [unreal.Name("ZompickPooledEnemy"), unreal.Name("EnemyType:ZombieDwarf"), unreal.Name(f"PoolIdx:{i}")])

    if bp_boss:
        try:
            cdo_boss = unreal.get_default_object(bp_boss.generated_class())
            if cdo_boss:
                cdo_boss.set_editor_property("tags", [
                    unreal.Name("ZompickEnemy"), unreal.Name("ZompickFinalBoss"),
                    unreal.Name("Archetype:FinalBoss"), unreal.Name("Room:5"),
                    unreal.Name("HP:5000"), unreal.Name("MaxHP:5000"),
                    unreal.Name("MeleeDamage:38"), unreal.Name("RangedDamage:22"),
                    unreal.Name("Speed:390"), unreal.Name("Frozen:True"),
                ])
                bu.compile_and_save_bp(bp_boss)
        except Exception:
            pass
    boss = actor_sub.spawn_actor_from_class(bp_boss.generated_class(), unreal.Vector(9850.0, 0.0, 160.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0))
    if boss:
        boss.set_actor_label("Sala5_JefeFinal_Boss")
        boss.set_folder_path("Zompick_Map/Sala_5")
        boss.set_editor_property("tags", [unreal.Name("ZompickEnemy"), unreal.Name("ZompickFinalBoss")])

    for r_idx in range(1, 5):
        k = actor_sub.spawn_actor_from_class(bp_key.generated_class(), _pool_park(p_cursor), zero_rot)
        p_cursor += 1
        if k:
            k.set_actor_label(f"Pool_Key_Room_{r_idx}")
            k.set_folder_path(pool_folder)
            k.set_editor_property("tags", [unreal.Name("ZompickPooledKey"), unreal.Name(f"KeyRoom:{r_idx}")])
    for dtype, bp_d in bp_drop_map.items():
        if not bp_d:
            continue
        for i in range(5):
            da = actor_sub.spawn_actor_from_class(bp_d.generated_class(), _pool_park(p_cursor), zero_rot)
            p_cursor += 1
            if da:
                da.set_actor_label(f"Pool_Drop_{dtype}_{i+1:02d}")
                da.set_folder_path(pool_folder)
                da.set_editor_property("tags", [unreal.Name("ZompickPooledDrop"), unreal.Name(f"DropType:{dtype}")])
    if bp_orb:
        try:
            cdo_orb = unreal.get_default_object(bp_orb.generated_class())
            if cdo_orb and float(cdo_orb.get_editor_property("initial_life_span")) != 0.0:
                cdo_orb.set_editor_property("initial_life_span", 0.0)
                bu.compile_and_save_bp(bp_orb)
        except Exception:
            pass
        for i in range(16):
            oa = actor_sub.spawn_actor_from_class(bp_orb.generated_class(), _pool_park(p_cursor), zero_rot)
            p_cursor += 1
            if oa:
                oa.set_actor_label(f"Pool_Proj_BossOrb_{i+1:02d}")
                oa.set_folder_path(pool_folder)
                oa.set_editor_property("initial_life_span", 0.0)
                oa.set_editor_property("tags", [unreal.Name("ZompickPooledBossOrb")])
    if bp_bomb:
        for i in range(8):
            ba = actor_sub.spawn_actor_from_class(bp_bomb.generated_class(), _pool_park(p_cursor), zero_rot)
            p_cursor += 1
            if ba:
                ba.set_actor_label(f"Pool_Proj_BossBomb_{i+1:02d}")
                ba.set_folder_path(pool_folder)
                ba.set_editor_property("initial_life_span", 0.0)
                ba.set_editor_property("tags", [unreal.Name("ZompickPooledBossBomb")])

    sm_pistol = eal.load_asset("/Game/Models/SM_Pistol")
    disp = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, _pool_park(p_cursor), zero_rot)
    if disp:
        disp.set_actor_label("Pool_LockerDisplayWeapon")
        disp.set_folder_path(pool_folder)
        disp.set_mobility(unreal.ComponentMobility.MOVABLE)
        disp.set_editor_property("tags", [unreal.Name("ZompickLockerDisplay")])
        smc = disp.get_editor_property("static_mesh_component")
        if smc:
            smc.set_mobility(unreal.ComponentMobility.MOVABLE)
            if sm_pistol:
                smc.set_static_mesh(sm_pistol)
            smc.set_collision_profile_name("NoCollision")
        disp.set_actor_scale3d(unreal.Vector(1.6, 1.6, 1.6))

    # Pools FX de Explosiones 3D, Anillos de Peligro del Jefe y Rayos Laser 3D
    bp_exp = eal.load_asset("/Game/Blueprints/FX/BP_ExplosionFX")
    if bp_exp:
        for i in range(6):
            exa = actor_sub.spawn_actor_from_class(bp_exp.generated_class(), _pool_park(p_cursor), zero_rot)
            p_cursor += 1
            if exa:
                exa.set_actor_label(f"Pool_ExplosionFX_{i+1:02d}")
                exa.set_folder_path(pool_folder)
                exa.set_editor_property("tags", [unreal.Name("ZompickPooledExplosionFX")])

    sm_wring = eal.load_asset("/Game/Models/SM_FX_WarningRing")
    for i in range(6):
        wra = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, _pool_park(p_cursor), zero_rot)
        p_cursor += 1
        if wra:
            wra.set_actor_label(f"Pool_WarningRing_{i+1:02d}")
            wra.set_folder_path(pool_folder)
            wra.set_mobility(unreal.ComponentMobility.MOVABLE)
            wra.set_editor_property("tags", [unreal.Name("ZompickPooledWarnRing")])
            smc = wra.get_editor_property("static_mesh_component")
            if smc:
                smc.set_mobility(unreal.ComponentMobility.MOVABLE)
                if sm_wring:
                    smc.set_static_mesh(sm_wring)
                smc.set_collision_profile_name("NoCollision")
                smc.set_editor_property("cast_shadow", False)

    sm_beam = eal.load_asset("/Game/Models/SM_FX_LaserBeam")
    for b_lbl, b_tag in [
        ("Pool_Boss_LaserBeamActor", "ZompickBossLaserBeam"),
        ("Pool_Boss_TelegraphBeamActor", "ZompickBossTelegraphBeam"),
    ]:
        lba = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, _pool_park(p_cursor), zero_rot)
        p_cursor += 1
        if lba:
            lba.set_actor_label(b_lbl)
            lba.set_folder_path(pool_folder)
            lba.set_mobility(unreal.ComponentMobility.MOVABLE)
            lba.set_editor_property("tags", [unreal.Name(b_tag)])
            smc = lba.get_editor_property("static_mesh_component")
            if smc:
                smc.set_mobility(unreal.ComponentMobility.MOVABLE)
                if sm_beam:
                    smc.set_static_mesh(sm_beam)
                smc.set_collision_profile_name("NoCollision")
                smc.set_editor_property("cast_shadow", False)

    for act in actor_sub.get_all_level_actors():
        if not act:
            continue
        cn = act.get_class().get_name()
        if cn == "PostProcessVolume":
            act.set_editor_property("unbound", True)
            act.set_editor_property("priority", 10.0)
            pps = act.get_editor_property("settings")
            pps.set_editor_property("override_auto_exposure_method", True)
            pps.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
            pps.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
            pps.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
            pps.set_editor_property("override_auto_exposure_bias", True)
            pps.set_editor_property("auto_exposure_bias", -1.48)
            pps.set_editor_property("override_auto_exposure_min_brightness", True)
            pps.set_editor_property("auto_exposure_min_brightness", 1.0)
            pps.set_editor_property("override_auto_exposure_max_brightness", True)
            pps.set_editor_property("auto_exposure_max_brightness", 1.0)
            pps.set_editor_property("override_bloom_intensity", True)
            pps.set_editor_property("bloom_intensity", 0.20)
            pps.set_editor_property("override_vignette_intensity", True)
            pps.set_editor_property("vignette_intensity", 0.48)
            pps.set_editor_property("override_color_saturation", True)
            pps.set_editor_property("color_saturation", unreal.Vector4(0.78, 0.82, 0.86, 1.0))
            act.set_editor_property("settings", pps)
        elif cn == "SkyLight":
            for slc in act.get_components_by_class(unreal.SkyLightComponent):
                slc.set_intensity(1.25)
                slc.set_light_color(unreal.LinearColor(0.48, 0.58, 0.72, 1.0))
        elif cn == "ExponentialHeightFog":
            act.set_actor_location(unreal.Vector(0.0, 0.0, -50.0), False, True)
            for fc in act.get_components_by_class(unreal.ExponentialHeightFogComponent):
                fc.set_fog_density(0.0055)
                fc.set_fog_height_falloff(0.28)
                fc.set_fog_max_opacity(0.30)
                fog_col = unreal.LinearColor(0.04, 0.055, 0.068, 1.0)
                if hasattr(fc, "set_fog_inscattering_color"):
                    fc.set_fog_inscattering_color(fog_col)
                else:
                    fc.set_editor_property("fog_inscattering_luminance", fog_col)
        elif cn == "DirectionalLight":
            for dlc in act.get_components_by_class(unreal.DirectionalLightComponent):
                dlc.set_intensity(32.0)
                dlc.set_cast_shadows(True)
        elif cn == "PlayerStart":
            act.set_actor_location_and_rotation(unreal.Vector(-820.0, 0.0, 108.0), zero_rot, False, True)
        elif cn == "NavMeshBoundsVolume":
            act.set_actor_location(unreal.Vector(4700.0, 0.0, 300.0), False, True)
            act.set_actor_scale3d(unreal.Vector(65.0, 14.0, 5.0))

    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        ew = ues.get_editor_world() if ues else None
        if ew:
            unreal.SystemLibrary.execute_console_command(ew, "RebuildNavigation")
    except Exception:
        pass

    try:
        actor_sub.set_selected_level_actors([])
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        if ues:
            ues.set_level_viewport_camera_info(unreal.Vector(-940.0, -160.0, 210.0), unreal.Rotator(roll=0.0, pitch=-7.0, yaw=7.0))
    except Exception:
        pass

    unreal.EditorLevelLibrary.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(False, True)
    zlog_fn("[step_v3_level] 5 salas unicas, iluminación, props tematicos y pools guardados.")
