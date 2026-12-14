# -*- coding: utf-8 -*-
"""
zompick_runtime.py - Motor de Gameplay v2 en Tiempo Real (60 FPS) para Zompick (Unreal Engine 5.7).
Incluye:
- Puertas blindadas animadas (deslizamiento suave de 2 hojas + cambio de luz rojo/verde)
- Brechas de spawn animadas (reja que se abre + enemigos que salen caminando desde adentro)
- Combate por LineTrace fisico 3D SIN autoapuntado + Hitboxes separadas de Cabeza (Headshot 2.2x) y Cuerpo
- Inventario flexible de 2 ranuras [1] y [2]: al agarrar arma de la caja se reemplaza la ranura en mano
- Caja Militar animada (tapa se abre, ruleta 3D + icono PNG en HUD + aviso claro de reemplazo)
- Animaciones vivas de enemigos (zancada, embestida, HitFlash en material, flinch por impacto/headshot y caida al morir)
- Feedback claro de daño al jugador (viñeta roja, 4 bordes direccionales, camera punch, flash azul de escudo)
- Llave limpia en el suelo sin esfera/linea de debug
"""
import importlib
import json
import math
import os
import random
import traceback
import unreal

try:
    import mocap_curves as _mocap_mod
    importlib.reload(_mocap_mod)
except Exception:
    _mocap_mod = None


def _sample_mocap(clip_name, phase_or_u, cyclic=True):
    if _mocap_mod is None:
        return None
    try:
        return _mocap_mod.sample_mocap_clip(clip_name, phase_or_u, cyclic=cyclic)
    except Exception:
        return None


# #############################################################################
#  [SECCION 1] BASE DE DATOS DE LAS 30 ARMAS (WEAPONS_DB)
#  Define estadisticas de cada arma: daño, cadencia, cargador, dispersion,
#  penetracion (pierce_count), radio explosivo (aoe_radius), malla y sonido.
# #############################################################################
WEAPONS_DB = {
    "Knife": {
        "name": "CUCHILLO TACTICO",
        "icon_path": "/Game/Textures/T_Weapon_Knife",
        "mesh_path": "/Game/Models/SM_Knife.SM_Knife",
        "sfx": "SFX_Knife_Slash",
        "is_melee": True,
        "damage": 58.0,
        "headshot_mult": 1.85,
        "range": 240.0,
        "fire_rate": 0.34,
        "mag_size": 0,
        "reserve_max": 0,
        "reload_time": 0.0,
        "spread": 0.0,
        "pellets": 1,
        "auto": False,
        "fp_loc": (32.0, 11.0, -15.0),
        "fp_rot": (-14.0, 20.0, -16.0),
        "fp_scale": (1.15, 1.15, 1.15),
        "tracer_col": (0.75, 0.78, 0.82),
    },
    "SmallPistol": {
        "name": "PISTOLA 9MM",
        "icon_path": "/Game/Textures/T_Weapon_SmallPistol",
        "mesh_path": "/Game/Models/SM_Pistol.SM_Pistol",
        "sfx": "SFX_Gun_Pistol",
        "reload_style": "pistol_slide",
        "is_melee": False,
        "damage": 42.0,
        "headshot_mult": 2.2,
        "range": 5000.0,
        "fire_rate": 0.22,
        "mag_size": 12,
        "reserve_max": 72,
        "reload_time": 1.15,
        "spread": 0.45,
        "pellets": 1,
        "auto": False,
        "fp_loc": (34.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.88, 0.88, 0.88),
        "tracer_col": (0.95, 0.82, 0.45),
    },
    "HeavyPistol": {
        "name": "MAGNUM .44",
        "icon_path": "/Game/Textures/T_Weapon_HeavyPistol",
        "mesh_path": "/Game/Models/SM_HeavyPistol.SM_HeavyPistol",
        "sfx": "SFX_Gun_HeavyPistol",
        "reload_style": "pistol_slide",
        "is_melee": False,
        "damage": 75.0,
        "headshot_mult": 2.4,
        "range": 5500.0,
        "fire_rate": 0.36,
        "mag_size": 8,
        "reserve_max": 48,
        "reload_time": 1.30,
        "spread": 0.22,
        "pellets": 1,
        "auto": False,
        "fp_loc": (34.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.88, 0.88, 0.88),
        "tracer_col": (0.98, 0.72, 0.32),
    },
    "SMG": {
        "name": "SUBFUSIL MP5",
        "icon_path": "/Game/Textures/T_Weapon_SMG",
        "mesh_path": "/Game/Models/SM_SMG.SM_SMG",
        "sfx": "SFX_Gun_SMG",
        "reload_style": "mag_tactical",
        "is_melee": False,
        "damage": 26.0,
        "headshot_mult": 2.0,
        "range": 4600.0,
        "fire_rate": 0.095,
        "mag_size": 32,
        "reserve_max": 160,
        "reload_time": 1.25,
        "spread": 1.05,
        "pellets": 1,
        "auto": True,
        "fp_loc": (34.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.86, 0.86, 0.86),
        "tracer_col": (0.88, 0.78, 0.48),
    },
    "PDW": {
        "name": "PDW TACTICO P90",
        "icon_path": "/Game/Textures/T_Weapon_PDW",
        "mesh_path": "/Game/Models/SM_PDW.SM_PDW",
        "sfx": "SFX_Gun_PDW",
        "reload_style": "pistol_slide",
        "is_melee": False,
        "damage": 24.0,
        "headshot_mult": 2.05,
        "range": 4800.0,
        "fire_rate": 0.068,
        "mag_size": 45,
        "reserve_max": 225,
        "reload_time": 1.30,
        "spread": 0.78,
        "pellets": 1,
        "auto": True,
        "fp_loc": (34.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.88, 0.88, 0.88),
        "tracer_col": (0.55, 0.88, 0.98),
    },
    "Shotgun": {
        "name": "ESCOPETA DE BOMBA",
        "icon_path": "/Game/Textures/T_Weapon_Shotgun",
        "mesh_path": "/Game/Models/SM_Shotgun.SM_Shotgun",
        "sfx": "SFX_Gun_Shotgun",
        "reload_style": "shell_pump",
        "is_melee": False,
        "damage": 23.0,
        "headshot_mult": 1.9,
        "range": 3200.0,
        "fire_rate": 0.65,
        "mag_size": 6,
        "reserve_max": 36,
        "reload_time": 1.45,
        "spread": 4.0,
        "pellets": 8,
        "auto": False,
        "fp_loc": (33.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.84, 0.84, 0.84),
        "tracer_col": (0.98, 0.60, 0.28),
    },
    "DoubleBarrel": {
        "name": "ESCOPETA DOBLE CAÑON",
        "icon_path": "/Game/Textures/T_Weapon_DoubleBarrel",
        "mesh_path": "/Game/Models/SM_DoubleBarrel.SM_DoubleBarrel",
        "sfx": "SFX_Gun_DoubleBarrel",
        "reload_style": "break_action",
        "is_melee": False,
        "damage": 20.0,
        "headshot_mult": 1.85,
        "range": 2600.0,
        "fire_rate": 0.42,
        "mag_size": 2,
        "reserve_max": 30,
        "reload_time": 1.05,
        "spread": 5.2,
        "pellets": 12,
        "auto": False,
        "fp_loc": (33.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.86, 0.86, 0.86),
        "tracer_col": (1.0, 0.50, 0.18),
    },
    "AssaultRifle": {
        "name": "RIFLE DE ASALTO",
        "icon_path": "/Game/Textures/T_Weapon_AssaultRifle",
        "mesh_path": "/Game/Models/SM_Rifle.SM_Rifle",
        "sfx": "SFX_Gun_Rifle",
        "reload_style": "mag_tactical",
        "is_melee": False,
        "damage": 44.0,
        "headshot_mult": 2.2,
        "range": 6200.0,
        "fire_rate": 0.11,
        "mag_size": 30,
        "reserve_max": 150,
        "reload_time": 1.40,
        "spread": 0.55,
        "pellets": 1,
        "auto": True,
        "fp_loc": (33.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.84, 0.84, 0.84),
        "tracer_col": (0.94, 0.78, 0.36),
    },
    "LMG": {
        "name": "AMETRALLADORA M249",
        "icon_path": "/Game/Textures/T_Weapon_LMG",
        "mesh_path": "/Game/Models/SM_LMG.SM_LMG",
        "sfx": "SFX_Gun_LMG",
        "reload_style": "belt_heavy",
        "is_melee": False,
        "damage": 38.0,
        "headshot_mult": 2.0,
        "range": 6200.0,
        "fire_rate": 0.092,
        "mag_size": 60,
        "reserve_max": 240,
        "reload_time": 2.05,
        "spread": 0.85,
        "pellets": 1,
        "auto": True,
        "fp_loc": (31.0, 16.0, -18.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.82, 0.82, 0.82),
        "tracer_col": (1.0, 0.72, 0.25),
    },
    "SniperDMR": {
        "name": "RIFLE FRANCOTIRADOR",
        "icon_path": "/Game/Textures/T_Weapon_SniperDMR",
        "mesh_path": "/Game/Models/SM_SniperDMR.SM_SniperDMR",
        "sfx": "SFX_Gun_Sniper",
        "reload_style": "bolt_mag",
        "is_melee": False,
        "damage": 165.0,
        "headshot_mult": 3.2,
        "range": 8800.0,
        "fire_rate": 0.86,
        "mag_size": 6,
        "reserve_max": 36,
        "reload_time": 1.65,
        "spread": 0.04,
        "pellets": 1,
        "auto": False,
        "fp_loc": (30.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.80, 0.80, 0.80),
        "tracer_col": (0.40, 0.92, 1.0),
    },
    "GrenadeLauncher": {
        "name": "LANZAGRANADAS M79",
        "icon_path": "/Game/Textures/T_Weapon_GrenadeLauncher",
        "mesh_path": "/Game/Models/SM_GrenadeLauncher.SM_GrenadeLauncher",
        "sfx": "SFX_Gun_Launcher",
        "reload_style": "launcher_breech",
        "is_melee": False,
        "damage": 195.0,
        "headshot_mult": 1.25,
        "range": 5200.0,
        "fire_rate": 0.90,
        "mag_size": 1,
        "reserve_max": 14,
        "reload_time": 1.50,
        "spread": 0.12,
        "pellets": 1,
        "auto": False,
        "aoe_radius": 330.0,
        "fp_loc": (32.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.86, 0.86, 0.86),
        "tracer_col": (1.0, 0.45, 0.12),
    },
    "Revolver": {
        "name": "REVOLVER .44 MAGNUM",
        "icon_path": "/Game/Textures/T_Weapon_Revolver",
        "mesh_path": "/Game/Models/SM_Revolver.SM_Revolver",
        "sfx": "SFX_Gun_Revolver",
        "reload_style": "revolver_cylinder",
        "is_melee": False,
        "damage": 98.0,
        "headshot_mult": 2.8,
        "range": 6000.0,
        "fire_rate": 0.40,
        "mag_size": 6,
        "reserve_max": 48,
        "reload_time": 1.50,
        "spread": 0.18,
        "pellets": 1,
        "auto": False,
        "fp_loc": (34.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.88, 0.88, 0.88),
        "tracer_col": (1.0, 0.78, 0.28),
    },
    "VectorSMG": {
        "name": "SUBFUSIL VECTOR .45",
        "icon_path": "/Game/Textures/T_Weapon_VectorSMG",
        "mesh_path": "/Game/Models/SM_VectorSMG.SM_VectorSMG",
        "sfx": "SFX_Gun_Vector",
        "reload_style": "pistol_slide",
        "is_melee": False,
        "damage": 27.0,
        "headshot_mult": 2.05,
        "range": 4800.0,
        "fire_rate": 0.058,
        "mag_size": 36,
        "reserve_max": 216,
        "reload_time": 1.15,
        "spread": 0.75,
        "pellets": 1,
        "auto": True,
        "fp_loc": (33.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.86, 0.86, 0.86),
        "tracer_col": (0.95, 0.90, 0.48),
    },
    "CombatShotgun": {
        "name": "ESCOPETA SPAS-12",
        "icon_path": "/Game/Textures/T_Weapon_CombatShotgun",
        "mesh_path": "/Game/Models/SM_CombatShotgun.SM_CombatShotgun",
        "sfx": "SFX_Gun_CombatShotgun",
        "reload_style": "shell_pump",
        "is_melee": False,
        "damage": 17.0,
        "headshot_mult": 1.75,
        "range": 3000.0,
        "fire_rate": 0.28,
        "mag_size": 8,
        "reserve_max": 64,
        "reload_time": 1.65,
        "spread": 4.4,
        "pellets": 9,
        "auto": False,
        "fp_loc": (33.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.84, 0.84, 0.84),
        "tracer_col": (1.0, 0.60, 0.22),
    },
    "BurstRifle": {
        "name": "FUSIL BULLPUP FAMAS",
        "icon_path": "/Game/Textures/T_Weapon_BurstRifle",
        "mesh_path": "/Game/Models/SM_BurstRifle.SM_BurstRifle",
        "sfx": "SFX_Gun_BurstRifle",
        "reload_style": "mag_tactical",
        "is_melee": False,
        "damage": 40.0,
        "headshot_mult": 2.45,
        "range": 6400.0,
        "fire_rate": 0.36,
        "burst_count": 3,
        "mag_size": 30,
        "reserve_max": 180,
        "reload_time": 1.35,
        "spread": 0.35,
        "pellets": 1,
        "auto": False,
        "fp_loc": (32.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.84, 0.84, 0.84),
        "tracer_col": (0.75, 0.95, 0.55),
    },
    "TacticalCarbine": {
        "name": "CARABINA SILENCIADA M4",
        "icon_path": "/Game/Textures/T_Weapon_TacticalCarbine",
        "mesh_path": "/Game/Models/SM_TacticalCarbine.SM_TacticalCarbine",
        "sfx": "SFX_Gun_Carbine",
        "reload_style": "mag_tactical",
        "is_melee": False,
        "damage": 39.0,
        "headshot_mult": 2.35,
        "range": 5800.0,
        "fire_rate": 0.095,
        "mag_size": 32,
        "reserve_max": 192,
        "reload_time": 1.20,
        "spread": 0.40,
        "pellets": 1,
        "auto": True,
        "fp_loc": (33.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.84, 0.84, 0.84),
        "tracer_col": (0.82, 0.92, 0.72),
    },
    "HeavySniper": {
        "name": "RIFLE ANTIMATERIAL .50",
        "icon_path": "/Game/Textures/T_Weapon_HeavySniper",
        "mesh_path": "/Game/Models/SM_HeavySniper.SM_HeavySniper",
        "sfx": "SFX_Gun_HeavySniper",
        "reload_style": "bolt_mag",
        "is_melee": False,
        "damage": 290.0,
        "headshot_mult": 3.5,
        "pierce_count": 3,
        "range": 9500.0,
        "fire_rate": 1.05,
        "mag_size": 5,
        "reserve_max": 30,
        "reload_time": 2.10,
        "spread": 0.03,
        "pellets": 1,
        "auto": False,
        "fp_loc": (29.0, 16.0, -18.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.76, 0.76, 0.76),
        "tracer_col": (1.0, 0.88, 0.45),
    },
    "Minigun": {
        "name": "ROTATIVA VULCAN M134",
        "icon_path": "/Game/Textures/T_Weapon_Minigun",
        "mesh_path": "/Game/Models/SM_Minigun.SM_Minigun",
        "sfx": "SFX_Gun_Minigun",
        "reload_style": "belt_heavy",
        "is_melee": False,
        "damage": 24.0,
        "headshot_mult": 1.65,
        "range": 5800.0,
        "fire_rate": 0.048,
        "mag_size": 120,
        "reserve_max": 360,
        "reload_time": 2.45,
        "spread": 1.75,
        "pellets": 1,
        "auto": True,
        "fp_loc": (30.0, 17.0, -19.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.78, 0.78, 0.78),
        "tracer_col": (1.0, 0.65, 0.18),
    },
    "Crossbow": {
        "name": "BALLESTA EXPLOSIVA X8",
        "icon_path": "/Game/Textures/T_Weapon_Crossbow",
        "mesh_path": "/Game/Models/SM_Crossbow.SM_Crossbow",
        "sfx": "SFX_Gun_Crossbow",
        "reload_style": "crossbow_draw",
        "is_melee": False,
        "damage": 225.0,
        "headshot_mult": 2.0,
        "aoe_radius": 215.0,
        "range": 6800.0,
        "fire_rate": 0.88,
        "mag_size": 1,
        "reserve_max": 22,
        "reload_time": 1.35,
        "spread": 0.08,
        "pellets": 1,
        "auto": False,
        "fp_loc": (31.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.82, 0.82, 0.82),
        "tracer_col": (1.0, 0.25, 0.25),
    },
    "PlasmaRifle": {
        "name": "RIFLE DE PLASMA CRYO-03",
        "icon_path": "/Game/Textures/T_Weapon_PlasmaRifle",
        "mesh_path": "/Game/Models/SM_PlasmaRifle.SM_PlasmaRifle",
        "sfx": "SFX_Gun_Plasma",
        "reload_style": "energy_vent",
        "is_melee": False,
        "damage": 58.0,
        "headshot_mult": 2.3,
        "pierce_count": 2,
        "range": 6800.0,
        "fire_rate": 0.145,
        "mag_size": 28,
        "reserve_max": 168,
        "reload_time": 1.55,
        "spread": 0.18,
        "pellets": 1,
        "auto": True,
        "fp_loc": (31.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.82, 0.82, 0.82),
        "tracer_col": (0.18, 0.96, 1.0),
    },
    "RocketLauncher": {
        "name": "LANZACOHETES M202 QUAD",
        "icon_path": "/Game/Textures/T_Weapon_RocketLauncher",
        "mesh_path": "/Game/Models/SM_RocketLauncher.SM_RocketLauncher",
        "sfx": "SFX_Gun_Rocket",
        "reload_style": "launcher_breech",
        "is_melee": False,
        "damage": 270.0,
        "headshot_mult": 1.25,
        "aoe_radius": 410.0,
        "range": 7200.0,
        "fire_rate": 0.82,
        "mag_size": 4,
        "reserve_max": 16,
        "reload_time": 2.30,
        "spread": 0.12,
        "pellets": 1,
        "auto": False,
        "fp_loc": (30.0, 17.0, -19.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.80, 0.80, 0.80),
        "tracer_col": (1.0, 0.42, 0.08),
    },
    "DesertEagle": {
        "name": "DESERT EAGLE .50 AE",
        "icon_path": "/Game/Textures/T_Weapon_DesertEagle",
        "mesh_path": "/Game/Models/SM_DesertEagle.SM_DesertEagle",
        "sfx": "SFX_Gun_Deagle",
        "reload_style": "pistol_slide",
        "is_melee": False,
        "damage": 112.0,
        "headshot_mult": 2.65,
        "range": 6200.0,
        "fire_rate": 0.36,
        "mag_size": 7,
        "reserve_max": 49,
        "reload_time": 1.30,
        "spread": 0.20,
        "pellets": 1,
        "auto": False,
        "fp_loc": (34.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.88, 0.88, 0.88),
        "tracer_col": (1.0, 0.82, 0.34),
    },
    "MP7": {
        "name": "SUBFUSIL MP7A1",
        "icon_path": "/Game/Textures/T_Weapon_MP7",
        "mesh_path": "/Game/Models/SM_MP7.SM_MP7",
        "sfx": "SFX_Gun_MP7",
        "reload_style": "pistol_slide",
        "is_melee": False,
        "damage": 28.0,
        "headshot_mult": 2.15,
        "range": 5000.0,
        "fire_rate": 0.062,
        "mag_size": 40,
        "reserve_max": 240,
        "reload_time": 1.18,
        "spread": 0.65,
        "pellets": 1,
        "auto": True,
        "fp_loc": (33.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.86, 0.86, 0.86),
        "tracer_col": (0.62, 0.92, 1.0),
    },
    "AA12": {
        "name": "ESCOPETA AUTO AA-12",
        "icon_path": "/Game/Textures/T_Weapon_AA12",
        "mesh_path": "/Game/Models/SM_AA12.SM_AA12",
        "sfx": "SFX_Gun_AA12",
        "reload_style": "mag_tactical",
        "is_melee": False,
        "damage": 15.0,
        "headshot_mult": 1.75,
        "range": 2900.0,
        "fire_rate": 0.22,
        "mag_size": 16,
        "reserve_max": 80,
        "reload_time": 1.65,
        "spread": 4.5,
        "pellets": 8,
        "auto": True,
        "fp_loc": (32.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.84, 0.84, 0.84),
        "tracer_col": (1.0, 0.56, 0.22),
    },
    "AK47": {
        "name": "FUSIL AK-47 CLASICO",
        "icon_path": "/Game/Textures/T_Weapon_AK47",
        "mesh_path": "/Game/Models/SM_AK47.SM_AK47",
        "sfx": "SFX_Gun_AK47",
        "reload_style": "mag_tactical",
        "is_melee": False,
        "damage": 52.0,
        "headshot_mult": 2.35,
        "range": 6600.0,
        "fire_rate": 0.115,
        "mag_size": 30,
        "reserve_max": 180,
        "reload_time": 1.45,
        "spread": 0.60,
        "pellets": 1,
        "auto": True,
        "fp_loc": (32.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.84, 0.84, 0.84),
        "tracer_col": (0.98, 0.72, 0.30),
    },
    "SCAR_H": {
        "name": "FUSIL SCAR-H 7.62",
        "icon_path": "/Game/Textures/T_Weapon_SCAR_H",
        "mesh_path": "/Game/Models/SM_SCAR_H.SM_SCAR_H",
        "sfx": "SFX_Gun_SCAR",
        "reload_style": "mag_tactical",
        "is_melee": False,
        "damage": 58.0,
        "headshot_mult": 2.45,
        "range": 7000.0,
        "fire_rate": 0.13,
        "mag_size": 20,
        "reserve_max": 140,
        "reload_time": 1.38,
        "spread": 0.35,
        "pellets": 1,
        "auto": True,
        "fp_loc": (32.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.84, 0.84, 0.84),
        "tracer_col": (0.86, 0.96, 0.56),
    },
    "Railgun": {
        "name": "CAÑON RAILGUN XR",
        "icon_path": "/Game/Textures/T_Weapon_Railgun",
        "mesh_path": "/Game/Models/SM_Railgun.SM_Railgun",
        "sfx": "SFX_Gun_Railgun",
        "reload_style": "energy_vent",
        "is_melee": False,
        "damage": 320.0,
        "headshot_mult": 3.0,
        "pierce_count": 4,
        "range": 9500.0,
        "fire_rate": 0.95,
        "mag_size": 4,
        "reserve_max": 24,
        "reload_time": 1.85,
        "spread": 0.02,
        "pellets": 1,
        "auto": False,
        "fp_loc": (29.0, 16.0, -18.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.76, 0.76, 0.76),
        "tracer_col": (0.28, 0.96, 1.0),
    },
    "SawedOff": {
        "name": "RECORTADA LUPARA .12",
        "icon_path": "/Game/Textures/T_Weapon_SawedOff",
        "mesh_path": "/Game/Models/SM_SawedOff.SM_SawedOff",
        "sfx": "SFX_Gun_SawedOff",
        "reload_style": "break_action",
        "is_melee": False,
        "damage": 22.0,
        "headshot_mult": 1.85,
        "range": 2100.0,
        "fire_rate": 0.45,
        "mag_size": 2,
        "reserve_max": 32,
        "reload_time": 1.00,
        "spread": 6.0,
        "pellets": 14,
        "auto": False,
        "fp_loc": (33.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.86, 0.86, 0.86),
        "tracer_col": (1.0, 0.48, 0.16),
    },
    "RayGun": {
        "name": "RAYGUN MK-II PROTOTIPO",
        "icon_path": "/Game/Textures/T_Weapon_RayGun",
        "mesh_path": "/Game/Models/SM_RayGun.SM_RayGun",
        "sfx": "SFX_Gun_RayGun",
        "reload_style": "energy_vent",
        "is_melee": False,
        "damage": 215.0,
        "headshot_mult": 1.80,
        "aoe_radius": 195.0,
        "range": 6400.0,
        "fire_rate": 0.32,
        "mag_size": 20,
        "reserve_max": 140,
        "reload_time": 1.40,
        "spread": 0.10,
        "pellets": 1,
        "auto": False,
        "fp_loc": (34.0, 15.0, -17.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.86, 0.86, 0.86),
        "tracer_col": (0.16, 1.0, 0.35),
    },
    "GaussGatling": {
        "name": "CAÑON GAUSS PESADO",
        "icon_path": "/Game/Textures/T_Weapon_GaussGatling",
        "mesh_path": "/Game/Models/SM_GaussGatling.SM_GaussGatling",
        "sfx": "SFX_Gun_Gauss",
        "reload_style": "belt_heavy",
        "is_melee": False,
        "damage": 30.0,
        "headshot_mult": 1.85,
        "pierce_count": 2,
        "range": 6200.0,
        "fire_rate": 0.055,
        "mag_size": 100,
        "reserve_max": 400,
        "reload_time": 2.25,
        "spread": 0.85,
        "pellets": 1,
        "auto": True,
        "fp_loc": (30.0, 17.0, -19.0),
        "fp_rot": (0.0, 0.0, 0.0),
        "fp_scale": (0.78, 0.78, 0.78),
        "tracer_col": (1.0, 0.35, 0.22),
    },
}

LOCKER_POOL = [
    "HeavyPistol", "SMG", "PDW", "Shotgun", "DoubleBarrel",
    "AssaultRifle", "LMG", "SniperDMR", "GrenadeLauncher",
    "Revolver", "VectorSMG", "CombatShotgun", "BurstRifle", "TacticalCarbine",
    "HeavySniper", "Minigun", "Crossbow", "PlasmaRifle", "RocketLauncher",
    "DesertEagle", "MP7", "AA12", "AK47", "SCAR_H",
    "Railgun", "SawedOff", "RayGun", "GaussGatling",
]

ROOM_BOX_MAX_USES = {1: 2, 2: 2}  # Sala 1 y 2: max 2 giros; Sala 3 y 4 sin limite ("a lo que ajuste de puntos")

# #############################################################################
#  [SECCION 2] CONFIGURACION DE LOS 5 SECTORES / SALAS (ROOMS_CONFIG)
#  Limites X/Y de cada sala, numero de enemigos, multiplicador de HP,
#  probabilidad de perros (beast_chance) y arena ampliada del Jefe Final (Sala 5).
# #############################################################################
ROOMS_CONFIG = {
    1: {"display_name": "SECTOR 1: CASA ABANDONADA", "short_name": "Casa Abandonada", "shape": "RectangleGable", "center_x": 0.0,    "x_min": -1100.0, "x_max": 1100.0,  "y_half": 640.0,  "door_x": 1100.0,  "total_enemies": 12, "beast_chance": 0.16, "hp_mult": 0.80, "spawn_interval": 2.10, "max_concurrent": 5, "enemy_damage": 16.0, "speed_mult": 0.88, "atk_cd": 1.25, "kill_pts": 95,  "hs_bonus": 25},
    2: {"display_name": "SECTOR 2: ALMACEN EN CRUZ", "short_name": "Almacen en Cruz", "shape": "CrossAlcove",    "center_x": 2200.0, "x_min":  1100.0, "x_max": 3300.0,  "y_half": 740.0,  "door_x": 3300.0,  "total_enemies": 16, "beast_chance": 0.28, "hp_mult": 0.98, "spawn_interval": 1.75, "max_concurrent": 5, "enemy_damage": 19.0, "speed_mult": 0.94, "atk_cd": 1.15, "kill_pts": 105, "hs_bonus": 25},
    3: {"display_name": "SECTOR 3: BIOLAB OCTOGONAL", "short_name": "BioLab Octogonal", "shape": "OctagonDome",   "center_x": 4500.0, "x_min":  3300.0, "x_max": 5700.0,  "y_half": 840.0,  "door_x": 5700.0,  "total_enemies": 22, "beast_chance": 0.38, "hp_mult": 1.25, "spawn_interval": 1.35, "max_concurrent": 6, "enemy_damage": 22.0, "speed_mult": 1.00, "atk_cd": 1.05, "kill_pts": 115, "hs_bonus": 30},
    4: {"display_name": "SECTOR 4: TUNEL DE TURBINAS", "short_name": "Tunel Turbinas", "shape": "HexTunnel",      "center_x": 6700.0, "x_min":  5700.0, "x_max": 7700.0,  "y_half": 700.0,  "door_x": 7700.0,  "total_enemies": 30, "beast_chance": 0.45, "hp_mult": 1.50, "spawn_interval": 1.10, "max_concurrent": 6, "enemy_damage": 25.0, "speed_mult": 1.00, "atk_cd": 1.05, "kill_pts": 125, "hs_bonus": 35},
    5: {"display_name": "SECTOR 5: ROTONDA OMEGA-09", "short_name": "Rotonda Omega-09", "shape": "CircleRotunda", "center_x": 10460.0, "x_min":  7700.0, "x_max": 13214.0, "y_half": 2280.0, "door_x": 99999.0, "total_enemies": 1,  "beast_chance": 0.00, "hp_mult": 1.80, "spawn_interval": 99.0, "max_concurrent": 1, "enemy_damage": 34.0, "speed_mult": 1.00, "atk_cd": 1.05, "kill_pts": 500, "hs_bonus": 50},
}

# Progresion atmosferica de terror unica por sala (niebla + temperatura interpolada suavemente al cruzar sectores)
ROOM_FOG_PROFILES = {
    1: {"color": (0.028, 0.036, 0.034), "density": 0.0082, "falloff": 0.24, "opacity": 0.42, "vol_scat": 1.45},
    2: {"color": (0.074, 0.052, 0.026), "density": 0.0072, "falloff": 0.24, "opacity": 0.38, "vol_scat": 1.45},
    3: {"color": (0.020, 0.088, 0.076), "density": 0.0088, "falloff": 0.22, "opacity": 0.42, "vol_scat": 1.75},
    4: {"color": (0.098, 0.038, 0.018), "density": 0.0104, "falloff": 0.20, "opacity": 0.46, "vol_scat": 1.95},
    5: {"color": (0.118, 0.018, 0.016), "density": 0.0084, "falloff": 0.19, "opacity": 0.40, "vol_scat": 2.15},
}

# Color Grading cinematografico por sector para ZompickMasterPPV + subtitulo narrativo al cruzar puertas
ROOM_PPV_PROFILES = {
    1: {
        "temp": 5350.0, "sat": (0.88, 0.92, 0.96, 0.92), "con": (1.06, 1.06, 1.08, 1.05), "gain": (0.94, 0.98, 1.04, 1.0),
        "sub": "MADERA PODRIDA  ·  LUZ DE LUNA FRIA  ·  CONTENCION NIVEL 1",
    },
    2: {
        "temp": 6650.0, "sat": (0.96, 0.94, 0.88, 0.95), "con": (1.08, 1.07, 1.05, 1.06), "gain": (1.04, 0.99, 0.91, 1.0),
        "sub": "CARGA INDUSTRIAL  ·  VAPOR DE SODIO  ·  CONTENCION NIVEL 2",
    },
    3: {
        "temp": 5500.0, "sat": (0.94, 1.06, 1.04, 0.98), "con": (1.08, 1.08, 1.08, 1.06), "gain": (0.91, 1.04, 1.02, 1.0),
        "sub": "CRIO-MUTAGENOS  ·  BIOLUMINISCENCIA  ·  CONTENCION NIVEL 3",
    },
    4: {
        "temp": 6900.0, "sat": (1.02, 0.95, 0.88, 0.96), "con": (1.11, 1.09, 1.07, 1.08), "gain": (1.05, 0.96, 0.89, 1.0),
        "sub": "BOBINAS DE ALTA TENSION  ·  VAPOR TERMICO  ·  CONTENCION NIVEL 4",
    },
    5: {
        "temp": 7300.0, "sat": (1.08, 0.93, 0.92, 1.00), "con": (1.13, 1.10, 1.10, 1.10), "gain": (1.07, 0.93, 0.91, 1.0),
        "sub": "NUCLEO DEL REACTOR  ·  AMENAZA OMEGA-09  ·  PROTOCOLO FINAL",
    },
}

# Probabilidades de variantes de zombis (fat_prob, dwarf_prob); el resto es zombi estandar
ZOMBIE_VARIANT_CHANCES = {
    1: (0.22, 0.22),
    2: (0.25, 0.25),
    3: (0.28, 0.26),
    4: (0.30, 0.28),
    5: (0.25, 0.25),
}

# Paletas ricas y bien iluminadas por spawn (verdes putridos, cafes tierra, oliva, ocre y ceniza) conservando el relieve 2K
ZOMBIE_SKIN_TINTS = [
    (0.74, 1.25, 0.64),  # Verde putrido / necrotico
    (1.26, 0.85, 0.58),  # Cafe tierra podrida
    (0.96, 1.20, 0.64),  # Verde oliva pantanoso
    (1.18, 0.92, 0.68),  # Cafe barro / cuero seco
    (0.86, 1.06, 1.18),  # Gris cadaverico frio
    (1.25, 1.05, 0.66),  # Ocre descompuesto
]
ZOMBIE_CLOTH_TINTS = [
    (1.02, 0.96, 0.88),
    (0.88, 0.96, 1.06),
    (1.06, 0.92, 0.80),
    (0.86, 1.02, 0.86),
    (1.04, 0.88, 0.84),
]
BEAST_FUR_TINTS = [
    (1.08, 1.00, 0.95),
    (0.94, 0.92, 0.96),
    (1.12, 0.96, 0.88),
    (0.98, 1.02, 1.06),
]

SECTOR_HUD_COLORS = {
    1: (1.00, 0.74, 0.28, 1.0),  # Sala 1: Ambar calido (Casa Abandonada)
    2: (0.98, 0.84, 0.22, 1.0),  # Sala 2: Oro industrial (Almacen en Cruz)
    3: (0.20, 0.96, 0.84, 1.0),  # Sala 3: Bio-Cian (BioLab Octogonal)
    4: (1.00, 0.48, 0.16, 1.0),  # Sala 4: Naranja Alta Tension (Tunel de Turbinas)
    5: (1.00, 0.18, 0.16, 1.0),  # Sala 5: Carmesi Sangre (Nucleo Final Boss)
}

# Calibracion estricta de 3 fases del Jefe Final OMEGA-09 (5000 HP)
# Regla estricta: Fase 3 (<=10%) conserva EXACTAMENTE velocidad y cadencias de Fase 2 (frenesi 100% visual)
BOSS_PHASE_STATS = {
    1: {
        "speed": 390.0, "melee_dmg": 36.0,
        "ranged_cd": 1.65, "orb_spread": (-16.5, 0.0, 16.5), "orb_dmg": 22.0, "orb_telegraph": 0.44,
        "bomb_cd": 4.30, "bomb_count": 2, "bomb_dmg": 32.0,
        "laser_cd": 5.30, "laser_charge": 0.85, "laser_arc": 0.64, "laser_dmg": 16.0,
        "dash_cd": 5.80, "dash_telegraph": 0.42, "slam_dmg": 28.0,
        "hound_wave_cd": 13.5, "hound_wave_count": 3,
    },
    2: {
        "speed": 465.0, "melee_dmg": 42.0,
        "ranged_cd": 1.15, "orb_spread": (-26.0, -13.0, 0.0, 13.0, 26.0), "orb_dmg": 26.0, "orb_telegraph": 0.34,
        "bomb_cd": 3.20, "bomb_count": 3, "bomb_dmg": 38.0,
        "laser_cd": 3.90, "laser_charge": 0.68, "laser_arc": 0.84, "laser_dmg": 20.0,
        "dash_cd": 4.40, "dash_telegraph": 0.34, "slam_dmg": 34.0,
        "hound_wave_cd": 11.0, "hound_wave_count": 4,
    },
}
BOSS_PHASE_STATS[3] = dict(BOSS_PHASE_STATS[2])


def _make_key(key_name):
    k = unreal.Key()
    k.set_editor_property("key_name", unreal.Name(key_name))
    return k


KEY_LMB = _make_key("LeftMouseButton")
KEY_RMB = _make_key("RightMouseButton")
KEY_1 = _make_key("One")
KEY_2 = _make_key("Two")
KEY_E = _make_key("E")
KEY_F = _make_key("F")
KEY_X = _make_key("X")
KEY_R = _make_key("R")
KEY_P = _make_key("P")
KEY_TAB = _make_key("Tab")
KEY_M = _make_key("M")
KEY_C = _make_key("C")
KEY_K = _make_key("K")
KEY_Q = _make_key("Q")
KEY_B = _make_key("B")
KEY_F1 = _make_key("F1")
KEY_F2 = _make_key("F2")
KEY_ENTER = _make_key("Enter")
KEY_LSHIFT = _make_key("LeftShift")
KEY_MW_UP = _make_key("MouseScrollUp")
KEY_MW_DN = _make_key("MouseScrollDown")

# #############################################################################
#  CONTROLES DE CONSOLA (XBOX / PS5 DUALSENSE / PS4 DUALSHOCK)
# #############################################################################
GP_A = _make_key("Gamepad_FaceButton_Bottom")          # Xbox A  / PS Equis (X)
GP_B = _make_key("Gamepad_FaceButton_Right")           # Xbox B  / PS Circulo (O)
GP_X = _make_key("Gamepad_FaceButton_Left")            # Xbox X  / PS Cuadrado
GP_Y = _make_key("Gamepad_FaceButton_Top")             # Xbox Y  / PS Triangulo
GP_LB = _make_key("Gamepad_LeftShoulder")              # LB / L1
GP_RB = _make_key("Gamepad_RightShoulder")             # RB / R1
GP_LT = _make_key("Gamepad_LeftTrigger")               # LT / L2
GP_RT = _make_key("Gamepad_RightTrigger")              # RT / R2
GP_LT_AXIS = _make_key("Gamepad_LeftTriggerAxis")
GP_RT_AXIS = _make_key("Gamepad_RightTriggerAxis")
GP_LX = _make_key("Gamepad_LeftX")
GP_LY = _make_key("Gamepad_LeftY")
GP_RX = _make_key("Gamepad_RightX")
GP_RY = _make_key("Gamepad_RightY")
GP_L3 = _make_key("Gamepad_LeftThumbstick")            # L3 (Correr / Sprint)
GP_START = _make_key("Gamepad_Special_Right")          # Start / Options (Pausa)
GP_SELECT = _make_key("Gamepad_Special_Left")          # Back / Share
GP_DPAD_RIGHT = _make_key("Gamepad_DPad_Right")        # Inspeccionar arma
GP_DPAD_LEFT = _make_key("Gamepad_DPad_Left")
GP_DPAD_UP = _make_key("Gamepad_DPad_Up")
GP_DPAD_DOWN = _make_key("Gamepad_DPad_Down")


# =============================================================================
# GEOMETRIA DE RAYCAST EXACTO (CERO AUTOAPUNTADO)
# =============================================================================
# #############################################################################
#  [SECCION 3] MATEMATICA DE RAYCAST PURO (ESFERA CABEZA + CAPSULA CUERPO)
#  Calcula sin autoapuntado si el disparo desde la camara golpea la esfera
#  de la cabeza (Headshot) o la capsula del cuerpo del enemigo.
# #############################################################################
def _ray_sphere_intersect(orig, rdir, center, radius):
    oc_x = orig.x - center.x
    oc_y = orig.y - center.y
    oc_z = orig.z - center.z
    b = oc_x * rdir.x + oc_y * rdir.y + oc_z * rdir.z
    c = (oc_x * oc_x + oc_y * oc_y + oc_z * oc_z) - (radius * radius)
    disc = b * b - c
    if disc < 0.0:
        return None
    sq = math.sqrt(disc)
    t1 = -b - sq
    if t1 > 1.0:
        return t1
    t2 = -b + sq
    if t2 > 1.0:
        return t2
    return None


def _ray_segment_closest_dist_t(orig, rdir, p0, p1):
    """Distancia minima entre un rayo (orig + t*rdir, t>=0) y el segmento [p0, p1]. Devuelve (t_ray, dist)."""
    ux, uy, uz = rdir.x, rdir.y, rdir.z
    vx, vy, vz = p1.x - p0.x, p1.y - p0.y, p1.z - p0.z
    wx, wy, wz = orig.x - p0.x, orig.y - p0.y, orig.z - p0.z

    a = ux * ux + uy * uy + uz * uz  # ~1.0
    b = ux * vx + uy * vy + uz * vz
    c = vx * vx + vy * vy + vz * vz
    d = ux * wx + uy * wy + uz * wz
    e = vx * wx + vy * wy + vz * wz
    denom = a * c - b * b

    if denom < 1e-6:
        t_ray = max(0.0, -d / max(a, 1e-6))
        s_seg = 0.0
    else:
        t_ray = (b * e - c * d) / denom
        if t_ray < 0.0:
            t_ray = 0.0
            s_seg = max(0.0, min(1.0, e / max(c, 1e-6)))
        else:
            s_seg = (a * e - b * d) / denom
            if s_seg < 0.0:
                s_seg = 0.0
                t_ray = max(0.0, -d / max(a, 1e-6))
            elif s_seg > 1.0:
                s_seg = 1.0
                t_ray = max(0.0, (b - d) / max(a, 1e-6))

    dx = (orig.x + u_mul(t_ray, ux)) - (p0.x + s_seg * vx)
    dy = (orig.y + u_mul(t_ray, uy)) - (p0.y + s_seg * vy)
    dz = (orig.z + u_mul(t_ray, uz)) - (p0.z + s_seg * vz)
    return t_ray, math.sqrt(dx * dx + dy * dy + dz * dz)


def u_mul(a, b):
    return a * b


def _ray_capsule_intersect(orig, rdir, p0, p1, radius):
    t_ray, dist = _ray_segment_closest_dist_t(orig, rdir, p0, p1)
    if dist <= radius and t_ray > 1.0:
        return max(1.0, t_ray - math.sqrt(max(0.0, radius * radius - dist * dist)))
    return None


def _perturb_dir_deg(fwd, right, up, spread_deg):
    if spread_deg <= 0.001:
        return fwd
    rad = math.radians(spread_deg)
    ang = random.uniform(0.0, math.tau)
    mag = rad * math.sqrt(random.random())
    ox = math.cos(ang) * mag
    oy = math.sin(ang) * mag
    dx = fwd.x + right.x * ox + up.x * oy
    dy = fwd.y + right.y * ox + up.y * oy
    dz = fwd.z + right.z * ox + up.z * oy
    inv = 1.0 / max(1e-6, math.sqrt(dx * dx + dy * dy + dz * dz))
    return unreal.Vector(dx * inv, dy * inv, dz * inv)


# #############################################################################
#  [SECCION 4] CLASE PRINCIPAL DEL JUEGO (ZompickGameSession)
#  Controlador central: guarda estado del jugador, inventario [1]/[2],
#  pools de actores (Object Pooling), enemigos activos, audio y widgets UMG.
# #############################################################################
class ZompickGameSession:
    def __init__(self):
        self.active_world_name = None
        self.state = "MAIN_MENU"
        self.prev_state_before_settings = "MAIN_MENU"
        self.quality_idx = 3
        self.master_volume = 1.0
        self.mouse_sensitivity = 1.0

        # Estadisticas del Jugador + Rastro Suave de Daño en HUD
        self.hp = 100.0
        self.max_hp = 100.0
        self.hp_trail = 100.0
        self.shield_active = False
        self.shield_timer = 0.0
        self.shield_max_duration = 8.0
        self.shield_hp = 0.0
        self.shield_trail = 0.0
        self.points = 50

        # Inventario Flexible de 2 Ranuras (1 y 2)
        self.slots = {
            1: {"id": "Knife", "mag": 0, "reserve": 0},
            2: {"id": "SmallPistol", "mag": 12, "reserve": 72},
        }
        self.active_slot = 2
        self.fire_cooldown = 0.0
        self.is_reloading = False
        self.reload_timer = 0.0
        self.reload_stage_idx = 0
        self.burst_shots_left = 0
        self.burst_timer = 0.0
        self.recoil_timer = 0.0
        self.equip_anim_timer = 0.0
        self.muzzle_flash_timer = 0.0
        self.hitmarker_timer = 0.0
        self.hitmarker_is_headshot = False
        self.hitinfo_timer = 0.0
        self.hitinfo_text = ""

        # Feedback de daño al jugador
        self.dmg_flash_timer = 0.0
        self.shield_flash_timer = 0.0
        self.heal_flash_timer = 0.0
        self.pickup_badge_timer = 0.0
        self.boss_cam_focus_timer = 0.0
        self.cam_shake_timer = 0.0
        self.dir_dmg = {"top": 0.0, "bottom": 0.0, "left": 0.0, "right": 0.0}
        self.player_death_timer = 0.0
        self.player_death_dur = 1.40
        self.death_thud_done = False
        self.death_cam_rot0 = None
        self.death_cam_wloc0 = None

        # Caja del Armero (Mystery Box)
        self.locker_state = "IDLE"      # "IDLE", "SPINNING", "OFFERING"
        self.locker_timer = 0.0
        self.locker_spin_tick = 0.0
        self.locker_spin_idx = 0
        self.locker_cooldown = 0.0
        self.locker_offered_weapon = None
        self.locker_active_info = None
        self.locker_display_actor = None
        self.locker_uses_in_room = 0

        # Progresion de las 5 Salas
        self.current_room = 1
        self.room_spawned_count = 0
        self.room_killed_count = 0
        self.room_total_enemies = ROOMS_CONFIG[1]["total_enemies"]
        self.has_room_key = False
        self.key_on_ground_actor = None
        self.key_alert_timer = 0.0
        self.spawn_timer = 1.2

        # Jefe Final (Sala 5 - 3 Fases 5000 HP) + Suministros + Animacion expresiva
        self.boss_actor = None
        self.boss_hp = 5000.0
        self.boss_max_hp = 5000.0
        self.boss_phase = 1
        self.boss_phase2 = False
        self.boss_phase3 = False
        self.boss_intro_timer = 0.0
        self.boss_intro_dur = 2.60
        self.boss_alert_timer = 0.0
        self.boss_slam_done = False
        self.boss_anim_state = "IDLE"
        self.boss_anim_timer = 0.0
        self.boss_anim_dur = 0.0
        self.boss_bomb_toss_timer = 0.0
        self.boss_stagger_cd = 0.0
        self.boss_burst_dmg = 0.0
        self.boss_burst_window = 0.0
        self.boss_p2_hounds_queue = []
        self.boss_p2_hound_timer = 0.0
        self.boss_p2_hounds_spawned = 0
        self.boss_hound_wave_timer = 11.5
        self.boss_hound_waves_count = 0
        self.boss_p3_spark_cd = 0.0
        self.boss_aura_mesh = None
        self.boss_aura_light = None
        self.boss_core_dmis = []
        self.boss_visor_dmis = []
        self.boss_laser_actor = None
        self.boss_telegraph_actor = None
        self.s5_drop_timer = 14.0
        self.s5_drop_toggle = 0
        self.s5_lights = []
        self.breach_window_actors = []
        self.boss_death_timer = 0.0
        self.boss_death_dur = 2.55
        self.boss_death_burst_cd = 0.0
        self.boss_death_actor = None
        self.boss_death_vis = None
        self.boss_death_limbs = {}
        self.boss_death_loc = None
        self.victory_menu_timer = 0.0
        self.obstacles_by_room = {1: [], 2: [], 3: [], 4: [], 5: []}
        self.fog_comp = None
        self.fog_cur_color = list(ROOM_FOG_PROFILES[1]["color"])
        self.fog_cur_density = float(ROOM_FOG_PROFILES[1]["density"])
        self.fog_cur_falloff = float(ROOM_FOG_PROFILES[1]["falloff"])
        self.fog_cur_opacity = float(ROOM_FOG_PROFILES[1]["opacity"])

        # Pools FX 3D + Balistica 3D Real (Cero esferas/lineas de debug) + Locomocion 1ra persona
        self.pool_explosions = []
        self.active_explosions = []
        self.pool_warn_rings = []
        self.pool_tracers = []
        self.active_tracers = []
        self.pool_shells = []
        self.active_shells = []
        self.pool_impacts_blood = []
        self.pool_impacts_spark = []
        self.active_impacts = []
        self.alt_spawns_by_room = {1: [], 2: [], 3: [], 4: [], 5: []}
        self.last_spawn_actor = None
        self.recoil_pos = 0.0
        self.recoil_vel = 0.0
        self.recoil_roll = 0.0
        self.minigun_spin_deg = 0.0
        self.comp_muzzle_mesh = None
        self.comp_reload_mag = None
        self.tracer_dmi_map = {}

        # Fase 3: ADS (Clic Derecho), Inspeccion [F], Camara Viva, PostProceso por Sala, Decals y VFX Volumetricos
        self.ads_alpha = 0.0
        self.inspect_timer = 0.0
        self.inspect_dur = 1.85
        self.strafe_roll = 0.0
        self.cam_recoil_pitch = 0.0
        self.explosion_trauma = 0.0
        self.xh_spread_px = 14.0
        self.kill_flash_timer = 0.0
        self.sector_intro_timer = 0.0
        self.sector_intro_dur = 3.10
        self.sector_intro_title = ""
        self.sector_intro_sub = ""
        self.master_ppv = None
        self.ppv_cur_temp = 5350.0
        self.ppv_cur_sat = [0.88, 0.92, 0.96, 0.92]
        self.ppv_cur_con = [1.06, 1.06, 1.08, 1.05]
        self.ppv_cur_gain = [0.94, 0.98, 1.04, 1.0]
        self.pool_bullet_holes = []
        self.bullet_hole_cursor = 0
        self.pool_blood_pools = []
        self.blood_pool_cursor = 0
        self.active_blood_pools = []
        self.pool_scorch_marks = []
        self.scorch_cursor = 0
        self.pool_smoke_puffs = []
        self.active_smoke_puffs = []
        self.pool_gore_chunks = []
        self.active_gore_chunks = []
        self.pool_dmg_nums = []
        self.active_dmg_nums = []
        self.ambient_embers = []
        self.spark_emitters = []
        self.steam_emitters = []
        self.env_fx_timer = 0.75

        self.walk_gait_phase = 0.0
        self.walk_step_sign = 1.0
        self.sprint_alpha = 0.0
        self.move_speed_alpha = 0.0
        self.hit_fov_pulse = 0.0
        self.prev_cam_rot = None
        self.sway_yaw = 0.0
        self.sway_pitch = 0.0
        self.land_dip = 0.0
        self.prev_falling = False
        self.attenuation_3d = None
        self.menu_cam_actor = None
        self.menu_diorama_active = False
        self.menu_diorama_clock = 0.0
        self.flicker_lights = []
        self.horror_beacons = []
        self.horror_creak_timer = 10.0
        self.heartbeat_timer = 0.0
        self.boss_menu_limbs = {}
        self.boss_menu_skm = None
        self.mixamo_cfg = {}
        self.mixamo_meshes = {}
        self.mixamo_anims = {}
        self.gameover_music_comp = None

        self.comp_fp_cam = None
        self.cam_base_loc = unreal.Vector(0.0, 0.0, 64.0)
        self.pawn_cmc = None
        self.base_walk_speed = 520.0

        # Pools y caches del nivel
        self.windows_by_room = {1: [], 2: [], 3: [], 4: [], 5: []}
        self.doors_by_from_room = {}
        self.all_doors_list = []
        self.lockers = []
        self.pool_zombies = []
        self.pool_zombies_fat = []
        self.pool_zombies_dwarf = []
        self.pool_beasts = []
        self.pool_keys = {}
        self.pool_drops = {"Medkit": [], "Shield": [], "Ammo": [], "Points": []}
        self.pool_boss_orbs = []
        self.pool_boss_bombs = []

        self.active_enemies = {}
        self.dying_enemies = []
        self.active_drops = []
        self.active_boss_projectiles = []
        self.active_boss_bombs = []
        self.boss_laser = None
        self.enemy_dmi_cache = {}
        self.enemy_dmi_info = {}

        self.comp_fp_arms = None
        self.comp_fp_knife = None
        self.comp_fp_gun = None
        self.comp_muzzle_mesh = None
        self.comp_reload_mag = None
        self.comp_muzzle_light = None
        self.comp_flashlight = None
        self.comp_fp_cam = None
        self._cached_pawn = None
        self.cam_base_loc = None
        self.pawn_cmc = None
        self.base_walk_speed = 0.0
        self.prev_cam_rot = None
        self.needs_fresh_reset = False
        self.flashlight_actor = None

        self.sfx_cache = {}
        self.tex_cache = {}
        self.mat_cache = {}
        self.mesh_cache = {}
        self.hud_initialized = False
        self.wc_map = {}
        self.uw_map = {}
        self.hud_refs = {}
        self.menu_refs = {}
        self.last_hud_cache = {}

        self.banner_text = ""
        self.banner_timer = 0.0
        self.interact_prompt = ""
        self.anim_clock = 0.0
        self.grace_timer = 0.0
        self.last_zombie_tint_idx = -1
        self.heal_flash_timer = 0.0
        self.pickup_badge_timer = 0.0
        self.pickup_badge_dur = 2.25
        self.pickup_badge_tex = ""
        self.pickup_badge_title = ""
        self.pickup_badge_sub = ""
        self.pickup_badge_col = (1.0, 0.86, 0.24)
        self.boss_cam_focus_timer = 0.0
        self.boss_spawn_xy = (10850.0, 0.0)
        self.boss_heal_spawn_timer = 16.0
        self.bgm_comp = None
        self.bgm_cur_vol = 0.0
        self.explosive_barrels = []
        self.upgrade_machines = []
        self.upgrade_display_actor = None
        self.upgrade_fx_timer = 0.0
        self.upgrade_fx_pos = None
        self.upgrade_fx_fwd = unreal.Vector(0.0, 0.0, 0.0)
        self.upgrade_fx_center_offset = unreal.Vector(0.0, 0.0, 0.0)
        self.upgrade_state = "IDLE"
        self.upgrade_slot_idx = 1
        self.upgrade_weapon_id = None
        self.upgrade_mesh_asset = None
        self.upgrade_fx_elapsed = 0.0
        self.upgrade_fx_total = 4.10
        self.upgrade_transformed = False
        self.upgrade_spark_cd = 0.0
        self.upgrade_spin_yaw = 0.0
        self.upgrade_energy_step = 0
        self.upgrade_active_machine = None
        self.upgrade_lights = []
        self._gp_rt_prev = False
        self._gp_rt_just_pressed = False
        self._gp_sprint_toggle = False
        self._using_gamepad = False
        self.menu_sel_idx = 0
        self.menu_nav_cooldown = 0.0
        self.last_death_sfx = None
        self.sector_ceiling_lights = {2: [], 3: [], 4: []}
        self.room_blackout_done = False
        self.room_blackout_timer = 0.0
        self.room_hound_rush_done = False
        self.event_hounds_alive = 0

    def _show_pickup_badge(self, tex_name, title, subtitle, accent_rgb=(1.0, 0.86, 0.24), dur=2.25):
        self.pickup_badge_tex = tex_name
        self.pickup_badge_title = title
        self.pickup_badge_sub = subtitle
        self.pickup_badge_col = tuple(accent_rgb)
        self.pickup_badge_dur = float(dur)
        self.pickup_badge_timer = float(dur)

    def show_banner(self, text, duration=1.8):
        self.banner_text = text
        self.banner_timer = min(float(duration), 2.1)

    def play_sfx(self, world, sfx_name, vol_mult=1.0, pitch=1.0):
        if self.master_volume <= 0.01 or not world:
            return
        try:
            snd = self.sfx_cache.get(sfx_name)
            if not snd:
                snd = unreal.load_object(None, f"/Game/Audio/{sfx_name}.{sfx_name}")
                if snd:
                    self.sfx_cache[sfx_name] = snd
            if snd:
                unreal.GameplayStatics.play_sound2d(world, snd, self.master_volume * vol_mult, pitch, 0.0)
        except Exception:
            pass

    def _play_gameover_music(self, world):
        """Reproduce la musica de derrota de terror (flatline + caja musical funebre) y la detiene al salir de Game Over."""
        self._stop_gameover_music()
        if self.master_volume <= 0.01 or not world:
            return
        try:
            snd = self.sfx_cache.get("SFX_GameOver_Music")
            if not snd:
                snd = unreal.load_object(None, "/Game/Audio/SFX_GameOver_Music.SFX_GameOver_Music")
                if snd:
                    self.sfx_cache["SFX_GameOver_Music"] = snd
            if snd:
                if hasattr(unreal.GameplayStatics, "spawn_sound2d"):
                    self.gameover_music_comp = unreal.GameplayStatics.spawn_sound2d(
                        world, snd, self.master_volume * 0.92, 1.0, 0.0
                    )
                else:
                    unreal.GameplayStatics.play_sound2d(world, snd, self.master_volume * 0.92, 1.0, 0.0)
        except Exception:
            self.play_sfx(world, "SFX_GameOver_Music", vol_mult=0.92, pitch=1.0)

    def _stop_gameover_music(self):
        comp = getattr(self, "gameover_music_comp", None)
        self.gameover_music_comp = None
        if comp and self._is_live_comp(comp):
            try:
                comp.stop()
            except Exception:
                pass

    def play_sfx_3d(self, world, sfx_name, loc, vol_mult=1.0, pitch=1.0):
        """Reproduce audio espacial 3D atenuado mediante /Game/Audio/SA_Zompick_3D (fallback seguro a 2D)."""
        if self.master_volume <= 0.01 or not world:
            return
        if loc is None:
            self.play_sfx(world, sfx_name, vol_mult=vol_mult, pitch=pitch)
            return
        try:
            snd = self.sfx_cache.get(sfx_name)
            if not snd:
                snd = unreal.load_object(None, f"/Game/Audio/{sfx_name}.{sfx_name}")
                if snd:
                    self.sfx_cache[sfx_name] = snd
            if not snd:
                return
            att = self.attenuation_3d if self._is_live_comp(self.attenuation_3d) else None
            unreal.GameplayStatics.play_sound_at_location(
                world, snd, loc,
                volume_multiplier=self.master_volume * vol_mult,
                pitch_multiplier=pitch,
                start_time=0.0,
                attenuation_settings=att,
            )
        except Exception:
            self.play_sfx(world, sfx_name, vol_mult=vol_mult, pitch=pitch)

    def _get_weapon_tex(self, weapon_id):
        path = WEAPONS_DB.get(weapon_id, {}).get("icon_path")
        if not path:
            return None
        t = self.tex_cache.get(path)
        if not t:
            t = unreal.load_object(None, f"{path}.{path.rsplit('/', 1)[-1]}") or unreal.load_asset(path)
            if t:
                self.tex_cache[path] = t
        return t

    def init_pie_world(self, world):
        self.active_world_name = world.get_path_name()
        self.hud_initialized = False
        self.wc_map.clear()
        self.uw_map.clear()
        self.hud_refs.clear()
        self.menu_refs.clear()
        self.last_hud_cache.clear()
        self.sfx_cache.clear()
        self.tex_cache.clear()
        self.mat_cache.clear()
        self.mesh_cache.clear()
        self.enemy_dmi_cache.clear()
        self.enemy_dmi_info.clear()
        self.boss_core_dmis.clear()
        self.boss_visor_dmis.clear()
        self.boss_aura_mesh = None
        self.boss_aura_light = None
        self.fog_comp = None
        self.dying_enemies.clear()
        self.comp_fp_arms = None
        self.comp_fp_knife = None
        self.comp_fp_gun = None
        self.comp_muzzle_mesh = None
        self.comp_reload_mag = None
        self.comp_muzzle_light = None
        self.comp_flashlight = None
        self.comp_fp_cam = None
        self._cached_pawn = None
        self.cam_base_loc = None
        self.pawn_cmc = None
        self.base_walk_speed = 0.0
        self.prev_cam_rot = None
        self.active_explosions.clear()
        self.player_death_timer = 0.0
        self.death_thud_done = False
        self.death_cam_rot0 = None
        self.death_cam_wloc0 = None
        self.boss_death_timer = 0.0
        self.boss_death_actor = None
        self.boss_death_vis = None
        self.boss_death_loc = None
        self.victory_menu_timer = 0.0
        self.obstacles_by_room = {1: [], 2: [], 3: [], 4: [], 5: []}
        self.needs_fresh_reset = False
        self.flashlight_actor = None
        self.hit_fov_pulse = 0.0
        self.menu_cam_actor = None
        self.menu_diorama_active = False
        self.menu_diorama_clock = 0.0
        self.flicker_lights = []
        self.horror_beacons = []
        self.horror_creak_timer = 10.0
        self.heartbeat_timer = 0.0
        self.boss_menu_limbs = {}
        self.boss_menu_skm = None
        self.mixamo_cfg = {}
        self.mixamo_meshes = {}
        self.mixamo_anims = {}
        self.gameover_music_comp = None
        self._load_mixamo_assets()
        self.attenuation_3d = unreal.load_object(None, "/Game/Audio/SA_Zompick_3D.SA_Zompick_3D") or unreal.load_asset("/Game/Audio/SA_Zompick_3D")

        try:
            unreal.WidgetLayoutLibrary.remove_all_widgets(world)
        except Exception:
            pass

        self._apply_render_quality_commands(world)

        for sname in [
            "SFX_Gun_Pistol", "SFX_Gun_HeavyPistol", "SFX_Gun_SMG", "SFX_Gun_PDW",
            "SFX_Gun_Shotgun", "SFX_Gun_DoubleBarrel", "SFX_Gun_Rifle", "SFX_Gun_LMG",
            "SFX_Gun_Sniper", "SFX_Gun_Launcher", "SFX_Explosion", "SFX_Door_Open",
            "SFX_Gun_Revolver", "SFX_Gun_Vector", "SFX_Gun_CombatShotgun", "SFX_Gun_BurstRifle",
            "SFX_Gun_Carbine", "SFX_Gun_HeavySniper", "SFX_Gun_Minigun", "SFX_Gun_Crossbow",
            "SFX_Gun_Plasma", "SFX_Gun_Rocket",
            "SFX_Gun_Deagle", "SFX_Gun_MP7", "SFX_Gun_AA12", "SFX_Gun_AK47",
            "SFX_Gun_SCAR", "SFX_Gun_Railgun", "SFX_Gun_SawedOff", "SFX_Gun_RayGun", "SFX_Gun_Gauss",
            "SFX_Gunshot_Pistol", "SFX_Gunshot_Heavy", "SFX_Knife_Slash",
            "SFX_Reload", "SFX_Reload_Heavy", "SFX_Reload_Energy", "SFX_HitMarker", "SFX_Enemy_Death",
            "SFX_Enemy_Death_1", "SFX_Enemy_Death_2", "SFX_Enemy_Death_3", "SFX_Enemy_Death_4",
            "SFX_Enemy_Death_5", "SFX_Enemy_Death_6", "SFX_Enemy_Death_7", "SFX_Enemy_Death_8",
            "SFX_Beast_Death_1", "SFX_Beast_Death_2", "SFX_Beast_Death_3",
            "SFX_Player_Hurt", "SFX_Shield_Break", "SFX_Horror_Creak", "SFX_LowHP_Heartbeat", "SFX_Pickup", "SFX_Locker_Buy", "SFX_Locker_Jingle", "SFX_UI_Click",
            "SFX_Pickup_Points", "SFX_Pickup_Shield", "SFX_Pickup_Heal", "SFX_Barrel_Explode",
            "SFX_Upgrade_Forge", "SFX_Upgrade_Jingle", "SFX_Upgrade_Ready", "SFX_Event_Blackout", "SFX_Fat_Pop",
            "SFX_Boss_LaserCharge", "SFX_Boss_LaserFire", "SFX_Boss_BombLaunch",
            "SFX_Boss_Alert", "SFX_Boss_Awaken", "SFX_Boss_Telegraph", "SFX_Boss_Roar", "SFX_Boss_Stagger",
            "SFX_Footstep", "SFX_GameOver", "SFX_GameOver_Music", "SFX_Victory", "BGM_Zompick_Ambient"
        ]:
            snd = unreal.load_object(None, f"/Game/Audio/{sname}.{sname}")
            if snd:
                self.sfx_cache[sname] = snd

        for btex in (
            "T_UI_Badge_MaxAmmo", "T_UI_Badge_Heal", "T_UI_Badge_Shield",
            "T_UI_Badge_Points", "T_UI_Badge_FinalBoss", "T_UI_Badge_Upgrade",
        ):
            t_p = f"/Game/Textures/{btex}"
            tobj = unreal.load_object(None, f"{t_p}.{btex}") or unreal.load_asset(t_p)
            if tobj:
                self.tex_cache[t_p] = tobj

        # Precarga de iconos, armas, poses FPS y variantes unicas de zombis para 0 ms de tirones!
        for wkey, wspec in WEAPONS_DB.items():
            self._get_weapon_tex(wkey)
            mp = wspec.get("mesh_path")
            if mp and mp not in self.mesh_cache:
                sm_obj = unreal.load_object(None, mp)
                if sm_obj:
                    self.mesh_cache[mp] = sm_obj

        extra_preload_meshes = [
            "/Game/Models/SM_FirstPersonArms.SM_FirstPersonArms",
            "/Game/Models/SM_FirstPersonArms_Pistol.SM_FirstPersonArms_Pistol",
            "/Game/Models/SM_FirstPersonArms_Knife.SM_FirstPersonArms_Knife",
            "/Game/Models/SM_ReloadMag_Curved.SM_ReloadMag_Curved",
            "/Game/Models/SM_ReloadMag_Pistol.SM_ReloadMag_Pistol",
            "/Game/Models/SM_ReloadShell_12G.SM_ReloadShell_12G",
            "/Game/Models/SM_Zombie_Body.SM_Zombie_Body", "/Game/Models/SM_Zombie_Head.SM_Zombie_Head",
            "/Game/Models/SM_Zombie_ArmL.SM_Zombie_ArmL", "/Game/Models/SM_Zombie_ArmR.SM_Zombie_ArmR",
            "/Game/Models/SM_Zombie_LegL.SM_Zombie_LegL", "/Game/Models/SM_Zombie_LegR.SM_Zombie_LegR",
            "/Game/Models/SM_ZombieLab_Body.SM_ZombieLab_Body", "/Game/Models/SM_ZombieLab_Head.SM_ZombieLab_Head",
            "/Game/Models/SM_ZombieLab_ArmL.SM_ZombieLab_ArmL", "/Game/Models/SM_ZombieLab_ArmR.SM_ZombieLab_ArmR",
            "/Game/Models/SM_ZombieLab_LegL.SM_ZombieLab_LegL", "/Game/Models/SM_ZombieLab_LegR.SM_ZombieLab_LegR",
            "/Game/Models/SM_ZombieGuard_Body.SM_ZombieGuard_Body", "/Game/Models/SM_ZombieGuard_Head.SM_ZombieGuard_Head",
            "/Game/Models/SM_ZombieGuard_ArmL.SM_ZombieGuard_ArmL", "/Game/Models/SM_ZombieGuard_ArmR.SM_ZombieGuard_ArmR",
            "/Game/Models/SM_ZombieGuard_LegL.SM_ZombieGuard_LegL", "/Game/Models/SM_ZombieGuard_LegR.SM_ZombieGuard_LegR",
        ]
        for emp in extra_preload_meshes:
            sm_o = unreal.load_object(None, emp)
            if sm_o:
                self.mesh_cache[emp] = sm_o

        for mname in (
            "MI_Door_Lamp_Red", "MI_Door_Lamp_Green", "MI_FX_HealthBar",
            "MI_Mat_Hero_Zombie", "MI_Mat_Hero_ZombieLab", "MI_Mat_Hero_ZombieGuard",
            "MI_Mat_Hero_ZombieFat", "MI_Mat_Hero_ZombieDwarf", "MI_Mat_Zombie_Eye",
            "MI_Weapon_PackAPunch_Body", "MI_Weapon_PackAPunch_Gold",
        ):
            mi = unreal.load_object(None, f"/Game/Materials/{mname}.{mname}") or unreal.load_asset(f"/Game/Materials/{mname}")
            if mi:
                self.mat_cache[mname] = mi

        self._discover_world_actors_and_pools(world)
        self.reset_to_room_1(world, start_in_menu=True)

    def _discover_world_actors_and_pools(self, world):
        self.windows_by_room = {1: [], 2: [], 3: [], 4: [], 5: []}
        self.breach_window_actors = []
        self.doors_by_from_room = {}
        self.all_doors_list = []
        self.lockers = []
        self.pool_zombies = []
        self.pool_zombies_fat = []
        self.pool_zombies_dwarf = []
        self.pool_beasts = []
        self.pool_keys = {}
        self.pool_drops = {"Medkit": [], "Shield": [], "Ammo": [], "Points": []}
        self.pool_boss_orbs = []
        self.pool_boss_bombs = []
        self.pool_explosions = []
        self.pool_warn_rings = []
        self.pool_tracers = []
        self.active_tracers = []
        self.pool_shells = []
        self.active_shells = []
        self.pool_impacts_blood = []
        self.pool_impacts_spark = []
        self.active_impacts = []
        self.tracer_dmi_map = {}
        self.alt_spawns_by_room = {1: [], 2: [], 3: [], 4: [], 5: []}
        self.master_ppv = None
        self.pool_bullet_holes = []
        self.bullet_hole_cursor = 0
        self.pool_blood_pools = []
        self.blood_pool_cursor = 0
        self.active_blood_pools = []
        self.pool_scorch_marks = []
        self.scorch_cursor = 0
        self.pool_smoke_puffs = []
        self.active_smoke_puffs = []
        self.pool_gore_chunks = []
        self.active_gore_chunks = []
        self.pool_dmg_nums = []
        self.active_dmg_nums = []
        self.ambient_embers = []
        self.spark_emitters = []
        self.steam_emitters = []
        self.boss_laser_actor = None
        self.boss_telegraph_actor = None
        self.s5_lights = []
        self.flicker_lights = []
        self.horror_beacons = []
        self.menu_cam_actor = None
        self.boss_menu_limbs = {}
        self.boss_actor = None
        self.boss_aura_mesh = None
        self.boss_aura_light = None
        self.fog_comp = None
        self.locker_display_actor = None
        self.upgrade_display_actor = None
        self.upgrade_machines = []
        self.sector_ceiling_lights = {2: [], 3: [], 4: []}
        self.obstacles_by_room = {1: [], 2: [], 3: [], 4: [], 5: []}
        self.explosive_barrels = []
        barrel_rings = []

        all_actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
        for act in all_actors:
            if not act:
                continue
            cls_name = act.get_class().get_name()
            tags = [str(t) for t in act.get_editor_property("tags")]
            loc = act.get_actor_location()

            if cls_name == "ExponentialHeightFog":
                fcs = act.get_components_by_class(unreal.ExponentialHeightFogComponent)
                if fcs:
                    self.fog_comp = fcs[0]
                continue

            if "ZompickMasterPPV" in tags or cls_name == "PostProcessVolume":
                self.master_ppv = act
                continue

            if "ZompickPoolBulletHole" in tags:
                self.pool_bullet_holes.append(act)
                continue

            if "ZompickPoolBloodPool" in tags:
                self.pool_blood_pools.append(act)
                continue

            if "ZompickPoolScorchMark" in tags:
                self.pool_scorch_marks.append(act)
                continue

            if "ZompickPoolSmokePuff" in tags:
                self.pool_smoke_puffs.append(act)
                continue

            if "ZompickPoolGoreChunk" in tags:
                self.pool_gore_chunks.append(act)
                continue

            if "ZompickPoolDmgNum" in tags:
                self.pool_dmg_nums.append(act)
                continue

            if "ZompickAmbientEmber" in tags:
                self.ambient_embers.append({
                    "actor": act,
                    "base_x": float(loc.x),
                    "base_y": float(loc.y),
                    "z": float(loc.z),
                    "phase": random.uniform(0.0, 6.28),
                })
                continue

            if "ZompickSparkPoint" in tags:
                self.spark_emitters.append({"pos": loc, "room": self._get_room_from_x(loc.x)})
                continue

            if "ZompickSteamPoint" in tags:
                self.steam_emitters.append({"pos": loc, "room": self._get_room_from_x(loc.x)})
                continue

            if "ZompickBarrelRing" in tags:
                barrel_rings.append((act, unreal.Vector(float(loc.x), float(loc.y), float(loc.z))))
                continue

            if "ZompickExplosiveBarrel" in tags:
                self.explosive_barrels.append({
                    "actor": act,
                    "pos": unreal.Vector(float(loc.x), float(loc.y), float(loc.z)),
                    "alive": True,
                    "room": self._get_room_from_x(loc.x),
                    "ring": None,
                })
                continue

            if "ZompickUpgradeDisplay" in tags:
                self.upgrade_display_actor = act
                continue

            if "ZompickUpgradeMachine" in tags:
                u_dmi = None
                try:
                    smc_um = act.get_editor_property("static_mesh_component")
                    if smc_um:
                        glow_slot = 2 if smc_um.get_num_materials() > 2 else 0
                        u_dmi = smc_um.create_dynamic_material_instance(glow_slot)
                except Exception:
                    pass
                self.upgrade_machines.append({
                    "actor": act,
                    "pos": unreal.Vector(float(loc.x), float(loc.y), float(loc.z)),
                    "room": self._get_room_from_x(loc.x),
                    "dmi": u_dmi,
                })
                continue

            if "ZompickUpgradeLight" in tags:
                for plc_u in act.get_components_by_class(unreal.PointLightComponent):
                    self.upgrade_lights.append({
                        "comp": plc_u,
                        "room": self._get_room_from_x(loc.x),
                    })
                continue

            if "ZompickLockerDisplay" in tags:
                self.locker_display_actor = act
                continue

            if "ZompickPooledExplosionFX" in tags:
                self.pool_explosions.append(act)
                continue

            if "ZompickPooledWarnRing" in tags:
                self.pool_warn_rings.append(act)
                continue

            if "ZompickPoolTracer" in tags:
                self.pool_tracers.append(act)
                for smc_t in act.get_components_by_class(unreal.StaticMeshComponent):
                    try:
                        dmi_t = smc_t.create_dynamic_material_instance(0)
                        if dmi_t:
                            self.tracer_dmi_map[act] = dmi_t
                    except Exception:
                        pass
                continue

            if "ZompickPoolShell" in tags or "ZompickPooledShellCasing" in tags:
                self.pool_shells.append(act)
                continue

            if "ZompickPoolImpactBlood" in tags:
                self.pool_impacts_blood.append(act)
                continue

            if "ZompickPoolImpactSpark" in tags:
                self.pool_impacts_spark.append(act)
                continue

            if "ZompickAltSpawn" in tags:
                r_alt = self._get_room_from_x(loc.x)
                skind = "FLOOR_GRATE"
                for tg in tags:
                    if tg.startswith("Room:"):
                        try:
                            r_alt = int(tg.split(":")[1])
                        except Exception:
                            pass
                    elif tg.startswith("SpawnKind:"):
                        skind = tg.split(":")[1]
                self.alt_spawns_by_room.setdefault(r_alt, []).append({
                    "actor": act,
                    "spawn_kind": skind,
                    "gate": None,
                    "light": None,
                    "gate_timer": 0.0,
                    "gate_angle": 0.0,
                })
                continue

            if "ZompickBossLaserBeam" in tags:
                self.boss_laser_actor = act
                continue

            if "ZompickBossTelegraphBeam" in tags:
                self.boss_telegraph_actor = act
                continue

            if "Sector5Light" in tags:
                for plc in act.get_components_by_class(unreal.PointLightComponent):
                    c_raw = plc.get_editor_property("light_color")
                    c_lin = unreal.LinearColor(pow(c_raw.r / 255.0, 2.2), pow(c_raw.g / 255.0, 2.2), pow(c_raw.b / 255.0, 2.2), 1.0)
                    self.s5_lights.append({
                        "plc": plc,
                        "base_color": c_lin,
                        "base_int": float(plc.get_editor_property("intensity")),
                    })
                continue

            if "ZompickMenuDioramaCamera" in tags or "BP_MenuDioramaCamera" in cls_name:
                self.menu_cam_actor = act
                continue

            if "ZompickFlickerLight" in tags or "BP_FlickerLight" in cls_name:
                f_spd = 1.0
                for tg in tags:
                    if tg.startswith("FlickerSpeed:"):
                        try:
                            f_spd = float(tg.split(":")[1])
                        except Exception:
                            f_spd = 1.0
                for plc in act.get_components_by_class(unreal.PointLightComponent):
                    self.flicker_lights.append({
                        "actor": act,
                        "plc": plc,
                        "base_int": float(plc.get_editor_property("intensity")),
                        "speed": f_spd,
                        "phase": random.uniform(0.0, 6.28),
                    })
                continue

            if "ZompickHorrorBeacon" in tags or "BP_HorrorAlarmBeacon" in cls_name:
                b_spd = 1.2
                for tg in tags:
                    if tg.startswith("BeaconSpeed:"):
                        try:
                            b_spd = float(tg.split(":")[1])
                        except Exception:
                            b_spd = 1.2
                for plc in act.get_components_by_class(unreal.PointLightComponent):
                    self.horror_beacons.append({
                        "actor": act,
                        "plc": plc,
                        "base_int": float(plc.get_editor_property("intensity")),
                        "speed": b_spd,
                        "phase": random.uniform(0.0, 6.28),
                    })
                continue

            if "ZompickPooledEnemy" in tags:
                self._disable_enemy_gravity(act)
                is_beast_pool = ("EnemyType:BeastFast" in tags)
                if "EnemyType:ZombieFat" in tags:
                    z_vis_off = -92.0
                    self.pool_zombies_fat.append(act)
                elif "EnemyType:ZombieDwarf" in tags:
                    z_vis_off = -56.0
                    self.pool_zombies_dwarf.append(act)
                elif is_beast_pool:
                    z_vis_off = -88.0
                    self.pool_beasts.append(act)
                else:
                    z_vis_off = -88.0
                    self.pool_zombies.append(act)
                for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                    if "EnemyVisualMesh" in smc.get_name():
                        smc.set_mobility(unreal.ComponentMobility.MOVABLE)
                        smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                        smc.set_relative_location(unreal.Vector(0.0, 0.0, z_vis_off), False, True)
                continue

            if "ZompickPooledKey" in tags:
                for t in tags:
                    if t.startswith("KeyRoom:"):
                        self.pool_keys[int(t.split(":")[1])] = act
                continue

            if "ZompickPooledDrop" in tags:
                for t in tags:
                    if t.startswith("DropType:"):
                        dtype = t.split(":")[1]
                        if dtype in self.pool_drops:
                            self.pool_drops[dtype].append(act)
                continue

            if "ZompickPooledBossOrb" in tags:
                try:
                    act.set_life_span(0.0)
                except Exception:
                    pass
                self.pool_boss_orbs.append(act)
                continue

            if "ZompickPooledBossBomb" in tags:
                try:
                    act.set_life_span(0.0)
                except Exception:
                    pass
                self.pool_boss_bombs.append(act)
                continue

            if "BP_SpawnWindow" in cls_name:
                self.breach_window_actors.append(act)
                r_idx = self._get_room_from_x(loc.x)
                gate_c = None
                light_c = None
                for sc in act.get_components_by_class(unreal.StaticMeshComponent):
                    if "BreachGateMesh" in sc.get_name():
                        gate_c = sc
                for lc in act.get_components_by_class(unreal.PointLightComponent):
                    light_c = lc
                self.windows_by_room[r_idx].append({
                    "actor": act,
                    "gate": gate_c,
                    "light": light_c,
                    "gate_timer": 0.0,
                    "gate_angle": 0.0,
                })

            elif "BP_WeaponLocker" in cls_name:
                lid_c = None
                light_c = None
                for sc in act.get_components_by_class(unreal.StaticMeshComponent):
                    if "CrateLidMesh" in sc.get_name():
                        lid_c = sc
                for lc in act.get_components_by_class(unreal.PointLightComponent):
                    light_c = lc
                self.lockers.append({
                    "actor": act,
                    "lid": lid_c,
                    "light": light_c,
                    "lid_angle": 0.0,
                })

            elif "BP_RoomDoor" in cls_name:
                d_entry = self._parse_door_actor(act)
                self.all_doors_list.append(d_entry)
                if "DoorType:ExitLocked" in tags:
                    for r_num in range(1, 5):
                        if f"FromRoom:{r_num}" in tags or (abs(loc.x - ROOMS_CONFIG[r_num]["door_x"]) < 350.0 and abs(loc.y) < 350.0):
                            self.doors_by_from_room[r_num] = d_entry
                            break

            elif "BP_FinalBoss" in cls_name:
                self._disable_enemy_gravity(act)
                self.boss_actor = act
                self.boss_menu_limbs = {}
                self.boss_menu_skm = None
                b_skm_m, _ = self._apply_mixamo_to_enemy(act, "boss", 150.0)
                if b_skm_m:
                    self.boss_menu_skm = b_skm_m
                    anim_sc = self.mixamo_anims.get("scream") or self.mixamo_anims.get("walk")
                    if anim_sc:
                        try:
                            b_skm_m.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
                            b_skm_m.play_animation(anim_sc, True)
                            b_skm_m.set_play_rate(0.42)
                        except Exception:
                            pass
                for smc in act.get_components_by_class(unreal.StaticMeshComponent):
                    sn_b = smc.get_name()
                    if "BossVisualMesh" in sn_b:
                        self.boss_menu_limbs["body"] = smc
                    elif "BossHeadMesh" in sn_b:
                        self.boss_menu_limbs["head"] = smc
                    elif "BossArmL" in sn_b:
                        self.boss_menu_limbs["arm_l"] = smc
                    elif "BossArmR" in sn_b:
                        self.boss_menu_limbs["arm_r"] = smc
                    elif "BossFrenzyAura" in sn_b:
                        self.boss_aura_mesh = smc
                        self.boss_menu_limbs["aura"] = smc
                        smc.set_visibility(False, False)
                        smc.set_hidden_in_game(True, False)
                for plc in act.get_components_by_class(unreal.PointLightComponent):
                    if "BossAuraLight" in plc.get_name():
                        self.boss_aura_light = plc

            # Registrar cajas AABB 2D reales para colision fisica de zombies y perros contra props/cajas/pilares/alcobas
            # (Las esquinas 45 deg, muros octogonales S3 y perimetro circular S5 se resuelven analiticamente)
            try:
                lbl_a = str(act.get_actor_label())
            except Exception:
                lbl_a = ""
            if lbl_a.startswith(("RoomLight_S2_", "RoomLight_S3_", "RoomLight_S4_")):
                r_lt = 2 if lbl_a.startswith("RoomLight_S2_") else (3 if lbl_a.startswith("RoomLight_S3_") else 4)
                for plc_s in act.get_components_by_class(unreal.PointLightComponent):
                    c_r = plc_s.get_editor_property("light_color")
                    c_l = unreal.LinearColor(pow(c_r.r / 255.0, 2.2), pow(c_r.g / 255.0, 2.2), pow(c_r.b / 255.0, 2.2), 1.0)
                    self.sector_ceiling_lights[r_lt].append({
                        "plc": plc_s,
                        "base_color": c_l,
                        "base_int": float(plc_s.get_editor_property("intensity")),
                    })
                continue
            skip_kw = (
                "_Piso", "_Techo", "_Dintel", "Hazard", "SupplyPad", "Lamp", "Pipe", "Top",
                "Conduit", "Pedestal", "Cartel3D", "Pool_", "Beacon", "VentanaSpawn", "RoomLight",
                "SkySphere", "PlayerStart", "PostProcess", "FX_", "Corner_", "Beam_", "WallRib_",
                "PilN_", "PilS_", "MuroOct", "MuroCirc", "Boveda", "Rafter", "Crane", "Skylight", "TunnelRib",
                "DomeRing", "BoardWin", "RoomMarker", "FlickerLight", "MenuDiorama",
                "Blood", "Chain", "Debris", "SteamPipe", "AlarmBeacon", "AltSpawn",
            )
            is_world_prop = (
                ("BP_WeaponLocker" in cls_name)
                or ("UpgradeMachine_" in lbl_a)
                or ("StoryProp_" in lbl_a)
                or ("Pilar" in lbl_a)
                or ("Decor_" in lbl_a)
                or ("Bastion" in lbl_a)
                or ("Barricad" in lbl_a)
                or ("Alcoba" in lbl_a)
                or ("_Muro" in lbl_a)
            )
            if is_world_prop and not any(k in lbl_a for k in skip_kw):
                try:
                    origin, ext = act.get_actor_bounds(only_colliding_components=True)
                    is_huge_shell = ("_Muro" in lbl_a) and (ext.x > 460.0 or ext.y > 460.0)
                    if (not is_huge_shell) and ext.x > 4.0 and ext.y > 4.0 and ext.z > 12.0 and (origin.z - ext.z) < 155.0:
                        box = (
                            float(origin.x - ext.x), float(origin.x + ext.x),
                            float(origin.y - ext.y), float(origin.y + ext.y),
                            lbl_a,
                        )
                        for r_i, rc in ROOMS_CONFIG.items():
                            if box[1] >= rc["x_min"] - 40.0 and box[0] <= rc["x_max"] + 40.0:
                                self.obstacles_by_room[r_i].append(box)
                except Exception:
                    pass

        for b_ent in self.explosive_barrels:
            bp = b_ent["pos"]
            for r_act, r_loc in barrel_rings:
                if math.hypot(bp.x - r_loc.x, bp.y - r_loc.y) < 85.0:
                    b_ent["ring"] = r_act
                    break

    def _parse_door_actor(self, act):
        leaf_l = None
        leaf_r = None
        frame_c = None
        block_box = None
        for sc in act.get_components_by_class(unreal.StaticMeshComponent):
            n = sc.get_name()
            if "DoorLeafLeft" in n:
                leaf_l = sc
            elif "DoorLeafRight" in n:
                leaf_r = sc
            elif "DoorFrameMesh" in n:
                frame_c = sc
        for bc in act.get_components_by_class(unreal.BoxComponent):
            if "DoorBlockingCollision" in bc.get_name():
                block_box = bc
        lights = list(act.get_components_by_class(unreal.PointLightComponent))
        lamp_slot = -1
        if frame_c:
            for idx, m in enumerate(frame_c.get_materials()):
                if m and "Door_Lamp" in m.get_name():
                    lamp_slot = idx
                    break
        return {
            "actor": act,
            "leaf_l": leaf_l,
            "leaf_r": leaf_r,
            "frame": frame_c,
            "lamp_slot": lamp_slot,
            "block_box": block_box,
            "lights": lights,
            "state": "LOCKED",
            "open_progress": 0.0,
            "collision_open": False,
        }

    def _set_door_visual_progress(self, d_info, progress):
        p = max(0.0, min(1.0, progress))
        ease = p * p * (3.0 - 2.0 * p)
        slide = 152.0 * ease
        if d_info["leaf_l"]:
            d_info["leaf_l"].set_relative_location(unreal.Vector(0.0, slide, 0.0), False, False)
        if d_info["leaf_r"]:
            d_info["leaf_r"].set_relative_location(unreal.Vector(0.0, -slide, 0.0), False, False)

        want_passable = (p >= 0.72)
        if want_passable != d_info["collision_open"]:
            d_info["collision_open"] = want_passable
            prof = "NoCollision" if want_passable else "BlockAllDynamic"
            if d_info["block_box"]:
                d_info["block_box"].set_collision_profile_name("NoCollision" if want_passable else "BlockAll")
            if d_info["leaf_l"]:
                d_info["leaf_l"].set_collision_profile_name(prof)
            if d_info["leaf_r"]:
                d_info["leaf_r"].set_collision_profile_name(prof)

    def _set_door_lamp_color(self, d_info, is_green):
        col = unreal.LinearColor(0.15, 0.95, 0.32, 1.0) if is_green else unreal.LinearColor(1.0, 0.18, 0.14, 1.0)
        for lc in d_info["lights"]:
            if lc:
                lc.set_light_color(col, True)
        if d_info["frame"] and d_info["lamp_slot"] >= 0:
            mi = self.mat_cache.get("MI_Door_Lamp_Green" if is_green else "MI_Door_Lamp_Red")
            if mi:
                d_info["frame"].set_material(d_info["lamp_slot"], mi)

    def _get_room_from_x(self, x_val):
        if x_val < 1100.0:
            return 1
        if x_val < 3300.0:
            return 2
        if x_val < 5700.0:
            return 3
        if x_val < 7700.0:
            return 4
        return 5

    @staticmethod
    def _is_live_comp(comp):
        if comp is None or not isinstance(comp, unreal.Object) or not unreal.SystemLibrary.is_valid(comp):
            return False
        try:
            return not str(comp.get_name()).startswith("TRASH_")
        except Exception:
            return False

    def _ensure_pawn_components(self, pawn, apply_visuals=True):
        real_pawn = getattr(pawn, "_p", pawn)
        if not self._is_live_comp(real_pawn):
            return
        need_recache = (
            getattr(self, "_cached_pawn", None) != real_pawn
            or not self._is_live_comp(self.comp_fp_gun)
            or not self._is_live_comp(self.comp_fp_arms)
            or not self._is_live_comp(self.comp_fp_knife)
            or not self._is_live_comp(self.comp_flashlight)
            or not self._is_live_comp(self.comp_fp_cam)
            or not self._is_live_comp(self.pawn_cmc)
        )
        if need_recache:
            prev_gun = self.comp_fp_gun
            prev_arms = self.comp_fp_arms
            prev_knife = self.comp_fp_knife
            self._cache_pawn_components(real_pawn)
            if apply_visuals and (self.comp_fp_gun != prev_gun or self.comp_fp_arms != prev_arms or self.comp_fp_knife != prev_knife):
                self._update_player_weapon_visuals(real_pawn)

    def _cache_pawn_components(self, pawn):
        real_pawn = getattr(pawn, "_p", pawn)
        if not self._is_live_comp(real_pawn):
            return
        pawn = real_pawn
        self._cached_pawn = pawn
        for skc in pawn.get_components_by_class(unreal.SkeletalMeshComponent):
            if not self._is_live_comp(skc):
                continue
            skc.set_visibility(False, True)
            skc.set_hidden_in_game(True, True)

        for smc in pawn.get_components_by_class(unreal.StaticMeshComponent):
            if not self._is_live_comp(smc):
                continue
            cname = smc.get_name()
            smc.set_mobility(unreal.ComponentMobility.MOVABLE)
            if "PlayerSuitMesh" in cname:
                smc.set_visibility(False, True)
                smc.set_hidden_in_game(True, True)
            elif "FirstPersonArms" in cname:
                self.comp_fp_arms = smc
            elif "WeaponSlot1_KnifeMesh" in cname:
                self.comp_fp_knife = smc
            elif "WeaponSlot2_GunMesh" in cname:
                self.comp_fp_gun = smc
            elif "MuzzleFlashMesh" in cname:
                self.comp_muzzle_mesh = smc
                smc.set_visibility(False, True)
                smc.set_hidden_in_game(True, True)
            elif "ReloadMagMesh" in cname:
                self.comp_reload_mag = smc
                smc.set_visibility(False, True)
                smc.set_hidden_in_game(True, True)
            else:
                smc.set_visibility(False, False)
                smc.set_hidden_in_game(True, False)

        for plc in pawn.get_components_by_class(unreal.PointLightComponent):
            if not self._is_live_comp(plc):
                continue
            if "MuzzleFlashLight" in plc.get_name():
                self.comp_muzzle_light = plc
                plc.set_cast_shadows(False)
        for slc in pawn.get_components_by_class(unreal.SpotLightComponent):
            if not self._is_live_comp(slc):
                continue
            if "PlayerFlashlight" in slc.get_name():
                self.comp_flashlight = slc
                slc.set_cast_shadows(self.quality_idx >= 2)
                slc.set_intensity(24.0 if self.state == "PLAYING" else 0.0)
                try:
                    slc.set_editor_property("volumetric_scattering_intensity", 2.65)
                except Exception:
                    pass
        cams = [c for c in pawn.get_components_by_class(unreal.CameraComponent) if self._is_live_comp(c)]
        if cams:
            self.comp_fp_cam = cams[0]
            if self.cam_base_loc is None:
                try:
                    cloc = cams[0].get_editor_property("relative_location")
                    self.cam_base_loc = unreal.Vector(float(cloc.x), float(cloc.y), float(cloc.z))
                except Exception:
                    self.cam_base_loc = unreal.Vector(0.0, 0.0, 64.0)
        cmcs = [c for c in pawn.get_components_by_class(unreal.CharacterMovementComponent) if self._is_live_comp(c)]
        if cmcs:
            self.pawn_cmc = cmcs[0]
            if self.base_walk_speed <= 0.0:
                try:
                    self.base_walk_speed = float(cmcs[0].get_editor_property("max_walk_speed"))
                except Exception:
                    self.base_walk_speed = 520.0

    def ensure_hud_initialized(self, world, pawn):
        if self.hud_initialized or not pawn:
            return
        self._cache_pawn_components(pawn)
        self._update_player_weapon_visuals(pawn)

        wcs = pawn.get_components_by_class(unreal.WidgetComponent)
        if not wcs:
            return

        comp_mapping = {
            "ZompickHUDWidgetComp": ("HUD", 10),
            "ZompickMainMenuWidgetComp": ("MAIN_MENU", 30),
            "ZompickSettingsWidgetComp": ("SETTINGS", 40),
            "ZompickPauseWidgetComp": ("PAUSED", 35),
            "ZompickGameOverWidgetComp": ("GAME_OVER", 50),
            "ZompickVictoryWidgetComp": ("VICTORY", 50),
        }

        for wc in wcs:
            wname = wc.get_name()
            uw = wc.get_user_widget_object()
            wc.set_visibility(False, True)
            wc.set_hidden_in_game(True, True)

            matched_key = None
            z_ord = 10
            for k_prefix, (s_key, z_val) in comp_mapping.items():
                if k_prefix in wname:
                    matched_key = s_key
                    z_ord = z_val
                    break

            if not matched_key:
                if uw:
                    try:
                        uw.remove_from_parent()
                    except Exception:
                        pass
                    uw.set_visibility(unreal.SlateVisibility.COLLAPSED)
                continue

            if uw and matched_key not in self.uw_map:
                self.wc_map[matched_key] = wc
                self.uw_map[matched_key] = uw
                try:
                    uw.remove_from_parent()
                except Exception:
                    pass
                try:
                    uw.add_to_viewport(z_ord)
                except Exception:
                    pass
                if matched_key == "HUD":
                    self.hud_refs = self._collect_named_widgets(uw)
                else:
                    try:
                        uw.set_editor_property("is_focusable", False)
                    except Exception:
                        pass
                    self.menu_refs.update(self._collect_named_widgets(uw))

        if "HUD" in self.uw_map and self.hud_refs:
            self.hud_initialized = True
            self._bind_all_menu_buttons()
            self.set_game_state(self.state)

    def _collect_named_widgets(self, user_widget):
        found = {}
        if not user_widget:
            return found
        wt = unreal.find_object(user_widget, "WidgetTree_0") or unreal.find_object(user_widget, "WidgetTree")
        if not wt:
            for obj in unreal.ObjectIterator():
                if obj.get_outer() == user_widget and obj.get_class().get_name() == "WidgetTree":
                    wt = obj
                    break
        if not wt:
            return found
        root_ov = unreal.find_object(wt, "Overlay_19")
        if not root_ov:
            return found

        def walk(w):
            if not w:
                return
            found[w.get_name()] = w
            if hasattr(w, "get_children_count") and hasattr(w, "get_child_at"):
                for i in range(w.get_children_count()):
                    walk(w.get_child_at(i))

        walk(root_ov)
        return found

    def _bind_all_menu_buttons(self):
        self._bind_btn("Btn_Play", lambda: self.start_from_main_menu())
        self._bind_btn("Btn_Settings", lambda: self.open_settings("MAIN_MENU"))
        self._bind_btn("Btn_Quit", lambda: self.quit_game())

        self._bind_btn("Btn_QualityCycle", lambda: self.cycle_quality())
        self._bind_btn("Btn_VolumeCycle", lambda: self.cycle_volume())
        self._bind_btn("Btn_SensCycle", lambda: self.cycle_sensitivity())
        self._bind_btn("Btn_BackSettings", lambda: self.set_game_state(self.prev_state_before_settings))

        self._bind_btn("Btn_Resume", lambda: self.set_game_state("PLAYING"))
        self._bind_btn("Btn_PauseSettings", lambda: self.open_settings("PAUSED"))
        self._bind_btn("Btn_Restart", lambda: self.restart_match())
        self._bind_btn("Btn_PauseMainMenu", lambda: self.return_to_main_menu())

        self._bind_btn("Btn_GORetry", lambda: self.restart_match())
        self._bind_btn("Btn_GOMainMenu", lambda: self.return_to_main_menu())
        self._bind_btn("Btn_GOQuit", lambda: self.quit_game())
        self._bind_btn("Btn_VicReplay", lambda: self.restart_match())
        self._bind_btn("Btn_VicMainMenu", lambda: self.return_to_main_menu())

    def _bind_btn(self, btn_name, callback):
        btn = self.menu_refs.get(btn_name)
        if btn and hasattr(btn, "on_clicked"):
            try:
                btn.set_editor_property("is_focusable", False)
                btn.set_editor_property("click_method", unreal.ButtonClickMethod.MOUSE_DOWN)
                btn.set_editor_property("touch_method", unreal.ButtonTouchMethod.DOWN)
            except Exception:
                pass
            try:
                btn.on_clicked.clear()
                btn.on_clicked.add_callable(callback)
            except Exception:
                pass

    def return_to_main_menu(self):
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if world:
            self.play_sfx(world, "SFX_UI_Click")
            self.reset_to_room_1(world, start_in_menu=True)
        else:
            self.needs_fresh_reset = True
            self.set_game_state("MAIN_MENU")

    def start_from_main_menu(self):
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if not world:
            return
        self.play_sfx(world, "SFX_UI_Click")
        if self.needs_fresh_reset or self.hp <= 0.0 or self.current_room > 1 or self.room_spawned_count > 0 or len(self.active_enemies) > 0:
            self.reset_to_room_1(world, start_in_menu=False)
        else:
            for _ in range(2):
                self._spawn_one_enemy_in_current_room(world)
            self._trigger_sector_intro_card(1)
            self.set_game_state("PLAYING")

    def open_settings(self, from_state):
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        self.play_sfx(world, "SFX_UI_Click")
        self.prev_state_before_settings = from_state
        self.set_game_state("SETTINGS")

    # #########################################################################
    #  [SECCION 5] MAQUINA DE ESTADOS DEL JUEGO (set_game_state)
    #  Controla transiciones: MAIN_MENU, PLAYING, PAUSED, DYING, GAME_OVER, VICTORY.
    #  Muestra/oculta menus UMG, bloquea/libera el raton y pausa/reanuda el mundo.
    # #########################################################################
    def set_game_state(self, new_state):
        if new_state != "GAME_OVER":
            self._stop_gameover_music()
        self.state = new_state
        vis_visible = unreal.SlateVisibility.VISIBLE
        vis_hidden = unreal.SlateVisibility.COLLAPSED

        for key, uw in self.uw_map.items():
            if not uw:
                continue
            is_active = ((key == "HUD" and new_state in ("PLAYING", "DYING", "BOSS_DYING")) or (key == new_state))
            uw.set_visibility(vis_visible if is_active else vis_hidden)

        for wc in self.wc_map.values():
            if wc:
                wc.set_visibility(False, True)
                wc.set_hidden_in_game(True, True)

        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if new_state == "PAUSED":
            r_meta = ROOMS_CONFIG.get(self.current_room, ROOMS_CONFIG[1])
            sec_name = r_meta.get("display_name", f"SECTOR {self.current_room}")
            sub_lbl = self.menu_refs.get("Txt_PauseSubTag")
            if sub_lbl:
                sub_lbl.set_text(unreal.Text(f"{sec_name}  ·  TELEMETRIA TACTICA EN VIVO"))
            sn_lbl = self.menu_refs.get("Txt_PauseSectorName")
            if sn_lbl:
                sn_lbl.set_text(unreal.Text(sec_name))
            st_lbl = self.menu_refs.get("Txt_PauseStatus")
            if st_lbl:
                rem = max(0, self.room_total_enemies - self.room_killed_count) if self.current_room < 5 else len(self.active_enemies)
                st_lbl.set_text(unreal.Text(f"Sector {self.current_room} / 5   ·   Puntos: {self.points} pts\nEnemigos restantes: {rem}"))
            hp_frac = max(0.0, min(1.0, self.hp / max(1.0, self.max_hp)))
            sh_active_now = (self.shield_active and self.shield_timer > 0.0 and self.shield_hp > 0.0)
            vt_lbl = self.menu_refs.get("Txt_PauseVitals")
            if vt_lbl:
                sh_txt = f"ACTIVO ({self.shield_timer:.1f}s)" if sh_active_now else "INACTIVO"
                vt_lbl.set_text(unreal.Text(f"Bio-Salud: {int(math.ceil(self.hp))}/{int(self.max_hp)} HP  |  Escudo: {sh_txt}"))
            bar_php = self.menu_refs.get("Bar_PauseHP")
            if bar_php:
                bar_php.set_percent(hp_frac)
                hp_c = (0.98, 0.20, 0.18, 1.0) if hp_frac <= 0.30 else ((0.98, 0.68, 0.16, 1.0) if hp_frac <= 0.60 else (0.14, 0.92, 0.44, 1.0))
                bar_php.set_fill_color_and_opacity(unreal.LinearColor(*hp_c))
            bar_psh = self.menu_refs.get("Bar_PauseShield")
            if bar_psh:
                bar_psh.set_percent((self.shield_timer / max(1.0, self.shield_max_duration)) if sh_active_now else 0.0)
            sh_lbl_p = self.menu_refs.get("Txt_PauseShieldLbl")
            if sh_lbl_p:
                if sh_active_now:
                    sh_lbl_p.set_text(unreal.Text(f"ESCUDO MATRIX: {int(round(self.shield_hp))}% ({self.shield_timer:.1f}s)"))
                else:
                    sh_lbl_p.set_text(unreal.Text("ESCUDO MATRIX: INACTIVO"))
            key_lbl_p = self.menu_refs.get("Txt_PauseKeyInfo")
            if key_lbl_p:
                if self.current_room == 5:
                    key_lbl_p.set_text(unreal.Text(f"OBJETIVO FINAL:\nDestruye a OMEGA-09 (Fase {self.boss_phase}/3 · {int(self.boss_hp)} HP). Recoge curas y escudos en los flancos."))
                elif self.has_room_key:
                    key_lbl_p.set_text(unreal.Text(f"OBJETIVO DEL SECTOR:\n¡LLAVE DORADA EN TU PODER! Ve a la compuerta blindada y pulsa [E] para avanzar."))
                elif self.key_on_ground_actor is not None:
                    key_lbl_p.set_text(unreal.Text("OBJETIVO DEL SECTOR:\nLa Llave Dorada cayo al suelo. Recogela para abrir el siguiente sector."))
                else:
                    key_lbl_p.set_text(unreal.Text(f"OBJETIVO DEL SECTOR:\nElimina a los {max(0, self.room_total_enemies - self.room_killed_count)} infectados restantes para liberar la Llave Dorada."))
            lo_lbl = self.menu_refs.get("Txt_PauseLoadout")
            if lo_lbl:
                lo_lbl.set_text(unreal.Text("Arsenal Equipado"))
            for idx_p, iname, lname in (
                (1, "Img_PauseWeapon1", "Txt_PauseSlot1Lbl"),
                (2, "Img_PauseWeapon2", "Txt_PauseSlot2Lbl"),
            ):
                sl_d = self.slots[idx_p]
                ws_p = WEAPONS_DB[sl_d["id"]]
                p_img = self.menu_refs.get(iname)
                p_tex = self._get_weapon_tex(sl_d["id"])
                if p_img and p_tex:
                    p_img.set_brush_from_texture(p_tex, False)
                p_lbl = self.menu_refs.get(lname)
                if p_lbl:
                    _, p_mmax, p_rmax, _, _, _, p_upg = self._effective_weapon_stats(sl_d, ws_p)
                    ammo_s = "CUERPO A CUERPO" if ws_p["is_melee"] else f"Balas: {sl_d['mag']} / {sl_d['reserve']}"
                    act_mark = "▶ " if self.active_slot == idx_p else ""
                    upg_mark = " ★ELITE" if p_upg else ""
                    p_lbl.set_text(unreal.Text(f"{act_mark}[{idx_p}] {ws_p['name']}{upg_mark}\n{ammo_s}"))

        if world:
            want_diorama = (new_state == "MAIN_MENU") or (new_state == "SETTINGS" and self.prev_state_before_settings == "MAIN_MENU")
            if want_diorama:
                self._enter_menu_diorama(world)
            else:
                self._exit_menu_diorama(world)

        if world:
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
            if pc:
                try:
                    is_menu = (new_state not in ("PLAYING", "DYING", "BOSS_DYING"))
                    pc.set_editor_property("show_mouse_cursor", is_menu)
                    pc.set_editor_property("enable_click_events", True)
                    pc.set_editor_property("enable_mouse_over_events", True)
                    pc.reset_ignore_move_input()
                    pc.reset_ignore_look_input()
                    if is_menu:
                        try:
                            pc.flush_pressed_keys()
                        except Exception:
                            pass
                        pc.set_ignore_move_input(True)
                        pc.set_ignore_look_input(True)
                        unreal.WidgetLibrary.set_input_mode_game_and_ui_ex(pc, None, unreal.MouseLockMode.DO_NOT_LOCK, False)
                        try:
                            unreal.WidgetLibrary.set_focus_to_game_viewport()
                        except Exception:
                            pass
                        self.menu_sel_idx = 0
                        self.menu_nav_cooldown = 0.16
                        self._refresh_menu_gamepad_focus()
                    else:
                        unreal.WidgetLibrary.set_input_mode_game_only(pc)
                        try:
                            unreal.WidgetLibrary.set_focus_to_game_viewport()
                        except Exception:
                            pass
                except Exception:
                    pass
        if world:
            pawn_cur = unreal.GameplayStatics.get_player_pawn(world, 0)
            if pawn_cur:
                self._ensure_pawn_components(pawn_cur, apply_visuals=False)
        if self._is_live_comp(getattr(self, "comp_flashlight", None)):
            try:
                self.comp_flashlight.set_cast_shadows(self.quality_idx >= 2)
                self.comp_flashlight.set_intensity(24.0 if new_state == "PLAYING" else 0.0)
            except Exception:
                pass

    def _enter_menu_diorama(self, world):
        """Activa el Diorama 3D en vivo en Sala 5 (OMEGA-09 respirando en la Rotonda Circular) para el Menu Principal."""
        if not world:
            return
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        if pc and self._is_live_comp(self.menu_cam_actor):
            try:
                pc.set_view_target_with_blend(self.menu_cam_actor, 0.0)
            except Exception:
                pass
        if self._is_live_comp(self.boss_actor):
            try:
                self.boss_actor.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                self.boss_actor.set_actor_location_and_rotation(
                    unreal.Vector(9850.0, 0.0, 160.0),
                    unreal.Rotator(roll=0.0, pitch=0.0, yaw=172.0),
                    False, True,
                )
                self.boss_actor.set_actor_hidden_in_game(False)
                self.boss_actor.set_actor_enable_collision(False)
                self._set_enemy_hitflash(self.boss_actor, 0.0)
                self._update_boss_emissive_visuals(2, pulse=0.5)
                if self._is_live_comp(self.boss_aura_mesh):
                    self.boss_aura_mesh.set_visibility(False, False)
                    self.boss_aura_mesh.set_hidden_in_game(True, False)
            except Exception:
                pass
        self.menu_diorama_active = True
        self._update_room_atmosphere(1.0, instant=True, room_override=5)

    def _exit_menu_diorama(self, world):
        """Devuelve la camara al jugador y oculta a OMEGA-09 si aun no estamos en Sala 5."""
        if not self.menu_diorama_active:
            return
        self.menu_diorama_active = False
        if not world:
            return
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
        if pc and pawn:
            try:
                pc.set_view_target_with_blend(pawn, 0.0)
            except Exception:
                pass
        if self.current_room < 5 and self._is_live_comp(self.boss_actor) and self.boss_actor not in self.active_enemies:
            try:
                self._update_boss_emissive_visuals(1, pulse=0.0)
                self.boss_actor.set_actor_hidden_in_game(True)
                self.boss_actor.set_actor_enable_collision(False)
            except Exception:
                pass
        self._restore_sector5_lights()
        self._update_room_atmosphere(1.0, instant=True)

    def _update_menu_diorama(self, world, dt):
        """Anima suavemente la camara BP_MenuDioramaCamera y al Jefe Final OMEGA-09 en el fondo del Menu."""
        if not self.menu_diorama_active:
            return
        self.menu_diorama_clock += dt
        t = self.menu_diorama_clock

        # Movimiento cinematico suave figura-8 de la camara dejando a OMEGA-09 y la cupula en el 65% derecho despejado
        if self._is_live_comp(self.menu_cam_actor):
            cam_x = 8930.0 + math.sin(t * 0.42) * 20.0
            cam_y = -230.0 + math.sin(t * 0.55) * 38.0
            cam_z = 195.0 + math.sin(t * 0.82) * 11.0
            cam_loc = unreal.Vector(cam_x, cam_y, cam_z)
            aim_loc = unreal.Vector(9850.0, -165.0 + math.cos(t * 0.38) * 14.0, 215.0 + math.sin(t * 0.6) * 5.0)
            cam_rot = unreal.MathLibrary.find_look_at_rotation(cam_loc, aim_loc)
            try:
                self.menu_cam_actor.set_actor_location_and_rotation(cam_loc, cam_rot, False, False)
            except Exception:
                pass

        # Respiracion amenazante y animacion real Mixamo del Jefe OMEGA-09 en su pedestal
        if self._is_live_comp(self.boss_menu_skm):
            try:
                self.boss_menu_skm.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0 + math.sin(t * 0.55) * 14.0), False, False)
            except Exception:
                pass
        elif self.boss_menu_limbs:
            limbs = self.boss_menu_limbs
            body = limbs.get("body")
            head = limbs.get("head")
            arm_l = limbs.get("arm_l")
            arm_r = limbs.get("arm_r")
            breath = math.sin(t * 1.65)
            if self._is_live_comp(body):
                body.set_relative_location(unreal.Vector(0.0, 0.0, -150.0 + breath * 3.8), False, False)
                body.set_relative_rotation(unreal.Rotator(roll=math.sin(t * 0.9) * 2.2, pitch=2.5 + breath * 2.4, yaw=0.0), False, False)
            if self._is_live_comp(head):
                head.set_relative_rotation(unreal.Rotator(roll=math.sin(t * 0.7) * 3.5, pitch=-3.0 + math.sin(t * 1.1) * 4.5, yaw=math.sin(t * 0.62) * 16.0), False, False)
            if self._is_live_comp(arm_l):
                arm_l.set_relative_rotation(unreal.Rotator(roll=-6.0 + breath * 3.0, pitch=10.0 + math.sin(t * 1.3) * 6.5, yaw=0.0), False, False)
            if self._is_live_comp(arm_r):
                arm_r.set_relative_rotation(unreal.Rotator(roll=6.0 - breath * 3.0, pitch=14.0 + math.cos(t * 1.2) * 5.5, yaw=0.0), False, False)

        # Pulso carmesi sutil del nucleo y las luces del reactor de Sala 5
        pulse = 0.5 + 0.5 * math.sin(t * 2.4)
        self._update_boss_emissive_visuals(2, pulse=0.35 + 0.65 * pulse)
        for idx_s5, s5 in enumerate(self.s5_lights):
            plc = s5.get("plc")
            if self._is_live_comp(plc):
                try:
                    w = 0.84 + 0.24 * math.sin(t * 1.9 + idx_s5 * 1.3)
                    plc.set_intensity(s5["base_int"] * w)
                except Exception:
                    pass
        rec_dot = self.menu_refs.get("DioramaRecDot")
        if rec_dot:
            try:
                rec_dot.set_brush_color(unreal.LinearColor(1.0, 0.18, 0.14, 0.45 + 0.55 * abs(math.sin(t * 3.2))))
            except Exception:
                pass

    def _update_flicker_lights(self, dt):
        """Parpadeo sutil de terror en lamparas Blueprint BP_FlickerLight (sin sombras dinamicas -> 0 ms coste)."""
        if not self.flicker_lights:
            return
        t = self.anim_clock
        for fl in self.flicker_lights:
            plc = fl.get("plc")
            if not self._is_live_comp(plc):
                continue
            spd = fl["speed"]
            ph = fl["phase"]
            wave = 0.78 + 0.16 * math.sin(t * 5.5 * spd + ph) + 0.10 * math.sin(t * 17.3 * spd + ph * 2.1)
            dip = 0.42 if (math.sin(t * 2.3 * spd + ph) > 0.91 and math.sin(t * 29.0 * spd) > 0.35) else 1.0
            try:
                plc.set_intensity(max(0.4, fl["base_int"] * wave * dip))
            except Exception:
                pass

    def _update_horror_ambience(self, world, pawn, dt):
        """Pulsa balizas rojas BP_HorrorAlarmBeacon, crujidos 3D lejanos y latido en vida critica."""
        t = self.anim_clock
        for hb in self.horror_beacons:
            plc = hb.get("plc")
            if not self._is_live_comp(plc):
                continue
            p = 0.18 + 0.82 * (0.5 + 0.5 * math.sin(t * 3.8 * hb["speed"] + hb["phase"])) ** 2
            try:
                plc.set_intensity(hb["base_int"] * p)
            except Exception:
                pass

        # Crujido/gemido metalico lejano 3D en un rincon aleatorio del sector actual (inmersion de terror)
        self.horror_creak_timer -= dt
        if self.horror_creak_timer <= 0.0:
            self.horror_creak_timer = random.uniform(12.0, 19.0)
            rc = ROOMS_CONFIG.get(self.current_room, ROOMS_CONFIG[1])
            cx = random.uniform(rc["x_min"] + 160.0, rc["x_max"] - 160.0)
            cy = random.choice((-1.0, 1.0)) * (rc["y_half"] * random.uniform(0.55, 0.88))
            self.play_sfx_3d(world, "SFX_Horror_Creak", unreal.Vector(cx, cy, 180.0), vol_mult=0.42, pitch=random.uniform(0.84, 1.12))

        # Latido cardiaco tenso cuando el jugador esta herido de gravedad (<= 35 HP)
        if 0.0 < self.hp <= 35.0:
            self.heartbeat_timer -= dt
            if self.heartbeat_timer <= 0.0:
                self.heartbeat_timer = 0.92 if self.hp <= 20.0 else 1.18
                self.play_sfx(world, "SFX_LowHP_Heartbeat", vol_mult=0.62 if self.hp <= 20.0 else 0.42, pitch=1.0)
        else:
            self.heartbeat_timer = 0.25

    # #########################################################################
    #  [SECCION 6] OPTIMIZACION GRAFICA Y FPS (_apply_render_quality_commands)
    #  Ajusta CVars de Unreal Engine 5.7 (Lumen, SSR, TSR, Sombras, 120 FPS)
    #  y oculta el suelo verde de navegacion (show Navigation 0).
    # #########################################################################
    def _apply_render_quality_commands(self, world):
        if not world:
            return
        if self.quality_idx >= 3:
            # EPICA (Lumen optimizado para altos FPS + niebla volumetrica rapida)
            cmds = [
                "r.DynamicGlobalIlluminationMethod 1",
                "r.ReflectionMethod 1",
                "r.Lumen.DiffuseIndirect.Allow 1",
                "r.Lumen.ScreenProbeGather.DownsampleFactor 32",
                "r.Lumen.Reflections.DownsampleFactor 2",
                "r.VolumetricFog 1",
                "r.VolumetricFog.GridPixelSize 16",
                "r.VolumetricFog.GridSizeZ 64",
                "r.Shadow.Virtual.MaxPhysicalPages 1024",
                "r.BloomQuality 3",
                "r.MotionBlurQuality 0",
                "r.ScreenPercentage 85",
                "t.MaxFPS 120",
                "showflag.navigation 0",
                "showflag.collision 0",
                "showflag.bounds 0",
            ]
        elif self.quality_idx == 2:
            # ALTA (Graficos nitidos de terror + 2x-3x mas FPS eliminando sobrecosto de Lumen/VSM!)
            cmds = [
                "r.DynamicGlobalIlluminationMethod 0",
                "r.Lumen.DiffuseIndirect.Allow 0",
                "r.ReflectionMethod 2",
                "r.Shadow.Virtual.Enable 0",
                "r.Shadow.MaxResolution 1024",
                "r.Shadow.DistanceScale 0.75",
                "r.VolumetricFog 1",
                "r.VolumetricFog.GridPixelSize 16",
                "r.VolumetricFog.GridSizeZ 48",
                "r.AmbientOcclusionLevels 1",
                "r.BloomQuality 3",
                "r.MotionBlurQuality 0",
                "r.AntiAliasingMethod 4",
                "r.ScreenPercentage 82",
                "t.MaxFPS 120",
                "showflag.navigation 0",
                "showflag.collision 0",
                "showflag.bounds 0",
            ]
        else:
            # BAJA / MEDIA (Maximos FPS)
            cmds = [
                "r.DynamicGlobalIlluminationMethod 0",
                "r.Lumen.DiffuseIndirect.Allow 0",
                "r.ReflectionMethod 2",
                "r.Shadow.Virtual.Enable 0",
                "r.Shadow.MaxResolution 512",
                "r.Shadow.DistanceScale 0.55",
                "r.VolumetricFog 0",
                "r.AmbientOcclusionLevels 0",
                "r.BloomQuality 1",
                "r.MotionBlurQuality 0",
                "r.ScreenPercentage 75",
                "t.MaxFPS 120",
                "showflag.navigation 0",
                "showflag.collision 0",
                "showflag.bounds 0",
            ]
        for cmd in cmds:
            try:
                unreal.SystemLibrary.execute_console_command(world, cmd)
            except Exception:
                pass

    def cycle_quality(self):
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        self.play_sfx(world, "SFX_UI_Click")
        names = ["BAJA (60+ FPS)", "MEDIA", "ALTA", "EPICA (LUMEN)"]
        self.quality_idx = (self.quality_idx + 1) % 4
        try:
            gus = unreal.GameUserSettings.get_game_user_settings()
            gus.set_overall_scalability_level(self.quality_idx)
            gus.apply_settings(False)
        except Exception:
            pass
        self._apply_render_quality_commands(world)
        if self._is_live_comp(self.comp_flashlight):
            try:
                self.comp_flashlight.set_cast_shadows(self.quality_idx >= 2)
            except Exception:
                pass
        lbl = self.menu_refs.get("Txt_QualityVal")
        if lbl:
            lbl.set_text(unreal.Text(f"CALIDAD GRAFICA: {names[self.quality_idx]}"))
        self._apply_volumetric_fog_quality()

    def _apply_volumetric_fog_quality(self):
        if not self._is_live_comp(self.fog_comp):
            return
        try:
            enable_vol = (self.quality_idx >= 2)
            self.fog_comp.set_volumetric_fog(enable_vol)
            if enable_vol:
                prof = ROOM_FOG_PROFILES.get(self.current_room, ROOM_FOG_PROFILES[1])
                self.fog_comp.set_volumetric_fog_scattering_distribution(0.25)
                self.fog_comp.set_volumetric_fog_extinction_scale(float(prof["vol_scat"]))
                self.fog_comp.set_volumetric_fog_distance(2400.0)
        except Exception:
            pass

    def _update_room_atmosphere(self, dt, instant=False, room_override=None):
        if not self._is_live_comp(self.fog_comp):
            return
        r_use = room_override if room_override is not None else self.current_room
        prof = ROOM_FOG_PROFILES.get(r_use, ROOM_FOG_PROFILES[1])
        tgt_c = list(prof["color"])
        tgt_d = float(prof["density"])
        tgt_f = float(prof["falloff"])
        tgt_o = float(prof["opacity"])
        if self.current_room == 5 and self.boss_phase >= 3:
            pulse = 0.5 + 0.5 * math.sin(self.anim_clock * 7.5)
            tgt_c[0] = min(0.28, tgt_c[0] * (1.25 + 0.55 * pulse))
            tgt_d *= (1.15 + 0.18 * pulse)
        a = 1.0 if instant else min(1.0, dt * 1.8)
        for i in range(3):
            self.fog_cur_color[i] += (tgt_c[i] - self.fog_cur_color[i]) * a
        self.fog_cur_density += (tgt_d - self.fog_cur_density) * a
        self.fog_cur_falloff += (tgt_f - self.fog_cur_falloff) * a
        self.fog_cur_opacity += (tgt_o - self.fog_cur_opacity) * a
        try:
            self.fog_comp.set_fog_density(self.fog_cur_density)
            self.fog_comp.set_fog_height_falloff(self.fog_cur_falloff)
            self.fog_comp.set_fog_max_opacity(self.fog_cur_opacity)
            lc = unreal.LinearColor(self.fog_cur_color[0], self.fog_cur_color[1], self.fog_cur_color[2], 1.0)
            if hasattr(self.fog_comp, "set_fog_inscattering_color"):
                self.fog_comp.set_fog_inscattering_color(lc)
            else:
                self.fog_comp.set_editor_property("fog_inscattering_luminance", lc)
        except Exception:
            pass

        # Post-Procesado Cinematografico Dinamico por Sector + Desaturacion en Baja Vida + Aberracion Cromatica
        if self._is_live_comp(self.master_ppv):
            pprof = ROOM_PPV_PROFILES.get(r_use, ROOM_PPV_PROFILES[1])
            a_pp = 1.0 if instant else min(1.0, dt * 2.2)
            self.ppv_cur_temp += (float(pprof["temp"]) - self.ppv_cur_temp) * a_pp
            low_hp_desat = max(0.38, self.hp / 35.0) if (self.state == "PLAYING" and 0.0 < self.hp <= 35.0) else 1.0
            for k_i in range(4):
                tgt_s = float(pprof["sat"][k_i]) * (low_hp_desat if k_i < 3 else 1.0)
                self.ppv_cur_sat[k_i] += (tgt_s - self.ppv_cur_sat[k_i]) * a_pp
                self.ppv_cur_con[k_i] += (float(pprof["con"][k_i]) - self.ppv_cur_con[k_i]) * a_pp
                self.ppv_cur_gain[k_i] += (float(pprof["gain"][k_i]) - self.ppv_cur_gain[k_i]) * a_pp
            fringe = 0.14 + min(2.4, self.dmg_flash_timer * 2.2 + self.explosion_trauma * 3.0 + self.shield_flash_timer * 1.4)
            vig = 0.44 + (0.24 * (1.0 - low_hp_desat)) + 0.10 * self.ads_alpha
            try:
                pps = self.master_ppv.get_editor_property("settings")
                pps.set_editor_property("white_temp", float(self.ppv_cur_temp))
                pps.set_editor_property("scene_fringe_intensity", float(fringe))
                pps.set_editor_property("vignette_intensity", float(vig))
                pps.set_editor_property("color_saturation", unreal.Vector4(*self.ppv_cur_sat))
                pps.set_editor_property("color_contrast", unreal.Vector4(*self.ppv_cur_con))
                pps.set_editor_property("color_gain", unreal.Vector4(*self.ppv_cur_gain))
                self.master_ppv.set_editor_property("settings", pps)
            except Exception:
                pass

    def cycle_volume(self):
        steps = [1.0, 0.75, 0.50, 0.25, 0.0]
        idx = (steps.index(self.master_volume) + 1) % len(steps) if self.master_volume in steps else 0
        self.master_volume = steps[idx]
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        self.play_sfx(world, "SFX_UI_Click")
        lbl = self.menu_refs.get("Txt_VolumeVal")
        if lbl:
            lbl.set_text(unreal.Text(f"VOLUMEN MAESTRO: {int(self.master_volume * 100)}%"))

    def cycle_sensitivity(self):
        steps = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
        idx = (steps.index(self.mouse_sensitivity) + 1) % len(steps) if self.mouse_sensitivity in steps else 2
        self.mouse_sensitivity = steps[idx]
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if world:
            self.play_sfx(world, "SFX_UI_Click")
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
            if pc:
                try:
                    pc.set_deprecated_input_yaw_scale(2.5 * self.mouse_sensitivity)
                    pc.set_deprecated_input_pitch_scale(-2.5 * self.mouse_sensitivity)
                except Exception:
                    pass
        lbl = self.menu_refs.get("Txt_SensVal")
        if lbl:
            lbl.set_text(unreal.Text(f"SENSIBILIDAD DEL RATON: {self.mouse_sensitivity:.2f}x"))

    def quit_game(self):
        try:
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            if les and les.is_in_play_in_editor():
                les.editor_request_end_play()
                return
        except Exception:
            pass
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if world:
            unreal.SystemLibrary.execute_console_command(world, "Exit")

    def restart_match(self):
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if world:
            self.play_sfx(world, "SFX_UI_Click")
            self.reset_to_room_1(world, start_in_menu=False)

    def _hide_pooled_actor(self, act, idx=0):
        if not act or not unreal.SystemLibrary.is_valid(act):
            return
        try:
            act.set_actor_hidden_in_game(True)
            act.set_actor_enable_collision(False)
            act.set_actor_tick_enabled(False)
            act.set_actor_location(unreal.Vector(-650.0 + (idx % 10) * 140.0, -360.0 + (idx // 10) * 110.0, -750.0), False, True)
        except Exception:
            pass

    # #########################################################################
    #  [SECCION 7] MAQUINA DE MEJORA (3000 PTS) — ENTREGA DE ARMA ELITE
    #  Aplica la mejora (+45% daño, +40% municion, Skin Elite Damasco/Oro)
    #  al finalizar la animacion de forja en 2 fases sobre el banco Sci-Fi.
    # #########################################################################
    def _finish_weapon_upgrade_delivery(self, world, pawn):
        """Completa la entrega del arma recien forjada al jugador con skin Elite, municion llena y animacion de inspeccion."""
        if self.upgrade_display_actor:
            self._hide_pooled_actor(self.upgrade_display_actor, 96)
        self.upgrade_fx_timer = 0.0
        if self.upgrade_state == "IDLE":
            return
        sl_idx = self.upgrade_slot_idx
        self.upgrade_state = "IDLE"
        self.upgrade_transformed = False
        self.upgrade_mesh_asset = None
        self.upgrade_energy_step = 0
        self._set_upgrade_machine_glow(self.upgrade_active_machine, active=False)
        self.upgrade_active_machine = None

        cur_sl = self.slots.get(sl_idx)
        if not cur_sl:
            return
        cur_ws = WEAPONS_DB.get(cur_sl["id"])
        if not cur_ws:
            return
        cur_sl["in_pap"] = False
        cur_sl["upgraded"] = True
        _, m_max_u, r_max_u, _, _, _, _ = self._effective_weapon_stats(cur_sl, cur_ws)
        if not cur_ws["is_melee"]:
            cur_sl["mag"] = m_max_u
            cur_sl["reserve"] = r_max_u
        self.active_slot = sl_idx
        self.is_reloading = False
        self.reload_timer = 0.0
        self.equip_anim_timer = 0.34
        self.inspect_timer = 1.65
        if pawn:
            self._update_player_weapon_visuals(pawn)
        if world:
            self.play_sfx(world, "SFX_Pickup", vol_mult=1.05, pitch=1.14)
        self.show_banner(f"★ ¡{cur_ws['name']} PACK-A-PUNCH EQUIPADA! ★", 2.4)
        self._show_pickup_badge(
            "T_UI_Badge_Upgrade",
            f"★ {cur_ws['name']} PACK-A-PUNCH! ★",
            "CAMUFLAJE PACK-A-PUNCH  ·  +45% DAÑO  ·  +40% MUNICION",
            (0.22, 0.92, 1.0),
            dur=2.75,
        )

    def _close_locker_box(self):
        self.locker_state = "IDLE"
        self.locker_timer = 0.0
        self.locker_cooldown = 0.85
        self.locker_offered_weapon = None
        self.locker_active_info = None
        if self.locker_display_actor:
            self._hide_pooled_actor(self.locker_display_actor, 95)

    def reset_to_room_1(self, world, start_in_menu=False):
        all_pooled_enemies = self.pool_zombies + self.pool_zombies_fat + self.pool_zombies_dwarf + self.pool_beasts
        for idx, e_act in enumerate(all_pooled_enemies):
            try:
                e_act.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            except Exception:
                pass
            self._hide_pooled_actor(e_act, idx)
            self._set_enemy_hitflash(e_act, 0.0)
        self.active_enemies.clear()
        self.dying_enemies.clear()

        for r_idx, k_act in self.pool_keys.items():
            self._hide_pooled_actor(k_act, 50 + r_idx)
        for d_list in self.pool_drops.values():
            for d_act in d_list:
                self._hide_pooled_actor(d_act, 60)
        self.active_drops.clear()

        for b_act in self.pool_boss_orbs:
            self._hide_pooled_actor(b_act, 80)
        for bb_act in self.pool_boss_bombs:
            self._hide_pooled_actor(bb_act, 82)
        for ex_act in self.pool_explosions:
            self._hide_pooled_actor(ex_act, 90)
        for wr_act in self.pool_warn_rings:
            self._hide_pooled_actor(wr_act, 92)
        for tr_act in self.pool_tracers:
            self._hide_pooled_actor(tr_act, 93)
        for sh_act in self.pool_shells:
            self._hide_pooled_actor(sh_act, 94)
        for ib_act in self.pool_impacts_blood:
            self._hide_pooled_actor(ib_act, 95)
        for is_act in self.pool_impacts_spark:
            self._hide_pooled_actor(is_act, 96)
        for bh_act in self.pool_bullet_holes:
            self._hide_pooled_actor(bh_act, 97)
        for bp_act in self.pool_blood_pools:
            self._hide_pooled_actor(bp_act, 98)
        for sc_act in self.pool_scorch_marks:
            self._hide_pooled_actor(sc_act, 99)
        for sm_act in self.pool_smoke_puffs:
            self._hide_pooled_actor(sm_act, 100)
        for gc_act in self.pool_gore_chunks:
            self._hide_pooled_actor(gc_act, 101)
        for dn_act in self.pool_dmg_nums:
            self._hide_pooled_actor(dn_act, 102)
        if self.boss_laser_actor:
            self._hide_pooled_actor(self.boss_laser_actor, 94)
        if self.boss_telegraph_actor:
            self._hide_pooled_actor(self.boss_telegraph_actor, 96)
        self.active_boss_projectiles.clear()
        self.active_boss_bombs.clear()
        self.active_explosions.clear()
        self.active_tracers.clear()
        self.active_shells.clear()
        self.active_impacts.clear()
        self.active_blood_pools.clear()
        self.active_smoke_puffs.clear()
        self.active_gore_chunks.clear()
        self.active_dmg_nums.clear()
        self.bullet_hole_cursor = 0
        self.blood_pool_cursor = 0
        self.scorch_cursor = 0
        self.boss_laser = None
        self.boss_phase = 1
        self.boss_phase2 = False
        self.boss_phase3 = False
        self.boss_intro_timer = 0.0
        self.boss_alert_timer = 0.0
        self.boss_slam_done = False
        self.boss_anim_state = "IDLE"
        self.boss_anim_timer = 0.0
        self.boss_anim_dur = 0.0
        self.boss_bomb_toss_timer = 0.0
        self.boss_stagger_cd = 0.0
        self.boss_burst_dmg = 0.0
        self.boss_burst_window = 0.0
        self.boss_p2_hounds_queue.clear()
        self.boss_p2_hound_timer = 0.0
        self.boss_p2_hounds_spawned = 0
        self.boss_hound_wave_timer = 11.5
        self.boss_hound_waves_count = 0
        self.boss_p3_spark_cd = 0.0
        self.s5_drop_timer = 14.0
        self._restore_sector5_lights()

        self._close_locker_box()
        for l_info in self.lockers:
            l_info["lid_angle"] = 0.0
            if l_info["lid"]:
                l_info["lid"].set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, False)

        for r_wins in self.windows_by_room.values():
            for w_info in r_wins:
                w_info["gate_timer"] = 0.0
                w_info["gate_angle"] = 0.0
                if w_info["gate"]:
                    w_info["gate"].set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, False)

        self.needs_fresh_reset = False
        self.key_on_ground_actor = None
        self.hp = 100.0
        self.max_hp = 100.0
        self.hp_trail = 100.0
        self.shield_active = False
        self.shield_max_duration = 8.0
        self.shield_timer = 0.0
        self.shield_hp = 0.0
        self.shield_trail = 0.0
        self.points = 50

        self.slots = {
            1: {"id": "Knife", "mag": 0, "reserve": 0, "upgraded": False},
            2: {"id": "SmallPistol", "mag": WEAPONS_DB["SmallPistol"]["mag_size"], "reserve": WEAPONS_DB["SmallPistol"]["reserve_max"], "upgraded": False},
        }
        self.active_slot = 2
        self.is_reloading = False
        self.reload_timer = 0.0
        self.reload_stage_idx = 0
        self.burst_shots_left = 0
        self.burst_timer = 0.0
        self.fire_cooldown = 0.0
        self.recoil_timer = 0.0
        self.recoil_pos = 0.0
        self.recoil_vel = 0.0
        self.recoil_roll = 0.0
        self.minigun_spin_deg = 0.0
        self.muzzle_flash_timer = 0.0
        if self._is_live_comp(self.comp_muzzle_mesh):
            self.comp_muzzle_mesh.set_visibility(False, False)
            self.comp_muzzle_mesh.set_hidden_in_game(True, False)
        if self._is_live_comp(self.comp_reload_mag):
            self.comp_reload_mag.set_visibility(False, False)
            self.comp_reload_mag.set_hidden_in_game(True, False)
        self.ads_alpha = 0.0
        self.inspect_timer = 0.0
        self.strafe_roll = 0.0
        self.cam_recoil_pitch = 0.0
        self.explosion_trauma = 0.0
        self.xh_spread_px = 14.0
        self.kill_flash_timer = 0.0
        self.sector_intro_timer = 0.0
        self.equip_anim_timer = 0.25
        self.grace_timer = 2.0
        self.hitmarker_timer = 0.0
        self.hitmarker_is_headshot = False
        self.hitinfo_timer = 0.0
        self.hitinfo_text = ""
        self.dmg_flash_timer = 0.0
        self.shield_flash_timer = 0.0
        self.heal_flash_timer = 0.0
        self.pickup_badge_timer = 0.0
        self.boss_cam_focus_timer = 0.0
        self.upgrade_fx_timer = 0.0
        self.upgrade_state = "IDLE"
        self.upgrade_transformed = False
        self.upgrade_mesh_asset = None
        self.upgrade_energy_step = 0
        self._set_upgrade_machine_glow(self.upgrade_active_machine, active=False)
        self.upgrade_active_machine = None
        self.room_blackout_done = False
        self.room_blackout_timer = 0.0
        self.room_hound_rush_done = False
        self.event_hounds_alive = 0
        if self.upgrade_display_actor:
            self._hide_pooled_actor(self.upgrade_display_actor, 96)
        self._restore_sector_ceiling_lights()
        for b_ent in self.explosive_barrels:
            b_ent["alive"] = True
            b_act = b_ent.get("actor")
            if b_act and unreal.SystemLibrary.is_valid(b_act):
                b_act.set_actor_hidden_in_game(False)
                b_act.set_actor_enable_collision(True)
            r_act = b_ent.get("ring")
            if r_act and unreal.SystemLibrary.is_valid(r_act):
                r_act.set_actor_hidden_in_game(False)
        self.cam_shake_timer = 0.0
        self.dir_dmg = {"top": 0.0, "bottom": 0.0, "left": 0.0, "right": 0.0}
        self.player_death_timer = 0.0
        self.player_death_dur = 1.40
        self.death_thud_done = False
        self.death_cam_rot0 = None
        self.death_cam_wloc0 = None
        self.boss_death_timer = 0.0
        self.boss_death_dur = 2.25
        self.boss_death_burst_cd = 0.0
        self.boss_death_actor = None
        self.boss_death_vis = None
        self.boss_death_loc = None
        self.victory_menu_timer = 0.0
        self.banner_text = ""
        self.banner_timer = 0.0
        self.interact_prompt = ""
        self.last_hud_cache.clear()

        self.current_room = 1
        self.room_spawned_count = 0
        self.room_killed_count = 0
        self.room_total_enemies = ROOMS_CONFIG[1]["total_enemies"]
        self.has_room_key = False
        self.key_alert_timer = 0.0
        self.locker_cooldown = 0.0
        self.locker_uses_in_room = 0
        self.spawn_timer = 1.4
        self.walk_gait_phase = 0.0
        self.sprint_alpha = 0.0
        self.move_speed_alpha = 0.0
        self.hit_fov_pulse = 0.0
        self.sway_yaw = 0.0
        self.sway_pitch = 0.0
        self.land_dip = 0.0
        self.prev_falling = False
        self.prev_cam_rot = None

        for d_info in self.all_doors_list:
            d_info["state"] = "LOCKED"
            d_info["open_progress"] = 0.0
            d_info["collision_open"] = True  # fuerza actualizacion en _set_door_visual_progress
            self._set_door_visual_progress(d_info, 0.0)
            self._set_door_lamp_color(d_info, is_green=False)

        self.boss_hp = 5000.0
        self.boss_max_hp = 5000.0
        self.boss_phase = 1
        self.boss_phase2 = False
        self.boss_phase3 = False
        if self.boss_actor and unreal.SystemLibrary.is_valid(self.boss_actor):
            self._set_enemy_hitflash(self.boss_actor, 0.0)
            self._update_boss_emissive_visuals(1)
            self.boss_actor.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            self.boss_actor.set_actor_location_and_rotation(
                unreal.Vector(9850.0, 0.0, 160.0),
                unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0),
                False, True
            )
            if self._is_live_comp(self.boss_aura_mesh):
                self.boss_aura_mesh.set_visibility(False, False)
                self.boss_aura_mesh.set_hidden_in_game(True, False)
            self.boss_actor.set_actor_hidden_in_game(True)
            self.boss_actor.set_actor_enable_collision(False)
            self.boss_actor.set_actor_tick_enabled(False)
        self._apply_volumetric_fog_quality()
        self._update_room_atmosphere(1.0, instant=True)

        pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
        if pawn:
            pawn.set_actor_location(unreal.Vector(-700.0, 0.0, 110.0), False, True)
            pawn.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), True)
            self._cache_pawn_components(pawn)
            if self.comp_fp_cam:
                try:
                    self.comp_fp_cam.set_relative_location(self.cam_base_loc or unreal.Vector(0.0, 0.0, 64.0), False, False)
                    self.comp_fp_cam.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, False)
                    self.comp_fp_cam.set_field_of_view(90.0)
                except Exception:
                    pass
            if self.pawn_cmc and self.base_walk_speed > 1.0:
                try:
                    self.pawn_cmc.max_walk_speed = float(self.base_walk_speed)
                except Exception:
                    pass
            self._update_player_weapon_visuals(pawn)
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        if pc:
            pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))

        if not start_in_menu:
            for _ in range(2):
                self._spawn_one_enemy_in_current_room(world)
            self._trigger_sector_intro_card(1)
            self.show_banner("SECTOR 1 ACTIVO - ELIMINA A LOS INFECTADOS", 2.0)
        self.set_game_state("MAIN_MENU" if start_in_menu else "PLAYING")

    def _active_slot_data(self):
        return self.slots[self.active_slot]

    def _active_weapon_spec(self):
        return WEAPONS_DB[self.slots[self.active_slot]["id"]]

    @staticmethod
    def _weapon_grip_arms_path(w_id):
        if w_id == "Knife":
            return "/Game/Models/SM_FirstPersonArms_Knife.SM_FirstPersonArms_Knife"
        if w_id in ("SmallPistol", "HeavyPistol", "Revolver", "DesertEagle", "RayGun", "SawedOff"):
            return "/Game/Models/SM_FirstPersonArms_Pistol.SM_FirstPersonArms_Pistol"
        return "/Game/Models/SM_FirstPersonArms.SM_FirstPersonArms"

    @staticmethod
    def _effective_weapon_stats(sdata, w_spec):
        """Calcula los atributos reales del arma considerando si fue mejorada en la Maquina de 3000 pts (Pack-a-Punch Elite)."""
        is_upg = bool(sdata.get("upgraded", False))
        if not is_upg:
            return (
                1.0,
                int(w_spec["mag_size"]),
                int(w_spec["reserve_max"]),
                float(w_spec["fire_rate"]),
                float(w_spec.get("reload_time", 1.2)),
                w_spec["tracer_col"],
                False,
            )
        is_m = bool(w_spec["is_melee"])
        mag_m = 0 if is_m else max(int(w_spec["mag_size"]) + 4, int(math.ceil(w_spec["mag_size"] * 1.40)))
        res_m = 0 if is_m else int(math.ceil(w_spec["reserve_max"] * 1.40))
        return (
            1.45,
            mag_m,
            res_m,
            float(w_spec["fire_rate"]) * 0.82,
            float(w_spec.get("reload_time", 1.2)) * 0.75,
            (0.20, 0.94, 1.0),
            True,
        )

    def _apply_weapon_skin_to_comp(self, comp, sm_mesh, is_upgraded):
        if not self._is_live_comp(comp):
            return
        try:
            comp.set_editor_property("override_materials", [])
        except Exception:
            pass
        if not is_upgraded or not sm_mesh:
            return
        mi_body = self.mat_cache.get("MI_Weapon_PackAPunch_Body") or unreal.load_object(None, "/Game/Materials/MI_Weapon_PackAPunch_Body.MI_Weapon_PackAPunch_Body") or unreal.load_asset("/Game/Materials/MI_Weapon_PackAPunch_Body")
        mi_gold = self.mat_cache.get("MI_Weapon_PackAPunch_Gold") or unreal.load_object(None, "/Game/Materials/MI_Weapon_PackAPunch_Gold.MI_Weapon_PackAPunch_Gold") or unreal.load_asset("/Game/Materials/MI_Weapon_PackAPunch_Gold")
        if mi_body:
            self.mat_cache["MI_Weapon_PackAPunch_Body"] = mi_body
        if mi_gold:
            self.mat_cache["MI_Weapon_PackAPunch_Gold"] = mi_gold
        if not mi_body:
            return
        try:
            n_mats = max(1, comp.get_num_materials())
            for m_i in range(n_mats):
                orig_m = sm_mesh.get_material(m_i)
                m_nm = orig_m.get_name() if orig_m else ""
                if "Scope_Lens" in m_nm:
                    comp.set_material(m_i, orig_m)
                else:
                    comp.set_material(m_i, mi_body if (m_i % 2 == 0) else (mi_gold or mi_body))
        except Exception:
            pass

    def _update_player_weapon_visuals(self, pawn):
        if pawn:
            self._ensure_pawn_components(pawn, apply_visuals=False)

        sdata_cur = self.slots[self.active_slot]
        w_id = sdata_cur["id"]
        is_upg = bool(sdata_cur.get("upgraded", False))
        is_knife = (w_id == "Knife")
        k_spec = WEAPONS_DB["Knife"]
        w_spec = WEAPONS_DB[w_id]
        active_spec = k_spec if is_knife else w_spec

        if self.comp_fp_arms:
            arms_mp = self._weapon_grip_arms_path(w_id)
            arms_sm = self.mesh_cache.get(arms_mp) or unreal.load_object(None, arms_mp)
            if arms_sm:
                self.mesh_cache[arms_mp] = arms_sm
                self.comp_fp_arms.set_static_mesh(arms_sm)
            ar = active_spec["fp_rot"]
            self.comp_fp_arms.set_relative_location(unreal.Vector(*active_spec["fp_loc"]), False, False)
            self.comp_fp_arms.set_relative_rotation(unreal.Rotator(roll=ar[0], pitch=ar[1], yaw=ar[2]), False, False)
            self.comp_fp_arms.set_relative_scale3d(unreal.Vector(*active_spec["fp_scale"]))
            self.comp_fp_arms.set_visibility(True, False)
            self.comp_fp_arms.set_hidden_in_game(False, False)

        if self.comp_fp_knife:
            k_mp = k_spec["mesh_path"]
            knife_mesh = self.mesh_cache.get(k_mp) or unreal.load_object(None, k_mp) or unreal.load_asset(k_mp.split(".")[0])
            if knife_mesh:
                self.mesh_cache[k_mp] = knife_mesh
                self.comp_fp_knife.set_static_mesh(knife_mesh)
                self._apply_weapon_skin_to_comp(self.comp_fp_knife, knife_mesh, is_upg and is_knife)
            kr = k_spec["fp_rot"]
            kmr = k_spec.get("mesh_rot", (0.0, 0.0, 0.0))
            kms = float(k_spec.get("mesh_scale", 1.0))
            kfs = k_spec["fp_scale"]
            kmo = k_spec.get("mesh_offset", (0.0, 0.0, 0.0))
            kl = k_spec["fp_loc"]
            k_base_rot = unreal.Rotator(roll=kr[0], pitch=kr[1], yaw=kr[2])
            k_off_w = unreal.MathLibrary.greater_greater_vector_rotator(unreal.Vector(kmo[0] * kfs[0], kmo[1] * kfs[1], kmo[2] * kfs[2]), k_base_rot)
            self.comp_fp_knife.set_relative_location(unreal.Vector(kl[0] + k_off_w.x, kl[1] + k_off_w.y, kl[2] + k_off_w.z), False, False)
            self.comp_fp_knife.set_relative_rotation(unreal.Rotator(roll=kr[0] + kmr[0], pitch=kr[1] + kmr[1], yaw=kr[2] + kmr[2]), False, False)
            self.comp_fp_knife.set_relative_scale3d(unreal.Vector(kfs[0] * kms, kfs[1] * kms, kfs[2] * kms))
            self.comp_fp_knife.set_visibility(is_knife, True)
            self.comp_fp_knife.set_hidden_in_game(not is_knife, True)

        if self.comp_fp_gun:
            if not is_knife:
                g_mp = w_spec["mesh_path"]
                gun_mesh = self.mesh_cache.get(g_mp) or unreal.load_object(None, g_mp) or unreal.load_asset(g_mp.split(".")[0])
                if gun_mesh:
                    self.mesh_cache[g_mp] = gun_mesh
                    self.comp_fp_gun.set_static_mesh(gun_mesh)
                    self._apply_weapon_skin_to_comp(self.comp_fp_gun, gun_mesh, is_upg)
                gr = w_spec["fp_rot"]
                gmr = w_spec.get("mesh_rot", (0.0, 0.0, 0.0))
                gms = float(w_spec.get("mesh_scale", 1.0))
                gfs = w_spec["fp_scale"]
                gmo = w_spec.get("mesh_offset", (0.0, 0.0, 0.0))
                gl = w_spec["fp_loc"]
                g_base_rot = unreal.Rotator(roll=gr[0], pitch=gr[1], yaw=gr[2])
                g_off_w = unreal.MathLibrary.greater_greater_vector_rotator(unreal.Vector(gmo[0] * gfs[0], gmo[1] * gfs[1], gmo[2] * gfs[2]), g_base_rot)
                self.comp_fp_gun.set_relative_location(unreal.Vector(gl[0] + g_off_w.x, gl[1] + g_off_w.y, gl[2] + g_off_w.z), False, False)
                self.comp_fp_gun.set_relative_rotation(unreal.Rotator(roll=gr[0] + gmr[0], pitch=gr[1] + gmr[1], yaw=gr[2] + gmr[2]), False, False)
                self.comp_fp_gun.set_relative_scale3d(unreal.Vector(gfs[0] * gms, gfs[1] * gms, gfs[2] * gms))
            self.comp_fp_gun.set_visibility(not is_knife, True)
            self.comp_fp_gun.set_hidden_in_game(is_knife, True)

        self.muzzle_flash_timer = 0.0
        if self._is_live_comp(self.comp_muzzle_mesh):
            self.comp_muzzle_mesh.set_visibility(False, True)
            self.comp_muzzle_mesh.set_hidden_in_game(True, True)
        if self._is_live_comp(self.comp_muzzle_light):
            self.comp_muzzle_light.set_intensity(0.0)

    def apply_damage_to_player(self, world, dmg_amount, pawn, attacker_loc=None):
        if self.state != "PLAYING" or self.grace_timer > 0.0:
            return
        self.play_sfx(world, "SFX_Player_Hurt")
        self.cam_shake_timer = 0.28

        # Camera punch fisico para que el jugador note inmediatamente el golpe
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        if pc:
            try:
                pc.add_pitch_input(random.uniform(-2.0, -1.1))
                pc.add_yaw_input(random.uniform(-1.5, 1.5))
            except Exception:
                pass

            # Calcular direccion del impacto respecto a la camara para bordes N/S/E/O
            if attacker_loc and pawn:
                p_loc = pawn.get_actor_location()
                dx = attacker_loc.x - p_loc.x
                dy = attacker_loc.y - p_loc.y
                plen = math.hypot(dx, dy)
                if plen > 1.0:
                    dx /= plen
                    dy /= plen
                    cam_rot = pc.player_camera_manager.get_camera_rotation()
                    fwd = unreal.MathLibrary.get_forward_vector(cam_rot)
                    right = unreal.MathLibrary.get_right_vector(cam_rot)
                    flen = max(1e-4, math.hypot(fwd.x, fwd.y))
                    rlen = max(1e-4, math.hypot(right.x, right.y))
                    f_dot = (dx * fwd.x + dy * fwd.y) / flen
                    r_dot = (dx * right.x + dy * right.y) / rlen
                    self.dir_dmg["top"]    = max(self.dir_dmg["top"],    max(0.0,  f_dot) * 0.95)
                    self.dir_dmg["bottom"] = max(self.dir_dmg["bottom"], max(0.0, -f_dot) * 0.95)
                    self.dir_dmg["right"]  = max(self.dir_dmg["right"],  max(0.0,  r_dot) * 0.95)
                    self.dir_dmg["left"]   = max(self.dir_dmg["left"],   max(0.0, -r_dot) * 0.95)

        if self.shield_active and self.shield_timer > 0.0 and self.shield_hp > 0.0:
            absorbed = min(self.shield_hp, dmg_amount)
            self.shield_hp -= absorbed
            rem = dmg_amount - absorbed
            self.shield_flash_timer = 0.50
            if self.shield_hp <= 0.0:
                self.shield_active = False
                self.shield_timer = 0.0
                self.shield_flash_timer = 0.65
                self.play_sfx(world, "SFX_Shield_Break", vol_mult=1.0, pitch=1.0)
                self.show_banner("⚠ ESCUDO MATRIX ROTO", 1.5)
            if rem > 0.0:
                self.hp = max(0.0, self.hp - rem)
                self.dmg_flash_timer = 0.70
        else:
            self.hp = max(0.0, self.hp - dmg_amount)
            self.dmg_flash_timer = 0.75

        if self.hp <= 0.0:
            self.begin_player_death(world, pawn)

    def begin_player_death(self, world=None, pawn=None):
        """Inicia animacion cinematica de caida/muerte en 1ra persona antes de mostrar GAME OVER."""
        if self.state == "DYING" or self.state == "GAME_OVER":
            return
        world = world or unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        self.state = "DYING"
        self.player_death_dur = 1.40
        self.player_death_timer = self.player_death_dur
        self.death_thud_done = False
        self.is_reloading = False
        self.burst_shots_left = 0
        self.boss_laser = None
        self.banner_text = ""
        self.banner_timer = 0.0
        self.interact_prompt = ""
        self.dmg_flash_timer = 0.75
        self.needs_fresh_reset = True

        self.play_sfx(world, "SFX_GameOver", vol_mult=1.0)
        if self._is_live_comp(self.comp_fp_cam):
            try:
                wl0 = self.comp_fp_cam.get_world_location()
                self.death_cam_wloc0 = (float(wl0.x), float(wl0.y), float(wl0.z))
            except Exception:
                self.death_cam_wloc0 = None
        else:
            self.death_cam_wloc0 = None
        if world:
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
            if pc:
                try:
                    r0 = pc.get_control_rotation()
                    self.death_cam_rot0 = (float(r0.roll), float(r0.pitch), float(r0.yaw))
                    pc.set_ignore_move_input(True)
                    pc.set_ignore_look_input(True)
                except Exception:
                    self.death_cam_rot0 = (0.0, 0.0, 0.0)
        self._refresh_hud_widgets()

    def _update_player_death_anim(self, world, pc, pawn, dt):
        self.anim_clock += dt
        self.player_death_timer = max(0.0, self.player_death_timer - dt)
        dur = max(0.1, float(self.player_death_dur))
        p = max(0.0, min(1.0, 1.0 - (self.player_death_timer / dur)))

        # Desplome hacia el suelo en espacio mundo con rebote final
        fall_u = min(1.0, p / 0.72)
        ease_d = 1.0 - (1.0 - fall_u) ** 2.6
        bounce = (math.sin(((p - 0.72) / 0.28) * math.pi) * 4.5) if p > 0.72 else 0.0

        if self._is_live_comp(self.comp_fp_cam):
            try:
                if self.death_cam_wloc0:
                    wx0, wy0, wz0 = self.death_cam_wloc0
                    drop_wz = -118.0 * ease_d + bounce * 1.8
                    self.comp_fp_cam.set_world_location(
                        unreal.Vector(wx0, wy0 + 14.0 * ease_d, max(28.0, wz0 + drop_wz)),
                        False, False
                    )
                self.comp_fp_cam.set_field_of_view(90.0 - 16.0 * ease_d)
            except Exception:
                pass

        # Inclinacion lateral (roll ~48 deg) y mirada al suelo al caer
        r0, p0, y0 = self.death_cam_rot0 or (0.0, 0.0, 0.0)
        target_roll = 48.0 * ease_d
        target_pitch = max(-72.0, min(72.0, p0 - 18.0 * ease_d + bounce * 0.8))
        target_yaw = y0 + 12.0 * ease_d
        if pc:
            try:
                pc.set_control_rotation(unreal.Rotator(roll=target_roll, pitch=target_pitch, yaw=target_yaw))
            except Exception:
                pass

        # Soltar manos y arma hacia abajo al perder fuerzas
        hide_fp = (p >= 0.70)
        w_drop_z = -28.0 * ease_d
        w_drop_pitch = -44.0 * ease_d
        w_drop_roll = -36.0 * ease_d
        for c_fp, base_loc in (
            (self.comp_fp_gun, (33.0, 15.0, -17.0)),
            (self.comp_fp_arms, (34.0, 15.0, -17.0)),
            (self.comp_fp_knife, (32.0, 11.0, -15.0)),
        ):
            if self._is_live_comp(c_fp):
                try:
                    c_fp.set_relative_location(unreal.Vector(base_loc[0] - 4.0 * ease_d, base_loc[1] + 6.0 * ease_d, base_loc[2] + w_drop_z), False, False)
                    c_fp.set_relative_rotation(unreal.Rotator(roll=w_drop_roll, pitch=w_drop_pitch, yaw=-14.0 * ease_d), False, False)
                    if hide_fp:
                        c_fp.set_visibility(False, True)
                        c_fp.set_hidden_in_game(True, True)
                except Exception:
                    pass

        if p >= 0.62 and not self.death_thud_done:
            self.death_thud_done = True
            self.play_sfx(world, "SFX_Footstep", vol_mult=0.75, pitch=0.55)
        if self._is_live_comp(self.comp_flashlight):
            try:
                fl_i = 0.0 if p >= 0.66 else (16.0 if (int(self.anim_clock * 22.0) % 2 == 0) else 2.5)
                self.comp_flashlight.set_intensity(fl_i)
            except Exception:
                pass

        self.dmg_flash_timer = max(self.dmg_flash_timer, 0.75)
        self._update_dying_enemies(dt)
        self._update_explosion_fx(dt)
        self._refresh_hud_widgets()

        if self.player_death_timer <= 0.0:
            self.trigger_game_over()

    def trigger_game_over(self):
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if self.state != "DYING":
            self.play_sfx(world, "SFX_GameOver", vol_mult=1.0)
        self.player_death_timer = 0.0
        self.needs_fresh_reset = True
        if self._is_live_comp(self.comp_fp_cam):
            try:
                self.comp_fp_cam.set_relative_location(self.cam_base_loc or unreal.Vector(0.0, 0.0, 64.0), False, False)
                self.comp_fp_cam.set_field_of_view(90.0)
            except Exception:
                pass
        lbl = self.menu_refs.get("Txt_GOStats")
        if lbl:
            lbl.set_text(unreal.Text(f"SECTOR: {self.current_room} / 5   ·   PUNTOS: {self.points} PTS   ·   BAJAS: {self.room_killed_count} / {self.room_total_enemies}"))
        self.set_game_state("GAME_OVER")
        self._play_gameover_music(world)

    def begin_boss_death(self, world, enemy_actor, e_data, death_loc):
        """Secuencia explosiva multi-etapa al derrotar al Jefe Final -> Pantalla de Victoria -> Menu."""
        self.boss_hp = 0.0
        self.boss_laser = None
        self.boss_anim_state = "DYING"
        self.boss_p2_hounds_queue.clear()
        for bm in self.active_boss_bombs:
            if bm.get("actor"):
                self._hide_pooled_actor(bm["actor"], 82)
            if bm.get("ring_actor"):
                self._hide_pooled_actor(bm["ring_actor"], 92)
        self.active_boss_bombs.clear()
        for bp in self.active_boss_projectiles:
            if bp.get("actor"):
                self._hide_pooled_actor(bp["actor"], 85)
        self.active_boss_projectiles.clear()
        if self.boss_laser_actor:
            self._hide_pooled_actor(self.boss_laser_actor, 94)
        if self.boss_telegraph_actor:
            self._hide_pooled_actor(self.boss_telegraph_actor, 96)
        # Retirar sabuesos sobrevivientes de Fase 2 limpiamente al derrotar al Jefe
        for m_act, m_data in list(self.active_enemies.items()):
            if m_act is not enemy_actor:
                self._hide_enemy_hp_widget(m_data)
                self._hide_pooled_actor(m_act, 12)
                self.active_enemies.pop(m_act, None)
        self.boss_alert_timer = 0.0
        self._restore_sector5_lights()

        self.boss_death_actor = enemy_actor
        self.boss_death_vis = e_data.get("vis_smc")
        self.boss_death_skm = e_data.get("mixamo_skm")
        if self._is_live_comp(self.boss_death_skm):
            anim_die_b = self.mixamo_anims.get("dying")
            if anim_die_b:
                try:
                    self.boss_death_skm.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
                    self.boss_death_skm.play_animation(anim_die_b, False)
                    self.boss_death_skm.set_play_rate(1.05)
                except Exception:
                    pass
        self.boss_death_limbs = {
            "head": e_data.get("head_smc"),
            "arm_l": e_data.get("arm_l_smc"),
            "arm_r": e_data.get("arm_r_smc"),
            "aura": e_data.get("aura_smc") or self.boss_aura_mesh,
        }
        self.boss_death_loc = unreal.Vector(death_loc.x, death_loc.y, death_loc.z)
        self.boss_death_dur = 2.65
        self.boss_death_timer = 2.65
        self.boss_death_burst_cd = 0.0
        self.boss_death_final_blast = False
        self.show_banner("¡HAS ERRADICADO LA INFECCION! · NUCLEO OMEGA-09 DESTRUIDO", 2.8)
        self.set_game_state("BOSS_DYING")

    def _update_boss_death_anim(self, world, dt):
        self.anim_clock += dt
        self.boss_death_timer = max(0.0, self.boss_death_timer - dt)
        dur = max(0.1, float(self.boss_death_dur))
        p = max(0.0, min(1.0, 1.0 - (self.boss_death_timer / dur)))

        b_act = self.boss_death_actor
        base_loc = self.boss_death_loc or unreal.Vector(9850.0, 0.0, 160.0)
        limbs = getattr(self, "boss_death_limbs", {}) or {}
        if b_act and unreal.SystemLibrary.is_valid(b_act):
            if p < 0.72:
                shake = 18.0 * (0.35 + p)
                jx = math.sin(self.anim_clock * 48.0) * shake
                jy = math.cos(self.anim_clock * 54.0) * shake
                jz = math.sin(self.anim_clock * 36.0) * (shake * 0.4) - 24.0 * p
                b_act.set_actor_location(unreal.Vector(base_loc.x + jx, base_loc.y + jy, base_loc.z + jz), False, False)
                if self.boss_death_vis:
                    tilt_p = -30.0 * p + math.sin(self.anim_clock * 32.0) * 12.0
                    tilt_r = math.cos(self.anim_clock * 27.0) * 16.0
                    self.boss_death_vis.set_relative_rotation(unreal.Rotator(roll=tilt_r, pitch=tilt_p, yaw=0.0), False, False)
                if self._is_live_comp(limbs.get("head")):
                    limbs["head"].set_relative_rotation(unreal.Rotator(roll=math.sin(self.anim_clock * 35.0) * 24.0, pitch=-38.0 * p, yaw=math.cos(self.anim_clock * 29.0) * 28.0), False, False)
                if self._is_live_comp(limbs.get("arm_l")):
                    limbs["arm_l"].set_relative_rotation(unreal.Rotator(roll=-32.0 * p, pitch=42.0 * (1.0 - p) - 28.0 * p + math.sin(self.anim_clock * 30.0) * 18.0, yaw=-22.0 * p), False, False)
                if self._is_live_comp(limbs.get("arm_r")):
                    limbs["arm_r"].set_relative_rotation(unreal.Rotator(roll=32.0 * p, pitch=38.0 * (1.0 - p) - 34.0 * p + math.cos(self.anim_clock * 28.0) * 18.0, yaw=22.0 * p), False, False)
                if self._is_live_comp(limbs.get("aura")):
                    limbs["aura"].set_relative_rotation(unreal.Rotator(roll=0.0, pitch=math.sin(self.anim_clock * 18.0) * 28.0, yaw=(self.anim_clock * 460.0) % 360.0), False, False)
                self._set_enemy_hitflash(b_act, 0.55 + 0.45 * abs(math.sin(self.anim_clock * 26.0)), True)
            else:
                if not getattr(self, "boss_death_final_blast", False):
                    self.boss_death_final_blast = True
                    if self._is_live_comp(limbs.get("aura")):
                        limbs["aura"].set_visibility(False, False)
                        limbs["aura"].set_hidden_in_game(True, False)
                    self.play_sfx(world, "SFX_Explosion", vol_mult=1.0, pitch=0.56)
                    self._spawn_explosion_fx(world, base_loc + unreal.Vector(0.0, 0.0, 35.0), radius=540.0, is_boss_bomb=True)
                    self._spawn_explosion_fx(world, base_loc + unreal.Vector(-60.0, 50.0, 85.0), radius=390.0, is_boss_bomb=True)
                sc_u = max(0.04, 1.0 - ((p - 0.72) / 0.22))
                b_act.set_actor_scale3d(unreal.Vector(sc_u, sc_u, sc_u))
                if p >= 0.90:
                    b_act.set_actor_hidden_in_game(True)

        if p < 0.70:
            self.boss_death_burst_cd -= dt
            if self.boss_death_burst_cd <= 0.0:
                self.boss_death_burst_cd = 0.36
                off = unreal.Vector(random.uniform(-68.0, 68.0), random.uniform(-68.0, 68.0), random.uniform(-20.0, 95.0))
                self.play_sfx(world, "SFX_Explosion", vol_mult=0.88, pitch=random.uniform(0.75, 1.12))
                self._spawn_explosion_fx(world, base_loc + off, radius=310.0, is_boss_bomb=True)

        self._update_dying_enemies(dt)
        self._update_explosion_fx(dt)
        self._refresh_hud_widgets()

        if self.boss_death_timer <= 0.0:
            if b_act and unreal.SystemLibrary.is_valid(b_act):
                b_act.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                self._set_enemy_hitflash(b_act, 0.0)
                self._hide_pooled_actor(b_act, 99)
            self.boss_death_actor = None
            self.boss_death_vis = None
            self.trigger_victory()

    def trigger_victory(self):
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        self.play_sfx(world, "SFX_Victory", vol_mult=1.0)
        self.needs_fresh_reset = True
        self.points += 1000
        self.victory_menu_timer = 4.0
        lbl_title = self.menu_refs.get("Txt_VicTitle")
        if lbl_title:
            lbl_title.set_text(unreal.Text("¡HAS ERRADICADO LA INFECCION!"))
        lbl = self.menu_refs.get("Txt_VicScore")
        if lbl:
            lbl.set_text(unreal.Text(f"PUNTUACION FINAL TOTAL: {self.points} PTS"))
        lbl_sub = self.menu_refs.get("Txt_VicSub")
        if lbl_sub:
            lbl_sub.set_text(unreal.Text(f"Amenaza neutralizada · Volviendo al Menu Principal en {self.victory_menu_timer:.1f}s..."))
        self.set_game_state("VICTORY")

    def _get_enemy_dmis(self, enemy_actor):
        dmis = self.enemy_dmi_cache.get(enemy_actor)
        if dmis is not None:
            return dmis
        dmis = []
        info = []
        is_boss_act = (enemy_actor is self.boss_actor)
        if is_boss_act:
            self.boss_core_dmis.clear()
            self.boss_visor_dmis.clear()
        for smc in enemy_actor.get_components_by_class(unreal.StaticMeshComponent):
            cname = smc.get_name()
            if any(k in cname for k in ("EnemyVisualMesh", "BossVisualMesh", "BossHead", "BossArm", "BossFrenzyAura", "Zombie", "Beast")):
                mats = list(smc.get_materials())
                for idx, base_m in enumerate(mats):
                    mname = base_m.get_name() if base_m else ""
                    dmi = smc.create_dynamic_material_instance(idx)
                    if not dmi:
                        continue
                    dmis.append(dmi)
                    kind = "other"
                    if "Zombie_Skin" in mname or "Hero_Zombie" in mname:
                        kind = "skin"
                    elif any(k in mname for k in ("Zombie_Rags", "Earth_Muted")):
                        kind = "cloth"
                    elif "Beast_Fur" in mname or "Hero_Beast" in mname:
                        kind = "fur"
                    elif "Zombie_Eye" in mname:
                        kind = "eye"
                    elif "Boss_Core" in mname:
                        kind = "boss_core"
                        if is_boss_act:
                            self.boss_core_dmis.append(dmi)
                    elif "Boss_Visor" in mname:
                        kind = "boss_visor"
                        if is_boss_act:
                            self.boss_visor_dmis.append(dmi)
                    info.append((dmi, kind))
        self.enemy_dmi_cache[enemy_actor] = dmis
        self.enemy_dmi_info[enemy_actor] = info
        return dmis

    def _apply_enemy_tonal_variation(self, enemy_actor, is_beast=False):
        if not enemy_actor or not unreal.SystemLibrary.is_valid(enemy_actor):
            return
        self._get_enemy_dmis(enemy_actor)
        info = self.enemy_dmi_info.get(enemy_actor, [])
        if not info:
            return
        if is_beast:
            fur_c = random.choice(BEAST_FUR_TINTS)
            for dmi, kind in info:
                if kind == "fur":
                    try:
                        dmi.set_vector_parameter_value("BaseColor", unreal.LinearColor(fur_c[0], fur_c[1], fur_c[2], 1.0))
                    except Exception:
                        pass
        else:
            avail_idx = [i for i in range(len(ZOMBIE_SKIN_TINTS)) if i != self.last_zombie_tint_idx] or [0]
            t_idx = random.choice(avail_idx)
            self.last_zombie_tint_idx = t_idx
            skin_c = ZOMBIE_SKIN_TINTS[t_idx]
            cloth_c = random.choice(ZOMBIE_CLOTH_TINTS)
            for dmi, kind in info:
                try:
                    if kind == "skin":
                        dmi.set_vector_parameter_value("BaseColor", unreal.LinearColor(skin_c[0], skin_c[1], skin_c[2], 1.0))
                    elif kind == "cloth":
                        dmi.set_vector_parameter_value("BaseColor", unreal.LinearColor(cloth_c[0], cloth_c[1], cloth_c[2], 1.0))
                except Exception:
                    pass

    def _update_boss_emissive_visuals(self, phase, pulse=0.0):
        if not self.boss_actor or not unreal.SystemLibrary.is_valid(self.boss_actor):
            return
        self._get_enemy_dmis(self.boss_actor)
        if phase >= 3:
            k = 1.0 + 0.65 * pulse
            core_em = unreal.LinearColor(8.5 * k, 1.45 * k, 0.55 * k, 1.0)
            visor_em = unreal.LinearColor(10.5 * k, 2.40 * k, 0.85 * k, 1.0)
            light_int = 2800.0 + 1800.0 * pulse
            light_col = unreal.LinearColor(1.0, 0.14 + 0.14 * pulse, 0.06, 1.0)
        elif phase == 2:
            k = 1.0 + 0.25 * pulse
            core_em = unreal.LinearColor(4.6 * k, 0.72 * k, 0.16 * k, 1.0)
            visor_em = unreal.LinearColor(5.2 * k, 1.05 * k, 0.22 * k, 1.0)
            light_int = 1850.0 + 450.0 * pulse
            light_col = unreal.LinearColor(1.0, 0.24, 0.08, 1.0)
        else:
            core_em = unreal.LinearColor(2.4, 0.32, 0.12, 1.0)
            visor_em = unreal.LinearColor(2.8, 0.55, 0.16, 1.0)
            light_int = 1200.0
            light_col = unreal.LinearColor(1.0, 0.25, 0.18, 1.0)
        for dmi in self.boss_core_dmis:
            try:
                dmi.set_vector_parameter_value("EmissiveColor", core_em)
            except Exception:
                pass
        for dmi in self.boss_visor_dmis:
            try:
                dmi.set_vector_parameter_value("EmissiveColor", visor_em)
            except Exception:
                pass
        if self._is_live_comp(self.boss_aura_light):
            try:
                self.boss_aura_light.set_intensity(light_int)
                self.boss_aura_light.set_light_color(light_col, True)
            except Exception:
                pass

    def _set_enemy_hitflash(self, enemy_actor, amount, is_headshot=False):
        if not enemy_actor or not unreal.SystemLibrary.is_valid(enemy_actor):
            return
        dmis = self._get_enemy_dmis(enemy_actor)
        col = unreal.LinearColor(1.0, 0.75, 0.12, 1.0) if is_headshot else unreal.LinearColor(1.0, 0.16, 0.06, 1.0)
        for dmi in dmis:
            try:
                dmi.set_scalar_parameter_value("HitFlash", float(amount))
                if amount > 0.01:
                    dmi.set_vector_parameter_value("HitFlashColor", col)
            except Exception:
                pass

    def _disable_enemy_gravity(self, enemy_actor):
        if not enemy_actor:
            return
        for cmc in enemy_actor.get_components_by_class(unreal.CharacterMovementComponent):
            cmc.set_editor_property("gravity_scale", 0.0)
            try:
                cmc.stop_movement_immediately()
                cmc.set_movement_mode(unreal.MovementMode.MOVE_NONE)
                cmc.set_component_tick_enabled(False)
            except Exception:
                pass

    # #########################################################################
    #  [SECCION 8] OBJECT POOLING Y SPAWN DE ENEMIGOS (0 ms de lag en combate)
    #  Recicla actores pre-instanciados de los pools (zombis, gordos, enanos,
    #  perros), les asigna mallas 3D, variantes y animaciones de mixamo_config.json.
    # #########################################################################
    def _acquire_pooled_enemy(self, want_variant):
        pool_map = {
            "beast": self.pool_beasts,
            "fat": self.pool_zombies_fat,
            "dwarf": self.pool_zombies_dwarf,
            "standard": self.pool_zombies,
        }
        order = [want_variant] + [k for k in ("standard", "fat", "dwarf", "beast") if k != want_variant]
        dying_set = {d["actor"] for d in self.dying_enemies}
        for vkey in order:
            for act in pool_map.get(vkey, []):
                if act and act not in self.active_enemies and act not in dying_set:
                    return act, vkey
        return None, "standard"

    _STD_ARCH_JOINTS = {
        "mechanic": {
            "ZombieHeadMesh": (13.0,   0.0, 140.0),
            "ZombieArmL":     ( 9.0, -21.0, 133.0),
            "ZombieArmR":     ( 9.0,  21.0, 133.0),
            "ZombieLegL":     ( 2.0, -11.0,  86.0),
            "ZombieLegR":     ( 2.0,  11.0,  86.0),
        },
        "hazmat": {
            "ZombieHeadMesh": (14.0,   0.0, 139.0),
            "ZombieArmL":     ( 9.5, -21.0, 132.0),
            "ZombieArmR":     ( 9.5,  21.0, 132.0),
            "ZombieLegL":     ( 2.0, -11.0,  86.0),
            "ZombieLegR":     ( 2.0,  11.0,  86.0),
        },
        "guard": {
            "ZombieHeadMesh": (22.0,   0.0, 129.0),
            "ZombieArmL":     (15.0, -23.0, 126.0),
            "ZombieArmR":     (15.0,  23.0, 126.0),
            "ZombieLegL":     (-2.0, -12.0,  82.0),
            "ZombieLegR":     (-2.0,  12.0,  82.0),
        },
    }

    def _load_mixamo_assets(self):
        """Carga los 7 SkeletalMeshes y las 6 AnimSequences reales descargadas de Mixamo (runtime-safe en PIE)."""
        self.mixamo_cfg = {"characters": {}, "animations": {}}
        self.mixamo_meshes = {}
        self.mixamo_anims = {}
        cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mixamo_config.json")
        if os.path.exists(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as rf:
                    self.mixamo_cfg = json.load(rf)
            except Exception:
                pass
        for rkey, cinfo in self.mixamo_cfg.get("characters", {}).items():
            obj_p = cinfo.get("object_path")
            ast_p = cinfo.get("asset_path")
            sk_obj = None
            if obj_p:
                sk_obj = unreal.load_object(None, obj_p)
            if not sk_obj and ast_p:
                sk_obj = unreal.load_asset(ast_p)
            if sk_obj:
                self.mixamo_meshes[rkey] = sk_obj
        for akey, ainfo in self.mixamo_cfg.get("animations", {}).items():
            obj_p = ainfo.get("object_path")
            ast_p = ainfo.get("asset_path")
            an_obj = None
            if obj_p:
                an_obj = unreal.load_object(None, obj_p)
            if not an_obj and ast_p:
                an_obj = unreal.load_asset(ast_p)
            if an_obj:
                self.mixamo_anims[akey] = an_obj

    def _apply_mixamo_to_enemy(self, e_act, role_key, base_z):
        """Activa el personaje 3D real de Mixamo en el SkeletalMeshComponent nativo del Character y oculta las mallas estaticas viejas."""
        if not e_act:
            return None, -float(base_z)
        sk_asset = self.mixamo_meshes.get(role_key)
        cfg = self.mixamo_cfg.get("characters", {}).get(role_key)
        if not sk_asset or not cfg:
            return None, -float(base_z)
        skms = list(e_act.get_components_by_class(unreal.SkeletalMeshComponent))
        if not skms:
            return None, -float(base_z)
        skm = skms[0]
        sc = float(cfg.get("scale", 1.0))
        min_z = float(cfg.get("min_z", 0.0))
        yaw_off = float(cfg.get("yaw_offset", -90.0))
        z_off = -float(base_z) - min_z * sc
        try:
            skm.set_skeletal_mesh_asset(sk_asset)
            skm.set_relative_location(unreal.Vector(0.0, 0.0, z_off), False, True)
            skm.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_off), False, True)
            skm.set_relative_scale3d(unreal.Vector(sc, sc, sc))
            skm.set_bounds_scale(5.0)
            skm.set_visibility(True, True)
            skm.set_hidden_in_game(False, True)
            skm.set_component_tick_enabled(True)
            skm.set_editor_property("cast_shadow", True)
            try:
                skm.set_editor_property(
                    "visibility_based_anim_tick_option",
                    unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES,
                )
            except Exception:
                pass
            skm.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        except Exception:
            return None, z_off

        old_keys = (
            "EnemyVisualMesh", "ZombieHeadMesh", "ZombieArmL", "ZombieArmR", "ZombieLegL", "ZombieLegR",
            "BeastHeadMesh", "BeastLegFL", "BeastLegFR", "BeastLegBL", "BeastLegBR",
            "BossVisualMesh", "BossHeadMesh", "BossArmL", "BossArmR",
        )
        for smc in e_act.get_components_by_class(unreal.StaticMeshComponent):
            sn = smc.get_name()
            if any(k in sn for k in old_keys):
                smc.set_visibility(False, False)
                smc.set_hidden_in_game(True, False)
        return skm, z_off

    def _play_mixamo_anim(self, e_data, anim_key, looping=True, play_rate=1.0, randomize_start=False):
        skm = e_data.get("mixamo_skm")
        anim = self.mixamo_anims.get(anim_key)
        if not self._is_live_comp(skm) or not anim:
            return False
        if e_data.get("cur_mixamo_anim") != anim_key:
            try:
                skm.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
                skm.play_animation(anim, bool(looping))
                if randomize_start and looping:
                    skm.set_position(random.uniform(0.0, 0.72), False)
                e_data["cur_mixamo_anim"] = anim_key
            except Exception:
                return False
        try:
            skm.set_play_rate(float(play_rate))
        except Exception:
            pass
        return True

    def _apply_standard_zombie_archetype(self, e_act, sub_arch):
        """Intercambia dinamicamente malla, pivotes anatomicos y atlas PBR 2K entre Caminante Camisa, Caminante Chaqueta y Acechador Encorvado!"""
        pref_map = {
            "mechanic": ("SM_Zombie",      "MI_Mat_Hero_Zombie"),
            "hazmat":   ("SM_ZombieLab",   "MI_Mat_Hero_ZombieLab"),
            "guard":    ("SM_ZombieGuard", "MI_Mat_Hero_ZombieGuard"),
        }
        pref, mi_name = pref_map.get(sub_arch, pref_map["mechanic"])
        joints = self._STD_ARCH_JOINTS.get(sub_arch, self._STD_ARCH_JOINTS["mechanic"])
        mi_hero = self.mat_cache.get(mi_name) or unreal.load_object(None, f"/Game/Materials/{mi_name}.{mi_name}") or unreal.load_asset(f"/Game/Materials/{mi_name}")
        mi_eye = self.mat_cache.get("MI_Mat_Zombie_Eye") or unreal.load_object(None, "/Game/Materials/MI_Mat_Zombie_Eye.MI_Mat_Zombie_Eye") or unreal.load_asset("/Game/Materials/MI_Mat_Zombie_Eye")
        if mi_hero:
            self.mat_cache[mi_name] = mi_hero
        if mi_eye:
            self.mat_cache["MI_Mat_Zombie_Eye"] = mi_eye

        part_map = {
            "EnemyVisualMesh": f"/Game/Models/{pref}_Body.{pref}_Body",
            "ZombieHeadMesh":  f"/Game/Models/{pref}_Head.{pref}_Head",
            "ZombieArmL":      f"/Game/Models/{pref}_ArmL.{pref}_ArmL",
            "ZombieArmR":      f"/Game/Models/{pref}_ArmR.{pref}_ArmR",
            "ZombieLegL":      f"/Game/Models/{pref}_LegL.{pref}_LegL",
            "ZombieLegR":      f"/Game/Models/{pref}_LegR.{pref}_LegR",
        }
        for smc in e_act.get_components_by_class(unreal.StaticMeshComponent):
            cname = smc.get_name()
            for key_c, mpath in part_map.items():
                if key_c in cname:
                    sm_asset = self.mesh_cache.get(mpath) or unreal.load_object(None, mpath)
                    if sm_asset:
                        self.mesh_cache[mpath] = sm_asset
                        smc.set_static_mesh(sm_asset)
                        if mi_hero:
                            smc.set_material(0, mi_hero)
                        if mi_eye and smc.get_num_materials() > 1:
                            smc.set_material(1, mi_eye)
                    if key_c in joints:
                        jx, jy, jz = joints[key_c]
                        smc.set_relative_location(unreal.Vector(jx, jy, jz), False, False)
                    break
        self.enemy_dmi_cache.pop(e_act, None)
        self.enemy_dmi_info.pop(e_act, None)

    def _activate_enemy_at_window(self, world, e_act, variant, win_info, r_cfg, is_boss_minion=False):
        w_act = win_info["actor"]
        w_loc = w_act.get_actor_location()
        spawn_kind = win_info.get("spawn_kind", "WALL_BREACH")
        p_pawn = unreal.GameplayStatics.get_player_pawn(world, 0) if world else None
        p_loc_now = p_pawn.get_actor_location() if p_pawn else unreal.Vector(0.0, 0.0, 90.0)

        if spawn_kind in ("FLOOR_GRATE", "CEILING_VENT"):
            dx_p = p_loc_now.x - w_loc.x
            dy_p = p_loc_now.y - w_loc.y
            dlen_p = max(1.0, math.hypot(dx_p, dy_p))
            inward_vec = unreal.Vector(dx_p / dlen_p, dy_p / dlen_p, 0.0)
            init_yaw = math.degrees(math.atan2(inward_vec.y, inward_vec.x))
        else:
            w_fwd = w_act.get_actor_forward_vector()
            flen_2d = math.hypot(w_fwd.x, w_fwd.y)
            if flen_2d > 0.01:
                inward_vec = unreal.Vector(w_fwd.x / flen_2d, w_fwd.y / flen_2d, 0.0)
                init_yaw = float(w_act.get_actor_rotation().yaw)
            else:
                inward_y_sign = 1.0 if w_loc.y < 0.0 else -1.0
                inward_vec = unreal.Vector(0.0, inward_y_sign, 0.0)
                init_yaw = 90.0 if w_loc.y < 0.0 else -90.0

        is_beast = (variant == "beast")
        base_z = 92.0 if variant == "fat" else (56.0 if variant == "dwarf" else 88.0)
        col_radius = 48.0 if variant == "fat" else (28.0 if variant == "dwarf" else (34.0 if is_beast else 38.0))

        # Diversidad visual real con los 4 personajes estandar de Mixamo: Warzombie, Copzombie, Zombiegirl y Parasite!
        sub_arch = "none"
        if variant == "standard":
            r_weights = {
                1: [("mechanic", 0.30), ("hazmat", 0.26), ("zombiegirl", 0.24), ("guard", 0.20)],
                2: [("mechanic", 0.26), ("hazmat", 0.28), ("zombiegirl", 0.22), ("guard", 0.24)],
                3: [("mechanic", 0.22), ("hazmat", 0.28), ("zombiegirl", 0.24), ("guard", 0.26)],
                4: [("mechanic", 0.24), ("hazmat", 0.24), ("zombiegirl", 0.22), ("guard", 0.30)],
                5: [("mechanic", 0.25), ("hazmat", 0.25), ("zombiegirl", 0.25), ("guard", 0.25)],
            }.get(self.current_room, [("mechanic", 0.25), ("hazmat", 0.25), ("zombiegirl", 0.25), ("guard", 0.25)])
            rv_a = random.random()
            acc_w = 0.0
            sub_arch = "mechanic"
            for aname, aw in r_weights:
                acc_w += aw
                if rv_a <= acc_w:
                    sub_arch = aname
                    break
            if sub_arch == getattr(self, "_last_std_arch", None) and random.random() < 0.78:
                others = [a for a, _ in r_weights if a != sub_arch]
                sub_arch = random.choice(others)
            self._last_std_arch = sub_arch
            if not self.mixamo_meshes:
                self._apply_standard_zombie_archetype(e_act, "mechanic" if sub_arch == "zombiegirl" else sub_arch)

        # Seleccionar estilo variado de entrada (donde salen y como salen!)
        if spawn_kind == "FLOOR_GRATE":
            emerge_style = "FLOOR_CLAW"
            emerge_dur = 1.05
            spawn_loc = unreal.Vector(w_loc.x, w_loc.y, base_z - 82.0)
        elif spawn_kind == "CEILING_VENT":
            emerge_style = "CEILING_DROP"
            emerge_dur = 0.78
            spawn_loc = unreal.Vector(w_loc.x, w_loc.y, 435.0)
        else:
            jitter_lim = 14.0 if variant == "fat" else 24.0
            jitter_lat = random.uniform(-jitter_lim, jitter_lim)
            lat_x, lat_y = -inward_vec.y, inward_vec.x
            spawn_loc = unreal.Vector(
                w_loc.x + inward_vec.x * 42.0 + lat_x * jitter_lat,
                w_loc.y + inward_vec.y * 42.0 + lat_y * jitter_lat,
                base_z,
            )
            if is_beast or (variant == "dwarf" and random.random() < 0.65):
                emerge_style = "FLANK_LEAP"
                emerge_dur = 0.62
                flank_ang = random.choice((-0.46, 0.46))
                ca, sa = math.cos(flank_ang), math.sin(flank_ang)
                inward_vec = unreal.Vector(inward_vec.x * ca - inward_vec.y * sa, inward_vec.x * sa + inward_vec.y * ca, 0.0)
            elif random.random() < 0.48:
                emerge_style = "BARRICADE_SMASH"
                emerge_dur = 0.84
            else:
                emerge_style = "BREACH_STALK"
                emerge_dur = 0.92

        sc_var = random.uniform(0.95, 1.06) if not is_boss_minion else random.uniform(0.96, 1.04)
        self._disable_enemy_gravity(e_act)
        e_act.set_actor_location_and_rotation(
            spawn_loc,
            unreal.Rotator(roll=0.0, pitch=0.0, yaw=init_yaw),
            False, True
        )
        e_act.set_actor_scale3d(unreal.Vector(sc_var, sc_var, sc_var))
        self._set_enemy_hitflash(e_act, 0.0)
        self._apply_enemy_tonal_variation(e_act, is_beast=is_beast)
        is_volatile_fat = (variant == "fat" and (not is_boss_minion) and random.random() < 0.42)
        if is_volatile_fat:
            for dmi_v, kind_v in self.enemy_dmi_info.get(e_act, []):
                if kind_v == "skin":
                    try:
                        dmi_v.set_vector_parameter_value("BaseColor", unreal.LinearColor(0.68, 1.32, 0.56, 1.0))
                    except Exception:
                        pass

        var_joints = None
        if variant == "fat":
            var_joints = {
                "ZombieHeadMesh": (15.0,   0.0, 145.0),
                "ZombieArmL":     ( 8.0, -33.0, 136.0),
                "ZombieArmR":     ( 8.0,  33.0, 136.0),
                "ZombieLegL":     ( 2.0, -17.5,  78.0),
                "ZombieLegR":     ( 2.0,  17.5,  78.0),
            }
        elif variant == "dwarf":
            var_joints = {
                "ZombieHeadMesh": ( 5.0,   0.0, 82.0),
                "ZombieArmL":     ( 3.5, -13.5, 78.0),
                "ZombieArmR":     ( 3.5,  13.5, 78.0),
                "ZombieLegL":     ( 1.0,  -7.5, 48.0),
                "ZombieLegR":     ( 1.0,   7.5, 48.0),
            }

        mixamo_role = None
        beast_breed = "hellhound"
        if is_beast:
            b_choices = ["hellhound", "plague"]
            if "beast_magma" in self.mixamo_meshes:
                b_choices.append("magma")
            beast_breed = random.choice(b_choices)
            if beast_breed == "magma" and "beast_magma" in self.mixamo_meshes:
                mixamo_role = "beast_magma"
            elif "beast" in self.mixamo_meshes:
                mixamo_role = "beast"
        else:
            if variant == "fat":
                mixamo_role = random.choice(["fat", "fat_mutant"]) if "fat_mutant" in self.mixamo_meshes else "fat"
            elif variant == "dwarf":
                mixamo_role = "dwarf"
            else:
                mixamo_role = sub_arch if sub_arch in self.mixamo_meshes else "mechanic"
        mix_skm, mix_zoff = self._apply_mixamo_to_enemy(e_act, mixamo_role, base_z) if mixamo_role else (None, -base_z)

        # Aplicar material variante para Sabueso Plaga (verde bioluminiscente) vs Sabueso Clasico!
        if is_beast and self._is_live_comp(mix_skm) and mixamo_role == "beast":
            try:
                m_key = "M_HellHound_Body_Plague" if beast_breed == "plague" else "M_HellHound_Body"
                m_obj = self.mat_cache.get(m_key)
                if not m_obj:
                    m_obj = unreal.load_object(None, f"/Game/Hellhound_Realistic/Materials/{m_key}.{m_key}")
                    if m_obj:
                        self.mat_cache[m_key] = m_obj
                if m_obj:
                    mix_skm.set_material(0, m_obj)
            except Exception:
                pass

        vis_smc = head_smc = arm_l_smc = arm_r_smc = leg_l_smc = leg_r_smc = None
        leg_fl_smc = leg_fr_smc = leg_bl_smc = leg_br_smc = None
        hp_bg_smc = hp_fill_smc = None
        show_old_static = (mix_skm is None)
        for smc in e_act.get_components_by_class(unreal.StaticMeshComponent):
            cname = smc.get_name()
            if var_joints:
                for jk, jpos in var_joints.items():
                    if jk in cname:
                        smc.set_relative_location(unreal.Vector(jpos[0], jpos[1], jpos[2]), False, False)
                        break
            if "EnemyVisualMesh" in cname:
                smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                smc.set_relative_location(unreal.Vector(0.0, 0.0, -base_z), False, True)
                smc.set_visibility(show_old_static, False)
                smc.set_hidden_in_game(not show_old_static, False)
                vis_smc = smc
            elif "ZombieHeadMesh" in cname or "BeastHeadMesh" in cname:
                smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                smc.set_visibility(show_old_static, False)
                smc.set_hidden_in_game(not show_old_static, False)
                head_smc = smc
            elif "ZombieArmL" in cname:
                smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=8.0, yaw=0.0), False, True)
                smc.set_visibility(show_old_static, False)
                smc.set_hidden_in_game(not show_old_static, False)
                arm_l_smc = smc
            elif "ZombieArmR" in cname:
                smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=8.0, yaw=0.0), False, True)
                smc.set_visibility(show_old_static, False)
                smc.set_hidden_in_game(not show_old_static, False)
                arm_r_smc = smc
            elif "ZombieLegL" in cname:
                smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                smc.set_visibility(show_old_static, False)
                smc.set_hidden_in_game(not show_old_static, False)
                leg_l_smc = smc
            elif "ZombieLegR" in cname:
                smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                smc.set_visibility(show_old_static, False)
                smc.set_hidden_in_game(not show_old_static, False)
                leg_r_smc = smc
            elif "BeastLegFL" in cname:
                smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                smc.set_visibility(show_old_static, False)
                smc.set_hidden_in_game(not show_old_static, False)
                leg_fl_smc = smc
            elif "BeastLegFR" in cname:
                smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                smc.set_visibility(show_old_static, False)
                smc.set_hidden_in_game(not show_old_static, False)
                leg_fr_smc = smc
            elif "BeastLegBL" in cname:
                smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                smc.set_visibility(show_old_static, False)
                smc.set_hidden_in_game(not show_old_static, False)
                leg_bl_smc = smc
            elif "BeastLegBR" in cname:
                smc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                smc.set_visibility(show_old_static, False)
                smc.set_hidden_in_game(not show_old_static, False)
                leg_br_smc = smc
            elif "EnemyHPBarBg" in cname:
                smc.set_visibility(True, False)
                smc.set_hidden_in_game(False, False)
                hp_bg_smc = smc
            elif "EnemyHPBarFill" in cname:
                smc.set_visibility(True, False)
                smc.set_hidden_in_game(False, False)
                hp_fill_smc = smc

        hp_bb = None
        for sc in e_act.get_components_by_class(unreal.SceneComponent):
            if "EnemyHPBillboard" in sc.get_name():
                sc.set_visibility(True, True)
                sc.set_hidden_in_game(False, True)
                hp_bb = sc
                break

        hp_text_comp = None
        for trc in e_act.get_components_by_class(unreal.TextRenderComponent):
            if "EnemyHPText" in trc.get_name():
                trc.set_visibility(True, False)
                trc.set_hidden_in_game(False, False)
                hp_text_comp = trc
                break

        hp_fill_dmi = None
        if hp_fill_smc:
            try:
                hp_fill_dmi = hp_fill_smc.create_dynamic_material_instance(0)
            except Exception:
                pass

        e_act.set_actor_hidden_in_game(False)
        e_act.set_actor_enable_collision(True)
        try:
            e_act.set_actor_tick_enabled(True)
        except Exception:
            pass

        # Efecto sonoro y fisico al irrumpir (reja abriendose, escombros en BARRICADE_SMASH o FLOOR_CLAW)
        if spawn_kind == "WALL_BREACH":
            win_info["gate_timer"] = 1.65
        if self.world_smoke_ready if False else (world is not None):
            self.play_sfx_3d(world, "SFX_Locker_Buy", w_loc, vol_mult=0.45, pitch=random.uniform(0.50, 0.72))
            dust_pos = unreal.Vector(w_loc.x + inward_vec.x * 38.0, w_loc.y + inward_vec.y * 38.0, 28.0 if spawn_kind != "CEILING_VENT" else 420.0)
            self._spawn_smoke_puff_3d(dust_pos, unreal.Vector(inward_vec.x * 55.0, inward_vec.y * 55.0, 48.0 if spawn_kind != "CEILING_VENT" else -95.0), start_sc=0.55, end_sc=1.85, dur=0.85)
            if emerge_style in ("BARRICADE_SMASH", "FLOOR_CLAW"):
                self._spawn_impact_burst_3d(
                    unreal.Vector(w_loc.x + inward_vec.x * 55.0, w_loc.y + inward_vec.y * 55.0, 55.0 if spawn_kind == "WALL_BREACH" else 18.0),
                    inward_vec, is_blood=False, scale_mult=1.55
                )

        if is_boss_minion:
            hp_val = 85.0
            base_spd = random.uniform(350.0, 395.0)
            spd_val = base_spd
            dmg_val = 20.0
            bonus_pts = 45
        else:
            base_hp = 75.0 if is_beast else (185.0 if variant == "fat" else (78.0 if variant == "dwarf" else 100.0))
            hp_val = base_hp * r_cfg["hp_mult"]
            spd_mult = float(r_cfg.get("speed_mult", 1.0))
            # REGLA ESTRICTA DE BALANCE: Zombi Estandar, Gordo y Enano usan EXACTAMENTE el mismo rango de velocidad!
            base_spd = random.uniform(345.0, 405.0) if is_beast else random.uniform(182.0, 226.0)
            spd_val = base_spd * spd_mult
            dmg_val = float(r_cfg.get("enemy_damage", 25.0))
            bonus_pts = 25 if variant == "fat" else (10 if variant == "dwarf" else 0)

        e_dict = {
            "hp": hp_val,
            "max_hp": hp_val,
            "disp_hp_frac": 1.0,
            "hp_bar_pulse": 0.0,
            "damage": dmg_val,
            "speed": spd_val,
            "base_z": base_z,
            "scale_var": sc_var,
            "col_radius": col_radius,
            "variant": variant,
            "sub_arch": sub_arch,
            "gait_style": random.choice(("limp_left", "limp_right", "stalker", "berserk")),
            "bonus_pts": bonus_pts,
            "is_boss": False,
            "is_beast": is_beast,
            "is_boss_minion": is_boss_minion,
            "is_volatile_fat": is_volatile_fat,
            "is_event_hound": False,
            "hop_timer": 0.0,
            "hop_cd": random.uniform(1.8, 3.2),
            "hop_side": random.choice((-1.0, 1.0)),
            "atk_cd": 0.6,
            "ranged_cd": 999.0,
            "emerge_style": emerge_style,
            "emerge_dur": emerge_dur,
            "emerge_timer": emerge_dur,
            "emerge_dir": inward_vec,
            "drop_landed": False,
            "mixamo_skm": mix_skm,
            "mixamo_z_off": mix_zoff,
            "mixamo_role": mixamo_role,
            "beast_breed": beast_breed,
            "walk_anim_key": random.choice(
                [k for k in (("walk", "walk_mutant") if variant == "fat" else ("walk", "walk_mutant", "walk_crawl")) if k in self.mixamo_anims] or ["walk"]
            ),
            "run_anim_key": random.choice(
                [k for k in ("run", "run_zombie") if k in self.mixamo_anims] or ["run"]
            ),
            "death_anim_key": random.choice(
                [k for k in ("dying", "death_fallback", "death_zombie", "death_flyback") if k in self.mixamo_anims] or ["dying"]
            ),
            "mixamo_rate": random.uniform(0.86, 1.24),
            "cur_mixamo_anim": None,
            "vis_smc": vis_smc,
            "head_smc": head_smc,
            "arm_l_smc": arm_l_smc,
            "arm_r_smc": arm_r_smc,
            "leg_l_smc": leg_l_smc,
            "leg_r_smc": leg_r_smc,
            "leg_fl_smc": leg_fl_smc,
            "leg_fr_smc": leg_fr_smc,
            "leg_bl_smc": leg_bl_smc,
            "leg_br_smc": leg_br_smc,
            "hp_bb": hp_bb,
            "hp_bg": hp_bg_smc,
            "hp_fill": hp_fill_smc,
            "hp_fill_dmi": hp_fill_dmi,
            "hp_text": hp_text_comp,
            "last_hp_int": -1,
            "last_hp_tier": -1,
            "last_bb_yaw": -9999.0,
            "steer_cache_timer": 0.0,
            "steer_cache_dir": None,
            "cur_yaw": init_yaw,
            "bank_roll": 0.0,
            "vel_x": inward_vec.x * spd_val * 0.5,
            "vel_y": inward_vec.y * spd_val * 0.5,
            "leap_timer": 0.0,
            "leap_cd": random.uniform(1.8, 3.4),
            "strafe_sign": random.choice((-1.0, 1.0)),
            "step_freq": (
                random.uniform(11.2, 13.8) if is_beast else (
                    random.uniform(4.5, 5.3) if variant == "fat" else (
                        random.uniform(9.2, 10.8) if variant == "dwarf" else (
                            random.uniform(7.2, 8.4) if sub_arch == "guard" else random.uniform(5.2, 6.4)
                        )
                    )
                )
            ),
            "head_cock_roll": random.choice((-1.0, 1.0)) * random.uniform(13.0, 20.0),
            "shoulder_droop": random.choice((-1.0, 1.0)) * random.uniform(4.0, 7.0),
            "flinch_side": 1.0,
            "dist_to_player": 600.0,
            "windup_timer": 0.0,
            "flash_timer": 0.0,
            "flash_hs": False,
            "flinch_timer": 0.0,
            "flinch_power": 0.0,
            "lunge_timer": 0.0,
            "kb_vel": unreal.Vector(0.0, 0.0, 0.0),
            "phase": random.uniform(0.0, 6.28),
            "player_yaw_rel": 0.0,
        }
        self.active_enemies[e_act] = e_dict
        self._update_enemy_hp_widget(e_act, e_dict, None)
        return True

    def _spawn_one_enemy_in_current_room(self, world=None, force_variant=None):
        r_cfg = ROOMS_CONFIG[self.current_room]
        if self.current_room < 5 and self.room_spawned_count >= self.room_total_enemies:
            return False
        windows = list(self.windows_by_room.get(self.current_room, []))
        alt_spawns = list(self.alt_spawns_by_room.get(self.current_room, []))
        if not windows and not alt_spawns:
            return False

        if force_variant is not None:
            want_variant = force_variant
        elif random.random() < r_cfg["beast_chance"]:
            want_variant = "beast"
        else:
            p_fat, p_dwarf = ZOMBIE_VARIANT_CHANCES.get(self.current_room, (0.24, 0.24))
            rv = random.random()
            if rv < p_fat:
                want_variant = "fat"
            elif rv < (p_fat + p_dwarf):
                want_variant = "dwarf"
            else:
                want_variant = "standard"

        e_act, actual_variant = self._acquire_pooled_enemy(want_variant)
        if not e_act:
            return False

        # Seleccion variada y no repetitiva entre brechas de pared, alcantarillas de suelo y ductos de techo!
        p_pawn = unreal.GameplayStatics.get_player_pawn(world, 0) if world else None
        p_loc_s = p_pawn.get_actor_location() if p_pawn else None
        use_alt = bool(alt_spawns) and (actual_variant != "fat") and (random.random() < 0.34)
        cand_pool = list(alt_spawns if use_alt else windows)
        if not cand_pool:
            cand_pool = windows + alt_spawns
        random.shuffle(cand_pool)

        chosen_spawn = cand_pool[0]
        for cand_w in cand_pool:
            if len(cand_pool) > 1 and cand_w["actor"] is self.last_spawn_actor:
                continue
            w_loc_c = cand_w["actor"].get_actor_location()
            if p_loc_s is not None and cand_w.get("spawn_kind") in ("FLOOR_GRATE", "CEILING_VENT"):
                # No aparecer literalmente encima de la cabeza del jugador (<190cm)
                if math.hypot(w_loc_c.x - p_loc_s.x, w_loc_c.y - p_loc_s.y) < 195.0:
                    continue
            crowded = False
            for ea_c, ed_c in self.active_enemies.items():
                if ea_c and ed_c.get("emerge_timer", 0.0) > 0.15:
                    el_c = ea_c.get_actor_location()
                    if math.hypot(el_c.x - w_loc_c.x, el_c.y - w_loc_c.y) < 145.0:
                        crowded = True
                        break
            if not crowded:
                chosen_spawn = cand_w
                break

        self.last_spawn_actor = chosen_spawn["actor"]
        self.room_spawned_count += 1
        return self._activate_enemy_at_window(world, e_act, actual_variant, chosen_spawn, r_cfg, is_boss_minion=False)

    def _spawn_boss_phase2_hound(self, world, win_info):
        """Invoca un sabueso controlado desde una brecha despejada de Sala 5 durante Fase 2 del Jefe."""
        e_act, actual_variant = self._acquire_pooled_enemy("beast")
        if not e_act:
            return False
        r_cfg = ROOMS_CONFIG[5]
        ok = self._activate_enemy_at_window(world, e_act, actual_variant, win_info, r_cfg, is_boss_minion=True)
        if ok:
            self.boss_p2_hounds_spawned += 1
        return ok

    def _gp_rt_down(self, pc):
        try:
            return pc.is_input_key_down(GP_RT) or (float(pc.get_input_analog_key_state(GP_RT_AXIS)) > 0.35)
        except Exception:
            return False

    def _gp_lt_down(self, pc):
        try:
            return pc.is_input_key_down(GP_LT) or (float(pc.get_input_analog_key_state(GP_LT_AXIS)) > 0.30)
        except Exception:
            return False

    def _update_gamepad_sticks_and_jump(self, pc, pawn, dt):
        """Soporte nativo completo para sticks, salto y Aim Assist suave en controles Xbox / PS5 / PS4."""
        if not pc or not pawn:
            return
        try:
            # Stick izquierdo: movimiento
            lx = float(pc.get_input_analog_key_state(GP_LX))
            ly = float(pc.get_input_analog_key_state(GP_LY))
            rx = float(pc.get_input_analog_key_state(GP_RX))
            ry = float(pc.get_input_analog_key_state(GP_RY))
            gp_active = (
                abs(lx) > 0.16 or abs(ly) > 0.16 or abs(rx) > 0.14 or abs(ry) > 0.14
                or self._gp_rt_down(pc) or self._gp_lt_down(pc)
            )
            if gp_active:
                self._using_gamepad = True

            if abs(lx) > 0.16 or abs(ly) > 0.16:
                crot = pc.get_control_rotation()
                yaw_only = unreal.Rotator(0.0, 0.0, crot.yaw)
                fwd_v = unreal.MathLibrary.get_forward_vector(yaw_only)
                rgt_v = unreal.MathLibrary.get_right_vector(yaw_only)
                if abs(ly) > 0.16:
                    pawn.add_movement_input(fwd_v, ly, False)
                if abs(lx) > 0.16:
                    pawn.add_movement_input(rgt_v, lx, False)

            # Auto-apuntado suave (Aim Assist + friccion ligera SOLO con mando, nunca brusco!)
            aa_friction = 1.0
            d_yaw_aa = 0.0
            d_pit_aa = 0.0
            crot = pc.get_control_rotation()
            cur_p = ((crot.pitch + 180.0) % 360.0) - 180.0
            cur_y = crot.yaw

            if getattr(self, "_using_gamepad", False) and self.active_enemies:
                cam_loc = pc.player_camera_manager.get_camera_location() if pc.player_camera_manager else (pawn.get_actor_location() + unreal.Vector(0.0, 0.0, 64.0))
                cam_fwd = unreal.MathLibrary.get_forward_vector(crot)
                best_ang = 11.5 if self._gp_lt_down(pc) else 8.5
                best_tgt = None
                for e_act, e_data in self.active_enemies.items():
                    if not e_act or not unreal.SystemLibrary.is_valid(e_act):
                        continue
                    head_c, _, bp0, bp1, _ = self._enemy_head_and_body_volumes(e_act, e_data)
                    # Apuntar suavemente al pecho superior (natural, sin snap brusco a la cabeza)
                    tgt_pt = unreal.Vector(
                        bp1.x * 0.65 + head_c.x * 0.35,
                        bp1.y * 0.65 + head_c.y * 0.35,
                        bp1.z * 0.65 + head_c.z * 0.35,
                    )
                    to_e = tgt_pt - cam_loc
                    dist_e = to_e.length()
                    if dist_e < 45.0 or dist_e > 1650.0:
                        continue
                    dot_v = max(-1.0, min(1.0, (to_e.x * cam_fwd.x + to_e.y * cam_fwd.y + to_e.z * cam_fwd.z) / dist_e))
                    ang_deg = math.degrees(math.acos(dot_v))
                    if ang_deg < best_ang:
                        best_ang = ang_deg
                        best_tgt = tgt_pt

                if best_tgt is not None:
                    # Friccion suave al pasar la mira sobre un enemigo
                    if best_ang < 6.5:
                        aa_friction = 0.68
                    # Tirar muy suavemente hacia el objetivo al apuntar (LT/L2), disparar (RT/R2) o mover stick
                    if self._gp_lt_down(pc) or self._gp_rt_down(pc) or abs(rx) > 0.14 or abs(ry) > 0.14 or abs(lx) > 0.25:
                        tgt_rot = unreal.MathLibrary.find_look_at_rotation(cam_loc, best_tgt)
                        tgt_p = ((tgt_rot.pitch + 180.0) % 360.0) - 180.0
                        dy = ((tgt_rot.yaw - cur_y + 180.0) % 360.0) - 180.0
                        dp = tgt_p - cur_p
                        pull_rate = 3.2 if self._gp_lt_down(pc) else 1.7
                        step_a = min(0.20, dt * pull_rate)
                        # Tope maximo por frame (<= 0.60 deg) para que jamas sea brusco!
                        d_yaw_aa = max(-0.60, min(0.60, dy * step_a))
                        d_pit_aa = max(-0.50, min(0.50, dp * step_a))

            # Stick derecho: rotacion directa normalizada en [-80, +80] (arriba = +pitch, abajo = -pitch!)
            d_yaw_st = 0.0
            d_pit_st = 0.0
            if abs(rx) > 0.14 or abs(ry) > 0.14:
                sens = float(getattr(self, "mouse_sens", 1.0)) * (0.55 if self.ads_alpha > 0.3 else 1.0) * aa_friction
                if abs(rx) > 0.14:
                    rx_c = math.copysign(abs(rx) ** 1.30, rx)
                    d_yaw_st = rx_c * 210.0 * sens * dt
                if abs(ry) > 0.14:
                    ry_c = math.copysign(abs(ry) ** 1.30, ry)
                    d_pit_st = ry_c * 162.0 * sens * dt

            if d_yaw_aa != 0.0 or d_pit_aa != 0.0 or d_yaw_st != 0.0 or d_pit_st != 0.0:
                new_p = max(-80.0, min(80.0, cur_p + d_pit_aa + d_pit_st))
                new_y = (cur_y + d_yaw_aa + d_yaw_st) % 360.0
                pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=new_p, yaw=new_y))

            # Boton A (Xbox) / X (PlayStation): Saltar
            if pc.was_input_key_just_pressed(GP_A) and hasattr(pawn, "jump"):
                pawn.jump()

            # L3 (Click stick izquierdo): activar/mantener Sprint
            if pc.was_input_key_just_pressed(GP_L3):
                self._gp_sprint_toggle = not self._gp_sprint_toggle
        except Exception:
            pass

    def _set_upgrade_machine_glow(self, u_info, active=False, phase=0, pulse=0.0):
        """Pulsa el brillo Fresnel del Terminal Sci-Fi y la luz de la sala durante la mejora de armas."""
        if not u_info:
            return
        dmi = u_info.get("dmi")
        r_idx = u_info.get("room", 0)
        if active:
            if phase == 1:
                col = unreal.LinearColor(0.18 + 0.82 * pulse, 0.85, 1.0 - 0.72 * pulse, 1.0)
                fp = 1.6 + 3.4 * pulse
                l_int = 12.0 + 18.0 * pulse
            else:
                col = unreal.LinearColor(1.0, 0.82, 0.22, 1.0)
                fp = 2.8 + 1.2 * pulse
                l_int = 20.0 + 6.0 * pulse
        else:
            col = unreal.LinearColor(0.15, 0.85, 1.0, 1.0)
            fp = 0.55
            l_int = 6.8
        if dmi and unreal.SystemLibrary.is_valid(dmi):
            try:
                dmi.set_vector_parameter_value("ForgeGlowColor", col)
                dmi.set_scalar_parameter_value("ForgePulse", float(fp))
            except Exception:
                pass
        for ul in self.upgrade_lights:
            if ul.get("room") == r_idx and self._is_live_comp(ul.get("comp")):
                try:
                    ul["comp"].set_light_color(col, True)
                    ul["comp"].set_intensity(float(l_int))
                except Exception:
                    pass

    # #########################################################################
    #  [SECCION 9] MUSICA AMBIENTAL CON DUCKING AUTOMATICO (BGM_Zompick_Ambient)
    #  Reproduce musica oscura leve durante el juego y baja automaticamente
    #  su volumen cuando usas la Caja Militar, Maquina de Mejora, Pausa o Jefe.
    # #########################################################################
    def _update_ambient_bgm(self, world, dt):
        """Reproduce musica ambiental leve en loop durante el juego y baja automaticamente su volumen al interactuar (Caja, Mejora, Jefe, Pausa)."""
        if not world:
            return
        snd = self.sfx_cache.get("BGM_Zompick_Ambient")
        if not snd:
            snd = unreal.load_object(None, "/Game/Audio/BGM_Zompick_Ambient.BGM_Zompick_Ambient")
            if snd:
                self.sfx_cache["BGM_Zompick_Ambient"] = snd
        if not snd:
            return
        # Iniciar o reiniciar el AudioComponent si esta en PLAYING
        comp_live = self.bgm_comp is not None and unreal.SystemLibrary.is_valid(self.bgm_comp)
        if comp_live:
            try:
                if not self.bgm_comp.is_playing():
                    comp_live = False
            except Exception:
                comp_live = False
        if (not comp_live) and self.state == "PLAYING":
            try:
                self.bgm_comp = unreal.GameplayStatics.spawn_sound_2d(world, snd, 0.01, 1.0, 0.0, None, False, False)
                self.bgm_cur_vol = 0.01
                comp_live = self.bgm_comp is not None and unreal.SystemLibrary.is_valid(self.bgm_comp)
            except Exception:
                comp_live = False
        if not comp_live:
            return

        # Calcular volumen objetivo con ducking automatico en interacciones!
        mvol = float(getattr(self, "master_volume", 1.0))
        if self.state in ("MAIN_MENU", "GAME_OVER", "VICTORY"):
            tgt = 0.001
        elif self.state == "PAUSED":
            tgt = 0.035 * mvol
        else:
            is_interacting = (
                (getattr(self, "locker_state", "IDLE") != "IDLE")
                or (getattr(self, "upgrade_state", "IDLE") != "IDLE")
                or (getattr(self, "upgrade_fx_timer", 0.0) > 0.0)
                or (getattr(self, "boss_intro_timer", 0.0) > 0.0)
                or (getattr(self, "boss_anim_state", "IDLE") in ("INTRO", "ROAR_P2", "ROAR_P3"))
            )
            tgt = (0.032 if is_interacting else 0.20) * mvol

        self.bgm_cur_vol += (tgt - self.bgm_cur_vol) * min(1.0, dt * 5.5)
        try:
            self.bgm_comp.set_volume_multiplier(max(0.001, self.bgm_cur_vol))
        except Exception:
            pass

    # #########################################################################
    #  [SECCION 10] BUCLE PRINCIPAL DEL JUEGO (tick — 60 a 120 FPS)
    #  Se ejecuta cada frame: BGM, pausa [P]/[TAB], animacion de Maquina de Mejora,
    #  curas periodicas de Sala 5, locomocion FPS, disparos, IA, drops y HUD.
    # #########################################################################
    def tick(self, world, dt):
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
        if not pc or not pawn:
            return
        self._update_ambient_bgm(world, dt)

        if not self.hud_initialized:
            self.ensure_hud_initialized(world, pawn)
        else:
            self._ensure_pawn_components(pawn)

        # Bloquear permanentemente el suelo verde de NavMesh / colisiones / texto debug que el Editor activa!
        if getattr(self, "_nav_hide_frames", 0) > 0:
            self._nav_hide_frames -= 1
            try:
                unreal.SystemLibrary.execute_console_command(world, "showflag.navigation 0")
                unreal.SystemLibrary.execute_console_command(world, "showflag.collision 0")
                unreal.SystemLibrary.execute_console_command(world, "showflag.bounds 0")
                unreal.SystemLibrary.execute_console_command(world, "DisableAllScreenMessages")
            except Exception:
                pass

        # Actualizar estado de gatillo derecho RT/R2 (disparo semi-auto en control Xbox/PS4/PS5)
        rt_now = self._gp_rt_down(pc)
        self._gp_rt_just_pressed = rt_now and (not self._gp_rt_prev)
        self._gp_rt_prev = rt_now

        if self.state in ("PLAYING", "PAUSED") and (pc.was_input_key_just_pressed(KEY_P) or pc.was_input_key_just_pressed(KEY_TAB) or pc.was_input_key_just_pressed(GP_START)):
            self._nav_hide_frames = 5
            try:
                unreal.SystemLibrary.execute_console_command(world, "showflag.navigation 0")
                unreal.SystemLibrary.execute_console_command(world, "showflag.collision 0")
                unreal.SystemLibrary.execute_console_command(world, "DisableAllScreenMessages")
            except Exception:
                pass
            self.play_sfx(world, "SFX_UI_Click")
            self.set_game_state("PAUSED" if self.state == "PLAYING" else "PLAYING")
            return

        if pc.was_input_key_just_pressed(KEY_M) or (self.state == "PAUSED" and pc.was_input_key_just_pressed(GP_SELECT)):
            self.play_sfx(world, "SFX_UI_Click")
            if self.state != "MAIN_MENU":
                self.return_to_main_menu()
            else:
                self.start_from_main_menu()
            return

        if self.state == "DYING":
            self._update_player_death_anim(world, pc, pawn, dt)
            return

        if self.state == "BOSS_DYING":
            self._update_boss_death_anim(world, dt)
            return

        if self.state == "VICTORY":
            self.victory_menu_timer = max(0.0, self.victory_menu_timer - dt)
            lbl_sub = self.menu_refs.get("Txt_VicSub")
            if lbl_sub:
                lbl_sub.set_text(unreal.Text(f"Amenaza neutralizada · Volviendo al Menu Principal en {self.victory_menu_timer:.1f}s..."))
            if self.victory_menu_timer <= 0.0:
                self.return_to_main_menu()
                return
            self._handle_menu_hotkeys(pc, dt)
            return

        if self.state != "PLAYING":
            if self.menu_diorama_active and self.state in ("MAIN_MENU", "SETTINGS"):
                self._update_menu_diorama(world, dt)
            self._handle_menu_hotkeys(pc, dt)
            return

        self.anim_clock += dt
        if self.grace_timer > 0.0:
            self.grace_timer = max(0.0, self.grace_timer - dt)
        if self.locker_cooldown > 0.0:
            self.locker_cooldown = max(0.0, self.locker_cooldown - dt)
        if self.key_alert_timer > 0.0:
            self.key_alert_timer = max(0.0, self.key_alert_timer - dt)

        # Decaimiento de timers de feedback de daño/hitmarker
        if self.hitmarker_timer > 0.0:
            self.hitmarker_timer = max(0.0, self.hitmarker_timer - dt)
        if self.hitinfo_timer > 0.0:
            self.hitinfo_timer = max(0.0, self.hitinfo_timer - dt)
            if self.hitinfo_timer == 0.0:
                self.hitinfo_text = ""
        if self.dmg_flash_timer > 0.0:
            self.dmg_flash_timer = max(0.0, self.dmg_flash_timer - dt)
        if self.shield_flash_timer > 0.0:
            self.shield_flash_timer = max(0.0, self.shield_flash_timer - dt)
        if self.heal_flash_timer > 0.0:
            self.heal_flash_timer = max(0.0, self.heal_flash_timer - dt)
        if self.pickup_badge_timer > 0.0:
            self.pickup_badge_timer = max(0.0, self.pickup_badge_timer - dt)
        if self.upgrade_fx_timer > 0.0:
            self.upgrade_fx_timer = max(0.0, self.upgrade_fx_timer - dt)
            self.upgrade_fx_elapsed += dt
            el_u = self.upgrade_fx_elapsed
            if self.upgrade_display_actor and self.upgrade_fx_pos:
                if self.upgrade_fx_timer > 0.0:
                    up_p = self.upgrade_fx_pos
                    up_fwd = getattr(self, "upgrade_fx_fwd", unreal.Vector(0.0, 0.0, 0.0))
                    ctr_off = getattr(self, "upgrade_fx_center_offset", unreal.Vector(0.0, 0.0, 0.0))

                    if el_u < 0.45:
                        # FASE 1 (PACK-A-PUNCH RAPIDO): EL ARMA QUE DISTE SE DESLIZA HACIA LOS RODILLOS (100% VISIBLE!)
                        u0 = min(1.0, el_u / 0.45)
                        ease_in = u0 * u0 * (3.0 - 2.0 * u0)
                        fwd_d = 94.0 - 40.0 * ease_in
                        self.upgrade_spin_yaw = (self.upgrade_spin_yaw + 55.0 * dt) % 360.0
                        bob_u = 128.0 + math.sin(u0 * math.pi) * 4.0
                        pitch_u = 0.0
                        roll_u = 0.0
                        sc_u = 1.32
                        self._set_upgrade_machine_glow(self.upgrade_active_machine, active=True, phase=1, pulse=0.45 + 0.55 * u0)
                    elif el_u < 1.85:
                        # FASE 2 (FORJA RAPIDA Y LIMPIA): ARMA 100% VISIBLE GIRANDO FRENTE A LA CAMARA SIN HUMO QUE LA TAPE!
                        u1 = min(1.0, (el_u - 0.45) / 1.40)
                        fwd_d = 54.0 + math.sin(el_u * 14.0) * 2.5
                        spin_spd = 210.0 + 480.0 * (u1 ** 1.35)
                        self.upgrade_spin_yaw = (self.upgrade_spin_yaw + spin_spd * dt) % 360.0
                        bob_u = 132.0 + math.sin(el_u * 12.0) * 3.5
                        pitch_u = math.sin(el_u * 10.0) * 5.0
                        roll_u = math.cos(el_u * 9.0) * 6.0
                        sc_u = 1.34 + 0.10 * math.sin(u1 * math.pi)
                        self._set_upgrade_machine_glow(self.upgrade_active_machine, active=True, phase=1, pulse=u1)

                        # Chispas ligeras debajo del arma (sin nubes ni esferas que la oculten!)
                        self.upgrade_spark_cd -= dt
                        if self.upgrade_spark_cd <= 0.0:
                            self.upgrade_spark_cd = 0.22
                            fx_sp = unreal.Vector(up_p.x + up_fwd.x * 52.0, up_p.y + up_fwd.y * 52.0, 108.0)
                            self._spawn_impact_burst_3d(fx_sp, unreal.Vector(up_fwd.x, up_fwd.y, 0.25), is_blood=False, scale_mult=0.65)

                        # Transformacion limpia a t = 1.35s: aplica Camuflaje Pack-a-Punch en vivo!
                        if (not self.upgrade_transformed) and el_u >= 1.35:
                            self.upgrade_transformed = True
                            smc_ud = self.upgrade_display_actor.get_editor_property("static_mesh_component")
                            if smc_ud and self.upgrade_mesh_asset:
                                self._apply_weapon_skin_to_comp(smc_ud, self.upgrade_mesh_asset, True)
                            self.play_sfx(world, "SFX_Upgrade_Ready", vol_mult=1.12, pitch=1.0)
                    else:
                        # FASE 3 (LISTA EN < 2 SEGUNDOS): EL ARMA MEJORADA SALE HACIA TI TOTALMENTE VISIBLE!
                        if self.upgrade_state != "READY":
                            self.upgrade_state = "READY"
                            ws_r = WEAPONS_DB.get(self.upgrade_weapon_id, {})
                            self.show_banner(f"★ ¡{ws_r.get('name', 'ARMA')} PACK-A-PUNCH LISTA! [E / X] PARA RECOGERLA ★", 3.0)
                        u_out = min(1.0, (el_u - 1.85) / 0.45)
                        ease_out = 1.0 - (1.0 - u_out) ** 2.2
                        fwd_d = 54.0 + 26.0 * ease_out
                        self.upgrade_spin_yaw = (self.upgrade_spin_yaw + 105.0 * dt) % 360.0
                        bob_u = 132.0 + 6.0 * ease_out + math.sin(el_u * 4.0) * 4.0
                        pitch_u = 4.0
                        roll_u = -2.0
                        sc_u = 1.42 + 0.04 * math.sin(el_u * 5.0)
                        self._set_upgrade_machine_glow(self.upgrade_active_machine, active=True, phase=2, pulse=0.5 + 0.5 * math.sin(el_u * 7.5))

                    w_ms_u = float(WEAPONS_DB.get(self.upgrade_weapon_id, {}).get("mesh_scale", 1.0))
                    sc_u_eff = sc_u * w_ms_u
                    rot_u = unreal.Rotator(roll=roll_u, pitch=pitch_u, yaw=self.upgrade_spin_yaw)
                    rot_off = unreal.MathLibrary.greater_greater_vector_rotator(
                        unreal.Vector(ctr_off.x * sc_u_eff, ctr_off.y * sc_u_eff, ctr_off.z * sc_u_eff),
                        rot_u,
                    )
                    disp_loc = unreal.Vector(
                        up_p.x + up_fwd.x * fwd_d - rot_off.x,
                        up_p.y + up_fwd.y * fwd_d - rot_off.y,
                        bob_u - rot_off.z,
                    )
                    self.upgrade_display_actor.set_actor_scale3d(unreal.Vector(sc_u_eff, sc_u_eff, sc_u_eff))
                    self.upgrade_display_actor.set_actor_location_and_rotation(
                        disp_loc,
                        rot_u,
                        False, True,
                    )
                else:
                    self._finish_weapon_upgrade_delivery(world, pawn)
        self._update_room_mini_events(world, dt)
        # Curas periodicas (+HP) en la Sala 5 durante el combate contra el Jefe Final
        if self.current_room == 5 and (self.boss_actor in self.active_enemies) and self.boss_hp > 0.0:
            self.boss_heal_spawn_timer -= dt
            if self.boss_heal_spawn_timer <= 0.0:
                self.boss_heal_spawn_timer = 22.0
                active_heals = sum(1 for d in self.active_drops if d.get("type") == "Heal")
                if active_heals < 2:
                    hx = random.uniform(8350.0, 12350.0)
                    hy = random.uniform(-1620.0, 1620.0)
                    self._activate_random_drop("Heal", unreal.Vector(hx, hy, 46.0), full_heal=True)
                    self.play_sfx(world, "SFX_Pickup_Heal", vol_mult=0.72, pitch=1.08)
                    self.show_banner("✚ ¡BOTIQUIN DE CURA (+HP) DESPLEGADO EN LA ARENA! ✚", 2.0)
        if self.boss_cam_focus_timer > 0.0:
            self.boss_cam_focus_timer = max(0.0, self.boss_cam_focus_timer - dt)
            try:
                cam_p = pc.player_camera_manager.get_camera_location()
                bx_f, by_f = self.boss_spawn_xy
                tgt_r = unreal.MathLibrary.find_look_at_rotation(cam_p, unreal.Vector(bx_f, by_f, 178.0))
                cur_r = pc.get_control_rotation()
                a_f = min(1.0, dt * 8.5)
                dy_f = ((tgt_r.yaw - cur_r.yaw + 180.0) % 360.0) - 180.0
                dp_f = ((tgt_r.pitch - cur_r.pitch + 180.0) % 360.0) - 180.0
                pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=cur_r.pitch + dp_f * a_f, yaw=cur_r.yaw + dy_f * a_f))
            except Exception:
                pass
        if self.cam_shake_timer > 0.0:
            self.cam_shake_timer = max(0.0, self.cam_shake_timer - dt)
        if self.kill_flash_timer > 0.0:
            self.kill_flash_timer = max(0.0, self.kill_flash_timer - dt)
        if self.explosion_trauma > 0.0:
            self.explosion_trauma = max(0.0, self.explosion_trauma - dt * 1.65)
        if self.sector_intro_timer > 0.0:
            self.sector_intro_timer = max(0.0, self.sector_intro_timer - dt)
        if self.inspect_timer > 0.0:
            self.inspect_timer = max(0.0, self.inspect_timer - dt)
        for k in self.dir_dmg:
            if self.dir_dmg[k] > 0.0:
                self.dir_dmg[k] = max(0.0, self.dir_dmg[k] - dt * 1.45)

        if self.boss_alert_timer > 0.0:
            self.boss_alert_timer = max(0.0, self.boss_alert_timer - dt)
        if abs(self.hit_fov_pulse) > 0.01:
            self.hit_fov_pulse *= max(0.0, 1.0 - dt * 18.0)
            if abs(self.hit_fov_pulse) < 0.02:
                self.hit_fov_pulse = 0.0
        self._update_sector5_lighting(dt)
        self._update_flicker_lights(dt)
        self._update_horror_ambience(world, pawn, dt)
        self._update_room_atmosphere(dt)

        if self.shield_active:
            self.shield_timer -= dt
            if self.shield_timer <= 0.0 or self.shield_hp <= 0.0:
                self.shield_active = False
                self.shield_timer = 0.0
                self.shield_hp = 0.0

        if self.banner_timer > 0.0:
            self.banner_timer = max(0.0, self.banner_timer - dt)
            if self.banner_timer == 0.0:
                self.banner_text = ""

        self._update_player_locomotion(world, pc, pawn, dt)

        # Cambio de Armas ([1]/[LB] Ranura 1, [2]/[RB] Ranura 2, Rueda o [Y/Triangulo])
        switched = False
        want_slot = None
        if (pc.was_input_key_just_pressed(KEY_1) or pc.was_input_key_just_pressed(GP_LB)) and self.active_slot != 1:
            want_slot = 1
        elif (pc.was_input_key_just_pressed(KEY_2) or pc.was_input_key_just_pressed(GP_RB)) and self.active_slot != 2:
            want_slot = 2
        elif pc.was_input_key_just_pressed(KEY_MW_UP) or pc.was_input_key_just_pressed(KEY_MW_DN) or pc.was_input_key_just_pressed(GP_Y):
            want_slot = 1 if self.active_slot == 2 else 2

        if want_slot is not None:
            if self.slots[want_slot].get("in_pap", False):
                self.show_banner("⚡ TU ARMA ESTA EN EL PACK-A-PUNCH... ESPERA A QUE SALGA ⚡", 1.2)
            else:
                self.active_slot = want_slot
                switched = True

        sdata = self._active_slot_data()
        w_spec = WEAPONS_DB[sdata["id"]]

        if switched:
            self.is_reloading = False
            self.reload_stage_idx = 0
            self.burst_shots_left = 0
            self.ads_alpha = 0.0
            self.inspect_timer = 0.0
            if self._is_live_comp(self.comp_reload_mag):
                self.comp_reload_mag.set_visibility(False, False)
                self.comp_reload_mag.set_hidden_in_game(True, False)
            self.equip_anim_timer = 0.25
            self.play_sfx(world, "SFX_Knife_Slash" if w_spec["is_melee"] else "SFX_Reload", pitch=1.15)
            self._update_player_weapon_visuals(pawn)

        # Apuntado con Mira (ADS con Clic Derecho RMB o LT/L2) + Inspeccion de Arma 3D con [F / D-Pad Der]
        want_ads = (
            (not w_spec["is_melee"])
            and (not self.is_reloading)
            and (self.locker_state == "IDLE")
            and (pc.is_input_key_down(KEY_RMB) or self._gp_lt_down(pc))
        )
        tgt_ads = 1.0 if want_ads else 0.0
        self.ads_alpha += (tgt_ads - self.ads_alpha) * min(1.0, dt * 13.5)
        if self.ads_alpha < 0.005:
            self.ads_alpha = 0.0
        elif self.ads_alpha > 0.995:
            self.ads_alpha = 1.0
        if want_ads and self.inspect_timer > 0.0:
            self.inspect_timer = 0.0

        if (not self.is_reloading) and (not want_ads) and self.fire_cooldown <= 0.0 and (pc.was_input_key_just_pressed(KEY_F) or pc.was_input_key_just_pressed(GP_DPAD_RIGHT)):
            self.inspect_timer = self.inspect_dur
            self.play_sfx(world, "SFX_Reload", vol_mult=0.42, pitch=1.34)

        try:
            _, _, _, is_sc = self._ads_optic_spec(sdata["id"], w_spec)
            zoom_sens = 1.0 - (0.52 if is_sc else 0.34) * self.ads_alpha
            pc.set_deprecated_input_yaw_scale(2.5 * self.mouse_sensitivity * zoom_sens)
            pc.set_deprecated_input_pitch_scale(-2.5 * self.mouse_sensitivity * zoom_sens)
        except Exception:
            pass

        # Recarga con [R] para cualquier ranura que tenga arma de fuego
        _, eff_mag_max, _, _, eff_rl_time, _, _ = self._effective_weapon_stats(sdata, w_spec)
        if not w_spec["is_melee"] and not self.is_reloading:
            if pc.was_input_key_just_pressed(KEY_R) or (pc.was_input_key_just_pressed(GP_X) and not self.interact_prompt):
                if sdata["mag"] < eff_mag_max and sdata["reserve"] > 0:
                    self._begin_reload(world, w_spec, show_msg=False, reload_dur_override=eff_rl_time)

        if self.is_reloading:
            self.reload_timer -= dt
            r_dur = max(0.05, eff_rl_time)
            p_rl = max(0.0, min(1.0, 1.0 - (self.reload_timer / r_dur)))
            self._update_reload_stage_sfx(world, w_spec, p_rl)
            if self.reload_timer <= 0.0:
                needed = eff_mag_max - sdata["mag"]
                transfer = min(needed, sdata["reserve"])
                sdata["mag"] += transfer
                sdata["reserve"] -= transfer
                self.is_reloading = False
                self.reload_timer = 0.0
                self.reload_stage_idx = 0
                if self._is_live_comp(self.comp_reload_mag):
                    self.comp_reload_mag.set_visibility(False, False)
                    self.comp_reload_mag.set_hidden_in_game(True, False)
                self._animate_fp_weapon()

        # Rastro suave de dano en barras de Vida y Escudo del jugador
        if self.hp_trail > self.hp:
            self.hp_trail = max(self.hp, self.hp_trail - dt * 28.0)
        else:
            self.hp_trail = self.hp
        cur_sh_pct = (self.shield_timer / max(1.0, self.shield_max_duration)) if (self.shield_active and self.shield_timer > 0.0) else 0.0
        if self.shield_trail > cur_sh_pct:
            self.shield_trail = max(cur_sh_pct, self.shield_trail - dt * 0.45)
        else:
            self.shield_trail = cur_sh_pct

        # Fisica resorte-amortiguador para el retroceso FPS por clase de arma!
        if self.recoil_timer > 0.0:
            self.recoil_timer = max(0.0, self.recoil_timer - dt * 6.5)
        spring_k = 185.0
        damping = 20.5
        acc_r = -spring_k * self.recoil_pos - damping * self.recoil_vel
        self.recoil_vel += acc_r * dt
        self.recoil_pos += self.recoil_vel * dt
        if abs(self.recoil_pos) < 0.002 and abs(self.recoil_vel) < 0.02:
            self.recoil_pos = 0.0
            self.recoil_vel = 0.0
        self.recoil_roll *= max(0.0, 1.0 - dt * 14.0)

        if self.equip_anim_timer > 0.0:
            self.equip_anim_timer = max(0.0, self.equip_anim_timer - dt)
        self._animate_fp_weapon(dt)

        if self.fire_cooldown > 0.0:
            self.fire_cooldown = max(0.0, self.fire_cooldown - dt)
        if self.muzzle_flash_timer > 0.0:
            self.muzzle_flash_timer = max(0.0, self.muzzle_flash_timer - dt)
            if self.muzzle_flash_timer == 0.0:
                if self.comp_muzzle_light:
                    self.comp_muzzle_light.set_intensity(0.0)
                if self._is_live_comp(self.comp_muzzle_mesh):
                    self.comp_muzzle_mesh.set_visibility(False, False)
                    self.comp_muzzle_mesh.set_hidden_in_game(True, False)

        if self.burst_shots_left > 0 and not self.is_reloading and not switched:
            self.burst_timer -= dt
            if self.burst_timer <= 0.0:
                self.burst_shots_left -= 1
                self.burst_timer = 0.055
                if sdata["mag"] > 0:
                    self._perform_player_attack(world, pc, pawn, sdata, w_spec, is_burst_followup=True)
                else:
                    self.burst_shots_left = 0

        want_fire = (pc.is_input_key_down(KEY_LMB) or self._gp_rt_down(pc)) if w_spec["auto"] else (pc.was_input_key_just_pressed(KEY_LMB) or self._gp_rt_just_pressed)
        if want_fire and self.fire_cooldown <= 0.0 and not self.is_reloading:
            self._perform_player_attack(world, pc, pawn, sdata, w_spec)

        e_consumed = self._update_mystery_box(world, pc, pawn, dt)
        self._update_interactions_and_doors(world, pc, pawn, dt, e_consumed=e_consumed)
        self._update_breach_gates(dt)
        self._update_room_spawner_and_ai(world, pawn, dt)
        self._update_dying_enemies(dt)
        self._update_explosion_fx(dt)
        self._update_ballistic_fx(dt)
        self._update_phase3_world_vfx(world, pc, pawn, dt)
        self._update_drops_pickup(world, pawn)
        self._refresh_hud_widgets()

    def _update_player_locomotion(self, world, pc, pawn, dt):
        """Locomocion realista en 1ra persona: carrera [Shift], bobbing figura-8, pasos e inercia."""
        self._ensure_pawn_components(pawn)
        vel = pawn.get_velocity()
        horiz_spd = math.hypot(vel.x, vel.y)
        is_falling = False
        if self.pawn_cmc:
            try:
                is_falling = bool(self.pawn_cmc.is_falling())
            except Exception:
                pass
        if self.prev_falling and (not is_falling):
            self.land_dip = 1.0
        self.prev_falling = is_falling
        self.land_dip = max(0.0, self.land_dip - dt * 5.2)

        self._update_gamepad_sticks_and_jump(pc, pawn, dt)
        if horiz_spd < 25.0:
            self._gp_sprint_toggle = False
        sprinting_now = (
            (pc.is_input_key_down(KEY_LSHIFT) or pc.is_input_key_down(GP_L3) or self._gp_sprint_toggle)
            and (not (pc.is_input_key_down(KEY_RMB) or self._gp_lt_down(pc)))
            and horiz_spd > 45.0
            and (not self.is_reloading)
            and (self.recoil_timer < 0.25)
            and (not is_falling)
        )
        tgt_sp = 1.0 if sprinting_now else 0.0
        self.sprint_alpha += (tgt_sp - self.sprint_alpha) * min(1.0, dt * 8.5)
        self.move_speed_alpha += (min(1.0, horiz_spd / 480.0) - self.move_speed_alpha) * min(1.0, dt * 10.0)

        if self.pawn_cmc and self.base_walk_speed > 1.0:
            ads_slow = 1.0 - 0.22 * self.ads_alpha
            want_spd = self.base_walk_speed * (1.0 + 0.42 * self.sprint_alpha) * ads_slow
            try:
                self.pawn_cmc.max_walk_speed = float(want_spd)
            except Exception:
                pass

        if self.move_speed_alpha > 0.06 and not is_falling:
            freq = 7.4 + 4.4 * self.sprint_alpha + 1.8 * self.move_speed_alpha
            self.walk_gait_phase += dt * freq
        else:
            self.walk_gait_phase += dt * 1.4

        # Inercia suave de giro de raton + Recuperacion automatica de retroceso de camara + Strafe Roll!
        lat_spd = 0.0
        try:
            crot = pc.get_control_rotation()
            cam_right = unreal.MathLibrary.get_right_vector(crot)
            lat_spd = vel.x * cam_right.x + vel.y * cam_right.y
            if self.prev_cam_rot is not None:
                dyaw = ((crot.yaw - self.prev_cam_rot.yaw + 180.0) % 360.0) - 180.0
                dpitch = ((crot.pitch - self.prev_cam_rot.pitch + 180.0) % 360.0) - 180.0
                sway_mult = 1.0 - 0.72 * self.ads_alpha
                self.sway_yaw = max(-3.8, min(3.8, self.sway_yaw - dyaw * 0.24 * sway_mult))
                self.sway_pitch = max(-3.2, min(3.2, self.sway_pitch - dpitch * 0.24 * sway_mult))
            self.prev_cam_rot = crot
            if self.cam_recoil_pitch > 0.01 and (not pc.is_input_key_down(KEY_LMB)) and (not self._gp_rt_down(pc)):
                rec_step = min(self.cam_recoil_pitch, dt * 6.8)
                pc.add_pitch_input(rec_step * 0.35)
                self.cam_recoil_pitch = max(0.0, self.cam_recoil_pitch - rec_step)
            else:
                self.cam_recoil_pitch *= max(0.0, 1.0 - dt * 5.0)
        except Exception:
            pass
        self.sway_yaw *= max(0.0, 1.0 - dt * 10.5)
        self.sway_pitch *= max(0.0, 1.0 - dt * 10.5)

        tgt_roll = max(-2.1, min(2.1, (lat_spd / 520.0) * 2.1)) * (1.0 - 0.65 * self.ads_alpha)
        self.strafe_roll += (tgt_roll - self.strafe_roll) * min(1.0, dt * 11.0)

        if self.comp_fp_cam:
            base = self.cam_base_loc if self.cam_base_loc else unreal.Vector(0.0, 0.0, 64.0)
            bob_ads = 1.0 - 0.78 * self.ads_alpha
            bob_amp = self.move_speed_alpha * (0.95 + 0.90 * self.sprint_alpha) * (0.0 if is_falling else 1.0) * bob_ads
            cam_bob_z = (abs(math.sin(self.walk_gait_phase)) - 0.5) * 2.1 * bob_amp - self.land_dip * 3.8
            cam_bob_y = math.cos(self.walk_gait_phase) * 0.95 * bob_amp
            trauma_r = math.sin(self.anim_clock * 47.0) * (self.explosion_trauma * 4.5)
            trauma_p = math.cos(self.anim_clock * 39.0) * (self.explosion_trauma * 3.2)
            sdata_c = self._active_slot_data()
            ads_fov, _, _, _ = self._ads_optic_spec(sdata_c["id"], WEAPONS_DB[sdata_c["id"]])
            hip_fov = 90.0 + 6.5 * self.sprint_alpha
            cur_fov = hip_fov + (ads_fov - hip_fov) * self.ads_alpha + self.hit_fov_pulse
            try:
                self.comp_fp_cam.set_relative_location(
                    unreal.Vector(base.x, base.y + cam_bob_y, base.z + cam_bob_z), False, False
                )
                self.comp_fp_cam.set_relative_rotation(
                    unreal.Rotator(roll=self.strafe_roll + trauma_r, pitch=trauma_p, yaw=0.0), False, False
                )
                self.comp_fp_cam.set_field_of_view(cur_fov)
            except Exception:
                pass

    _RELOAD_KEYFRAMES = {
        "pistol_slide": [
            (0.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
            (0.22, (-2.0, -3.5, -4.2), (-34.0, -18.0, -22.0)),
            (0.55, (-1.0, -2.0, 2.8), (-26.0, 11.0, -15.0)),
            (0.78, (3.6, 0.0, -0.5),  (-10.0, -6.0, -5.0)),
            (0.90, (-2.5, 0.0, 1.0),  (0.0, 5.0, 0.0)),
            (1.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
        ],
        "revolver_cylinder": [
            (0.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
            (0.18, (-2.0, -4.5, -2.8), (-62.0, 14.0, -18.0)),
            (0.36, (-2.0, -4.5, -6.2), (-65.0, 18.0, -20.0)),
            (0.52, (-2.0, -4.5, -2.0), (-60.0, 12.0, -18.0)),
            (0.68, (-2.0, -4.5, -6.0), (-65.0, 18.0, -20.0)),
            (0.84, (1.2, 2.2, 1.8),   (16.0, -6.0, 8.0)),
            (1.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
        ],
        "mag_tactical": [
            (0.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
            (0.22, (-2.0, -3.0, -6.2), (-28.0, -22.0, -18.0)),
            (0.50, (-2.0, -3.0, -7.8), (-32.0, -24.0, -20.0)),
            (0.66, (-1.0, -1.8, 3.0), (-22.0, 10.0, -14.0)),
            (0.82, (-4.8, -1.0, 0.6), (-10.0, -4.0, -6.0)),
            (1.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
        ],
        "bolt_mag": [
            (0.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
            (0.22, (-3.0, -3.0, -7.2), (-24.0, -20.0, -15.0)),
            (0.50, (-2.0, -2.0, 2.4), (-20.0, 8.0, -10.0)),
            (0.68, (-1.0, 1.2, 0.6),  (28.0, 14.0, 10.0)),
            (0.84, (-5.8, 0.0, -1.0), (18.0, 8.0, 8.0)),
            (1.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
        ],
        "shell_pump": [
            (0.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
            (0.16, (-2.0, 2.0, -3.2), (48.0, 14.0, -24.0)),
            (0.34, (-2.0, 2.0, -0.4), (50.0, 18.0, -26.0)),
            (0.50, (-2.0, 2.0, -4.4), (46.0, 12.0, -22.0)),
            (0.66, (-2.0, 2.0, -0.4), (50.0, 18.0, -26.0)),
            (0.82, (-5.4, 0.0, -1.5), (12.0, -8.0, -8.0)),
            (0.92, (2.2, 0.0, 1.0),   (0.0, 5.0, 0.0)),
            (1.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
        ],
        "break_action": [
            (0.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
            (0.22, (4.8, -2.0, -5.2), (-12.0, -48.0, -10.0)),
            (0.48, (3.2, -2.0, -8.2), (-14.0, -54.0, -12.0)),
            (0.68, (1.6, -1.0, -3.0), (-10.0, -36.0, -8.0)),
            (0.86, (-1.5, 0.0, 2.8),  (0.0, 16.0, 0.0)),
            (1.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
        ],
        "belt_heavy": [
            (0.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
            (0.24, (-4.0, -4.5, -9.5), (-22.0, -18.0, 16.0)),
            (0.55, (-3.0, -5.0, -11.2), (-26.0, -24.0, 20.0)),
            (0.76, (-1.0, -2.0, 3.8), (-12.0, 12.0, 8.0)),
            (0.90, (2.0, 0.0, -1.0),  (0.0, -4.0, 0.0)),
            (1.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
        ],
        "launcher_breech": [
            (0.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
            (0.25, (4.2, -2.0, -6.2), (38.0, -34.0, -14.0)),
            (0.56, (6.4, -2.0, -8.4), (42.0, -38.0, -16.0)),
            (0.78, (1.0, 0.0, 2.2),   (16.0, 12.0, -6.0)),
            (1.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
        ],
        "crossbow_draw": [
            (0.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
            (0.20, (-2.0, -2.0, -3.2), (-42.0, -10.0, -12.0)),
            (0.58, (-9.5, -3.0, -4.6), (-46.0, -14.0, -14.0)),
            (0.78, (-4.0, -1.0, 2.8), (-24.0, 6.0, -6.0)),
            (1.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
        ],
        "energy_vent": [
            (0.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
            (0.20, (-2.0, 2.2, -2.2), (54.0, 12.0, 18.0)),
            (0.45, (-4.8, 3.6, 1.8),  (58.0, 18.0, 22.0)),
            (0.70, (-1.0, 1.0, -4.8), (44.0, -8.0, 14.0)),
            (0.86, (1.8, 0.0, 2.6),   (10.0, 6.0, 0.0)),
            (1.00, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0)),
        ],
    }

    @staticmethod
    def _ads_optic_spec(w_id, spec):
        """Zoom tactico limpio acercando el arma sin tapar jamas la mira central con modelos 3D!"""
        if spec.get("is_melee"):
            return 90.0, 32.0, -15.0, False
        hx, _, hz = spec["fp_loc"]
        if w_id in ("SniperDMR", "HeavySniper", "Railgun", "Crossbow"):
            return 60.0, hx - 5.5, hz + 2.4, False
        if w_id in ("Minigun", "GaussGatling"):
            return 76.0, hx - 4.0, hz + 1.8, False
        if w_id in ("AssaultRifle", "BurstRifle", "TacticalCarbine", "SCAR_H", "PlasmaRifle", "AK47", "SMG", "PDW", "VectorSMG", "MP7"):
            return 68.0, hx - 5.2, hz + 2.5, False
        return 74.0, hx - 4.8, hz + 2.2, False

    @staticmethod
    def _reload_mag_mesh_path(style):
        """Desactivado permanentemente: cada arma ya tiene su propio cargador modelado en el receptor (cero cargador flotando en el aire!)."""
        return None

    def _begin_reload(self, world, w_spec, show_msg=False, reload_dur_override=None):
        self.is_reloading = True
        self.ads_alpha = 0.0
        self.inspect_timer = 0.0
        rl_d = float(reload_dur_override) if reload_dur_override is not None else float(w_spec.get("reload_time", 1.25))
        self.reload_timer = rl_d
        self.reload_stage_idx = 0
        self.burst_shots_left = 0
        style = w_spec.get("reload_style", "mag_tactical")
        if self._is_live_comp(self.comp_reload_mag):
            self.comp_reload_mag.set_visibility(False, True)
            self.comp_reload_mag.set_hidden_in_game(True, True)
        if style == "energy_vent":
            self.play_sfx(world, "SFX_Reload_Energy", pitch=1.0)
        elif style in ("belt_heavy", "launcher_breech", "bolt_mag", "break_action"):
            self.play_sfx(world, "SFX_Reload_Heavy", pitch=0.95)
        else:
            self.play_sfx(world, "SFX_Reload", pitch=1.08)
        if show_msg:
            self.show_banner(f"Recargando {w_spec['name']}...", rl_d)

    def _update_reload_stage_sfx(self, world, w_spec, p_rl):
        style = w_spec.get("reload_style", "mag_tactical")
        is_heavy = style in ("belt_heavy", "launcher_breech", "bolt_mag", "break_action")
        if self.reload_stage_idx == 0 and p_rl >= 0.36:
            self.reload_stage_idx = 1
            sfx = "SFX_Reload_Energy" if style == "energy_vent" else ("SFX_Reload_Heavy" if is_heavy else "SFX_Reload")
            self.play_sfx(world, sfx, vol_mult=0.72, pitch=0.86)
        elif self.reload_stage_idx == 1 and p_rl >= 0.72:
            self.reload_stage_idx = 2
            self.play_sfx(world, "SFX_Reload_Heavy" if is_heavy else "SFX_Reload", vol_mult=0.85, pitch=1.24)

    def _eval_reload_pose(self, style, p):
        kfs = self._RELOAD_KEYFRAMES.get(style, self._RELOAD_KEYFRAMES["mag_tactical"])
        p = max(0.0, min(1.0, float(p)))
        for i in range(len(kfs) - 1):
            t0, l0, r0 = kfs[i]
            t1, l1, r1 = kfs[i + 1]
            if t0 <= p <= t1:
                span = max(1e-4, t1 - t0)
                u = (p - t0) / span
                s = u * u * (3.0 - 2.0 * u)
                loc = tuple(l0[k] + (l1[k] - l0[k]) * s for k in range(3))
                rot = tuple(r0[k] + (r1[k] - r0[k]) * s for k in range(3))
                return loc, rot
        return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)

    def _animate_fp_weapon(self, dt=0.016):
        if not self._is_live_comp(self.comp_fp_gun) or not self._is_live_comp(self.comp_fp_arms):
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            if w:
                p = unreal.GameplayStatics.get_player_pawn(w, 0)
                if p:
                    self._ensure_pawn_components(p, apply_visuals=False)
        dip_z = -self.equip_anim_timer * 32.0 - self.land_dip * 3.2
        shake_x = math.sin(self.anim_clock * 52.0) * (self.cam_shake_timer * 4.5)
        shake_z = math.cos(self.anim_clock * 43.0) * (self.cam_shake_timer * 4.5)
        w_id = self.slots[self.active_slot]["id"]
        spec = WEAPONS_DB[w_id]
        hip_x, hip_y, hip_z = spec["fp_loc"]
        hr_r, hr_p, hr_y = spec["fp_rot"]
        ads_a = 0.0 if (spec["is_melee"] or self.is_reloading) else self.ads_alpha
        _, ads_x, ads_z, is_scope = self._ads_optic_spec(w_id, spec)
        ads_y = hip_y * 0.62
        bx = hip_x + (ads_x - hip_x) * ads_a
        by = hip_y + (ads_y - hip_y) * ads_a
        bz = hip_z + (ads_z - hip_z) * ads_a
        br_r = hr_r * (1.0 - ads_a)
        br_p = hr_p * (1.0 - ads_a)
        br_y = hr_y * (1.0 - ads_a)

        stab = 1.0 - 0.76 * ads_a
        ma = 0.0 if self.is_reloading else self.move_speed_alpha * stab
        sp = 0.0 if self.is_reloading else self.sprint_alpha * (1.0 - ads_a)
        gp = self.walk_gait_phase
        mc_fp = _sample_mocap("fp_tactical_jog", gp, cyclic=True) if ma > 0.02 else None
        mc_bz = (mc_fp["bob_z"] * 0.38) if mc_fp else 0.0
        mc_rl = (mc_fp["torso_roll"] * 0.52) if mc_fp else 0.0
        mc_pt = (mc_fp["torso_pitch"] * 0.45) if mc_fp else 0.0
        idle_z = 0.0 if (self.is_reloading or ma > 0.05) else math.sin(self.anim_clock * 1.85) * 0.12 * stab
        fig8_y = math.cos(gp) * (1.35 + 1.55 * sp) * ma
        fig8_z = (-abs(math.sin(gp)) * (1.15 + 1.35 * sp) + mc_bz) * ma - self.land_dip * 2.4 * stab
        fig8_roll = (math.cos(gp) * (1.6 + 2.1 * sp) + mc_rl) * ma
        fig8_pitch = (math.sin(gp * 2.0) * (0.95 + 1.25 * sp) + mc_pt) * ma
        cant_loc = (-2.2 * sp, -3.8 * sp, -3.2 * sp)
        cant_rot = (-14.0 * sp, -10.5 * sp, 16.0 * sp)
        sway_y_off = 0.0 if self.is_reloading else self.sway_yaw * stab
        sway_p_off = 0.0 if self.is_reloading else self.sway_pitch * stab

        # Animacion 3D de Inspeccion de Arma [F]: muestra ambos flancos del receptor PBR 2K!
        insp_loc = (0.0, 0.0, 0.0)
        insp_rot = (0.0, 0.0, 0.0)
        if self.inspect_timer > 0.0 and not self.is_reloading and ads_a < 0.05:
            u_in = 1.0 - (self.inspect_timer / max(0.1, self.inspect_dur))
            if u_in < 0.48:
                s_in = math.sin((u_in / 0.48) * math.pi)
                insp_loc = (-3.5 * s_in, -5.5 * s_in, 3.8 * s_in)
                insp_rot = (36.0 * s_in, 12.0 * s_in, 26.0 * s_in)
            else:
                s_in = math.sin(((u_in - 0.48) / 0.52) * math.pi)
                insp_loc = (-2.5 * s_in, -3.2 * s_in, 2.4 * s_in)
                insp_rot = (-30.0 * s_in, -8.0 * s_in, -22.0 * s_in)

        if spec["is_melee"]:
            # Cuchillada diagonal fluida enriquecida con curva mocap real de golpe y mano bloqueada 1:1 al mango!
            slash_u = self.recoil_timer
            slash_arc = math.sin(slash_u * math.pi)
            mc_sl = _sample_mocap("melee_slash", 1.0 - slash_u, cyclic=False) if slash_u > 0.01 else None
            sl_m_r = (mc_sl["torso_roll"] * 0.45) if mc_sl else 0.0
            sl_m_y = (mc_sl["torso_yaw"] * 0.45) if mc_sl else 0.0
            loc_v = unreal.Vector(
                bx + slash_arc * 18.0 + cant_loc[0] + insp_loc[0],
                by - slash_arc * 9.5 + shake_x + fig8_y + sway_y_off * 0.3 + cant_loc[1] + insp_loc[1],
                bz + dip_z + slash_arc * 3.5 + shake_z + fig8_z + idle_z + cant_loc[2] + insp_loc[2],
            )
            rot_v = unreal.Rotator(
                roll=br_r - slash_arc * 28.0 + sl_m_r * slash_arc + fig8_roll + cant_rot[0] + insp_rot[0],
                pitch=br_p - slash_arc * 16.0 + fig8_pitch + sway_p_off + cant_rot[1] + insp_rot[1],
                yaw=br_y - slash_arc * 34.0 + sl_m_y * slash_arc + sway_y_off + cant_rot[2] + insp_rot[2],
            )
            if self.comp_fp_knife:
                kmr_a = spec.get("mesh_rot", (0.0, 0.0, 0.0))
                kmo_a = spec.get("mesh_offset", (0.0, 0.0, 0.0))
                kfs_a = spec["fp_scale"]
                k_off_a = unreal.MathLibrary.greater_greater_vector_rotator(unreal.Vector(kmo_a[0] * kfs_a[0], kmo_a[1] * kfs_a[1], kmo_a[2] * kfs_a[2]), rot_v)
                k_rot_a = unreal.Rotator(roll=rot_v.roll + kmr_a[0], pitch=rot_v.pitch + kmr_a[1], yaw=rot_v.yaw + kmr_a[2])
                self.comp_fp_knife.set_relative_location(unreal.Vector(loc_v.x + k_off_a.x, loc_v.y + k_off_a.y, loc_v.z + k_off_a.z), False, False)
                self.comp_fp_knife.set_relative_rotation(k_rot_a, False, False)
            if self.comp_fp_arms:
                self.comp_fp_arms.set_relative_location(loc_v, False, False)
                self.comp_fp_arms.set_relative_rotation(rot_v, False, False)
            if self._is_live_comp(self.comp_reload_mag):
                self.comp_reload_mag.set_visibility(False, False)
                self.comp_reload_mag.set_hidden_in_game(True, False)
        else:
            rl_loc = (0.0, 0.0, 0.0)
            rl_rot = (0.0, 0.0, 0.0)
            p_rl = 0.0
            r_style = spec.get("reload_style", "mag_tactical")
            if self.is_reloading:
                _, _, _, _, eff_r_dur, _, _ = self._effective_weapon_stats(self.slots[self.active_slot], spec)
                r_dur = max(0.05, eff_r_dur)
                p_rl = max(0.0, min(1.0, 1.0 - (self.reload_timer / r_dur)))
                rl_loc, rl_rot = self._eval_reload_pose(r_style, p_rl)

            # Ciclo secundario post-disparo para escopetas de corredera (pump) y rifles de cerrojo (bolt)!
            sec_x = sec_z = sec_pitch = sec_roll = 0.0
            fr_tot = max(0.05, float(spec.get("fire_rate", 0.2)))
            if not self.is_reloading and self.fire_cooldown > 0.0:
                u_fc = 1.0 - (self.fire_cooldown / fr_tot)
                if r_style == "shell_pump" and 0.30 < u_fc < 0.88:
                    p_pmp = math.sin(((u_fc - 0.30) / 0.58) * math.pi)
                    sec_x = -3.8 * p_pmp
                    sec_z = -1.6 * p_pmp
                    sec_roll = -9.5 * p_pmp
                elif r_style == "bolt_mag" and 0.32 < u_fc < 0.92:
                    p_blt = math.sin(((u_fc - 0.32) / 0.60) * math.pi)
                    sec_roll = 14.0 * p_blt
                    sec_pitch = 4.5 * p_blt
                    sec_z = -1.8 * p_blt

            # Vibracion mecanica de alta cadencia en Minigun / GaussGatling / LMG
            vib_y = vib_z = 0.0
            if w_id in ("Minigun", "GaussGatling") and self.fire_cooldown > 0.0:
                vib_y = math.sin(self.anim_clock * 95.0) * 0.45
                vib_z = math.cos(self.anim_clock * 88.0) * 0.42

            # Escala de retroceso especifica por arquetipo (en ADS mas controlada y centrada)
            is_pistol_arch = w_id in ("SmallPistol", "HeavyPistol", "Revolver", "DesertEagle", "RayGun")
            is_heavy_kick = (spec["pellets"] > 1) or (spec["damage"] >= 90.0)
            rk = self.recoil_pos * (1.0 - 0.32 * ads_a)
            kick_back = -rk * (8.5 if is_heavy_kick else (5.2 if is_pistol_arch else 6.4)) + sec_x
            kick_up = rk * (2.6 if is_heavy_kick else (2.2 if is_pistol_arch else 1.5)) + sec_z
            pitch_kick = rk * (11.5 if is_pistol_arch else (9.5 if is_heavy_kick else 5.8)) + sec_pitch

            final_loc = unreal.Vector(
                bx + kick_back + rl_loc[0] + cant_loc[0] + insp_loc[0],
                by + shake_x * stab + vib_y + rl_loc[1] + fig8_y + sway_y_off * 0.35 + cant_loc[1] + insp_loc[1],
                bz + dip_z + kick_up + shake_z * stab + vib_z + rl_loc[2] + fig8_z + idle_z + cant_loc[2] + insp_loc[2],
            )
            final_rot = unreal.Rotator(
                roll=br_r + self.recoil_roll * stab + sec_roll + rl_rot[0] + fig8_roll + sway_y_off * 0.6 + cant_rot[0] + insp_rot[0],
                pitch=br_p + pitch_kick + rl_rot[1] + fig8_pitch + sway_p_off + cant_rot[1] + insp_rot[1],
                yaw=br_y + rl_rot[2] + sway_y_off + cant_rot[2] + insp_rot[2],
            )
            hide_for_scope = (is_scope and ads_a > 0.76)
            if self.comp_fp_gun:
                gmr_a = spec.get("mesh_rot", (0.0, 0.0, 0.0))
                gmo_a = spec.get("mesh_offset", (0.0, 0.0, 0.0))
                gfs_a = spec["fp_scale"]
                g_off_a = unreal.MathLibrary.greater_greater_vector_rotator(unreal.Vector(gmo_a[0] * gfs_a[0], gmo_a[1] * gfs_a[1], gmo_a[2] * gfs_a[2]), final_rot)
                g_rot_a = unreal.Rotator(roll=final_rot.roll + gmr_a[0], pitch=final_rot.pitch + gmr_a[1], yaw=final_rot.yaw + gmr_a[2])
                self.comp_fp_gun.set_relative_location(unreal.Vector(final_loc.x + g_off_a.x, final_loc.y + g_off_a.y, final_loc.z + g_off_a.z), False, False)
                self.comp_fp_gun.set_relative_rotation(g_rot_a, False, False)
                self.comp_fp_gun.set_visibility(not hide_for_scope, True)
                self.comp_fp_gun.set_hidden_in_game(hide_for_scope, True)
            if self.comp_fp_arms:
                self.comp_fp_arms.set_relative_location(final_loc, False, False)
                self.comp_fp_arms.set_relative_rotation(final_rot, False, False)
                self.comp_fp_arms.set_visibility(not hide_for_scope, False)
                self.comp_fp_arms.set_hidden_in_game(hide_for_scope, False)

            # Cero cargador suelto flotando en el aire durante la recarga!
            if self._is_live_comp(self.comp_reload_mag):
                self.comp_reload_mag.set_visibility(False, True)
                self.comp_reload_mag.set_hidden_in_game(True, True)

    def _get_menu_entries(self, state):
        if state == "MAIN_MENU":
            return [
                ("Btn_Play", lambda: self.start_from_main_menu()),
                ("Btn_Settings", lambda: self.open_settings("MAIN_MENU")),
                ("Btn_Quit", lambda: self.quit_game()),
            ]
        elif state == "PAUSED":
            return [
                ("Btn_Resume", lambda: self.set_game_state("PLAYING")),
                ("Btn_PauseSettings", lambda: self.open_settings("PAUSED")),
                ("Btn_Restart", lambda: self.restart_match()),
                ("Btn_PauseMainMenu", lambda: self.return_to_main_menu()),
            ]
        elif state == "SETTINGS":
            return [
                ("Btn_QualityCycle", lambda: self.cycle_quality()),
                ("Btn_VolumeCycle", lambda: self.cycle_volume()),
                ("Btn_SensCycle", lambda: self.cycle_sensitivity()),
                ("Btn_BackSettings", lambda: self.set_game_state(self.prev_state_before_settings)),
            ]
        elif state == "GAME_OVER":
            return [
                ("Btn_GORetry", lambda: self.restart_match()),
                ("Btn_GOMainMenu", lambda: self.return_to_main_menu()),
                ("Btn_GOQuit", lambda: self.quit_game()),
            ]
        elif state == "VICTORY":
            return [
                ("Btn_VicReplay", lambda: self.restart_match()),
                ("Btn_VicMainMenu", lambda: self.return_to_main_menu()),
            ]
        return []

    def _refresh_menu_gamepad_focus(self):
        """Resalta visualmente el boton actualmente seleccionado con control en el menu activo."""
        entries = self._get_menu_entries(self.state)
        if not entries:
            return
        self.menu_sel_idx = max(0, min(len(entries) - 1, int(getattr(self, "menu_sel_idx", 0))))
        for idx, (bname, _) in enumerate(entries):
            btn = self.menu_refs.get(bname)
            if not btn:
                continue
            is_sel = (idx == self.menu_sel_idx)
            try:
                if is_sel:
                    btn.set_render_scale(unreal.Vector2D(1.05, 1.05))
                    btn.set_color_and_opacity(unreal.LinearColor(1.0, 0.92, 0.52, 1.0))
                else:
                    btn.set_render_scale(unreal.Vector2D(1.0, 1.0))
                    btn.set_color_and_opacity(unreal.LinearColor(0.86, 0.90, 0.95, 0.90))
            except Exception:
                pass

    def _handle_menu_hotkeys(self, pc, dt=0.016):
        """Navegacion completa de todos los menus con Control (Cruceta/Stick Izq + A/X + B/O) y Teclado."""
        entries = self._get_menu_entries(self.state)
        self.menu_nav_cooldown = max(0.0, float(getattr(self, "menu_nav_cooldown", 0.0)) - dt)

        if entries:
            move_dir = 0
            if pc.was_input_key_just_pressed(GP_DPAD_UP):
                move_dir = -1
            elif pc.was_input_key_just_pressed(GP_DPAD_DOWN):
                move_dir = 1
            elif self.menu_nav_cooldown <= 0.0:
                try:
                    ly_m = float(pc.get_input_analog_key_state(GP_LY))
                except Exception:
                    ly_m = 0.0
                if ly_m > 0.48:
                    move_dir = -1
                    self.menu_nav_cooldown = 0.22
                elif ly_m < -0.48:
                    move_dir = 1
                    self.menu_nav_cooldown = 0.22

            if move_dir != 0:
                self._using_gamepad = True
                self.menu_sel_idx = (int(getattr(self, "menu_sel_idx", 0)) + move_dir) % len(entries)
                self._refresh_menu_gamepad_focus()
                world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
                if world:
                    self.play_sfx(world, "SFX_UI_Click", vol_mult=0.65, pitch=1.12)
                return

            # Confirmar opcion resaltada con A (Xbox) / X (PlayStation) o Enter
            if pc.was_input_key_just_pressed(GP_A) or pc.was_input_key_just_pressed(KEY_ENTER):
                if pc.was_input_key_just_pressed(GP_A):
                    self._using_gamepad = True
                idx = max(0, min(len(entries) - 1, int(getattr(self, "menu_sel_idx", 0))))
                entries[idx][1]()
                return

            # En Ajustes: D-Pad Izq/Der o Stick Izq/Der tambien cambian el ajuste seleccionado
            if self.state == "SETTINGS":
                lr_hit = pc.was_input_key_just_pressed(GP_DPAD_LEFT) or pc.was_input_key_just_pressed(GP_DPAD_RIGHT)
                if (not lr_hit) and self.menu_nav_cooldown <= 0.0:
                    try:
                        lx_m = float(pc.get_input_analog_key_state(GP_LX))
                    except Exception:
                        lx_m = 0.0
                    if abs(lx_m) > 0.55:
                        lr_hit = True
                        self.menu_nav_cooldown = 0.24
                if lr_hit and int(getattr(self, "menu_sel_idx", 0)) in (0, 1, 2):
                    entries[int(self.menu_sel_idx)][1]()
                    return

        # Boton B (Xbox) / Circulo (PlayStation) para volver o reanudar
        if pc.was_input_key_just_pressed(GP_B):
            self._using_gamepad = True
            if self.state == "PAUSED":
                self.set_game_state("PLAYING")
            elif self.state == "SETTINGS":
                self.set_game_state(self.prev_state_before_settings)
            elif self.state in ("GAME_OVER", "VICTORY"):
                self.return_to_main_menu()
            elif self.state == "MAIN_MENU":
                self.quit_game()
            return

        # Atajos rapidos de teclado y botones secundarios
        if self.state == "MAIN_MENU":
            if pc.was_input_key_just_pressed(GP_START):
                self.start_from_main_menu()
            elif pc.was_input_key_just_pressed(KEY_C) or pc.was_input_key_just_pressed(GP_Y):
                self.open_settings("MAIN_MENU")
            elif pc.was_input_key_just_pressed(KEY_Q):
                self.quit_game()
        elif self.state == "SETTINGS":
            if pc.was_input_key_just_pressed(KEY_F1) or pc.was_input_key_just_pressed(GP_X):
                self.cycle_quality()
            elif pc.was_input_key_just_pressed(KEY_F2) or pc.was_input_key_just_pressed(GP_Y):
                self.cycle_volume()
            elif pc.was_input_key_just_pressed(GP_LB) or pc.was_input_key_just_pressed(GP_RB):
                self.cycle_sensitivity()
            elif pc.was_input_key_just_pressed(KEY_B):
                self.set_game_state(self.prev_state_before_settings)
        elif self.state == "PAUSED":
            if pc.was_input_key_just_pressed(KEY_C) or pc.was_input_key_just_pressed(GP_Y):
                self.open_settings("PAUSED")
            elif pc.was_input_key_just_pressed(KEY_K) or pc.was_input_key_just_pressed(GP_X):
                self.restart_match()
        elif self.state in ("GAME_OVER", "VICTORY"):
            if pc.was_input_key_just_pressed(KEY_R):
                self.restart_match()
            elif pc.was_input_key_just_pressed(KEY_Q):
                self.return_to_main_menu()

    # =========================================================================
    # CAJA MILITAR DEL ARMERO (TAPA ANIMADA + ELECCION DE RANURA EN MANO)
    # =========================================================================
    def _start_locker_spin(self, world, l_info):
        self.locker_uses_in_room += 1
        self.locker_state = "SPINNING"
        self.locker_timer = 2.20
        self.locker_spin_tick = 0.06
        self.locker_spin_idx = 0
        self.locker_pop_scale = 0.72
        self.locker_active_info = l_info

        owned = {self.slots[1]["id"], self.slots[2]["id"]}
        candidates = [w for w in LOCKER_POOL if w not in owned] or LOCKER_POOL
        self.locker_offered_weapon = random.choice(candidates)
        self.play_sfx(world, "SFX_Locker_Jingle", vol_mult=1.0, pitch=1.0)

        if self.locker_display_actor and l_info:
            l_loc = l_info["actor"].get_actor_location()
            self.locker_display_actor.set_actor_location_and_rotation(
                unreal.Vector(l_loc.x, l_loc.y, 42.0),
                unreal.Rotator(roll=-5.0, pitch=8.0, yaw=0.0),
                False, True
            )
            self.locker_display_actor.set_actor_scale3d(unreal.Vector(0.72, 0.72, 0.72))
            self.locker_display_actor.set_actor_hidden_in_game(False)
            self._set_locker_display_mesh(LOCKER_POOL[0])

    def _set_locker_display_mesh(self, weapon_id):
        if not self.locker_display_actor:
            return
        w_spec = WEAPONS_DB.get(weapon_id)
        if not w_spec:
            return
        mp = w_spec["mesh_path"]
        self.locker_display_scale_mult = float(w_spec.get("mesh_scale", 1.0))
        sm = self.mesh_cache.get(mp) or unreal.load_object(None, mp) or unreal.load_asset(mp.split(".")[0])
        if sm:
            self.mesh_cache[mp] = sm
            smc = self.locker_display_actor.get_editor_property("static_mesh_component")
            if smc:
                smc.set_static_mesh(sm)

    def _update_mystery_box(self, world, pc, pawn, dt):
        # Animar las tapas de todas las cajas militares a 86 deg verticales limpios (sin chocar jamas con muros ni vigas traseras!)
        for l_info in self.lockers:
            is_open = (self.locker_state != "IDLE" and l_info is self.locker_active_info)
            target_pitch = 86.0 if is_open else 0.0
            cur = l_info["lid_angle"]
            if abs(cur - target_pitch) > 0.2:
                step = dt * 280.0
                if cur > target_pitch:
                    cur = max(target_pitch, cur - step)
                else:
                    cur = min(target_pitch, cur + step)
                l_info["lid_angle"] = cur
                if l_info["lid"]:
                    l_info["lid"].set_relative_rotation(unreal.Rotator(roll=0.0, pitch=cur, yaw=0.0), False, False)
            if l_info["light"]:
                if is_open and self.locker_state == "OFFERING" and self.locker_offered_weapon:
                    wid_l = self.locker_offered_weapon
                    if wid_l in ("RayGun", "Railgun", "PlasmaRifle", "GaussGatling"):
                        l_col = unreal.LinearColor(0.18, 0.88, 1.0, 1.0)
                    elif wid_l in ("RocketLauncher", "Minigun", "HeavySniper", "GrenadeLauncher", "Crossbow", "LMG"):
                        l_col = unreal.LinearColor(1.0, 0.48, 0.14, 1.0)
                    elif wid_l in ("AA12", "CombatShotgun", "SCAR_H", "AK47", "VectorSMG", "BurstRifle", "TacticalCarbine", "SniperDMR", "DesertEagle"):
                        l_col = unreal.LinearColor(0.20, 0.96, 0.54, 1.0)
                    else:
                        l_col = unreal.LinearColor(1.0, 0.82, 0.30, 1.0)
                    l_info["light"].set_light_color(l_col, True)
                    l_info["light"].set_intensity(2500.0 + 450.0 * math.sin(self.anim_clock * 6.0))
                elif is_open:
                    l_info["light"].set_light_color(unreal.LinearColor(1.0, 0.82, 0.28, 1.0), True)
                    l_info["light"].set_intensity(2300.0)
                else:
                    l_info["light"].set_light_color(unreal.LinearColor(1.0, 0.78, 0.28, 1.0), True)
                    l_info["light"].set_intensity(850.0)

        if self.locker_state == "IDLE":
            return False

        pop_cur = float(getattr(self, "locker_pop_scale", 1.0))
        pop_tgt = 1.02 if self.locker_state == "SPINNING" else 1.12
        pop_cur += (pop_tgt - pop_cur) * min(1.0, dt * 14.0)
        self.locker_pop_scale = pop_cur

        if self.locker_state == "SPINNING":
            self.locker_timer -= dt
            self.locker_spin_tick -= dt
            progress = max(0.0, min(1.0, 1.0 - (self.locker_timer / 2.20)))
            ease_up = 1.0 - (1.0 - progress) ** 2.2

            if self.locker_display_actor and self.locker_active_info:
                l_loc = self.locker_active_info["actor"].get_actor_location()
                # Sube desde adentro de la caja (Z=42) hasta Z=92 (justo debajo del letrero de pared, sin taparlo!)
                cur_z = 42.0 + ease_up * 50.0
                cur_yaw = (self.anim_clock * (340.0 - 160.0 * progress)) % 360.0
                self.locker_display_actor.set_actor_location_and_rotation(
                    unreal.Vector(l_loc.x + 8.0 * ease_up, l_loc.y, cur_z),
                    unreal.Rotator(roll=-5.0, pitch=8.0, yaw=cur_yaw),
                    False, True
                )
                sc_l = pop_cur * float(getattr(self, "locker_display_scale_mult", 1.0))
                self.locker_display_actor.set_actor_scale3d(unreal.Vector(sc_l, sc_l, sc_l))

            if self.locker_spin_tick <= 0.0:
                # Ruleta desacelerando con suspenso estilo clasico!
                self.locker_spin_tick = 0.065 + 0.21 * (progress ** 2.1)
                self.locker_spin_idx = (self.locker_spin_idx + 1) % len(LOCKER_POOL)
                self.locker_pop_scale = 1.20
                self._set_locker_display_mesh(LOCKER_POOL[self.locker_spin_idx])
                self.play_sfx(world, "SFX_UI_Click", vol_mult=0.22, pitch=0.88 + 0.05 * (self.locker_spin_idx % 9))

            if self.locker_timer <= 0.0:
                self.locker_state = "OFFERING"
                self.locker_timer = 10.0
                self.locker_pop_scale = 1.34
                self._set_locker_display_mesh(self.locker_offered_weapon)
                self.play_sfx(world, "SFX_Pickup", pitch=1.18)
            return True

        if self.locker_state == "OFFERING":
            self.locker_timer -= dt
            if self.locker_display_actor and self.locker_active_info:
                l_loc = self.locker_active_info["actor"].get_actor_location()
                bob_z = 93.0 + math.sin(self.anim_clock * 3.8) * 5.0
                cur_yaw = (self.anim_clock * 85.0) % 360.0
                self.locker_display_actor.set_actor_location_and_rotation(
                    unreal.Vector(l_loc.x + 10.0, l_loc.y, bob_z),
                    unreal.Rotator(roll=-4.0, pitch=7.5 + math.sin(self.anim_clock * 2.5) * 2.5, yaw=cur_yaw),
                    False, True
                )
                sc_l = pop_cur * float(getattr(self, "locker_display_scale_mult", 1.0))
                self.locker_display_actor.set_actor_scale3d(unreal.Vector(sc_l, sc_l, sc_l))

            if pc.was_input_key_just_pressed(KEY_E) or pc.was_input_key_just_pressed(GP_X):
                self._accept_locker_offer(world, pawn)
                return True

            if pc.was_input_key_just_pressed(KEY_X) or pc.was_input_key_just_pressed(GP_B) or self.locker_timer <= 0.0:
                self.play_sfx(world, "SFX_UI_Click", pitch=0.65)
                self.show_banner("Caja cerrada", 1.2)
                self._close_locker_box()
                return True
        return True

    def _accept_locker_offer(self, world, pawn):
        """Equipa el arma sorteada en la ranura actualmente en mano (active_slot) y descarta la reemplazada."""
        if not self.locker_offered_weapon:
            return
        new_w = self.locker_offered_weapon
        target_slot = self.active_slot
        replaced_name = WEAPONS_DB[self.slots[target_slot]["id"]]["name"]
        self.slots[target_slot] = {
            "id": new_w,
            "mag": WEAPONS_DB[new_w]["mag_size"],
            "reserve": WEAPONS_DB[new_w]["reserve_max"],
            "upgraded": False,
        }
        self.is_reloading = False
        self.equip_anim_timer = 0.28
        if pawn:
            self._update_player_weapon_visuals(pawn)
        if world:
            self.play_sfx(world, "SFX_Pickup", pitch=1.0)
            self.play_sfx(world, "SFX_Reload", pitch=1.0)
        self.show_banner(f"[{target_slot}] {WEAPONS_DB[new_w]['name']} equipada (soltaste {replaced_name})", 1.8)
        self._close_locker_box()

    # =========================================================================
    # COMBATE POR RAYCAST FISICO SIN AUTOAPUNTADO + HEADSHOTS
    # =========================================================================
    # #########################################################################
    #  [SECCION 11] HITBOXES CALIBRADAS POR ARQUETIPO (_enemy_head_and_body_volumes)
    #  Devuelve esfera de cabeza y capsula de cuerpo 1:1 para:
    #  Jefe (310cm), Gordos/Mutant (216cm), Enanos Goblin (152cm), Perros y Crawlers.
    # #########################################################################
    def _enemy_head_and_body_volumes(self, e_act, e_data):
        loc = e_act.get_actor_location()
        fwd = e_act.get_actor_forward_vector()
        if e_data.get("is_boss"):
            z_feet = loc.z - 150.0
            head_c = unreal.Vector(loc.x + fwd.x * 8.0, loc.y + fwd.y * 8.0, z_feet + 278.0)
            body_p0 = unreal.Vector(loc.x, loc.y, z_feet + 35.0)
            body_p1 = unreal.Vector(loc.x, loc.y, z_feet + 235.0)
            return head_c, 34.0, body_p0, body_p1, 64.0
        elif e_data.get("is_beast"):
            z_feet = loc.z - 88.0
            head_c = unreal.Vector(loc.x + fwd.x * 44.0, loc.y + fwd.y * 44.0, z_feet + 68.0)
            body_p0 = unreal.Vector(loc.x - fwd.x * 44.0, loc.y - fwd.y * 44.0, z_feet + 36.0)
            body_p1 = unreal.Vector(loc.x + fwd.x * 36.0, loc.y + fwd.y * 36.0, z_feet + 56.0)
            return head_c, 25.0, body_p0, body_p1, 35.0
        elif e_data.get("walk_anim_key") == "walk_crawl" and not e_data.get("is_beast"):
            # Hitbox baja a ras del suelo para zombis que se arrastran!
            z_feet = loc.z - float(e_data.get("base_z", 88.0))
            head_c = unreal.Vector(loc.x + fwd.x * 42.0, loc.y + fwd.y * 42.0, z_feet + 34.0)
            body_p0 = unreal.Vector(loc.x - fwd.x * 52.0, loc.y - fwd.y * 52.0, z_feet + 20.0)
            body_p1 = unreal.Vector(loc.x + fwd.x * 32.0, loc.y + fwd.y * 32.0, z_feet + 28.0)
            return head_c, 24.0, body_p0, body_p1, 30.0
        elif e_data.get("variant") == "fat":
            z_feet = loc.z - 92.0
            is_mut = (e_data.get("mixamo_role") == "fat_mutant")
            head_c = unreal.Vector(loc.x + fwd.x * (24.0 if is_mut else 16.0), loc.y + fwd.y * (24.0 if is_mut else 16.0), z_feet + (192.0 if is_mut else 188.0))
            body_p0 = unreal.Vector(loc.x + fwd.x * 6.0, loc.y + fwd.y * 6.0, z_feet + 28.0)
            body_p1 = unreal.Vector(loc.x + fwd.x * 16.0, loc.y + fwd.y * 16.0, z_feet + 164.0)
            return head_c, 29.0, body_p0, body_p1, 56.0
        elif e_data.get("variant") == "dwarf":
            # Nuevo Goblin Enano de 152cm de altura real!
            z_feet = loc.z - 56.0
            head_c = unreal.Vector(loc.x + fwd.x * 14.0, loc.y + fwd.y * 14.0, z_feet + 136.0)
            body_p0 = unreal.Vector(loc.x, loc.y, z_feet + 18.0)
            body_p1 = unreal.Vector(loc.x + fwd.x * 8.0, loc.y + fwd.y * 8.0, z_feet + 112.0)
            return head_c, 23.0, body_p0, body_p1, 28.0
        elif e_data.get("sub_arch") == "guard":
            z_feet = loc.z - 88.0
            head_c = unreal.Vector(loc.x + fwd.x * 24.0, loc.y + fwd.y * 24.0, z_feet + 158.0)
            body_p0 = unreal.Vector(loc.x, loc.y, z_feet + 22.0)
            body_p1 = unreal.Vector(loc.x + fwd.x * 14.0, loc.y + fwd.y * 14.0, z_feet + 136.0)
            return head_c, 23.0, body_p0, body_p1, 32.0
        else:
            z_feet = loc.z - 88.0
            head_c = unreal.Vector(loc.x + fwd.x * 16.0, loc.y + fwd.y * 16.0, z_feet + 164.0)
            body_p0 = unreal.Vector(loc.x, loc.y, z_feet + 22.0)
            body_p1 = unreal.Vector(loc.x + fwd.x * 10.0, loc.y + fwd.y * 10.0, z_feet + 138.0)
            return head_c, 23.0, body_p0, body_p1, 30.0

    def _spawn_bullet_tracer_3d(self, start_pos, end_pos, color_rgb, is_heavy=False):
        """Lanza un proyectil/trazadora 3D real SM_FX_BulletTracer (punta de cobre + estela luminosa) a velocidad supersonica!"""
        busy = {t["actor"] for t in self.active_tracers}
        act = None
        for cand in self.pool_tracers:
            if cand and unreal.SystemLibrary.is_valid(cand) and cand not in busy:
                act = cand
                break
        if not act:
            return
        diff = end_pos - start_pos
        dist = diff.length()
        if dist < 25.0:
            return
        dir_v = diff / dist
        rot = unreal.MathLibrary.find_look_at_rotation(start_pos, end_pos)
        spd = 13800.0 if is_heavy else 11200.0
        seg_len = min(dist * 0.55, 220.0 if is_heavy else 145.0)
        thick = 1.45 if is_heavy else 0.95
        dmi = self.tracer_dmi_map.get(act)
        if dmi:
            try:
                dmi.set_vector_parameter_value("EmissiveColor", unreal.LinearColor(color_rgb[0] * 4.5, color_rgb[1] * 4.5, color_rgb[2] * 4.5, 1.0))
                dmi.set_vector_parameter_value("BaseColor", unreal.LinearColor(color_rgb[0], color_rgb[1], color_rgb[2], 1.0))
            except Exception:
                pass
        init_pos = start_pos + dir_v * (seg_len * 0.45)
        act.set_actor_location_and_rotation(init_pos, rot, False, True)
        act.set_actor_scale3d(unreal.Vector(seg_len / 100.0, thick, thick))
        act.set_actor_hidden_in_game(False)
        self.active_tracers.append({
            "actor": act,
            "pos": init_pos,
            "dir": dir_v,
            "rot": rot,
            "speed": spd,
            "rem_dist": max(10.0, dist - seg_len * 0.55),
            "seg_len": seg_len,
            "thick": thick,
        })

    def _spawn_shell_casing_3d(self, cam_loc, fwd, right, up, is_heavy=False, is_shotgun=False):
        """Expulsa un casquillo real 3D (laton SM_FX_BrassCasing o cartucho rojo 12G SM_FX_ShotgunShell) girando con rebote en piso!"""
        busy = {s["actor"] for s in self.active_shells}
        act = None
        for cand in self.pool_shells:
            if cand and unreal.SystemLibrary.is_valid(cand) and cand not in busy:
                act = cand
                break
        if not act:
            return
        mesh_p = "/Game/Models/SM_FX_ShotgunShell.SM_FX_ShotgunShell" if is_shotgun else "/Game/Models/SM_FX_BrassCasing.SM_FX_BrassCasing"
        sm_c = self.mesh_cache.get(mesh_p) or unreal.load_object(None, mesh_p)
        if sm_c:
            self.mesh_cache[mesh_p] = sm_c
            try:
                smc_s = act.get_editor_property("static_mesh_component")
                if smc_s:
                    smc_s.set_static_mesh(sm_c)
            except Exception:
                pass
        ej_pos = cam_loc + fwd * 32.0 + right * (17.5 * (1.0 - 0.35 * self.ads_alpha)) - up * (10.5 - 2.5 * self.ads_alpha)
        vel = right * random.uniform(145.0, 225.0) + up * random.uniform(115.0, 180.0) + fwd * random.uniform(-30.0, 50.0)
        sc = 1.18 if is_shotgun else (1.28 if is_heavy else 1.05)
        act.set_actor_location_and_rotation(ej_pos, unreal.Rotator(random.uniform(0, 360), random.uniform(0, 360), random.uniform(0, 360)), False, True)
        act.set_actor_scale3d(unreal.Vector(sc, sc, sc))
        act.set_actor_hidden_in_game(False)
        self.active_shells.append({
            "actor": act,
            "pos": ej_pos,
            "vel": vel,
            "spin": (random.uniform(460.0, 820.0), random.uniform(400.0, 720.0), random.uniform(340.0, 660.0)),
            "life": 0.92,
        })

    def _spawn_impact_burst_3d(self, hit_pos, shot_dir, is_blood=True, scale_mult=1.0):
        """Desactivado a peticion del jugador: cero efectos solidos de impacto/mercurio al disparar!"""
        return

    def _update_ballistic_fx(self, dt):
        if self.active_tracers:
            rem_t = []
            for tr in self.active_tracers:
                act = tr["actor"]
                if not act or not unreal.SystemLibrary.is_valid(act):
                    continue
                step = tr["speed"] * dt
                tr["rem_dist"] -= step
                if tr["rem_dist"] <= 0.0:
                    self._hide_pooled_actor(act, 93)
                    continue
                tr["pos"] = tr["pos"] + tr["dir"] * step
                act.set_actor_location(tr["pos"], False, False)
                rem_t.append(tr)
            self.active_tracers = rem_t

        if self.active_shells:
            rem_s = []
            for sh in self.active_shells:
                act = sh["actor"]
                sh["life"] -= dt
                if not act or not unreal.SystemLibrary.is_valid(act) or sh["life"] <= 0.0:
                    self._hide_pooled_actor(act, 94)
                    continue
                sh["vel"] = unreal.Vector(sh["vel"].x, sh["vel"].y, sh["vel"].z - 960.0 * dt)
                sh["pos"] = sh["pos"] + sh["vel"] * dt
                if sh["pos"].z < 4.5:
                    sh["pos"].z = 4.5
                    sh["vel"] = unreal.Vector(sh["vel"].x * 0.52, sh["vel"].y * 0.52, abs(sh["vel"].z) * 0.36)
                    sh["spin"] = (sh["spin"][0] * 0.55, sh["spin"][1] * 0.55, sh["spin"][2] * 0.55)
                r_cur = act.get_actor_rotation()
                sp = sh["spin"]
                act.set_actor_location_and_rotation(
                    sh["pos"],
                    unreal.Rotator(
                        roll=(r_cur.roll + sp[0] * dt) % 360.0,
                        pitch=(r_cur.pitch + sp[1] * dt) % 360.0,
                        yaw=(r_cur.yaw + sp[2] * dt) % 360.0,
                    ),
                    False, False
                )
                rem_s.append(sh)
            self.active_shells = rem_s

        if self.active_impacts:
            rem_i = []
            for im in self.active_impacts:
                act = im["actor"]
                im["timer"] -= dt
                if not act or not unreal.SystemLibrary.is_valid(act) or im["timer"] <= 0.0:
                    self._hide_pooled_actor(act, 95)
                    continue
                u = 1.0 - (im["timer"] / max(0.02, im["dur"]))
                sc = im["max_sc"] * math.sin(min(1.0, u * 1.35) * (math.pi * 0.5)) * (1.0 - 0.35 * u)
                act.set_actor_scale3d(unreal.Vector(max(0.05, sc), max(0.05, sc), max(0.05, sc)))
                rem_i.append(im)
            self.active_impacts = rem_i

    # =========================================================================
    # FASE 3: DECALS PERSISTENTES, HUMO VOLUMETRICO, GORE Y NUMEROS DE DAÑO 3D
    # =========================================================================
    def _trigger_sector_intro_card(self, room_idx):
        rc = ROOMS_CONFIG.get(room_idx, ROOMS_CONFIG[1])
        pp = ROOM_PPV_PROFILES.get(room_idx, ROOM_PPV_PROFILES[1])
        self.sector_intro_title = rc.get("display_name", f"SECTOR {room_idx}")
        self.sector_intro_sub = pp.get("sub", "")
        self.sector_intro_timer = self.sector_intro_dur

    def _spawn_bullet_hole_decal(self, hit_pos, hit_normal):
        return

    def _spawn_blood_pool_decal(self, death_loc):
        return

    def _spawn_scorch_decal(self, center_pos, radius=300.0):
        return

    def _spawn_smoke_puff_3d(self, pos, vel, start_sc=0.32, end_sc=1.35, dur=0.72):
        return

    def _spawn_gore_burst_3d(self, head_pos, shot_dir):
        return

    def _spawn_floating_dmg_num(self, hit_pos, dmg_val, is_hs=False):
        if not self.pool_dmg_nums:
            return
        busy = {dn["actor"] for dn in self.active_dmg_nums}
        act = None
        for cand in self.pool_dmg_nums:
            if cand and unreal.SystemLibrary.is_valid(cand) and cand not in busy:
                act = cand
                break
        if not act and self.active_dmg_nums:
            oldest = self.active_dmg_nums.pop(0)
            act = oldest.get("actor")
        if not act:
            return
        trc = act.get_editor_property("text_render")
        if trc:
            val_i = max(1, int(round(dmg_val)))
            txt_s = f"* {val_i} CRIT!" if is_hs else f"-{val_i}"
            trc.set_text(unreal.Text(txt_s))
            trc.set_editor_property("world_size", 26.0 if is_hs else 18.5)
            col = unreal.Color(r=255, g=214, b=46, a=255) if is_hs else unreal.Color(r=245, g=250, b=255, a=255)
            try:
                trc.set_text_render_color(col)
            except Exception:
                pass
        start_p = unreal.Vector(
            hit_pos.x + random.uniform(-14.0, 14.0),
            hit_pos.y + random.uniform(-14.0, 14.0),
            hit_pos.z + (22.0 if is_hs else 12.0),
        )
        act.set_actor_location(start_p, False, True)
        act.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
        act.set_actor_hidden_in_game(False)
        self.active_dmg_nums.append({
            "actor": act,
            "pos": start_p,
            "vz": 96.0 if is_hs else 72.0,
            "timer": 0.68 if is_hs else 0.52,
            "dur": 0.68 if is_hs else 0.52,
        })

    def _update_phase3_world_vfx(self, world, pc, pawn, dt):
        # 1. Charcos de sangre expandiendose suavemente en el suelo
        if self.active_blood_pools:
            rem_bp = []
            for bp in self.active_blood_pools:
                act = bp["actor"]
                if not act or not unreal.SystemLibrary.is_valid(act):
                    continue
                bp["cur_sc"] += (bp["max_sc"] - bp["cur_sc"]) * min(1.0, dt * 3.8)
                act.set_actor_scale3d(unreal.Vector(bp["cur_sc"], bp["cur_sc"], 1.0))
                if abs(bp["max_sc"] - bp["cur_sc"]) > 0.015:
                    rem_bp.append(bp)
            self.active_blood_pools = rem_bp

        # 2. Volutas volumetricas de humo de canon, polvo de brechas y vapor a presion
        if self.active_smoke_puffs:
            rem_sm = []
            for sp in self.active_smoke_puffs:
                act = sp["actor"]
                sp["timer"] -= dt
                if not act or not unreal.SystemLibrary.is_valid(act) or sp["timer"] <= 0.0:
                    self._hide_pooled_actor(act, 100)
                    continue
                u = 1.0 - (sp["timer"] / max(0.05, sp["dur"]))
                sp["pos"] = sp["pos"] + sp["vel"] * dt
                sp["vel"] = sp["vel"] * max(0.0, 1.0 - dt * 2.4)
                fade = math.sin(min(1.0, u * 1.15) * math.pi) if u > 0.55 else math.sin(u * math.pi * 0.9) + 0.25
                sc = (sp["start_sc"] + (sp["end_sc"] - sp["start_sc"]) * u) * max(0.08, min(1.15, fade))
                r_cur = act.get_actor_rotation()
                act.set_actor_location_and_rotation(
                    sp["pos"],
                    unreal.Rotator(roll=r_cur.roll, pitch=r_cur.pitch, yaw=(r_cur.yaw + sp["spin"] * dt) % 360.0),
                    False, False
                )
                act.set_actor_scale3d(unreal.Vector(sc, sc, sc * 0.85))
                rem_sm.append(sp)
            self.active_smoke_puffs = rem_sm

        # 3. Fragmentos viscerales/craneales por Headshot mortal (con rebote en el piso)
        if self.active_gore_chunks:
            rem_gc = []
            for gc in self.active_gore_chunks:
                act = gc["actor"]
                gc["life"] -= dt
                if not act or not unreal.SystemLibrary.is_valid(act) or gc["life"] <= 0.0:
                    self._hide_pooled_actor(act, 101)
                    continue
                gc["vel"] = unreal.Vector(gc["vel"].x, gc["vel"].y, gc["vel"].z - 980.0 * dt)
                npos = gc["pos"] + gc["vel"] * dt
                if npos.z < 6.0:
                    npos.z = 6.0
                    gc["vel"] = unreal.Vector(gc["vel"].x * 0.55, gc["vel"].y * 0.55, abs(gc["vel"].z) * 0.35)
                gc["pos"] = npos
                r_c = act.get_actor_rotation()
                sp_g = gc["spin"]
                act.set_actor_location_and_rotation(
                    npos,
                    unreal.Rotator(roll=(r_c.roll + sp_g[0] * dt) % 360.0, pitch=(r_c.pitch + sp_g[1] * dt) % 360.0, yaw=(r_c.yaw + sp_g[2] * dt) % 360.0),
                    False, False
                )
                if gc["life"] < 0.22:
                    f_sc = max(0.08, gc["life"] / 0.22)
                    act.set_actor_scale3d(unreal.Vector(f_sc, f_sc, f_sc))
                rem_gc.append(gc)
            self.active_gore_chunks = rem_gc

        # 4. Numeros de daño flotantes 3D orientados hacia la camara del jugador!
        if self.active_dmg_nums:
            cam_loc = pc.player_camera_manager.get_camera_location() if pc else unreal.Vector(0, 0, 160)
            rem_dn = []
            for dn in self.active_dmg_nums:
                act = dn["actor"]
                dn["timer"] -= dt
                if not act or not unreal.SystemLibrary.is_valid(act) or dn["timer"] <= 0.0:
                    self._hide_pooled_actor(act, 102)
                    continue
                dn["pos"] = unreal.Vector(dn["pos"].x, dn["pos"].y, dn["pos"].z + dn["vz"] * dt)
                dn["vz"] *= max(0.0, 1.0 - dt * 3.2)
                look_r = unreal.MathLibrary.find_look_at_rotation(dn["pos"], cam_loc)
                u_d = 1.0 - (dn["timer"] / max(0.05, dn["dur"]))
                pop_sc = (1.0 + 0.28 * math.sin(min(1.0, u_d * 3.5) * math.pi)) * (1.0 if u_d < 0.72 else max(0.15, (1.0 - u_d) / 0.28))
                act.set_actor_location_and_rotation(dn["pos"], unreal.Rotator(0.0, look_r.pitch * 0.35, look_r.yaw), False, False)
                act.set_actor_scale3d(unreal.Vector(pop_sc, pop_sc, pop_sc))
                rem_dn.append(dn)
            self.active_dmg_nums = rem_dn

        # 5. Brasas incandescentes ascendentes en Sala 5 + Chispas de techo y Vapor de tuberias en el sector actual!
        if self.current_room == 5 and self.ambient_embers:
            for emb in self.ambient_embers:
                ea = emb["actor"]
                if not ea or not unreal.SystemLibrary.is_valid(ea):
                    continue
                emb["z"] += 74.0 * dt
                if emb["z"] > 540.0:
                    emb["z"] = 24.0
                ph_e = self.anim_clock * 1.6 + emb["phase"]
                ex = emb["base_x"] + math.sin(ph_e) * 28.0
                ey = emb["base_y"] + math.cos(ph_e * 0.85) * 28.0
                ea.set_actor_location_and_rotation(
                    unreal.Vector(ex, ey, emb["z"]),
                    unreal.Rotator(0.0, 0.0, (self.anim_clock * 68.0 + emb["phase"] * 50.0) % 360.0),
                    False, False
                )

        self.env_fx_timer -= dt
        if self.env_fx_timer <= 0.0:
            self.env_fx_timer = random.uniform(0.95, 1.85)
            room_sparks = [s["pos"] for s in self.spark_emitters if s["room"] == self.current_room]
            if room_sparks and random.random() < 0.65:
                sp_pos = random.choice(room_sparks)
                self._spawn_impact_burst_3d(sp_pos, unreal.Vector(0.0, 0.0, -1.0), is_blood=False, scale_mult=1.25)
            room_steams = [s["pos"] for s in self.steam_emitters if s["room"] == self.current_room]
            if room_steams:
                st_pos = random.choice(room_steams)
                inward_y = -95.0 if st_pos.y > 0.0 else 95.0
                self._spawn_smoke_puff_3d(st_pos, unreal.Vector(random.uniform(-20.0, 20.0), inward_y, 35.0), start_sc=0.38, end_sc=1.65, dur=0.95)

    def _perform_player_attack(self, world, pc, pawn, sdata, w_spec, is_burst_followup=False):
        is_melee = w_spec["is_melee"]
        w_id = sdata["id"]
        eff_dmg_mult, _, _, eff_fire_rate, eff_rl_t, eff_tracer_col, is_upg = self._effective_weapon_stats(sdata, w_spec)
        self.inspect_timer = 0.0
        if not is_melee:
            if sdata["mag"] <= 0:
                self.burst_shots_left = 0
                if sdata["reserve"] > 0:
                    self._begin_reload(world, w_spec, show_msg=True, reload_dur_override=eff_rl_t)
                else:
                    self.play_sfx(world, "SFX_UI_Click", pitch=0.6)
                    self.show_banner("¡SIN MUNICION! Cambia de arma o recoge Municion", 2.0)
                return
            sdata["mag"] -= 1
            if self.comp_muzzle_light:
                self.comp_muzzle_light.set_light_color(unreal.LinearColor(0.22, 0.90, 1.0, 1.0) if is_upg else unreal.LinearColor(1.0, 0.72, 0.35, 1.0), True)
                self.comp_muzzle_light.set_intensity(680.0 if is_upg else 560.0)
            self.muzzle_flash_timer = 0.042
            if self._is_live_comp(self.comp_muzzle_mesh):
                self.comp_muzzle_mesh.set_visibility(False, True)
                self.comp_muzzle_mesh.set_hidden_in_game(True, True)

        self.play_sfx(world, w_spec["sfx"], pitch=random.uniform(1.04, 1.12) if is_upg else random.uniform(0.94, 1.06))
        if not is_burst_followup:
            self.fire_cooldown = eff_fire_rate
            bc = int(w_spec.get("burst_count", 1))
            if bc > 1 and not is_melee:
                self.burst_shots_left = max(0, bc - 1)
                self.burst_timer = 0.055
        self.recoil_timer = 1.0
        # Impulso fisico al resorte de retroceso FPS + patada de camara recuperable!
        is_heavy_shot = (w_spec["pellets"] > 1) or (w_spec["damage"] >= 80.0)
        self.recoil_pos = min(1.35, self.recoil_pos + (0.78 if is_heavy_shot else 0.46))
        self.recoil_vel = 5.5 if is_heavy_shot else 3.4
        self.recoil_roll = random.uniform(-4.2, 4.2) if is_heavy_shot else random.uniform(-2.0, 2.0)
        if not is_melee and pc:
            kick_p = (0.85 if is_heavy_shot else 0.36) * (1.0 - 0.35 * self.ads_alpha)
            try:
                pc.add_pitch_input(-kick_p * 0.38)
                pc.add_yaw_input(random.uniform(-0.18, 0.18) * (1.0 - 0.45 * self.ads_alpha))
                self.cam_recoil_pitch = min(3.2, self.cam_recoil_pitch + kick_p)
            except Exception:
                pass

        cam_loc = pc.player_camera_manager.get_camera_location()
        cam_rot = pc.player_camera_manager.get_camera_rotation()
        fwd = unreal.MathLibrary.get_forward_vector(cam_rot)
        right = unreal.MathLibrary.get_right_vector(cam_rot)
        up = unreal.MathLibrary.get_up_vector(cam_rot)

        pellets = w_spec["pellets"]
        max_range = w_spec["range"]
        spread_deg = w_spec["spread"] * (0.85 if is_upg else 1.0)
        tc = eff_tracer_col
        muz_right = 15.0 * (1.0 - self.ads_alpha)
        muz_down = 12.5 - 4.0 * self.ads_alpha
        muz_start = cam_loc + fwd * 52.0 + right * muz_right - up * muz_down

        if not is_melee and w_spec.get("reload_style") not in ("energy_vent", "crossbow_draw", "launcher_breech"):
            self._spawn_shell_casing_3d(cam_loc, fwd, right, up, is_heavy=is_heavy_shot, is_shotgun=(pellets > 1))
        if not is_melee and (is_heavy_shot or random.random() < 0.48):
            self._spawn_smoke_puff_3d(
                muz_start + fwd * 10.0,
                fwd * 45.0 + up * 42.0 + right * random.uniform(-14.0, 14.0),
                start_sc=0.18 if not is_heavy_shot else 0.28,
                end_sc=0.68 if not is_heavy_shot else 1.05,
                dur=0.46 if not is_heavy_shot else 0.62,
            )

        hit_any = False
        any_headshot = False
        dmg_accum_by_enemy = {}
        ignore_list = [pawn] + [a for a in self.active_enemies.keys() if a]
        ads_spread_mult = (1.0 - 0.55 * self.ads_alpha) if pellets > 1 else (1.0 - 0.72 * self.ads_alpha)
        move_bloom = (0.35 * self.move_speed_alpha + 0.65 * self.sprint_alpha) * (1.0 - 0.70 * self.ads_alpha)

        for p_idx in range(pellets):
            base_sp = spread_deg if (pellets > 1 or spread_deg > 0.3) else 0.14
            cur_spread = max(0.015, (base_sp + move_bloom) * ads_spread_mult)
            shot_dir = _perturb_dir_deg(fwd, right, up, cur_spread)

            # 1. LineTrace fisico contra mundo/suelo/paredes/pilares/cajas/puertas/props narrativos
            trace_end = cam_loc + shot_dir * max_range
            world_dist = max_range
            world_hit_pos = trace_end
            world_hit_normal = unreal.Vector(0.0, 0.0, 1.0)
            world_blocked = False
            try:
                hit_res = unreal.SystemLibrary.line_trace_single(
                    world, cam_loc, trace_end,
                    unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                    False, ignore_list, unreal.DrawDebugTrace.NONE, True
                )
                if hit_res:
                    ht = hit_res.to_tuple()
                    if ht[0]:  # bBlockingHit
                        world_dist = float(ht[3])
                        world_hit_pos = ht[5]     # ImpactPoint
                        world_hit_normal = ht[6]  # ImpactNormal
                        world_blocked = True
            except Exception:
                pass

            # 2. Interseccion exacta del rayo contra hitboxes de Cabeza y Cuerpo (con soporte pierce_count)
            pierce_max = max(1, int(w_spec.get("pierce_count", 1)))
            ray_hits = []
            best_dist = world_dist
            hit_pos = world_hit_pos

            melee_pad = 10.0 if is_melee else 0.0
            hit_barrel = None
            for b_ent in self.explosive_barrels:
                if not b_ent.get("alive") or b_ent.get("room") != self.current_room:
                    continue
                bp = b_ent["pos"]
                tb = _ray_capsule_intersect(
                    cam_loc, shot_dir,
                    unreal.Vector(bp.x, bp.y, bp.z + 10.0),
                    unreal.Vector(bp.x, bp.y, bp.z + 92.0),
                    39.0 + melee_pad,
                )
                if tb is not None and tb <= world_dist + 48.0 and tb <= max_range:
                    if hit_barrel is None or tb < hit_barrel[0]:
                        hit_barrel = (tb, b_ent)
            if hit_barrel is not None and hit_barrel[0] < best_dist:
                best_dist = hit_barrel[0]
                hit_pos = cam_loc + shot_dir * best_dist

            for e_act, e_data in list(self.active_enemies.items()):
                if not e_act:
                    continue
                head_c, head_r, body_p0, body_p1, body_r = self._enemy_head_and_body_volumes(e_act, e_data)
                t_head = _ray_sphere_intersect(cam_loc, shot_dir, head_c, head_r + melee_pad)
                t_body = _ray_capsule_intersect(cam_loc, shot_dir, body_p0, body_p1, body_r + melee_pad)

                t_hit = None
                is_hs = False
                if t_head is not None and (t_body is None or t_head <= t_body + 10.0):
                    t_hit = t_head
                    is_hs = True
                elif t_body is not None:
                    t_hit = t_body
                    is_hs = False

                if t_hit is not None and t_hit < best_dist and t_hit <= max_range:
                    ray_hits.append((t_hit, e_act, is_hs, cam_loc + shot_dir * t_hit))

            ray_hits.sort(key=lambda item: item[0])
            pierced = ray_hits[:pierce_max]
            if pierced:
                hit_pos = pierced[-1][3]

            # Bala / Trazadora 3D real SM_FX_BulletTracer
            if not is_melee and (pellets == 1 or p_idx < 4):
                self._spawn_bullet_tracer_3d(muz_start, hit_pos, tc, is_heavy=(w_spec["damage"] >= 75.0))

            if hit_barrel is not None and (not pierced or hit_barrel[0] <= pierced[0][0]):
                self._detonate_explosive_barrel(world, hit_barrel[1])
                hit_any = True

            aoe_r = float(w_spec.get("aoe_radius", 0.0))
            if aoe_r > 0.0:
                aoe_pos = pierced[0][3] if pierced else hit_pos
                self._detonate_grenade_at(world, aoe_pos, w_spec, dmg_mult=eff_dmg_mult)
                hit_any = True
            elif pierced:
                for p_idx_h, (_, tgt_act, tgt_hs, tgt_pos) in enumerate(pierced):
                    if tgt_act not in self.active_enemies:
                        continue
                    hit_any = True
                    if tgt_hs:
                        any_headshot = True
                    dmg_decay = 0.85 ** p_idx_h
                    dmg_val = w_spec["damage"] * eff_dmg_mult * (w_spec["headshot_mult"] if tgt_hs else 1.0) * dmg_decay
                    prev_d = dmg_accum_by_enemy.get(tgt_act)
                    if prev_d is None:
                        dmg_accum_by_enemy[tgt_act] = [dmg_val, tgt_hs, tgt_pos]
                    else:
                        prev_d[0] += dmg_val
                        prev_d[1] = prev_d[1] or tgt_hs
                        if tgt_hs:
                            prev_d[2] = tgt_pos
                    if p_idx < 3:
                        self._spawn_impact_burst_3d(tgt_pos, shot_dir, is_blood=True, scale_mult=1.35 if tgt_hs else 1.0)
                    self._damage_enemy(world, tgt_act, dmg_val, shot_dir, tgt_hs)
            elif world_blocked and not is_melee and (pellets == 1 or p_idx < 3):
                self._spawn_impact_burst_3d(world_hit_pos, shot_dir, is_blood=False, scale_mult=0.95)
                self._spawn_bullet_hole_decal(world_hit_pos, world_hit_normal)

        for _, (tot_d, was_hs, d_pos) in dmg_accum_by_enemy.items():
            self._spawn_floating_dmg_num(d_pos, tot_d, is_hs=was_hs)

        if hit_any:
            self.hitmarker_timer = 0.22
            self.hitmarker_is_headshot = any_headshot
            if any_headshot or is_melee:
                self.hit_fov_pulse = -1.8
            self.play_sfx(world, "SFX_HitMarker", pitch=1.35 if any_headshot else random.uniform(0.95, 1.04))

    # #########################################################################
    #  [SECCION 12] EXPLOSIONES DIFERENCIADAS (RAYGUN ENERGIA vs MISILES FUEGO)
    #  fx_style="energy": plasma para RayGun/Railgun/Gauss.
    #  fx_style="missile": bola de fuego animada + 3 columnas de humo para misiles/jefe.
    # #########################################################################
    def _spawn_explosion_fx(self, world, center_pos, radius=320.0, is_boss_bomb=False, fx_style="missile"):
        """Activa explosion 3D: estilo 'energy' (plasma/RayGun) o 'missile' (bola de fuego realista + humo denso para misiles/barriles/jefe)!"""
        is_missile = (fx_style != "energy")
        if center_pos.z < 95.0 and radius >= 180.0:
            self._spawn_scorch_decal(center_pos, radius=radius)
            n_plumes = 3 if is_missile else 1
            for pi in range(n_plumes):
                ox = random.uniform(-55.0, 55.0) if pi > 0 else 0.0
                oy = random.uniform(-55.0, 55.0) if pi > 0 else 0.0
                self._spawn_smoke_puff_3d(
                    unreal.Vector(center_pos.x + ox, center_pos.y + oy, max(28.0, center_pos.z + 18.0 + pi * 14.0)),
                    unreal.Vector(random.uniform(-35.0, 35.0), random.uniform(-35.0, 35.0), 95.0 + pi * 28.0),
                    start_sc=0.72 if is_missile else 0.65, end_sc=2.85 if is_missile else 2.25, dur=1.25 if is_missile else 0.92
                )
        if world:
            p_pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            if p_pawn:
                d_ex = (p_pawn.get_actor_location() - center_pos).length()
                if d_ex < 1150.0:
                    w_tr = max(0.0, 1.0 - (d_ex / 1150.0))
                    self.explosion_trauma = min(1.0, max(self.explosion_trauma, w_tr * 0.85))
        busy = {ex["actor"] for ex in self.active_explosions}
        fx_act = None
        for cand in self.pool_explosions:
            if cand and unreal.SystemLibrary.is_valid(cand) and cand not in busy:
                fx_act = cand
                break
        if not fx_act:
            return
        spawn_pos = unreal.Vector(center_pos.x, center_pos.y, max(22.0, center_pos.z + 18.0))
        fx_act.set_actor_location_and_rotation(spawn_pos, unreal.Rotator(0.0, 0.0, random.uniform(0.0, 360.0)), False, True)
        fx_act.set_actor_hidden_in_game(False)
        mat_fire = self.mat_cache.get("M_FX_MissileFireball") or unreal.load_object(None, "/Game/Materials/M_FX_MissileFireball.M_FX_MissileFireball")
        mat_ring = self.mat_cache.get("M_FX_MissileRing") or unreal.load_object(None, "/Game/Materials/M_FX_MissileRing.M_FX_MissileRing")
        mat_energy = self.mat_cache.get("MI_Mat_Explosion_Core") or unreal.load_object(None, "/Game/Materials/MI_Mat_Explosion_Core.MI_Mat_Explosion_Core")
        if mat_fire:
            self.mat_cache["M_FX_MissileFireball"] = mat_fire
        if mat_ring:
            self.mat_cache["M_FX_MissileRing"] = mat_ring
        if mat_energy:
            self.mat_cache["MI_Mat_Explosion_Core"] = mat_energy

        core_c = ring_c = light_c = None
        debris_list = []
        for smc in fx_act.get_components_by_class(unreal.StaticMeshComponent):
            n = smc.get_name()
            if "FX_CoreMesh" in n:
                core_c = smc
                if is_missile and mat_fire:
                    smc.set_material(0, mat_fire)
                elif (not is_missile) and mat_energy:
                    smc.set_material(0, mat_energy)
                smc.set_relative_location(unreal.Vector(0.0, 0.0, 0.0), False, False)
                smc.set_relative_scale3d(unreal.Vector(0.35, 0.35, 0.35))
            elif "FX_RingMesh" in n:
                ring_c = smc
                if is_missile and mat_ring:
                    smc.set_material(0, mat_ring)
                elif (not is_missile) and mat_energy:
                    smc.set_material(0, mat_energy)
                smc.set_relative_location(unreal.Vector(0.0, 0.0, -14.0), False, False)
                smc.set_relative_scale3d(unreal.Vector(0.30, 0.30, 1.0))
            elif "FX_Debris" in n:
                ang = len(debris_list) * (math.tau * 0.25) + random.uniform(-0.35, 0.35)
                spd = random.uniform(250.0, 480.0) if is_missile else random.uniform(220.0, 420.0)
                vz = random.uniform(220.0, 400.0) if is_missile else random.uniform(190.0, 360.0)
                smc.set_relative_location(unreal.Vector(0.0, 0.0, 0.0), False, False)
                smc.set_relative_scale3d(unreal.Vector(1.35, 1.35, 1.35) if is_missile else unreal.Vector(1.25, 1.25, 1.25))
                debris_list.append({"comp": smc, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd, "vz": vz, "x": 0.0, "y": 0.0, "z": 0.0})
        for plc in fx_act.get_components_by_class(unreal.PointLightComponent):
            if "FX_FlashLight" in plc.get_name():
                light_c = plc
                if not is_missile:
                    plc.set_light_color(unreal.LinearColor(0.25, 0.95, 1.0, 1.0), True)
                else:
                    plc.set_light_color(unreal.LinearColor(1.0, 0.36 if is_boss_bomb else 0.52, 0.10, 1.0), True)
                plc.set_intensity(34.0 if is_missile else 28.0)
                plc.set_attenuation_radius(max(520.0, radius * 2.2))
        self.active_explosions.append({
            "actor": fx_act,
            "core": core_c,
            "ring": ring_c,
            "debris": debris_list,
            "light": light_c,
            "timer": 0.0,
            "dur": 0.72 if is_missile else 0.46,
            "max_core_sc": max(1.35, radius / 110.0) if is_missile else max(1.15, radius / 125.0),
            "max_ring_sc": max(1.60, radius / 80.0) if is_missile else max(1.4, radius / 85.0),
        })

    def _update_explosion_fx(self, dt):
        if not self.active_explosions:
            return
        rem = []
        for ex in self.active_explosions:
            ex["timer"] += dt
            p = ex["timer"] / ex["dur"]
            act = ex["actor"]
            if p >= 1.0 or not act or not unreal.SystemLibrary.is_valid(act):
                if ex.get("light"):
                    try:
                        ex["light"].set_intensity(0.0)
                    except Exception:
                        pass
                self._hide_pooled_actor(act, 90)
                continue
            # Bola de fuego: estallido rapido ease-out [0..0.32], sostenido y disipacion [0.65..1.0]
            if p < 0.30:
                u = p / 0.30
                csc = ex["max_core_sc"] * (0.28 + 0.72 * (1.0 - (1.0 - u) ** 3))
            elif p < 0.68:
                csc = ex["max_core_sc"] * (1.0 + 0.14 * ((p - 0.30) / 0.38))
            else:
                fade = max(0.04, 1.0 - ((p - 0.68) / 0.32))
                csc = ex["max_core_sc"] * 1.14 * fade
            if ex.get("core"):
                ex["core"].set_relative_scale3d(unreal.Vector(csc, csc, csc * 0.92))
                ex["core"].set_relative_rotation(unreal.Rotator(roll=p * 65.0, pitch=p * 45.0, yaw=p * 140.0), False, False)
            if ex.get("ring"):
                ru = 1.0 - (1.0 - min(1.0, p * 1.25)) ** 2
                rsc = 0.25 + (ex["max_ring_sc"] - 0.25) * ru
                rz = max(0.08, 1.25 * (1.0 - p))
                ex["ring"].set_relative_scale3d(unreal.Vector(rsc, rsc, rz))
            for db in ex.get("debris", []):
                db["vz"] -= 860.0 * dt
                db["x"] += db["vx"] * dt
                db["y"] += db["vy"] * dt
                db["z"] = max(-18.0, db["z"] + db["vz"] * dt)
                dsc = max(0.10, 1.25 * (1.0 - p))
                db["comp"].set_relative_location(unreal.Vector(db["x"], db["y"], db["z"]), False, False)
                db["comp"].set_relative_rotation(unreal.Rotator(roll=p * 520.0, pitch=p * 410.0, yaw=p * 680.0), False, False)
                db["comp"].set_relative_scale3d(unreal.Vector(dsc, dsc, dsc))
            if ex.get("light"):
                lint = max(0.0, 28.0 * ((1.0 - min(1.0, p * 1.45)) ** 2))
                try:
                    ex["light"].set_intensity(lint)
                except Exception:
                    pass
            rem.append(ex)
        self.active_explosions = rem

    def _detonate_explosive_barrel(self, world, b_entry, depth=0):
        """Detona un barril rojo explosivo en la sala actual dañando y lanzando por los aires a los zombis cercanos!"""
        if not b_entry or not b_entry.get("alive"):
            return
        b_entry["alive"] = False
        b_act = b_entry.get("actor")
        if b_act and unreal.SystemLibrary.is_valid(b_act):
            b_act.set_actor_hidden_in_game(True)
            b_act.set_actor_enable_collision(False)
        r_act = b_entry.get("ring")
        if r_act and unreal.SystemLibrary.is_valid(r_act):
            r_act.set_actor_hidden_in_game(True)

        bp = b_entry["pos"]
        center = unreal.Vector(bp.x, bp.y, bp.z + 45.0)
        radius = 420.0
        self.play_sfx_3d(world, "SFX_Barrel_Explode", center, vol_mult=1.15, pitch=random.uniform(0.94, 1.06))
        self._spawn_explosion_fx(world, center, radius=radius, is_boss_bomb=False)
        self.cam_shake_timer = max(self.cam_shake_timer, 0.36)
        self.points += 35
        self.show_banner("💥 ¡BARRIL EXPLOSIVO DETONADO! +35 PTS", 1.7)

        for e_act, e_data in list(self.active_enemies.items()):
            if not e_act:
                continue
            eloc = e_act.get_actor_location()
            diff = eloc - center
            dist = diff.length()
            if dist <= radius:
                falloff = max(0.38, 1.0 - (dist / radius) * 0.62)
                push_dir = (diff / dist) if dist > 1.0 else unreal.Vector(1.0, 0.0, 0.0)
                dmg_b = 295.0 * falloff
                self._spawn_floating_dmg_num(eloc + unreal.Vector(0.0, 0.0, 36.0), dmg_b, is_hs=(falloff > 0.78))
                self._damage_enemy(world, e_act, dmg_b, push_dir, is_headshot=False)

        if depth < 3:
            for other_b in self.explosive_barrels:
                if other_b is not b_entry and other_b.get("alive") and other_b.get("room") == self.current_room:
                    if (other_b["pos"] - bp).length() <= 335.0:
                        self._detonate_explosive_barrel(world, other_b, depth=depth + 1)

    def _detonate_grenade_at(self, world, center_pos, w_spec, dmg_mult=1.0):
        """Explosion radial 3D para armas explosivas: anima bola de fuego, onda de choque y daña cercanos."""
        radius = float(w_spec.get("aoe_radius", 330.0))
        base_dmg = float(w_spec["damage"]) * float(dmg_mult)
        self.play_sfx_3d(world, "SFX_Explosion", center_pos, vol_mult=1.0, pitch=random.uniform(0.94, 1.06))
        w_low = str(w_spec.get("name", "")).lower()
        is_energy_wpn = any(k in w_low for k in ("ray", "plasma", "gauss", "rail"))
        self._spawn_explosion_fx(world, center_pos, radius=radius, is_boss_bomb=False, fx_style="energy" if is_energy_wpn else "missile")

        for e_act, e_data in list(self.active_enemies.items()):
            if not e_act:
                continue
            eloc = e_act.get_actor_location()
            diff = eloc - center_pos
            dist = diff.length()
            if dist <= radius:
                falloff = max(0.35, 1.0 - (dist / radius) * 0.65)
                push_dir = (diff / dist) if dist > 1.0 else unreal.Vector(1.0, 0.0, 0.0)
                self._damage_enemy(world, e_act, base_dmg * falloff, push_dir, is_headshot=False)

    # #########################################################################
    #  [SECCION 13] SISTEMA DE DAÑO, HITFLASH, MUERTE Y 12 SONIDOS VARIADOS
    #  Resta HP, aplica knockback/HitFlash dinamico y, al morir, elige sonido
    #  sin repetir consecutivo y envia el enemigo al ciclo de muerte/desplome.
    # #########################################################################
    def _damage_enemy(self, world, enemy_actor, dmg, shot_dir, is_headshot=False):
        e_data = self.active_enemies.get(enemy_actor)
        if not e_data:
            return
        e_data["hp"] -= dmg
        v_tag = e_data.get("variant", "standard")
        if e_data.get("is_boss"):
            e_label = "JEFE FINAL"
        elif e_data.get("is_beast"):
            e_label = "BESTIA VELOZ"
        elif v_tag == "fat":
            e_label = "ZOMBI GORDO"
        elif v_tag == "dwarf":
            e_label = "ZOMBI ENANO"
        else:
            e_label = "ZOMBI"
        hs_tag = "¡TIRO A LA CABEZA! " if is_headshot else ""

        if e_data["hp"] > 0.0:
            # Animacion de daño: HitFlash en material + Flinch hacia atras + knockback interpolado
            e_data["flash_timer"] = 0.15
            e_data["flash_hs"] = is_headshot
            self._set_enemy_hitflash(enemy_actor, 1.0, is_headshot)
            if not e_data.get("is_boss"):
                e_data["flinch_timer"] = 0.26
                e_data["flinch_power"] = 26.0 if is_headshot else 15.0
                e_data["flinch_side"] = random.choice((-1.0, 1.0))
                kb_speed = (165.0 if v_tag == "fat" else 240.0) if is_headshot else (95.0 if v_tag == "fat" else 140.0)
                e_data["kb_vel"] = unreal.Vector(shot_dir.x * kb_speed, shot_dir.y * kb_speed, 0.0)
                self._update_enemy_hp_widget(enemy_actor, e_data, None)
            else:
                self.boss_hp = max(0.0, e_data["hp"])
                self.boss_burst_dmg += float(dmg)
                self.boss_burst_window = 0.65
                if (
                    self.boss_intro_timer <= 0.0
                    and self.boss_anim_state not in ("ROAR_P2", "ROAR_P3", "HEAVY_STAGGER", "DYING")
                    and self.boss_stagger_cd <= 0.0
                    and (dmg >= 300.0 or self.boss_burst_dmg >= 320.0)
                ):
                    self.boss_anim_state = "HEAVY_STAGGER"
                    self.boss_anim_dur = 0.48
                    self.boss_anim_timer = 0.48
                    self.boss_stagger_cd = 4.0
                    self.boss_burst_dmg = 0.0
                    e_data["atk_telegraph"] = None
                    if self.boss_telegraph_actor:
                        self._hide_pooled_actor(self.boss_telegraph_actor, 96)
                    self.play_sfx_3d(world, "SFX_Boss_Stagger", enemy_actor.get_actor_location(), vol_mult=0.95, pitch=random.uniform(0.95, 1.05))
            self.hitinfo_text = f"{hs_tag}-{int(dmg)} HP   |   {e_label}: {int(math.ceil(e_data['hp']))}/{int(e_data['max_hp'])} HP"
            self.hitinfo_timer = 0.55
            return

        # Muerte del enemigo -> ocultar barra flotante y ejecutar secuencia de muerte
        self._hide_enemy_hp_widget(e_data)
        death_loc = enemy_actor.get_actor_location()
        is_boss = e_data.get("is_boss", False)
        is_boss_minion = e_data.get("is_boss_minion", False)
        is_volatile_fat = e_data.get("is_volatile_fat", False)
        is_event_hound = e_data.get("is_event_hound", False)
        vis_smc = e_data.get("vis_smc")
        e_base_z = float(e_data.get("base_z", 88.0))
        del self.active_enemies[enemy_actor]
        enemy_actor.set_actor_enable_collision(False)

        if is_boss:
            self.begin_boss_death(world, enemy_actor, e_data, death_loc)
            return

        # Sonidos variados de muerte (9 grabaciones reales para zombis, 3 para perros, sin repetir consecutivo!)
        if e_data.get("is_beast"):
            d_pool = [s for s in ("SFX_Beast_Death_1", "SFX_Beast_Death_2", "SFX_Beast_Death_3") if s in self.sfx_cache] or ["SFX_Enemy_Death"]
            d_pitch = random.uniform(0.92, 1.14)
        else:
            d_pool = [s for s in (
                "SFX_Enemy_Death", "SFX_Enemy_Death_1", "SFX_Enemy_Death_2", "SFX_Enemy_Death_3",
                "SFX_Enemy_Death_4", "SFX_Enemy_Death_5", "SFX_Enemy_Death_6", "SFX_Enemy_Death_7", "SFX_Enemy_Death_8"
            ) if s in self.sfx_cache] or ["SFX_Enemy_Death"]
            var_d = e_data.get("variant", "standard")
            if var_d == "fat":
                d_pitch = random.uniform(0.70, 0.84)
            elif var_d == "dwarf":
                d_pitch = random.uniform(1.18, 1.34)
            else:
                d_pitch = random.uniform(0.88, 1.14)
            if is_headshot:
                d_pitch += 0.08
        d_cands = [s for s in d_pool if s != self.last_death_sfx] or d_pool
        chosen_dsfx = random.choice(d_cands)
        self.last_death_sfx = chosen_dsfx
        self.play_sfx_3d(world, chosen_dsfx, death_loc, vol_mult=1.0, pitch=d_pitch)
        self._set_enemy_hitflash(enemy_actor, 0.9, is_headshot)
        self.kill_flash_timer = 0.24
        self._spawn_blood_pool_decal(death_loc)

        # Estallido bio-acido LEVE en algunos Zombis Gordos (empuja y daña levemente a otros zombis cercanos sin exagerar!)
        if is_volatile_fat:
            pop_center = unreal.Vector(death_loc.x, death_loc.y, max(28.0, death_loc.z - 25.0))
            self.play_sfx_3d(world, "SFX_Fat_Pop", pop_center, vol_mult=0.88, pitch=random.uniform(0.92, 1.06))
            self._spawn_explosion_fx(world, pop_center, radius=148.0, is_boss_bomb=False)
            self.cam_shake_timer = max(self.cam_shake_timer, 0.08)
            for o_act, o_data in list(self.active_enemies.items()):
                if not o_act or o_data.get("is_boss"):
                    continue
                oloc = o_act.get_actor_location()
                odiff = oloc - pop_center
                odist = odiff.length()
                if odist <= 195.0:
                    opush = (odiff / odist) if odist > 1.0 else unreal.Vector(1.0, 0.0, 0.0)
                    self._damage_enemy(world, o_act, 62.0 * max(0.45, 1.0 - odist / 210.0), opush, is_headshot=False)
            p_pawn_f = unreal.GameplayStatics.get_player_pawn(world, 0) if world else None
            if p_pawn_f and (p_pawn_f.get_actor_location() - death_loc).length() <= 160.0:
                self.apply_damage_to_player(world, 12.0, p_pawn_f, attacker_loc=death_loc)

        # Desmembramiento real en Headshot mortal: vuela la cabeza + fragmentos craneales 3D y rafaga carmesi!
        head_c_m = e_data.get("head_smc")
        if is_headshot and self._is_live_comp(head_c_m):
            try:
                head_wpos = head_c_m.get_world_location()
                head_c_m.set_visibility(False, False)
                head_c_m.set_hidden_in_game(True, False)
                self._spawn_gore_burst_3d(head_wpos, shot_dir)
                self._spawn_impact_burst_3d(head_wpos, shot_dir, is_blood=True, scale_mult=1.85)
                self._spawn_impact_burst_3d(head_wpos + unreal.Vector(0.0, 0.0, 10.0), unreal.Vector(0.0, 0.0, 1.0), is_blood=True, scale_mult=1.45)
                self.hit_fov_pulse = -2.6
            except Exception:
                pass

        for lg_k in ("leg_l_smc", "leg_r_smc", "leg_fl_smc", "leg_fr_smc", "leg_bl_smc", "leg_br_smc"):
            lg_c = e_data.get(lg_k)
            if lg_c:
                lg_c.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=12.0, yaw=0.0), False, False)
        mix_skm_d = e_data.get("mixamo_skm")
        is_crawler_d = (not e_data.get("is_beast")) and (e_data.get("walk_anim_key") == "walk_crawl")
        if self._is_live_comp(mix_skm_d):
            if is_crawler_d:
                # Los zombis que se arrastran NUNCA se levantan al morir: se detienen y se desploman en el suelo!
                try:
                    mix_skm_d.set_play_rate(0.06)
                except Exception:
                    pass
            else:
                if e_data.get("is_beast"):
                    die_k = "magma_idle" if e_data.get("beast_breed") == "magma" and "magma_idle" in self.mixamo_anims else "hh_death"
                else:
                    if is_headshot and "death_flyback" in self.mixamo_anims and random.random() < 0.65:
                        die_k = "death_flyback"
                    else:
                        die_k = e_data.get("death_anim_key", "dying")
                        if die_k not in self.mixamo_anims:
                            die_k = "dying"
                anim_die = self.mixamo_anims.get(die_k)
                if anim_die:
                    try:
                        mix_skm_d.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
                        mix_skm_d.play_animation(anim_die, False)
                        mix_skm_d.set_play_rate(1.15 if e_data.get("is_beast") else random.uniform(1.18, 1.48))
                    except Exception:
                        pass
        d_dur_use = (1.10 if (e_data.get("is_beast") or is_crawler_d) else 1.75) if self._is_live_comp(mix_skm_d) else 0.62
        self.dying_enemies.append({
            "actor": enemy_actor,
            "mixamo_skm": mix_skm_d,
            "is_beast": bool(e_data.get("is_beast")),
            "is_crawler": is_crawler_d,
            "mixamo_role": e_data.get("mixamo_role", "beast"),
            "mixamo_z_off": float(e_data.get("mixamo_z_off", -e_base_z)),
            "vis_smc": vis_smc,
            "head_smc": e_data.get("head_smc"),
            "arm_l_smc": e_data.get("arm_l_smc"),
            "arm_r_smc": e_data.get("arm_r_smc"),
            "leg_l_smc": e_data.get("leg_l_smc"),
            "leg_r_smc": e_data.get("leg_r_smc"),
            "death_style": random.choice(("fall_fwd", "fall_back_spin", "crumple_side")),
            "death_side": random.choice((-1.0, 1.0)),
            "timer": d_dur_use,
            "dur": d_dur_use,
            "is_boss": False,
            "base_z": e_base_z,
            "z_off": -e_base_z,
        })

        r_cfg = ROOMS_CONFIG[self.current_room]
        hs_bonus = int(r_cfg.get("hs_bonus", 15)) if is_headshot else 0
        if is_boss_minion:
            total_pts = int(e_data.get("bonus_pts", 50)) + hs_bonus
            self.points += total_pts
            self.hitinfo_text = f"¡{hs_tag}{e_label} ABATIDO! +{total_pts} PTS"
            self.hitinfo_timer = 0.85
            if is_event_hound:
                self.event_hounds_alive = max(0, self.event_hounds_alive - 1)
                if self.event_hounds_alive == 0:
                    rw_type = "Shield" if random.random() < 0.5 else "Ammo"
                    self._activate_random_drop(rw_type, death_loc)
                    self.play_sfx(world, "SFX_Pickup_Points", vol_mult=1.0, pitch=1.12)
                    self.show_banner("★ ¡ASALTO DE SABUESOS SUPERADO! PLUS DE RECOMPENSA LIBERADO ★", 2.0)
            elif random.random() < 0.22:
                self._activate_random_drop("Ammo", death_loc)
            return

        total_pts = r_cfg["kill_pts"] + int(e_data.get("bonus_pts", 0)) + hs_bonus
        self.points += total_pts
        self.room_killed_count += 1
        self.hitinfo_text = f"¡{hs_tag}{e_label} ABATIDO! +{total_pts} PTS"
        self.hitinfo_timer = 0.85

        if self.current_room < 5 and self.room_spawned_count < self.room_total_enemies:
            self._spawn_one_enemy_in_current_room(world)

        if self.current_room < 5 and self.room_killed_count >= self.room_total_enemies:
            self.play_sfx(world, "SFX_Locker_Buy", pitch=1.2)
            self._activate_key_drop(self.current_room, death_loc)
        else:
            non_key_drops = sum(1 for d in self.active_drops if d.get("type") != "RoomKey")
            if non_key_drops < 2 and random.random() < 0.25:
                dtype = random.choice(["Medkit", "Shield", "Ammo", "Points"])
                self._activate_random_drop(dtype, death_loc)

    def _activate_key_drop(self, room_idx, loc):
        k_act = self.pool_keys.get(room_idx)
        if not k_act:
            return
        k_act.set_actor_location_and_rotation(
            unreal.Vector(loc.x, loc.y, 48.0),
            unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0),
            False, True
        )
        k_act.set_actor_hidden_in_game(False)
        k_act.set_actor_enable_collision(False)
        k_act.set_actor_tick_enabled(False)
        self.key_on_ground_actor = k_act
        self.key_alert_timer = 2.2
        self.active_drops.append({"actor": k_act, "type": "RoomKey", "base_pos": (loc.x, loc.y)})

    def _activate_random_drop(self, dtype, loc, full_heal=False):
        pool = self.pool_drops.get(dtype, [])
        active_actors = {d["actor"] for d in self.active_drops}
        chosen = None
        for d_act in pool:
            if d_act and d_act not in active_actors:
                chosen = d_act
                break
        if chosen is None and full_heal and pool:
            for idx_d, d_old in enumerate(list(self.active_drops)):
                if d_old.get("type") == dtype and not d_old.get("full_heal"):
                    chosen = d_old.get("actor")
                    self.active_drops.pop(idx_d)
                    break
        if chosen:
            chosen.set_actor_location_and_rotation(
                unreal.Vector(loc.x, loc.y, 46.0 if full_heal else 42.0),
                unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0),
                False, True
            )
            sc_d = 1.38 if full_heal else 1.0
            chosen.set_actor_scale3d(unreal.Vector(sc_d, sc_d, sc_d))
            chosen.set_actor_hidden_in_game(False)
            chosen.set_actor_enable_collision(False)
            chosen.set_actor_tick_enabled(False)
            self.active_drops.append({"actor": chosen, "type": dtype, "base_pos": (loc.x, loc.y), "full_heal": bool(full_heal)})

    def _update_drops_pickup(self, world, pawn):
        if not self.active_drops:
            return
        p_loc = pawn.get_actor_location()
        remaining = []
        for d in self.active_drops:
            act = d["actor"]
            if not act:
                continue
            dtype = d["type"]
            is_full_heal = bool(d.get("full_heal", False))
            bx, by = d.get("base_pos", (act.get_actor_location().x, act.get_actor_location().y))

            # Todos los drops flotan y giran limpio en Yaw (el Plus 100% Vida detras del Jefe flota mas alto y visible!)
            base_z = 52.0 if is_full_heal else (50.0 if dtype == "RoomKey" else 42.0)
            bob_z = base_z + math.sin(self.anim_clock * 3.2) * 9.0
            yaw_d = (self.anim_clock * 115.0) % 360.0
            act.set_actor_location_and_rotation(
                unreal.Vector(bx, by, bob_z),
                unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_d),
                False, True
            )

            if (act.get_actor_location() - p_loc).length() < 162.0:
                if dtype == "RoomKey":
                    self.has_room_key = True
                    self.key_on_ground_actor = None
                    self.key_alert_timer = 2.2
                    self.play_sfx(world, "SFX_Pickup", pitch=1.18)
                    self.play_sfx(world, "SFX_Locker_Buy", pitch=1.25)
                elif dtype == "Medkit":
                    self.play_sfx(world, "SFX_Pickup_Heal", vol_mult=1.15, pitch=1.0)
                    self.heal_flash_timer = 0.95
                    if is_full_heal:
                        self.hp = self.max_hp
                        self.hp_trail = self.max_hp
                        self.show_banner("✚ ¡VIDA AL 100% RESTABLECIDA! (100 / 100 HP)", 2.0)
                        self._show_pickup_badge(
                            "T_UI_Badge_Heal",
                            "✚ VIDA AL 100% RESTABLECIDA!",
                            "CURACION COMPLETA DE SALA FINAL (100 / 100 HP)",
                            (0.20, 1.0, 0.52),
                            dur=2.60,
                        )
                    else:
                        heal = 30.0 if self.current_room == 5 else (34.0 + (self.current_room - 1) * 4.0)
                        self.hp = min(self.max_hp, self.hp + heal)
                        self.show_banner(f"✚ +{int(heal)} HP CURADOS ({int(math.ceil(self.hp))}/100 HP)", 1.5)
                        self._show_pickup_badge(
                            "T_UI_Badge_Heal",
                            f"✚ +{int(heal)} VIDA RECUPERADA",
                            f"BIO-MONITOR RESTAURADO A {int(math.ceil(self.hp))} / {int(self.max_hp)} HP",
                            (0.20, 1.0, 0.52),
                            dur=2.15,
                        )
                elif dtype == "Shield":
                    sh_dur = 7.0 if self.current_room == 5 else 8.5
                    self.shield_active = True
                    self.shield_max_duration = sh_dur
                    self.shield_timer = sh_dur
                    self.shield_hp = 75.0 if self.current_room == 5 else 100.0
                    self.shield_flash_timer = 0.58
                    self.play_sfx(world, "SFX_Pickup_Shield", vol_mult=1.12, pitch=1.0)
                    self.show_banner(f"🛡 ESCUDO MATRIX ACTIVO ({sh_dur:.1f}s)", 1.6)
                    self._show_pickup_badge(
                        "T_UI_Badge_Shield",
                        "🛡 ESCUDO REACTIVO ACTIVO",
                        f"BARRERA HEXAGONAL CARGADA DURANTE {sh_dur:.1f}s",
                        (0.22, 0.88, 1.0),
                        dur=2.15,
                    )
                elif dtype == "Ammo":
                    refilled_any = False
                    for sl_i in (1, 2):
                        sl_d = self.slots[sl_i]
                        ws_d = WEAPONS_DB[sl_d["id"]]
                        if not ws_d["is_melee"]:
                            _, m_max_a, r_max_a, _, _, _, _ = self._effective_weapon_stats(sl_d, ws_d)
                            sl_d["mag"] = m_max_a
                            sl_d["reserve"] = r_max_a
                            refilled_any = True
                    if refilled_any:
                        self.is_reloading = False
                        self.reload_timer = 0.0
                    else:
                        self.points += 50
                    self.play_sfx(world, "SFX_Pickup", vol_mult=1.0, pitch=1.14)
                    self.play_sfx(world, "SFX_Reload_Energy", vol_mult=0.95, pitch=1.22)
                    self.show_banner("★ MAX AMMO! MUNICION MAXIMA RESTABLECIDA ★", 2.0)
                    self._show_pickup_badge(
                        "T_UI_Badge_MaxAmmo",
                        "★  MAX AMMO!  ★",
                        "MUNICION MAXIMA RESTABLECIDA AL 100%",
                        (1.0, 0.86, 0.22),
                        dur=2.45,
                    )
                elif dtype == "Points":
                    bonus = 50 + (self.current_room - 1) * 25
                    self.points += bonus
                    self.play_sfx(world, "SFX_Pickup_Points", vol_mult=1.15, pitch=1.0)
                    self.show_banner(f"◈ +{bonus} PUNTOS EXTRA! ◈", 1.4)
                    self._show_pickup_badge(
                        "T_UI_Badge_Points",
                        f"◈ +{bonus} PUNTOS EXTRA!",
                        f"TOTAL ACUMULADO: {self.points} PTS",
                        (1.0, 0.86, 0.22),
                        dur=2.05,
                    )

                act.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                self._hide_pooled_actor(act, 70)
            else:
                remaining.append(d)
        self.active_drops = remaining

    def _update_interactions_and_doors(self, world, pc, pawn, dt, e_consumed=False):
        p_loc = pawn.get_actor_location()
        self.interact_prompt = ""
        pressed_e = (not e_consumed) and (pc.was_input_key_just_pressed(KEY_E) or pc.was_input_key_just_pressed(GP_X))

        if self.locker_state == "IDLE" and self.locker_cooldown <= 0.0:
            for l_info in self.lockers:
                loc_act = l_info["actor"]
                if not loc_act:
                    continue
                if (loc_act.get_actor_location() - p_loc).length() < 260.0:
                    max_box = ROOM_BOX_MAX_USES.get(self.current_room)
                    if max_box is not None and self.locker_uses_in_room >= max_box:
                        self.interact_prompt = f"CAJA AGOTADA EN SECTOR {self.current_room} ({self.locker_uses_in_room}/{max_box}) · SIGUIENTE SALA"
                    elif self.points >= 500:
                        cur_w_name = WEAPONS_DB[self.slots[self.active_slot]["id"]]["name"]
                        rem_tag = f" | Quedan {max_box - self.locker_uses_in_room}" if max_box is not None else ""
                        self.interact_prompt = f"[E] Abrir Caja (-500 pts | Reemplaza [{self.active_slot}] {cur_w_name}{rem_tag})"
                        if pressed_e:
                            self.points -= 500
                            self._start_locker_spin(world, l_info)
                            return
                    else:
                        self.interact_prompt = f"Caja de Armas: 500 pts (Tienes {self.points} pts)"
                    break

            # Maquina PACK-A-PUNCH (3000 PTS en Sala 3 y Sala 4 -> Entrega real: arma entra a la maquina y cambias a tu secundaria/cuchillo!)
            if not self.interact_prompt:
                for u_info in self.upgrade_machines:
                    if u_info["room"] != self.current_room or not u_info.get("actor"):
                        continue
                    if (u_info["pos"] - p_loc).length() < 268.0:
                        if self.upgrade_state == "FORGING":
                            self.interact_prompt = "⚡ PACK-A-PUNCH MEJORANDO TU ARMA... Espera a que salga ⚡"
                            break
                        if self.upgrade_state == "READY":
                            ws_r = WEAPONS_DB.get(self.upgrade_weapon_id, {})
                            self.interact_prompt = f"[E / X] Recoger ★ {ws_r.get('name', 'Arma')} PACK-A-PUNCH ★"
                            if pressed_e:
                                self._finish_weapon_upgrade_delivery(world, pawn)
                                return
                            break
                        cur_sl = self.slots[self.active_slot]
                        cur_ws = WEAPONS_DB[cur_sl["id"]]
                        if cur_sl.get("upgraded"):
                            self.interact_prompt = f"★ [{self.active_slot}] {cur_ws['name']} YA TIENE PACK-A-PUNCH · Cambia con [1]/[2] o [Y/△]"
                        elif self.points >= 3000:
                            self.interact_prompt = f"[E / X] PACK-A-PUNCH [{self.active_slot}] {cur_ws['name']} (-3000 pts | +Camuflaje +45% Daño +Municion)"
                            if pressed_e:
                                self.points -= 3000
                                self.upgrade_state = "FORGING"
                                self.upgrade_active_machine = u_info
                                self.upgrade_slot_idx = self.active_slot
                                self.upgrade_weapon_id = cur_sl["id"]
                                self.upgrade_fx_elapsed = 0.0
                                self.upgrade_fx_total = 16.0
                                self.upgrade_fx_timer = 16.0
                                self.upgrade_transformed = False
                                self.upgrade_energy_step = 0
                                self.upgrade_spark_cd = 0.0
                                self.upgrade_spin_yaw = 0.0
                                # Entregar el arma a la Pack-a-Punch y cambiar automaticamente a tu arma secundaria / cuchillo!
                                cur_sl["in_pap"] = True
                                self.active_slot = 1 if self.active_slot == 2 else 2
                                self.is_reloading = False
                                self.reload_timer = 0.0
                                self.ads_alpha = 0.0
                                self.inspect_timer = 0.0
                                self.equip_anim_timer = 0.30
                                self._update_player_weapon_visuals(pawn)
                                self.play_sfx(world, "SFX_Upgrade_Jingle", vol_mult=1.15, pitch=1.0)
                                if (not self.upgrade_display_actor) or (not unreal.SystemLibrary.is_valid(self.upgrade_display_actor)):
                                    try:
                                        self.upgrade_display_actor = unreal.GameplayStatics.begin_deferred_actor_spawn_from_class(
                                            world, unreal.StaticMeshActor, unreal.Transform(), unreal.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN
                                        )
                                        unreal.GameplayStatics.finish_spawning_actor(self.upgrade_display_actor, unreal.Transform())
                                    except Exception:
                                        self.upgrade_display_actor = None
                                if self.upgrade_display_actor:
                                    mp_u = cur_ws["mesh_path"]
                                    sm_u = self.mesh_cache.get(mp_u) or unreal.load_object(None, mp_u) or unreal.load_asset(mp_u.split(".")[0])
                                    self.upgrade_mesh_asset = sm_u
                                    if sm_u:
                                        self.mesh_cache[mp_u] = sm_u
                                        smc_ud = self.upgrade_display_actor.get_editor_property("static_mesh_component")
                                        if smc_ud:
                                            try:
                                                smc_ud.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
                                            except Exception:
                                                pass
                                            smc_ud.set_static_mesh(sm_u)
                                            smc_ud.set_visibility(True, True)
                                            smc_ud.set_hidden_in_game(False, True)
                                            # Empieza con su skin normal y cambia en vivo a Camuflaje Pack-a-Punch 2K!
                                            self._apply_weapon_skin_to_comp(smc_ud, sm_u, False)
                                    self.upgrade_fx_pos = u_info["pos"]
                                    try:
                                        uf_v = u_info["actor"].get_actor_forward_vector()
                                        flen_u = max(0.001, math.hypot(uf_v.x, uf_v.y))
                                        self.upgrade_fx_fwd = unreal.Vector(uf_v.x / flen_u, uf_v.y / flen_u, 0.0)
                                    except Exception:
                                        self.upgrade_fx_fwd = unreal.Vector(0.0, 0.0, 0.0)
                                    try:
                                        ub_o = sm_u.get_bounds().origin if sm_u else unreal.Vector(0.0, 0.0, 0.0)
                                        self.upgrade_fx_center_offset = unreal.Vector(float(ub_o.x), float(ub_o.y), float(ub_o.z))
                                    except Exception:
                                        self.upgrade_fx_center_offset = unreal.Vector(0.0, 0.0, 0.0)
                                    self.upgrade_display_actor.set_actor_scale3d(unreal.Vector(1.04, 1.04, 1.04))
                                    self.upgrade_display_actor.set_actor_hidden_in_game(False)
                                self.show_banner(f"⚡ {cur_ws['name']} INSERTADA EN PACK-A-PUNCH... ⚡", 2.2)
                                return
                        else:
                            self.interact_prompt = f"PACK-A-PUNCH: 3000 pts (Tienes {self.points} pts)"
                        break

        # Actualizar animacion de todas las puertas
        for d_info in self.all_doors_list:
            if d_info["state"] == "OPENING":
                d_info["open_progress"] = min(1.0, d_info["open_progress"] + dt * 0.90)
                self._set_door_visual_progress(d_info, d_info["open_progress"])
                if d_info["open_progress"] >= 1.0:
                    d_info["state"] = "OPEN"
            elif d_info["state"] == "CLOSING":
                d_info["open_progress"] = max(0.0, d_info["open_progress"] - dt * 1.35)
                self._set_door_visual_progress(d_info, d_info["open_progress"])
                if d_info["open_progress"] <= 0.0:
                    d_info["state"] = "SEALED"

        d_info = self.doors_by_from_room.get(self.current_room)
        if d_info and d_info["actor"]:
            d_act = d_info["actor"]
            dist_door = (d_act.get_actor_location() - p_loc).length()
            if d_info["state"] == "LOCKED" and dist_door < 360.0:
                is_boss_gate = (self.current_room == 4)
                if self.has_room_key:
                    if is_boss_gate:
                        self.interact_prompt = "[E] ☠ ABRIR COMPUERTA DEL JEFE FINAL (OMEGA-09) ☠"
                    else:
                        next_short = ROOMS_CONFIG.get(self.current_room + 1, {}).get("short_name", f"Sector {self.current_room + 1}")
                        self.interact_prompt = f"[E] Abrir Compuerta -> Sala {self.current_room + 1} ({next_short})"
                    if pressed_e:
                        d_info["state"] = "OPENING"
                        self.has_room_key = False
                        self.key_alert_timer = 0.0
                        self._set_door_lamp_color(d_info, is_green=True)
                        self.play_sfx(world, "SFX_Door_Open", pitch=0.78 if is_boss_gate else 1.0)
                        if is_boss_gate:
                            self.play_sfx(world, "SFX_Boss_Alert", vol_mult=0.75, pitch=0.88)
                        d_loc = d_act.get_actor_location()
                        for sy_st in (-135.0, 135.0):
                            for sz_st in (65.0, 195.0):
                                self._spawn_smoke_puff_3d(
                                    unreal.Vector(d_loc.x - 18.0, d_loc.y + sy_st, sz_st),
                                    unreal.Vector(-35.0, -sy_st * 0.85, 42.0),
                                    start_sc=0.42, end_sc=1.75, dur=0.92
                                )
                else:
                    rem_e = max(0, self.room_total_enemies - self.room_killed_count)
                    if is_boss_gate:
                        self.interact_prompt = f"☠ COMPUERTA DEL JEFE FINAL SELLADA ({rem_e} enemigos restantes) ☠"
                    else:
                        self.interact_prompt = f"Puerta bloqueada ({rem_e} enemigos restantes)"

            if d_info["state"] in ("OPENING", "OPEN"):
                door_x = ROOMS_CONFIG[self.current_room]["door_x"]
                if p_loc.x > door_x + 145.0:
                    d_info["state"] = "CLOSING"
                    self._set_door_lamp_color(d_info, is_green=False)
                    self.play_sfx(world, "SFX_Door_Open", pitch=0.72)
                    self._activate_next_room(world, self.current_room + 1)

    def _update_breach_gates(self, dt):
        for r_wins in self.windows_by_room.values():
            for w_info in r_wins:
                if w_info["gate_timer"] > 0.0:
                    w_info["gate_timer"] = max(0.0, w_info["gate_timer"] - dt)
                # SM_BreachGate se extiende en -Y en local; yaw +105 abre hacia +X (adentro de la sala)
                target_ang = 105.0 if w_info["gate_timer"] > 0.0 else 0.0
                cur = w_info["gate_angle"]
                if abs(cur - target_ang) > 0.2:
                    spd = 260.0 if target_ang > cur else 140.0
                    if cur < target_ang:
                        cur = min(target_ang, cur + dt * spd)
                    else:
                        cur = max(target_ang, cur - dt * spd)
                    w_info["gate_angle"] = cur
                    if w_info["gate"]:
                        w_info["gate"].set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=cur), False, False)
                if w_info["light"]:
                    w_info["light"].set_intensity(1750.0 if w_info["gate_timer"] > 0.0 else 750.0)

    def _restore_sector_ceiling_lights(self):
        for lt_list in self.sector_ceiling_lights.values():
            for item in lt_list:
                plc = item.get("plc")
                if self._is_live_comp(plc):
                    try:
                        plc.set_light_color(item["base_color"], True)
                        plc.set_intensity(item["base_int"])
                    except Exception:
                        pass
        if self._is_live_comp(getattr(self, "comp_flashlight", None)):
            try:
                self.comp_flashlight.set_intensity(24.0 if self.state == "PLAYING" else 0.0)
            except Exception:
                pass

    def _update_room_mini_events(self, world, dt):
        """Mini-eventos dinamicos sorpresa en Salas 2, 3 y 4: Apagon de Emergencia y Asalto Relampago de Sabuesos."""
        if self.current_room not in (2, 3, 4):
            return

        # 1. Actualizar o disparar Apagon de Emergencia (9.5s) en Sala 2 o Sala 3
        if self.room_blackout_timer > 0.0:
            self.room_blackout_timer = max(0.0, self.room_blackout_timer - dt)
            if self.room_blackout_timer > 0.0:
                pulse_em = 0.55 + 0.45 * abs(math.sin(self.anim_clock * 5.2))
                em_col = unreal.LinearColor(1.0, 0.07, 0.04, 1.0)
                for item in self.sector_ceiling_lights.get(self.current_room, []):
                    plc = item.get("plc")
                    if self._is_live_comp(plc):
                        try:
                            plc.set_light_color(em_col, True)
                            plc.set_intensity(item["base_int"] * 0.22 * pulse_em)
                        except Exception:
                            pass
            else:
                self._restore_sector_ceiling_lights()
                self.play_sfx(world, "SFX_Reload_Energy", vol_mult=0.78, pitch=1.22)
                self.show_banner("⚡ ENERGIA PRINCIPAL DEL SECTOR RESTABLECIDA ⚡", 1.7)
        elif (
            self.current_room in (2, 3)
            and (not self.room_blackout_done)
            and self.room_killed_count >= max(4, int(self.room_total_enemies * 0.42))
            and self.room_killed_count < self.room_total_enemies - 2
        ):
            self.room_blackout_done = True
            self.room_blackout_timer = 9.5
            self.play_sfx(world, "SFX_Event_Blackout", vol_mult=1.0, pitch=1.0)
            if self._is_live_comp(self.comp_flashlight):
                try:
                    self.comp_flashlight.set_intensity(44.0)
                except Exception:
                    pass
            self.show_banner("⚡ APAGON DE EMERGENCIA EN EL SECTOR · USA TU LINTERNA ⚡", 2.1)

        # 2. Asalto Relampago de Sabuesos en Sala 3 y Sala 4 (~66% de bajas -> recompensa Plus al superarlo!)
        if (
            self.current_room in (3, 4)
            and (not self.room_hound_rush_done)
            and self.room_killed_count >= max(7, int(self.room_total_enemies * 0.66))
            and self.room_killed_count < self.room_total_enemies - 2
        ):
            self.room_hound_rush_done = True
            wins = list(self.windows_by_room.get(self.current_room, []))
            random.shuffle(wins)
            r_cfg = ROOMS_CONFIG[self.current_room]
            spawned_h = 0
            for w_inf in wins[:3]:
                e_act, act_var = self._acquire_pooled_enemy("beast")
                if not e_act:
                    break
                if self._activate_enemy_at_window(world, e_act, act_var, w_inf, r_cfg, is_boss_minion=True):
                    if e_act in self.active_enemies:
                        self.active_enemies[e_act]["is_event_hound"] = True
                        self.active_enemies[e_act]["bonus_pts"] = 55
                        spawned_h += 1
            if spawned_h > 0:
                self.event_hounds_alive = spawned_h
                self.play_sfx(world, "SFX_Boss_Roar", vol_mult=0.72, pitch=1.45)
                self.show_banner(f"⚡ ¡ASALTO RELAMPAGO DE SABUESOS ({spawned_h})! ABATELOS POR UN PLUS ⚡", 2.1)

    def _restore_sector5_lights(self):
        for s5 in self.s5_lights:
            plc = s5.get("plc")
            if plc and unreal.SystemLibrary.is_valid(plc):
                try:
                    plc.set_light_color(s5["base_color"], True)
                    plc.set_intensity(s5["base_int"])
                except Exception:
                    pass

    def _update_sector5_lighting(self, dt):
        if self.current_room != 5 or not self.s5_lights:
            return
        if self.boss_alert_timer > 0.0:
            pulse = 0.5 + 0.5 * math.sin(self.anim_clock * 14.0)
            alert_col = unreal.LinearColor(1.0, 0.04 + 0.06 * pulse, 0.03, 1.0)
            for s5 in self.s5_lights:
                plc = s5.get("plc")
                if plc and unreal.SystemLibrary.is_valid(plc):
                    try:
                        plc.set_light_color(alert_col, True)
                        plc.set_intensity(3.5 + 9.0 * pulse)
                    except Exception:
                        pass
        elif self.boss_phase >= 3:
            pulse = 0.5 + 0.5 * math.sin(self.anim_clock * 13.5)
            p3_col = unreal.LinearColor(1.0, 0.05 + 0.16 * pulse, 0.04 + 0.08 * pulse, 1.0)
            for s5 in self.s5_lights:
                plc = s5.get("plc")
                if plc and unreal.SystemLibrary.is_valid(plc):
                    try:
                        plc.set_light_color(p3_col, True)
                        plc.set_intensity(s5["base_int"] * (0.72 + 0.72 * pulse))
                    except Exception:
                        pass
        elif self.boss_phase == 2:
            pulse = 0.5 + 0.5 * math.sin(self.anim_clock * 5.2)
            p2_col = unreal.LinearColor(1.0, 0.12 + 0.08 * pulse, 0.08, 1.0)
            for s5 in self.s5_lights:
                plc = s5.get("plc")
                if plc and unreal.SystemLibrary.is_valid(plc):
                    try:
                        plc.set_light_color(p2_col, True)
                        plc.set_intensity(s5["base_int"] * (0.90 + 0.25 * pulse))
                    except Exception:
                        pass

    def _update_sector5_supply_drops(self, world, dt):
        """Genera curas y escudos de forma dosificada y espaciada en la arena del Jefe (max 1 por tipo activo)."""
        self.s5_drop_timer -= dt
        if self.s5_drop_timer > 0.0:
            return
        self.s5_drop_timer = 19.5
        pads = [(8750.0, -680.0), (8750.0, 680.0), (9350.0, -680.0), (9350.0, 680.0)]
        dtype = "Medkit" if (self.s5_drop_toggle % 2 == 0) else "Shield"
        self.s5_drop_toggle += 1

        alive_same = [d for d in self.active_drops if d["type"] == dtype]
        if len(alive_same) >= 1:
            other = "Shield" if dtype == "Medkit" else "Medkit"
            if len([d for d in self.active_drops if d["type"] == other]) < 1:
                dtype = other
            else:
                return

        used_xy = {(round(d["base_pos"][0], 0), round(d["base_pos"][1], 0)) for d in self.active_drops}
        free_pads = [p for p in pads if (round(p[0], 0), round(p[1], 0)) not in used_xy]
        pad = random.choice(free_pads or pads)
        self._activate_random_drop(dtype, unreal.Vector(pad[0], pad[1], 42.0))
        self.play_sfx(world, "SFX_Pickup", vol_mult=0.65, pitch=1.35)
        lbl = "BOTIQUIN DE EMERGENCIA" if dtype == "Medkit" else "ESCUDO MATRIX"
        self.show_banner(f"SUMINISTRO EN ARENA: {lbl} DISPONIBLE", 1.7)

    def _activate_next_room(self, world, next_room_idx):
        self._close_locker_box()
        self.current_room = next_room_idx
        self.locker_uses_in_room = 0
        r_cfg = ROOMS_CONFIG[next_room_idx]
        self.room_spawned_count = 0
        self.room_killed_count = 0
        self.room_total_enemies = r_cfg["total_enemies"]
        self.has_room_key = False
        self.key_on_ground_actor = None
        self.spawn_timer = 0.5
        self.room_blackout_done = False
        self.room_blackout_timer = 0.0
        self.room_hound_rush_done = False
        self.event_hounds_alive = 0
        self._restore_sector_ceiling_lights()
        self._apply_volumetric_fog_quality()
        self._trigger_sector_intro_card(next_room_idx)

        if next_room_idx == 5 and self.boss_actor:
            for d in list(self.active_drops):
                if d.get("actor"):
                    self._hide_pooled_actor(d["actor"], 72)
            self.active_drops.clear()

            self.boss_phase = 1
            self.boss_phase2 = False
            self.boss_phase3 = False
            self.boss_hp = self.boss_max_hp
            self.boss_anim_state = "INTRO"
            self.boss_anim_timer = 0.0
            self.boss_anim_dur = 0.0
            self.boss_bomb_toss_timer = 0.0
            self.boss_stagger_cd = 0.0
            self.boss_burst_dmg = 0.0
            self.boss_burst_window = 0.0
            self.boss_p2_hounds_queue.clear()
            self.boss_p2_hound_timer = 0.0
            self.boss_p2_hounds_spawned = 0
            self.boss_hound_wave_timer = 11.5
            self.boss_hound_waves_count = 0
            self.boss_p3_spark_cd = 0.0
            for bm in self.active_boss_bombs:
                if bm.get("ring_actor"):
                    self._hide_pooled_actor(bm["ring_actor"], 92)
            self.active_boss_bombs.clear()
            self.boss_laser = None
            self.boss_spawn_xy = (10850.0, 0.0)
            self.boss_heal_spawn_timer = 16.0
            self.boss_intro_timer = 3.55
            self.boss_intro_dur = 3.55
            self.boss_alert_timer = 5.50
            self.grace_timer = 3.80
            self.boss_cam_focus_timer = 0.62
            self.boss_slam_done = False
            self.s5_drop_timer = 22.0
            self.s5_drop_toggle = 0

            self.boss_actor.set_actor_location_and_rotation(
                unreal.Vector(self.boss_spawn_xy[0], self.boss_spawn_xy[1], -210.0),
                unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0),
                False, True
            )
            self.boss_actor.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            self.boss_actor.set_actor_hidden_in_game(False)
            self.boss_actor.set_actor_enable_collision(True)
            self._set_enemy_hitflash(self.boss_actor, 0.0)
            self._update_boss_emissive_visuals(1)
            b_skm, b_zoff = self._apply_mixamo_to_enemy(self.boss_actor, "boss", 150.0)
            b_smc = b_head = b_arml = b_armr = b_aura = None
            for sc in self.boss_actor.get_components_by_class(unreal.StaticMeshComponent):
                sn = sc.get_name()
                if "BossVisualMesh" in sn:
                    b_smc = sc
                    sc.set_relative_location(unreal.Vector(0.0, 0.0, -150.0), False, True)
                    sc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                    if b_skm:
                        sc.set_visibility(False, False)
                        sc.set_hidden_in_game(True, False)
                elif "BossHeadMesh" in sn:
                    b_head = sc
                    sc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                    if b_skm:
                        sc.set_visibility(False, False)
                        sc.set_hidden_in_game(True, False)
                elif "BossArmL" in sn:
                    b_arml = sc
                    sc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                    if b_skm:
                        sc.set_visibility(False, False)
                        sc.set_hidden_in_game(True, False)
                elif "BossArmR" in sn:
                    b_armr = sc
                    sc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, True)
                    if b_skm:
                        sc.set_visibility(False, False)
                        sc.set_hidden_in_game(True, False)
                elif "BossFrenzyAura" in sn:
                    b_aura = sc
                    self.boss_aura_mesh = sc
                    sc.set_visibility(False, False)
                    sc.set_hidden_in_game(True, False)
                    sc.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            p1 = BOSS_PHASE_STATS[1]
            self.active_enemies[self.boss_actor] = {
                "hp": self.boss_max_hp,
                "max_hp": self.boss_max_hp,
                "damage": p1["melee_dmg"],
                "speed": p1["speed"],
                "base_z": 160.0,
                "col_radius": 58.0,
                "variant": "boss",
                "is_boss": True,
                "is_beast": False,
                "is_boss_minion": False,
                "mixamo_skm": b_skm,
                "mixamo_z_off": b_zoff,
                "cur_mixamo_anim": None,
                "atk_cd": 0.0,
                "ranged_cd": 1.35,
                "laser_cd": 5.2,
                "bomb_cd": 3.8,
                "dash_cd": 6.8,
                "dash_timer": 0.0,
                "dash_dir": unreal.Vector(-1.0, 0.0, 0.0),
                "atk_telegraph": None,
                "emerge_timer": 0.0,
                "emerge_dir": unreal.Vector(-1.0, 0.0, 0.0),
                "vis_smc": b_smc,
                "head_smc": b_head,
                "arm_l_smc": b_arml,
                "arm_r_smc": b_armr,
                "aura_smc": b_aura,
                "steer_cache_timer": 0.0,
                "steer_cache_dir": None,
                "cur_yaw": 180.0,
                "strafe_sign": 1.0,
                "step_freq": 5.8,
                "windup_timer": 0.0,
                "flash_timer": 0.0,
                "flash_hs": False,
                "flinch_timer": 0.0,
                "flinch_power": 0.0,
                "lunge_timer": 0.0,
                "kb_vel": unreal.Vector(0.0, 0.0, 0.0),
                "phase": 0.0,
            }
            # Plus de Vida al 100% garantizado justo detras de donde emerge el Jefe Final OMEGA-09!
            self._activate_random_drop("Medkit", unreal.Vector(9850.0, 0.0, 52.0), full_heal=True)
            self.play_sfx(world, "SFX_Boss_Alert", vol_mult=1.0, pitch=1.0)
            self.play_sfx(world, "SFX_Boss_Awaken", vol_mult=0.98, pitch=1.0)
            self.show_banner("☠ FINAL BOSS: OMEGA-09  ·  PLUS DE VIDA 100% DETRAS DEL JEFE ☠", 2.1)
        else:
            for _ in range(3):
                self._spawn_one_enemy_in_current_room(world)
            sec_title = r_cfg.get("display_name", f"SECTOR {next_room_idx}")
            self.show_banner(f"{sec_title}  ·  {self.room_total_enemies} infectados", 1.9)

    def _trace_horizontal_clear(self, world, start_pos, dir_x, dir_y, reach, ignore_list):
        """Comprueba si hay obstaculo solido frente al enemigo y devuelve fraccion libre [0..1]."""
        try:
            end_pos = unreal.Vector(start_pos.x + dir_x * reach, start_pos.y + dir_y * reach, start_pos.z)
            hr = unreal.SystemLibrary.line_trace_single(
                world, start_pos, end_pos, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                False, ignore_list, unreal.DrawDebugTrace.NONE, True
            )
            if hr:
                ht = hr.to_tuple()
                if ht[0]:
                    return float(ht[2])
        except Exception:
            pass
        return 1.0

    def _hide_enemy_hp_widget(self, e_data):
        bb = e_data.get("hp_bb")
        if self._is_live_comp(bb):
            try:
                bb.set_visibility(False, True)
                bb.set_hidden_in_game(True, True)
            except Exception:
                pass
        for key in ("hp_bg", "hp_fill", "hp_text"):
            comp = e_data.get(key)
            if self._is_live_comp(comp):
                try:
                    comp.set_visibility(False, False)
                    comp.set_hidden_in_game(True, False)
                except Exception:
                    pass

    def _update_enemy_hp_widget(self, e_act, e_data, p_loc=None):
        if e_data.get("is_boss") or not e_act:
            return
        bb = e_data.get("hp_bb")
        if self._is_live_comp(bb) and p_loc is not None:
            e_loc = e_act.get_actor_location()
            yaw_p = math.degrees(math.atan2(p_loc.y - e_loc.y, p_loc.x - e_loc.x))
            prev_y = float(e_data.get("last_bb_yaw", -9999.0))
            dy_bb = abs(((yaw_p - prev_y + 180.0) % 360.0) - 180.0)
            if dy_bb > 2.0 or prev_y < -9000.0:
                e_data["last_bb_yaw"] = yaw_p
                try:
                    bb.set_world_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_p), False, False)
                except Exception:
                    pass
        max_hp = max(1.0, float(e_data.get("max_hp", 100.0)))
        cur_hp = max(0.0, float(e_data.get("hp", max_hp)))
        hp_int = int(math.ceil(cur_hp))
        frac = max(0.0, min(1.0, cur_hp / max_hp))
        disp_frac = float(e_data.get("disp_hp_frac", frac))
        if abs(disp_frac - frac) > 0.002:
            disp_frac += (frac - disp_frac) * 0.24
            e_data["disp_hp_frac"] = disp_frac
            hp_fl = e_data.get("hp_fill")
            if self._is_live_comp(hp_fl):
                try:
                    pulse_z = 1.0 + 0.28 * float(e_data.get("flash_timer", 0.0)) / 0.15
                    fill_sy = max(0.006, 0.42 * disp_frac)
                    hp_fl.set_relative_scale3d(unreal.Vector(0.028, fill_sy, 0.036 * pulse_z))
                    hp_fl.set_relative_location(unreal.Vector(1.3, 21.0 * (1.0 - disp_frac), 0.0), False, False)
                except Exception:
                    pass
        tier = 2 if frac > 0.55 else (1 if frac > 0.25 else 0)

        if hp_int != e_data.get("last_hp_int", -1):
            e_data["last_hp_int"] = hp_int
            hp_tx = e_data.get("hp_text")
            if self._is_live_comp(hp_tx):
                try:
                    hp_tx.set_text(unreal.Text(f"{hp_int} HP"))
                except Exception:
                    pass
            hp_fl = e_data.get("hp_fill")
            if self._is_live_comp(hp_fl):
                try:
                    fill_sy = max(0.006, 0.42 * disp_frac)
                    hp_fl.set_relative_scale3d(unreal.Vector(0.028, fill_sy, 0.036))
                    hp_fl.set_relative_location(unreal.Vector(1.3, 21.0 * (1.0 - disp_frac), 0.0), False, False)
                except Exception:
                    pass

        if tier != e_data.get("last_hp_tier", -1):
            e_data["last_hp_tier"] = tier
            dmi = e_data.get("hp_fill_dmi")
            if self._is_live_comp(dmi):
                if tier == 2:
                    bc = unreal.LinearColor(0.14, 0.95, 0.36, 1.0)
                    ec = unreal.LinearColor(0.24, 1.65, 0.55, 1.0)
                elif tier == 1:
                    bc = unreal.LinearColor(0.98, 0.72, 0.14, 1.0)
                    ec = unreal.LinearColor(1.45, 0.95, 0.18, 1.0)
                else:
                    bc = unreal.LinearColor(0.98, 0.16, 0.14, 1.0)
                    ec = unreal.LinearColor(1.55, 0.22, 0.18, 1.0)
                try:
                    dmi.set_vector_parameter_value("BaseColor", bc)
                    dmi.set_vector_parameter_value("EmissiveColor", ec)
                except Exception:
                    pass

    def _obstacle_segment_clear(self, room_idx, sx, sy, dx, dy, reach, pad=36.0):
        """Comprueba fraccion libre [0..1] frente al enemigo contra AABBs solidos del sector."""
        boxes = self.obstacles_by_room.get(room_idx, [])
        if not boxes:
            return 1.0
        vx = dx * reach
        vy = dy * reach
        best_t = 1.0
        nx_step = sx + dx * 12.0
        ny_step = sy + dy * 12.0
        for xmin, xmax, ymin, ymax, _lbl in boxes:
            ex0 = xmin - pad
            ex1 = xmax + pad
            ey0 = ymin - pad
            ey1 = ymax + pad
            if abs(vx) < 1e-6:
                if sx < ex0 or sx > ex1:
                    continue
                t0, t1 = 0.0, 1.0
            else:
                invx = 1.0 / vx
                tx0 = (ex0 - sx) * invx
                tx1 = (ex1 - sx) * invx
                if tx0 > tx1:
                    tx0, tx1 = tx1, tx0
                t0 = max(0.0, tx0)
                t1 = min(1.0, tx1)
            if abs(vy) < 1e-6:
                if sy < ey0 or sy > ey1:
                    continue
            else:
                invy = 1.0 / vy
                ty0 = (ey0 - sy) * invy
                ty1 = (ey1 - sy) * invy
                if ty0 > ty1:
                    ty0, ty1 = ty1, ty0
                t0 = max(t0, ty0)
                t1 = min(t1, ty1)
            if t0 <= t1 and t1 > 0.0:
                if t0 > 0.0:
                    if t0 < best_t:
                        best_t = t0
                else:
                    cx = 0.5 * (xmin + xmax)
                    cy = 0.5 * (ymin + ymax)
                    d_now = (sx - cx) ** 2 + (sy - cy) ** 2
                    d_next = (nx_step - cx) ** 2 + (ny_step - cy) ** 2
                    if d_next < d_now and 0.02 < best_t:
                        best_t = 0.02
        return best_t

    def _resolve_enemy_obstacles(self, room_idx, x, y, radius=36.0, is_boss=False):
        """Impide fisicamente que zombis/perros/jefe traspasen objetos, pilares o muros del sector."""
        nx, ny = float(x), float(y)
        r2 = radius * radius
        boxes = self.obstacles_by_room.get(room_idx, [])
        for _ in range(2):
            for xmin, xmax, ymin, ymax, _lbl in boxes:
                cx = max(xmin, min(xmax, nx))
                cy = max(ymin, min(ymax, ny))
                vx = nx - cx
                vy = ny - cy
                d2 = vx * vx + vy * vy
                if d2 < r2:
                    if d2 > 1e-6:
                        d = math.sqrt(d2)
                        nx = cx + (vx / d) * radius
                        ny = cy + (vy / d) * radius
                    else:
                        dl = nx - xmin
                        dr = xmax - nx
                        db = ny - ymin
                        dt = ymax - ny
                        m = min(dl, dr, db, dt)
                        if m == dl:
                            nx = xmin - radius
                        elif m == dr:
                            nx = xmax + radius
                        elif m == db:
                            ny = ymin - radius
                        else:
                            ny = ymax + radius
        rc = ROOMS_CONFIG.get(room_idx)
        if rc:
            shape = rc.get("shape", "RectangleGable")
            in_room_box = (rc["x_min"] - 10.0) <= nx <= (rc["x_max"] + 10.0) and abs(ny) <= (rc["y_half"] + 10.0)
            if shape == "OctagonDome" and in_room_box:
                # Sala 3 BioLab Octogonal: 4 muros diagonales a 45 deg (distancia exacta desde esquina = 340cm)
                s2 = 0.70710678
                min_corner_d = 340.0 + radius
                x0, x1, yh = rc["x_min"], rc["x_max"], rc["y_half"]
                for dist_c, ux, uy in (
                    (((nx - x0) + (ny + yh)) * s2,  s2,  s2),
                    (((nx - x0) + (yh - ny)) * s2,  s2, -s2),
                    (((x1 - nx) + (ny + yh)) * s2, -s2,  s2),
                    (((x1 - nx) + (yh - ny)) * s2, -s2, -s2),
                ):
                    if dist_c < min_corner_d:
                        push = min_corner_d - dist_c
                        nx += ux * push
                        ny += uy * push
            elif shape == "HexTunnel" and in_room_box:
                # Sala 4 Tunel Hexagonal: 4 esquinas biseladas SM_Arch_CornerChamfer
                s2 = 0.70710678
                min_corner_d = 124.0 + radius
                x0, x1, yh = rc["x_min"], rc["x_max"], rc["y_half"]
                for dist_c, ux, uy in (
                    (((nx - x0) + (ny + yh)) * s2,  s2,  s2),
                    (((nx - x0) + (yh - ny)) * s2,  s2, -s2),
                    (((x1 - nx) + (ny + yh)) * s2, -s2,  s2),
                    (((x1 - nx) + (yh - ny)) * s2, -s2, -s2),
                ):
                    if dist_c < min_corner_d:
                        push = min_corner_d - dist_c
                        nx += ux * push
                        ny += uy * push
            elif shape == "CircleRotunda":
                # Sala 5 Rotonda Circular (elipse 1400 x 1160 centrada en X=9100, Y=0)
                pad_e = max(radius + 20.0, 72.0 if is_boss else 52.0)
                rx_lim = 1380.0 - pad_e
                ry_lim = 1140.0 - pad_e
                ex = (nx - rc["center_x"]) / rx_lim
                ey = ny / ry_lim
                er2 = ex * ex + ey * ey
                if er2 > 1.0:
                    inv_e = 1.0 / math.sqrt(er2)
                    nx = rc["center_x"] + ex * inv_e * rx_lim
                    ny = ey * inv_e * ry_lim
            if not is_boss and shape != "CircleRotunda":
                if (rc["x_min"] - 10.0) <= x <= (rc["x_max"] + 10.0) and abs(y) <= (rc["y_half"] + 10.0):
                    pad_w = max(radius, 42.0)
                    nx = max(rc["x_min"] + pad_w, min(rc["x_max"] - pad_w, nx))
                    ny = max(-rc["y_half"] + pad_w, min(rc["y_half"] - pad_w, ny))
        return nx, ny

    def _update_room_spawner_and_ai(self, world, pawn, dt):
        r_cfg = ROOMS_CONFIG[self.current_room]
        p_loc = pawn.get_actor_location()

        max_concurrent = int(r_cfg.get("max_concurrent", 6))
        non_boss_alive = sum(1 for d in self.active_enemies.values() if not d.get("is_boss"))
        can_spawn_more = (self.current_room < 5) and (self.room_spawned_count < self.room_total_enemies)

        if can_spawn_more and non_boss_alive < max_concurrent:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0.0:
                self.spawn_timer = r_cfg["spawn_interval"]
                self._spawn_one_enemy_in_current_room(world)

        if self.current_room == 5 and self.boss_actor in self.active_enemies:
            self._update_sector5_supply_drops(world, dt)
            if self.boss_stagger_cd > 0.0:
                self.boss_stagger_cd = max(0.0, self.boss_stagger_cd - dt)
            if self.boss_burst_window > 0.0:
                self.boss_burst_window = max(0.0, self.boss_burst_window - dt)
                if self.boss_burst_window == 0.0:
                    self.boss_burst_dmg = 0.0
            if self.boss_bomb_toss_timer > 0.0:
                self.boss_bomb_toss_timer = max(0.0, self.boss_bomb_toss_timer - dt)
            if self.boss_p2_hounds_queue:
                self.boss_p2_hound_timer -= dt
                if self.boss_p2_hound_timer <= 0.0:
                    win_info = self.boss_p2_hounds_queue.pop(0)
                    self._spawn_boss_phase2_hound(world, win_info)
                    self.boss_p2_hound_timer = 0.35
            elif self.boss_intro_timer <= 0.0:
                # Oleadas periodicas de 3 a 4 perros cada cierto tiempo durante toda la pelea del Jefe Final
                self.boss_hound_wave_timer -= dt
                if self.boss_hound_wave_timer <= 0.0:
                    pst_w = BOSS_PHASE_STATS.get(self.boss_phase, BOSS_PHASE_STATS[1])
                    self.boss_hound_wave_timer = float(pst_w.get("hound_wave_cd", 12.0))
                    w_cnt = int(pst_w.get("hound_wave_count", 3 if self.boss_phase == 1 else 4))
                    self._summon_boss_hound_wave(world, p_loc, desired_count=w_cnt, is_phase_transition=False)

        all_items = list(self.active_enemies.items())
        all_locs = [(a, a.get_actor_location()) for a, _ in all_items if a]
        ignore_world = [pawn] + [a for a, _ in all_locs]
        ignore_steer = ignore_world + [w for w in getattr(self, "breach_window_actors", []) if w]

        for e_act, e_data in all_items:
            if not e_act:
                self.active_enemies.pop(e_act, None)
                continue
            if e_data["atk_cd"] > 0.0:
                e_data["atk_cd"] = max(0.0, e_data["atk_cd"] - dt)
            if e_data["flash_timer"] > 0.0:
                e_data["flash_timer"] = max(0.0, e_data["flash_timer"] - dt)
                self._set_enemy_hitflash(e_act, e_data["flash_timer"] / 0.15, e_data["flash_hs"])
            if e_data["flinch_timer"] > 0.0:
                e_data["flinch_timer"] = max(0.0, e_data["flinch_timer"] - dt)
            if e_data["lunge_timer"] > 0.0:
                e_data["lunge_timer"] = max(0.0, e_data["lunge_timer"] - dt)

            e_loc = e_act.get_actor_location()
            base_z = float(e_data.get("base_z", 160.0 if e_data["is_boss"] else 88.0))
            col_rad = float(e_data.get("col_radius", 58.0 if e_data["is_boss"] else (34.0 if e_data.get("is_beast") else 38.0)))

            kb_dx = e_data["kb_vel"].x * dt
            kb_dy = e_data["kb_vel"].y * dt
            e_data["kb_vel"] = e_data["kb_vel"] * max(0.0, 1.0 - dt * 8.0)

            # Fase 0 (Jefe Final): Animacion cinematica de entrada emergiendo de la compuerta del Reactor
            if e_data["is_boss"] and self.boss_intro_timer > 0.0:
                self.boss_anim_state = "INTRO"
                self.boss_intro_timer = max(0.0, self.boss_intro_timer - dt)
                ip = max(0.0, min(1.0, 1.0 - (self.boss_intro_timer / max(0.1, self.boss_intro_dur))))
                if ip < 0.72:
                    u = ip / 0.72
                    ease_r = u * u * (3.0 - 2.0 * u)
                    cur_z = -210.0 + 370.0 * ease_r
                elif ip < 0.88:
                    u2 = (ip - 0.72) / 0.16
                    cur_z = 160.0 + math.sin(u2 * math.pi) * 48.0
                else:
                    bx_sp, by_sp = self.boss_spawn_xy
                    if not self.boss_slam_done:
                        self.boss_slam_done = True
                        self.cam_shake_timer = 0.42
                        self.play_sfx(world, "SFX_Explosion", vol_mult=0.98, pitch=0.72)
                        self._spawn_explosion_fx(world, unreal.Vector(bx_sp, by_sp, 45.0), radius=360.0, is_boss_bomb=True)
                    cur_z = 160.0
                bx_sp, by_sp = self.boss_spawn_xy
                look_yaw = math.degrees(math.atan2(p_loc.y - by_sp, p_loc.x - bx_sp))
                e_data["cur_yaw"] = look_yaw
                e_act.set_actor_location_and_rotation(unreal.Vector(bx_sp, by_sp, cur_z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=look_yaw), False, False)
                self._animate_boss_rig(e_data, dt, moving=False, intro_prog=ip)
                if self.boss_intro_timer <= 0.0:
                    self.boss_anim_state = "LOCOMOTION"
                continue

            # Transiciones de Fase 2 (<=60% HP) y Fase 3 (<=10% HP) del Jefe Final antes de actuar
            if e_data["is_boss"]:
                self.boss_hp = max(0.0, e_data["hp"])
                hp_ratio = self.boss_hp / max(1.0, e_data["max_hp"])
                if self.boss_phase == 1 and self.boss_hp > 0.0 and hp_ratio <= 0.60:
                    self._trigger_boss_phase2(world, e_act, e_data, p_loc)
                if self.boss_phase == 2 and self.boss_hp > 0.0 and hp_ratio <= 0.10:
                    self._trigger_boss_phase3(world, e_act, e_data)

                # Emisivos dinamicos y chispas de sobrecalentamiento inofensivas en Fase 3
                p_osc = 0.5 + 0.5 * math.sin(self.anim_clock * (14.5 if self.boss_phase >= 3 else 5.0))
                if self.boss_phase >= 2:
                    self._update_boss_emissive_visuals(self.boss_phase, pulse=p_osc)
                if self.boss_phase >= 3:
                    self.boss_p3_spark_cd -= dt
                    if self.boss_p3_spark_cd <= 0.0:
                        self.boss_p3_spark_cd = 0.95
                        sp_off = unreal.Vector(random.uniform(-65.0, 65.0), random.uniform(-65.0, 65.0), random.uniform(-10.0, 85.0))
                        self._spawn_explosion_fx(world, e_loc + sp_off, radius=145.0, is_boss_bomb=True)

                # Animaciones expresivas prioritarias: Rugidos de Fase 2 / Fase 3 y Retroceso Fuerte (Stagger)
                if self.boss_anim_timer > 0.0 and self.boss_anim_state in ("ROAR_P2", "ROAR_P3", "HEAVY_STAGGER"):
                    self.boss_anim_timer = max(0.0, self.boss_anim_timer - dt)
                    look_yaw = math.degrees(math.atan2(p_loc.y - e_loc.y, p_loc.x - e_loc.x))
                    e_data["cur_yaw"] = look_yaw
                    e_act.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=look_yaw), False)
                    self._animate_boss_rig(e_data, dt, moving=False)
                    if self.boss_anim_timer <= 0.0:
                        self.boss_anim_state = "LOCOMOTION"
                    continue

            # Telegrafo de fijado del Jefe (con prediccion de carrera cuando track_player=True y bloqueo final de 0.12s)
            tele = e_data.get("atk_telegraph") if e_data["is_boss"] else None
            if tele:
                tele["timer"] -= dt
                if tele.get("track_player") and tele["timer"] > 0.12 and pawn:
                    p_vel_t = pawn.get_velocity()
                    lead_s = 0.34 if self.boss_phase >= 2 else 0.25
                    lx_t = max(7850.0, min(10350.0, p_loc.x + p_vel_t.x * lead_s))
                    ly_t = max(-950.0, min(950.0, p_loc.y + p_vel_t.y * lead_s))
                    tele["target"] = unreal.Vector(lx_t, ly_t, p_loc.z)
                    if tele["kind"] == "DASH":
                        ddx_t = lx_t - e_loc.x
                        ddy_t = ly_t - e_loc.y
                        dlen_t = max(1.0, math.hypot(ddx_t, ddy_t))
                        tele["dir"] = unreal.Vector(ddx_t / dlen_t, ddy_t / dlen_t, 0.0)
                t_pos = tele["target"]
                t_start = unreal.Vector(e_loc.x, e_loc.y, 218.0)
                lock_yaw = math.degrees(math.atan2(t_pos.y - e_loc.y, t_pos.x - e_loc.x))
                e_data["cur_yaw"] = lock_yaw
                e_act.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=lock_yaw), False)
                self.boss_anim_state = "TELEGRAPH_ORBS" if tele["kind"] == "ORBS" else "TELEGRAPH_DASH"
                self._animate_boss_rig(e_data, dt, moving=False)
                if self.boss_telegraph_actor and unreal.SystemLibrary.is_valid(self.boss_telegraph_actor):
                    t_diff = (t_pos + unreal.Vector(0.0, 0.0, 20.0)) - t_start
                    t_dist = max(40.0, t_diff.length())
                    t_rot = unreal.MathLibrary.find_look_at_rotation(t_start, t_pos + unreal.Vector(0.0, 0.0, 20.0))
                    pulse_r = 0.28 + 0.18 * abs(math.sin(self.anim_clock * 28.0))
                    self.boss_telegraph_actor.set_actor_location_and_rotation(t_start, t_rot, False, False)
                    self.boss_telegraph_actor.set_actor_scale3d(unreal.Vector(t_dist / 100.0, pulse_r, pulse_r))
                    self.boss_telegraph_actor.set_actor_hidden_in_game(False)
                if tele["timer"] <= 0.0:
                    e_data["atk_telegraph"] = None
                    self.boss_anim_state = "LOCOMOTION"
                    if self.boss_telegraph_actor:
                        self._hide_pooled_actor(self.boss_telegraph_actor, 96)
                    if tele["kind"] == "ORBS":
                        self._spawn_boss_ranged_orb(world, e_loc, t_pos)
                    elif tele["kind"] == "DASH":
                        e_data["dash_timer"] = 0.64
                        e_data["dash_dir"] = tele["dir"]
                        self.play_sfx(world, "SFX_Boss_BombLaunch", vol_mult=0.85, pitch=1.32)
                        self._spawn_explosion_fx(world, unreal.Vector(e_loc.x, e_loc.y, 45.0), radius=220.0, is_boss_bomb=True)
                continue

            # Fase 1: Emerger con 4 estilos distintos (FLOOR_CLAW desde alcantarilla, CEILING_DROP desde techo, FLANK_LEAP y BARRICADE_SMASH)
            if e_data["emerge_timer"] > 0.0:
                e_data["emerge_timer"] = max(0.0, e_data["emerge_timer"] - dt)
                edir = e_data["emerge_dir"]
                edur = max(0.1, float(e_data.get("emerge_dur", 0.92)))
                u_em = max(0.0, min(1.0, 1.0 - (e_data["emerge_timer"] / edur)))
                estyle = e_data.get("emerge_style", "BREACH_STALK")
                e_yaw = math.degrees(math.atan2(edir.y, edir.x))
                e_data["cur_yaw"] = e_yaw

                if estyle == "FLOOR_CLAW":
                    ease_z = u_em * u_em * (3.0 - 2.0 * u_em)
                    cur_z = (base_z - 82.0) + 82.0 * ease_z
                    em_nx, em_ny = e_loc.x + edir.x * (35.0 * dt), e_loc.y + edir.y * (35.0 * dt)
                elif estyle == "CEILING_DROP":
                    if u_em < 0.68:
                        f_fall = (u_em / 0.68) ** 2
                        cur_z = 435.0 - (435.0 - base_z) * f_fall
                    else:
                        if not e_data.get("drop_landed"):
                            e_data["drop_landed"] = True
                            self.play_sfx_3d(world, "SFX_Footstep", unreal.Vector(e_loc.x, e_loc.y, 12.0), vol_mult=0.75, pitch=0.65)
                            self._spawn_impact_burst_3d(unreal.Vector(e_loc.x, e_loc.y, 16.0), unreal.Vector(0, 0, 1), is_blood=False, scale_mult=1.35)
                        cur_z = base_z
                    em_nx, em_ny = e_loc.x + edir.x * (55.0 * dt), e_loc.y + edir.y * (55.0 * dt)
                elif estyle == "FLANK_LEAP":
                    em_step = max(e_data["speed"] * 1.28, 340.0) * dt
                    cur_z = base_z + math.sin(u_em * math.pi) * 34.0
                    em_nx, em_ny = e_loc.x + edir.x * em_step + kb_dx, e_loc.y + edir.y * em_step + kb_dy
                else:
                    em_step = max(e_data["speed"] * (1.18 if estyle == "BARRICADE_SMASH" else 1.0), 195.0) * dt
                    cur_z = base_z
                    em_nx, em_ny = e_loc.x + edir.x * em_step + kb_dx, e_loc.y + edir.y * em_step + kb_dy

                if e_data["emerge_timer"] < 0.32 or estyle in ("FLOOR_CLAW", "CEILING_DROP"):
                    em_nx, em_ny = self._resolve_enemy_obstacles(self.current_room, em_nx, em_ny, radius=col_rad, is_boss=False)
                e_act.set_actor_location_and_rotation(unreal.Vector(em_nx, em_ny, cur_z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=e_yaw), False, False)
                self._animate_enemy_visual_mesh(e_data, dt, moving=True)
                self._update_enemy_hp_widget(e_act, e_data, p_loc)
                continue

            # Fase 2: Persecucion organica (rodear obstaculos + separacion + paso asimetrico + amague)
            dx = p_loc.x - e_loc.x
            dy = p_loc.y - e_loc.y
            dist_2d = math.hypot(dx, dy)
            moving = False

            if dist_2d > 1.0:
                inv_d = 1.0 / dist_2d
                dir_x = dx * inv_d
                dir_y = dy * inv_d
                melee_reach = 215.0 if e_data["is_boss"] else (142.0 if e_data.get("variant") == "fat" else 135.0)
                spd_base = float(e_data["speed"])

                # Separacion entre enemigos para formar horda abierta (no se apilan en un punto)
                sep_x, sep_y = 0.0, 0.0
                if spd_base > 1.0:
                    for other_a, o_loc in all_locs:
                        if other_a is e_act:
                            continue
                        sdx = e_loc.x - o_loc.x
                        sdy = e_loc.y - o_loc.y
                        sdist2 = sdx * sdx + sdy * sdy
                        if 1.0 < sdist2 < 14400.0:  # < 120 cm
                            sdist = math.sqrt(sdist2)
                            w_sep = (120.0 - sdist) / 120.0
                            sep_x += (sdx / sdist) * w_sep
                            sep_y += (sdy / sdist) * w_sep

                # Rumbo organico con zig-zag sutil si esta lejos + evasion de obstaculos (cache 0.12s anti-stutter)
                steer_x, steer_y = dir_x + sep_x * 1.15, dir_y + sep_y * 1.15
                if spd_base > 1.0 and dist_2d > 210.0:
                    ph_w = self.anim_clock * 2.1 + e_data.get("phase", 0.0)
                    perp_x, perp_y = -dir_y, dir_x
                    weave_amp = 0.34 if e_data.get("is_beast") else 0.24
                    wv = math.sin(ph_w) * e_data.get("strafe_sign", 1.0) * weave_amp
                    steer_x += perp_x * wv
                    steer_y += perp_y * wv

                slen = math.hypot(steer_x, steer_y)
                if slen > 1e-4:
                    steer_x /= slen
                    steer_y /= slen

                if spd_base > 1.0 and dist_2d > melee_reach:
                    e_data["steer_cache_timer"] = max(0.0, float(e_data.get("steer_cache_timer", 0.0)) - dt)
                    reach_s = 165.0 if e_data.get("is_beast") else 145.0
                    c0_box = self._obstacle_segment_clear(self.current_room, e_loc.x, e_loc.y, steer_x, steer_y, reach_s, pad=col_rad)
                    if e_data["steer_cache_timer"] > 0.0 and e_data.get("steer_cache_dir") is not None and c0_box < 0.96:
                        steer_x, steer_y = e_data["steer_cache_dir"]
                    else:
                        low_pos = unreal.Vector(e_loc.x, e_loc.y, 34.0)
                        c0_tr = 1.0
                        if c0_box >= 0.94:
                            c0_tr = self._trace_horizontal_clear(world, low_pos, steer_x, steer_y, reach_s, ignore_steer)
                        if min(c0_box, c0_tr) < 0.94:
                            ang0 = math.atan2(steer_y, steer_x)
                            s_pref = e_data.get("strafe_sign", 1.0)
                            cand_offs = (s_pref * 0.48, -s_pref * 0.48, s_pref * 0.92, -s_pref * 0.92, s_pref * 1.38, -s_pref * 1.38, s_pref * 1.85, -s_pref * 1.85)
                            best_ang = ang0
                            best_score = min(c0_box, c0_tr)
                            chosen_off = 0.0
                            for off in cand_offs:
                                ca = ang0 + off
                                cx_d, cy_d = math.cos(ca), math.sin(ca)
                                cb = self._obstacle_segment_clear(self.current_room, e_loc.x, e_loc.y, cx_d, cy_d, reach_s + 20.0, pad=col_rad)
                                ct = self._trace_horizontal_clear(world, low_pos, cx_d, cy_d, reach_s + 15.0, ignore_steer) if cb > best_score * 0.7 else cb
                                clr = min(cb, ct)
                                align = max(0.05, math.cos(off) * 0.35 + 0.65)
                                score = clr * align + (0.04 if (off * s_pref > 0.0) else 0.0)
                                if score > best_score:
                                    best_score = score
                                    best_ang = ca
                                    chosen_off = off
                            steer_x, steer_y = math.cos(best_ang), math.sin(best_ang)
                            e_data["steer_cache_dir"] = (steer_x, steer_y)
                            e_data["steer_cache_timer"] = 0.12
                            if abs(chosen_off) > 0.15:
                                e_data["strafe_sign"] = 1.0 if chosen_off > 0.0 else -1.0
                        else:
                            e_data["steer_cache_dir"] = None

                # Giro exponencial fluido + inclinacion lateral (banking) al doblar esquinas + seguimiento de cabeza al jugador!
                target_yaw = math.degrees(math.atan2(steer_y, steer_x))
                cur_yaw = e_data.get("cur_yaw", target_yaw)
                diff_yaw = ((target_yaw - cur_yaw + 180.0) % 360.0) - 180.0
                turn_rate = 9.5 if e_data.get("is_beast") else 5.8
                cur_yaw = cur_yaw + diff_yaw * min(1.0, dt * turn_rate)
                e_data["cur_yaw"] = cur_yaw
                tgt_bank = max(-18.0, min(18.0, diff_yaw * (0.34 if e_data.get("is_beast") else 0.14)))
                e_data["bank_roll"] = float(e_data.get("bank_roll", 0.0)) + (tgt_bank - float(e_data.get("bank_roll", 0.0))) * min(1.0, dt * 10.0)
                player_abs_yaw = math.degrees(math.atan2(dy, dx))
                e_data["player_yaw_rel"] = max(-32.0, min(32.0, ((player_abs_yaw - cur_yaw + 180.0) % 360.0) - 180.0))
                upright_rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=cur_yaw)

                if dist_2d > melee_reach * 0.85 and spd_base > 1.0:
                    moving = True
                    freq = e_data.get("step_freq", 6.5)
                    ph_g = self.anim_clock * freq + e_data.get("phase", 0.0)
                    if e_data["is_boss"]:
                        d_tmr = float(e_data.get("dash_timer", 0.0))
                        if d_tmr > 0.0:
                            new_dtmr = max(0.0, d_tmr - dt)
                            e_data["dash_timer"] = new_dtmr
                            dd = e_data.get("dash_dir", unreal.Vector(steer_x, steer_y, 0.0))
                            step = 960.0 * dt
                            nx, ny = e_loc.x + dd.x * step, e_loc.y + dd.y * step
                            nx = max(7820.0, min(10360.0, nx))
                            ny = max(-960.0, min(960.0, ny))
                            nx, ny = self._resolve_enemy_obstacles(self.current_room, nx, ny, radius=col_rad, is_boss=True)
                            e_act.set_actor_location_and_rotation(unreal.Vector(nx, ny, base_z), upright_rot, False, False)
                            if new_dtmr <= 0.0:
                                slam_pos = unreal.Vector(nx, ny, 42.0)
                                self.play_sfx_3d(world, "SFX_Explosion", slam_pos, vol_mult=0.92, pitch=0.68)
                                self._spawn_explosion_fx(world, slam_pos, radius=390.0, is_boss_bomb=True)
                                self.cam_shake_timer = max(self.cam_shake_timer, 0.30)
                                d_slam = math.hypot(p_loc.x - nx, p_loc.y - ny)
                                if d_slam <= 375.0:
                                    slam_dmg = float(BOSS_PHASE_STATS[self.boss_phase].get("slam_dmg", 28.0))
                                    self.apply_damage_to_player(world, slam_dmg, pawn, attacker_loc=slam_pos)
                        else:
                            laser_slow = 0.0 if self.boss_laser else 1.0
                            gait_mult = (0.94 + 0.12 * (math.sin(ph_g) ** 2)) * laser_slow
                            step = spd_base * gait_mult * dt
                            nx = max(7820.0, min(10360.0, e_loc.x + steer_x * step + kb_dx))
                            ny = max(-960.0, min(960.0, e_loc.y + steer_y * step + kb_dy))
                            nx, ny = self._resolve_enemy_obstacles(self.current_room, nx, ny, radius=col_rad, is_boss=True)
                            e_act.set_actor_location_and_rotation(
                                unreal.Vector(nx, ny, base_z),
                                upright_rot, False, False
                            )
                    else:
                        # Salto depredador para Perros Zombi + Brinquito lateral esquivo para Zombis Enanos!
                        leap_z = 0.0
                        dwarf_dodge_vx = dwarf_dodge_vy = 0.0
                        if e_data.get("is_beast"):
                            e_data["leap_cd"] = max(0.0, float(e_data.get("leap_cd", 2.0)) - dt)
                            if e_data.get("leap_timer", 0.0) <= 0.0 and e_data["leap_cd"] <= 0.0 and 195.0 < dist_2d < 335.0 and e_data["flinch_timer"] <= 0.0:
                                e_data["leap_timer"] = 0.38
                                e_data["leap_cd"] = random.uniform(2.6, 4.2)
                            if e_data.get("leap_timer", 0.0) > 0.0:
                                e_data["leap_timer"] = max(0.0, e_data["leap_timer"] - dt)
                                u_lp = 1.0 - (e_data["leap_timer"] / 0.38)
                                leap_z = math.sin(u_lp * math.pi) * 28.0
                        elif e_data.get("variant") == "dwarf":
                            e_data["hop_cd"] = max(0.0, float(e_data.get("hop_cd", 2.2)) - dt)
                            if e_data.get("hop_timer", 0.0) <= 0.0 and e_data["hop_cd"] <= 0.0 and 175.0 < dist_2d < 560.0 and e_data["flinch_timer"] <= 0.0:
                                e_data["hop_timer"] = 0.36
                                e_data["hop_cd"] = random.uniform(2.1, 3.5)
                                e_data["hop_side"] = random.choice((-1.0, 1.0))
                            if e_data.get("hop_timer", 0.0) > 0.0:
                                e_data["hop_timer"] = max(0.0, e_data["hop_timer"] - dt)
                                u_hp = 1.0 - (e_data["hop_timer"] / 0.36)
                                leap_z = math.sin(u_hp * math.pi) * 24.0
                                h_side = float(e_data.get("hop_side", 1.0))
                                dwarf_dodge_vx = (-dir_y * h_side) * spd_base * 0.92
                                dwarf_dodge_vy = ( dir_x * h_side) * spd_base * 0.92
                        # Impulso asimetrico de paso/arrastre de zombi real (media ~0.98 para preservar el balance exacto!)
                        e_data["dist_to_player"] = dist_2d
                        if e_data.get("is_beast"):
                            gait_mult = 0.86 + 0.28 * (math.sin(ph_g) ** 2)
                        elif e_data.get("variant") == "fat":
                            # Paso pesado bamboleante con frenado al estampar cada pie
                            gait_mult = 0.78 + 0.40 * (math.sin(ph_g) ** 2)
                        elif e_data.get("variant") == "dwarf":
                            # Correteo erratico nervioso
                            gait_mult = 0.84 + 0.32 * abs(math.sin(ph_g * 1.5))
                        elif e_data.get("sub_arch") == "guard":
                            # Zancada depredadora encorvada
                            gait_mult = 0.80 + 0.42 * (math.sin(ph_g) ** 2)
                        else:
                            # Cojera clasica de caminante: tiron al apoyar la pierna sana y pausa al arrastrar la otra!
                            lurch = max(0.0, math.sin(ph_g + 0.35 * math.sin(ph_g)))
                            gait_mult = 0.56 + 0.68 * lurch + 0.16 * (math.sin(ph_g) ** 2)
                        if e_data.get("leap_timer", 0.0) > 0.0:
                            gait_mult = 1.26
                        spd_mult = (0.30 if e_data["flinch_timer"] > 0.0 else gait_mult)
                        want_vx = steer_x * spd_base * spd_mult + dwarf_dodge_vx
                        want_vy = steer_y * spd_base * spd_mult + dwarf_dodge_vy
                        inert = min(1.0, dt * (11.5 if e_data.get("is_beast") else 8.2))
                        vx = float(e_data.get("vel_x", want_vx)) + (want_vx - float(e_data.get("vel_x", want_vx))) * inert
                        vy = float(e_data.get("vel_y", want_vy)) + (want_vy - float(e_data.get("vel_y", want_vy))) * inert
                        e_data["vel_x"] = vx
                        e_data["vel_y"] = vy
                        nx, ny = self._resolve_enemy_obstacles(self.current_room, e_loc.x + vx * dt + kb_dx, e_loc.y + vy * dt + kb_dy, radius=col_rad, is_boss=False)
                        e_act.set_actor_location_and_rotation(
                            unreal.Vector(nx, ny, base_z + leap_z),
                            upright_rot, False, False
                        )
                else:
                    if spd_base > 1.0 or abs(kb_dx) > 1e-4 or abs(kb_dy) > 1e-4:
                        nx, ny = self._resolve_enemy_obstacles(self.current_room, e_loc.x + kb_dx, e_loc.y + kb_dy, radius=col_rad, is_boss=e_data["is_boss"])
                    else:
                        nx, ny = e_loc.x, e_loc.y
                    e_act.set_actor_location_and_rotation(
                        unreal.Vector(nx, ny, base_z),
                        upright_rot, False, False
                    )

                # Amague visible antes del golpe cuerpo a cuerpo
                wup = e_data.get("windup_timer", 0.0)
                if wup > 0.0:
                    wup = max(0.0, wup - dt)
                    e_data["windup_timer"] = wup
                    if wup == 0.0 and dist_2d <= melee_reach + 36.0 and e_data["flinch_timer"] <= 0.0:
                        e_data["atk_cd"] = float(r_cfg.get("atk_cd", 1.05))
                        e_data["lunge_timer"] = 0.22
                        self.apply_damage_to_player(world, e_data["damage"], pawn, attacker_loc=e_loc)
                elif dist_2d <= melee_reach and e_data["atk_cd"] <= 0.0 and e_data["flinch_timer"] <= 0.0:
                    e_data["windup_timer"] = 0.20

            if e_data["is_boss"]:
                if self.boss_laser:
                    self.boss_anim_state = "LASER_CHARGE" if self.boss_laser["state"] == "CHARGING" else "LASER_FIRE"
                elif self.boss_bomb_toss_timer > 0.0:
                    self.boss_anim_state = "BOMB_TOSS"
                else:
                    self.boss_anim_state = "LOCOMOTION"
                self._animate_boss_rig(e_data, dt, moving=moving)
            else:
                self._animate_enemy_visual_mesh(e_data, dt, moving=moving)
                self._update_enemy_hp_widget(e_act, e_data, p_loc)

            if e_data["is_boss"]:
                pst = BOSS_PHASE_STATS[self.boss_phase]
                e_data["ranged_cd"] -= dt
                e_data["laser_cd"] = e_data.get("laser_cd", pst["laser_cd"]) - dt
                e_data["bomb_cd"] = e_data.get("bomb_cd", pst["bomb_cd"]) - dt
                e_data["dash_cd"] = e_data.get("dash_cd", pst["dash_cd"]) - dt

                if e_data["laser_cd"] <= 0.0 and (not self.boss_laser) and 240.0 < dist_2d < 2500.0:
                    e_data["laser_cd"] = pst["laser_cd"]
                    self._start_boss_laser(world, e_loc, p_loc)
                elif e_data["bomb_cd"] <= 0.0 and dist_2d > 220.0:
                    e_data["bomb_cd"] = pst["bomb_cd"]
                    self.boss_bomb_toss_timer = 0.48
                    self._launch_boss_bombs(world, e_loc, p_loc)
                elif e_data["ranged_cd"] <= 0.0 and (not e_data.get("atk_telegraph")) and (not self.boss_laser) and dist_2d > 220.0:
                    e_data["ranged_cd"] = pst["ranged_cd"]
                    self.play_sfx(world, "SFX_Boss_Telegraph", vol_mult=0.85, pitch=1.0)
                    p_vel_o = pawn.get_velocity() if pawn else unreal.Vector(0.0, 0.0, 0.0)
                    lead_o = 0.34 if self.boss_phase >= 2 else 0.25
                    tgt_o = unreal.Vector(
                        max(7850.0, min(10350.0, p_loc.x + p_vel_o.x * lead_o)),
                        max(-950.0, min(950.0, p_loc.y + p_vel_o.y * lead_o)),
                        p_loc.z,
                    )
                    e_data["atk_telegraph"] = {
                        "kind": "ORBS",
                        "timer": pst["orb_telegraph"],
                        "target": tgt_o,
                        "track_player": True,
                    }

                if e_data["dash_cd"] <= 0.0 and (not e_data.get("atk_telegraph")) and 280.0 < dist_2d < 1300.0 and (not self.boss_laser):
                    e_data["dash_cd"] = pst["dash_cd"]
                    inv_d2 = 1.0 / max(1.0, dist_2d)
                    self.play_sfx(world, "SFX_Boss_Telegraph", vol_mult=0.85, pitch=0.78)
                    e_data["atk_telegraph"] = {
                        "kind": "DASH",
                        "timer": pst["dash_telegraph"],
                        "target": unreal.Vector(p_loc.x, p_loc.y, p_loc.z),
                        "dir": unreal.Vector(dx * inv_d2, dy * inv_d2, 0.0),
                        "track_player": True,
                    }

        if self.active_boss_projectiles:
            rem_projs = []
            for bp in self.active_boss_projectiles:
                b_act = bp["actor"]
                bp["life"] -= dt
                if not b_act or not unreal.SystemLibrary.is_valid(b_act) or bp["life"] <= 0.0:
                    self._hide_pooled_actor(b_act, 85)
                    continue
                b_loc = b_act.get_actor_location()
                new_loc = b_loc + bp["dir"] * (1580.0 * dt)
                # Pilares y barricadas bloquean los orbes del Jefe!
                blocked_orb = False
                try:
                    hr_o = unreal.SystemLibrary.line_trace_single(
                        world, b_loc, new_loc, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                        False, ignore_world, unreal.DrawDebugTrace.NONE, True
                    )
                    if hr_o and hr_o.to_tuple()[0]:
                        blocked_orb = True
                except Exception:
                    pass
                if blocked_orb:
                    self._spawn_explosion_fx(world, b_loc, radius=135.0, is_boss_bomb=True)
                    self._hide_pooled_actor(b_act, 85)
                    continue
                # Estetica realista del proyectil SM_Boss_OrbProjectile: pulso y giro giroscopico en vuelo
                sc_orb = 1.05 + 0.16 * math.sin(self.anim_clock * 24.0 + bp.get("phase", 0.0))
                b_act.set_actor_scale3d(unreal.Vector(sc_orb, sc_orb, sc_orb))
                b_act.set_actor_location_and_rotation(
                    new_loc,
                    unreal.Rotator(roll=(self.anim_clock * 360.0) % 360.0, pitch=(self.anim_clock * 210.0) % 360.0, yaw=(self.anim_clock * 480.0) % 360.0),
                    False, False,
                )
                if (new_loc - p_loc).length() < 72.0:
                    self._spawn_explosion_fx(world, new_loc, radius=150.0, is_boss_bomb=True)
                    self.apply_damage_to_player(world, bp["damage"], pawn, attacker_loc=new_loc)
                    self._hide_pooled_actor(b_act, 85)
                    continue
                rem_projs.append(bp)
            self.active_boss_projectiles = rem_projs

        self._update_boss_laser(world, pawn, ignore_world, dt)
        self._update_boss_bombs(world, pawn, dt)

    def _summon_boss_hound_wave(self, world, p_loc, desired_count=3, is_phase_transition=False):
        """Invoca una oleada controlada de 3 o 4 sabuesos desde las brechas radiales de Sala 5 mas alejadas del jugador."""
        s5_wins = list(self.windows_by_room.get(5, []))
        if not s5_wins:
            return 0
        alive_minions = sum(1 for d in self.active_enemies.values() if d.get("is_boss_minion")) + len(self.boss_p2_hounds_queue)
        max_alive_cap = 6
        to_spawn = min(int(desired_count), max(0, max_alive_cap - alive_minions))
        if to_spawn <= 0:
            return 0

        def _dist_pl(w):
            wl = w["actor"].get_actor_location()
            return math.hypot(wl.x - p_loc.x, wl.y - p_loc.y)

        s5_sorted = sorted(s5_wins, key=_dist_pl, reverse=True)
        safe_wins = [w for w in s5_sorted if _dist_pl(w) >= 380.0]
        pool_wins = safe_wins if len(safe_wins) >= 2 else s5_sorted
        chosen = [pool_wins[i % len(pool_wins)] for i in range(to_spawn)]
        self.boss_p2_hounds_queue.extend(chosen)
        self.boss_p2_hound_timer = 0.22
        self.boss_hound_waves_count += 1
        if not is_phase_transition and self.boss_actor and unreal.SystemLibrary.is_valid(self.boss_actor):
            b_loc = self.boss_actor.get_actor_location()
            self.play_sfx_3d(world, "SFX_Boss_Roar", b_loc, vol_mult=0.88, pitch=1.12)
            self._spawn_explosion_fx(world, unreal.Vector(b_loc.x, b_loc.y, 42.0), radius=260.0, is_boss_bomb=True)
            self.show_banner(f"⚠ OMEGA-09 LIBERA MANADA DE SABUESOS ({to_spawn} PERROS) ⚠", 1.8)
        return to_spawn

    def _trigger_boss_phase2(self, world, e_act, e_data, p_loc):
        """Transicion a Fase 2 (<= 60% HP): rugido expresivo, 3 sabuesos desde brechas despejadas y furia regulada."""
        self.boss_phase = 2
        self.boss_phase2 = True
        pst = BOSS_PHASE_STATS[2]
        e_data["speed"] = pst["speed"]
        e_data["damage"] = pst["melee_dmg"]
        e_data["step_freq"] = 7.2
        e_data["atk_telegraph"] = None
        self.boss_laser = None
        if self.boss_laser_actor:
            self._hide_pooled_actor(self.boss_laser_actor, 94)
        if self.boss_telegraph_actor:
            self._hide_pooled_actor(self.boss_telegraph_actor, 96)

        self.boss_anim_state = "ROAR_P2"
        self.boss_anim_dur = 1.35
        self.boss_anim_timer = 1.35
        self.cam_shake_timer = 0.42
        self._set_enemy_hitflash(e_act, 1.0, False)
        e_data["flash_timer"] = 0.30
        self._update_boss_emissive_visuals(2, pulse=0.8)
        b_loc = e_act.get_actor_location()
        self.play_sfx_3d(world, "SFX_Boss_Roar", b_loc, vol_mult=1.0, pitch=1.0)
        self._spawn_explosion_fx(world, unreal.Vector(b_loc.x, b_loc.y, 40.0), radius=360.0, is_boss_bomb=True)

        # Invocar 3 sabuesos inmediatos en la transicion de Fase 2 y programar la siguiente oleada periodica de 4 perros
        self.boss_p2_hounds_queue.clear()
        self._summon_boss_hound_wave(world, p_loc, desired_count=3, is_phase_transition=True)
        self.boss_hound_wave_timer = float(pst.get("hound_wave_cd", 11.0))
        self.show_banner("⚠ FASE 2: FURIA DE OMEGA-09 — ¡SABUESOS LIBERADOS EN LA ARENA!", 2.1)

    def _trigger_boss_phase3(self, world, e_act, e_data):
        """Transicion a Fase 3 (<= 10% HP): FRENESI VISUAL extremo manteniendo velocidad y cadencia EXACTAS de Fase 2."""
        self.boss_phase = 3
        self.boss_phase2 = True
        self.boss_phase3 = True
        pst = BOSS_PHASE_STATS[3]
        e_data["speed"] = pst["speed"]      # Identica a Fase 2 (465.0)
        e_data["damage"] = pst["melee_dmg"] # Identico a Fase 2 (40.0)
        e_data["atk_telegraph"] = None
        self.boss_laser = None
        if self.boss_laser_actor:
            self._hide_pooled_actor(self.boss_laser_actor, 94)
        if self.boss_telegraph_actor:
            self._hide_pooled_actor(self.boss_telegraph_actor, 96)

        self.boss_anim_state = "ROAR_P3"
        self.boss_anim_dur = 1.05
        self.boss_anim_timer = 1.05
        self.boss_p3_spark_cd = 0.65
        self.cam_shake_timer = 0.48
        self._set_enemy_hitflash(e_act, 1.0, True)
        e_data["flash_timer"] = 0.35
        aura = e_data.get("aura_smc") or self.boss_aura_mesh
        if self._is_live_comp(aura):
            aura.set_visibility(True, False)
            aura.set_hidden_in_game(False, False)
        self._update_boss_emissive_visuals(3, pulse=1.0)
        b_loc = e_act.get_actor_location()
        self.play_sfx_3d(world, "SFX_Boss_Roar", b_loc, vol_mult=1.0, pitch=1.18)
        self._spawn_explosion_fx(world, unreal.Vector(b_loc.x, b_loc.y, 65.0), radius=420.0, is_boss_bomb=True)
        self.show_banner("⚠ FASE 3: FRENESI CRITICO — ¡REMATA AL NUCLEO OMEGA-09!", 2.1)

    # #########################################################################
    #  [SECCION 14] ANIMACIONES DEL JEFE FINAL OMEGA-09 (3 FASES)
    #  Sincroniza animaciones Mixamo (boss_roar, boss_jump_atk, boss_swipe,
    #  run_zombie, walk_mutant, agonize) y aura de Fase 3 segun el estado del Jefe.
    # #########################################################################
    def _animate_boss_rig(self, e_data, dt, moving, intro_prog=0.0):
        """Anima el Jefe Final OMEGA-09 con su malla y animaciones esqueletales reales de Mixamo + aura de Fase 3."""
        mix_skm = e_data.get("mixamo_skm")
        aura = e_data.get("aura_smc") or self.boss_aura_mesh
        t = self.anim_clock
        is_p3 = (self.boss_phase >= 3)
        st = self.boss_anim_state

        if self._is_live_comp(mix_skm):
            if st in ("INTRO", "ROAR_P2", "ROAR_P3"):
                roar_k = "boss_roar" if "boss_roar" in self.mixamo_anims else "scream"
                self._play_mixamo_anim(e_data, roar_k, looping=False, play_rate=1.10 if st == "ROAR_P3" else 0.92)
            elif st == "HEAVY_STAGGER":
                stag_k = "agonize" if "agonize" in self.mixamo_anims else "hit"
                self._play_mixamo_anim(e_data, stag_k, looping=False, play_rate=0.95)
            elif st in ("BOMB_TOSS", "TELEGRAPH_DASH"):
                jmp_k = "boss_jump_atk" if "boss_jump_atk" in self.mixamo_anims else ("boss_swipe" if "boss_swipe" in self.mixamo_anims else "attack")
                self._play_mixamo_anim(e_data, jmp_k, looping=False, play_rate=1.28 if is_p3 else 1.10)
            elif st in ("TELEGRAPH_ORBS", "LASER_CHARGE", "LASER_FIRE") or e_data.get("windup_timer", 0.0) > 0.0 or e_data.get("lunge_timer", 0.0) > 0.0:
                atk_k = "boss_swipe" if "boss_swipe" in self.mixamo_anims else "attack"
                self._play_mixamo_anim(e_data, atk_k, looping=True, play_rate=1.25 if is_p3 else 1.05)
            elif moving and self.boss_phase >= 2:
                self._play_mixamo_anim(e_data, "run_zombie" if "run_zombie" in self.mixamo_anims else "run", looping=True, play_rate=1.22 if is_p3 else 0.96)
            elif moving:
                self._play_mixamo_anim(e_data, "walk_mutant" if "walk_mutant" in self.mixamo_anims else "walk", looping=True, play_rate=0.95)
            else:
                idle_k = "idle" if "idle" in self.mixamo_anims else "walk"
                self._play_mixamo_anim(e_data, idle_k, looping=True, play_rate=0.85 if idle_k == "idle" else 0.32)

            if self._is_live_comp(aura):
                if is_p3:
                    aura.set_visibility(True, False)
                    aura.set_hidden_in_game(False, False)
                    sc_a = 1.02 + 0.16 * math.sin(t * 14.0)
                    aura.set_relative_scale3d(unreal.Vector(sc_a, sc_a, sc_a))
                    aura.set_relative_rotation(unreal.Rotator(roll=math.sin(t * 11.0) * 18.0, pitch=math.cos(t * 9.0) * 24.0, yaw=(t * 260.0) % 360.0), False, False)
                else:
                    aura.set_visibility(False, False)
                    aura.set_hidden_in_game(True, False)
            return

        body = e_data.get("vis_smc")
        if not body:
            return
        head = e_data.get("head_smc")
        arm_l = e_data.get("arm_l_smc")
        arm_r = e_data.get("arm_r_smc")
        z_off = -150.0
        b_roll = b_pitch = b_yaw = 0.0
        bob_z = 0.0
        h_roll = h_pitch = h_yaw = 0.0
        al_roll = al_pitch = al_yaw = 0.0
        ar_roll = ar_pitch = ar_yaw = 0.0

        if st == "INTRO":
            if intro_prog < 0.72:
                u = intro_prog / 0.72
                b_pitch = -14.0 * (1.0 - u)
                h_pitch = -20.0 * (1.0 - u)
                al_pitch = -18.0 + 38.0 * u
                ar_pitch = -14.0 + 32.0 * u
            elif intro_prog < 0.88:
                u2 = (intro_prog - 0.72) / 0.16
                b_pitch = -18.0 + u2 * 30.0
                h_pitch = -28.0 * (1.0 - u2)
                al_pitch, al_roll = 58.0, -28.0
                ar_pitch, ar_roll = 54.0, 28.0
            else:
                u3 = (intro_prog - 0.88) / 0.12
                b_pitch = 14.0 * (1.0 - u3)
                al_pitch, al_roll = 58.0 * (1.0 - u3), -24.0 * (1.0 - u3)
                ar_pitch, ar_roll = 54.0 * (1.0 - u3), 24.0 * (1.0 - u3)
            b_roll = math.sin(intro_prog * 18.0) * 5.0
        elif st in ("ROAR_P2", "ROAR_P3"):
            p = 1.0 - (self.boss_anim_timer / max(0.1, self.boss_anim_dur))
            env = math.sin(min(1.0, max(0.0, p)) * math.pi)
            trem = math.sin(t * 48.0) * (6.5 if st == "ROAR_P3" else 4.0) * env
            b_pitch = -18.0 * env
            b_roll = trem
            bob_z = 12.0 * env
            h_pitch = -36.0 * env
            h_yaw = math.sin(t * 36.0) * 18.0 * env
            h_roll = math.cos(t * 40.0) * 14.0 * env
            al_pitch, al_roll, al_yaw = 68.0 * env + trem, -34.0 * env, -18.0 * env
            ar_pitch, ar_roll, ar_yaw = 64.0 * env - trem, 34.0 * env, 18.0 * env
        elif st == "HEAVY_STAGGER":
            p = 1.0 - (self.boss_anim_timer / max(0.1, self.boss_anim_dur))
            env = math.sin(min(1.0, max(0.0, p)) * math.pi)
            mc_hs = _sample_mocap("hit_stagger", p, cyclic=False)
            b_pitch = -24.0 * env + (mc_hs["torso_pitch"] * 0.35 * env if mc_hs else 0.0)
            b_roll = 14.0 * env * math.sin(p * 9.0) + (mc_hs["torso_roll"] * 0.45 * env if mc_hs else 0.0)
            b_yaw = (mc_hs["torso_yaw"] * 0.45 * env) if mc_hs else 0.0
            h_pitch = -32.0 * env
            h_yaw = 26.0 * env
            al_pitch, al_roll, al_yaw = -28.0 * env, -32.0 * env, -24.0 * env
            ar_pitch, ar_roll, ar_yaw = -24.0 * env, 30.0 * env, 24.0 * env
        elif st in ("TELEGRAPH_ORBS", "LASER_CHARGE", "LASER_FIRE"):
            brace = 1.0 if st == "LASER_FIRE" else 0.78
            jitter = math.sin(t * (54.0 if is_p3 else 28.0)) * (4.5 if is_p3 else 1.8)
            b_pitch = (-8.0 if st != "LASER_FIRE" else -12.0) + (8.0 if is_p3 else 0.0)
            b_roll = jitter * 0.6
            h_pitch = 10.0 * brace
            al_pitch, al_roll = -18.0 * brace, -12.0 * brace
            ar_pitch, ar_roll = 28.0 * brace + jitter, 6.0 * brace
        elif st == "TELEGRAPH_DASH":
            b_pitch = 18.0
            bob_z = -12.0
            h_pitch = -12.0
            al_pitch, al_roll = 48.0, -16.0
            ar_pitch, ar_roll = -26.0, 14.0
        elif st == "BOMB_TOSS":
            u_b = max(0.0, min(1.0, 1.0 - (self.boss_bomb_toss_timer / 0.48)))
            heave = math.sin(u_b * math.pi)
            b_pitch = -12.0 * heave + 8.0 * u_b
            al_pitch, al_roll = 64.0 * heave - 16.0 * u_b, -18.0 * heave
            ar_pitch = 14.0
        else:
            # LOCOMOTION con captura de movimiento real (.BVH boss_colossus) diferenciada por Fase 1, 2 y 3!
            freq = 12.8 if is_p3 else (7.4 if self.boss_phase == 2 else 5.6)
            ph = t * freq + e_data.get("phase", 0.0)
            amp = 1.0 if moving else 0.30
            mc_b = _sample_mocap("boss_colossus", ph, cyclic=True)
            m_tr = mc_b["torso_roll"] if mc_b else 0.0
            m_tp = mc_b["torso_pitch"] if mc_b else 0.0
            m_ty = mc_b["torso_yaw"] if mc_b else 0.0
            m_bz = mc_b["bob_z"] if mc_b else 0.0
            m_al = mc_b["arm_l_pitch"] if mc_b else 0.0
            m_ar = mc_b["arm_r_pitch"] if mc_b else 0.0
            if is_p3:
                b_pitch = 14.0 + (math.sin(ph * 2.0) * 4.2 + m_tp * 0.55) * amp + math.sin(t * 58.0) * 2.4
                b_roll = (math.sin(ph) * 6.5 + m_tr * 0.75) * amp + math.cos(t * 52.0) * 3.8
                b_yaw = m_ty * 0.70 * amp
                bob_z = (abs(math.sin(ph)) * 6.5 + abs(m_bz) * 0.75) * amp
                h_pitch = -12.0 + math.sin(t * 42.0) * 8.0
                h_yaw = math.sin(t * 31.0) * 16.0
                h_roll = math.cos(t * 37.0) * 14.0
                al_pitch = 22.0 + (math.sin(ph) * 18.0 + m_al * 0.70) * amp + math.sin(t * 44.0) * 8.0
                al_roll = -14.0 + math.cos(ph) * 10.0
                ar_pitch = 18.0 + (-math.sin(ph) * 14.0 + m_ar * 0.65) * amp + math.cos(t * 46.0) * 7.0
                ar_roll = 12.0
            else:
                lean = 8.0 if self.boss_phase == 2 else 4.0
                ph_sc = 1.25 if self.boss_phase == 2 else 1.0
                b_pitch = lean + (math.sin(ph * 2.0) * 2.2 + m_tp * 0.45) * amp
                b_roll = (math.sin(ph) * 4.0 * ph_sc + m_tr * 0.65 * ph_sc) * amp
                b_yaw = m_ty * 0.58 * amp
                bob_z = (abs(math.sin(ph)) * 4.2 * ph_sc + abs(m_bz) * 0.55) * amp
                h_yaw = math.sin(ph * 0.5) * 7.0 + (mc_b["head_yaw"] * 0.45 if mc_b else 0.0)
                h_roll = (math.sin(ph) * 3.0 + (mc_b["head_roll"] * 0.45 if mc_b else 0.0)) * amp
                al_pitch = 8.0 + (math.sin(ph) * 12.0 * ph_sc + m_al * 0.65 * ph_sc) * amp
                ar_pitch = 12.0 + (-math.sin(ph) * 9.0 * ph_sc + m_ar * 0.55 * ph_sc) * amp
            if e_data.get("windup_timer", 0.0) > 0.0:
                w = e_data["windup_timer"] / 0.20
                b_pitch -= 12.0 * w
                al_pitch += 46.0 * w
            elif e_data.get("lunge_timer", 0.0) > 0.0:
                lu = e_data["lunge_timer"] / 0.22
                mc_bsl = _sample_mocap("melee_slash", 1.0 - lu, cyclic=False)
                b_pitch += 18.0 * lu
                al_pitch -= 36.0 * lu - (mc_bsl["arm_r_pitch"] * 0.25 if mc_bsl else 0.0)

        body.set_relative_rotation(unreal.Rotator(roll=b_roll, pitch=b_pitch, yaw=b_yaw), False, False)
        body.set_relative_location(unreal.Vector(0.0, 0.0, z_off + bob_z), False, False)
        if self._is_live_comp(head):
            head.set_relative_rotation(unreal.Rotator(roll=h_roll, pitch=h_pitch, yaw=h_yaw), False, False)
        if self._is_live_comp(arm_l):
            arm_l.set_relative_rotation(unreal.Rotator(roll=al_roll, pitch=al_pitch, yaw=al_yaw), False, False)
        if self._is_live_comp(arm_r):
            arm_r.set_relative_rotation(unreal.Rotator(roll=ar_roll, pitch=ar_pitch, yaw=ar_yaw), False, False)
        if self._is_live_comp(aura):
            if is_p3:
                aura.set_visibility(True, False)
                aura.set_hidden_in_game(False, False)
                sc_a = 1.02 + 0.16 * math.sin(t * 14.0)
                aura.set_relative_scale3d(unreal.Vector(sc_a, sc_a, sc_a))
                aura.set_relative_rotation(unreal.Rotator(roll=math.sin(t * 11.0) * 18.0, pitch=math.cos(t * 9.0) * 24.0, yaw=(t * 260.0) % 360.0), False, False)
            else:
                aura.set_visibility(False, False)
                aura.set_hidden_in_game(True, False)

    def _animate_enemy_visual_mesh(self, e_data, dt, moving):
        smc = e_data.get("vis_smc")
        if not smc:
            return
        z_off = -float(e_data.get("base_z", 150.0 if e_data.get("is_boss") else 88.0))
        freq = e_data.get("step_freq", 12.2 if e_data.get("is_beast") else 6.4)
        ph = self.anim_clock * freq + e_data.get("phase", 0.0)
        bank = float(e_data.get("bank_roll", 0.0))
        wup = e_data.get("windup_timer", 0.0)
        em_tmr = float(e_data.get("emerge_timer", 0.0))
        estyle = e_data.get("emerge_style", "BREACH_STALK")

        # --- A. SABUESOS REALISTAS (3 VARIANTES: HellHound Clasico, Sabueso Plaga, Infernal Magma Hound!) ---
        if e_data.get("is_beast"):
            hh_skm = e_data.get("mixamo_skm")
            if self._is_live_comp(hh_skm):
                lp_tmr = float(e_data.get("leap_timer", 0.0))
                base_rt = float(e_data.get("mixamo_rate", 1.0))
                b_role = e_data.get("mixamo_role", "beast")
                is_magma = (b_role == "beast_magma")
                if is_magma:
                    if moving or lp_tmr > 0.0 or wup > 0.0:
                        self._play_mixamo_anim(e_data, "magma_run", looping=True, play_rate=(2.10 if (wup > 0.0 or lp_tmr > 0.0) else 1.65) * base_rt, randomize_start=True)
                    else:
                        self._play_mixamo_anim(e_data, "magma_idle", looping=True, play_rate=1.0)
                else:
                    if e_data.get("flinch_timer", 0.0) > 0.0:
                        self._play_mixamo_anim(e_data, "hh_hit", looping=False, play_rate=1.45)
                    elif lp_tmr > 0.0:
                        self._play_mixamo_anim(e_data, "hh_leap", looping=False, play_rate=1.25)
                    elif wup > 0.0 or e_data.get("lunge_timer", 0.0) > 0.0:
                        self._play_mixamo_anim(e_data, "hh_bite", looping=False, play_rate=1.50)
                    elif moving:
                        self._play_mixamo_anim(e_data, "hh_gallop", looping=True, play_rate=1.85 * base_rt, randomize_start=True)
                    else:
                        self._play_mixamo_anim(e_data, "hh_gallop", looping=True, play_rate=0.35)
                try:
                    hh_yaw = float(self.mixamo_cfg.get("characters", {}).get(b_role, {}).get("yaw_offset", 0.0))
                    lp_pitch = -16.0 if lp_tmr > 0.0 else (math.sin(ph) * 5.0 if moving else 0.0)
                    hh_skm.set_relative_rotation(unreal.Rotator(roll=bank * 0.55, pitch=lp_pitch, yaw=hh_yaw), False, False)
                except Exception:
                    pass
                return
            lp_tmr = float(e_data.get("leap_timer", 0.0))
            if lp_tmr > 0.0:
                u_lp = 1.0 - (lp_tmr / 0.38)
                pitch = 18.0 - 34.0 * u_lp
                roll = bank * 0.85
                bob_z = 4.0
                fl_p = fr_p = 44.0 - 20.0 * u_lp
                bl_p = br_p = -42.0 + 18.0 * u_lp
            elif moving:
                pitch = math.cos(ph) * 10.5
                roll = bank + math.sin(ph) * 3.8
                bob_z = abs(math.sin(ph)) * 8.5
                # Fase de galope rotatorio canino real: FL(0) -> FR(+1.05) -> BR(+3.05) -> BL(+4.10)
                fl_p = math.sin(ph) * 36.0
                fr_p = math.sin(ph + 1.05) * 36.0
                br_p = math.sin(ph + 3.05) * 38.0
                bl_p = math.sin(ph + 4.10) * 38.0
            else:
                pitch = 2.0 + math.sin(ph * 0.35) * 2.2
                roll = math.sin(ph * 0.3) * 1.5
                bob_z = abs(math.sin(ph * 0.35)) * 1.5
                fl_p = fr_p = bl_p = br_p = 0.0

            if e_data["flinch_timer"] > 0.0:
                fl_t = e_data["flinch_timer"] / 0.25
                pitch -= e_data["flinch_power"] * fl_t
                roll += math.sin(fl_t * 14.0) * 9.0
            elif wup > 0.0:
                u_w = wup / 0.20
                pitch -= 14.0 * u_w
                bob_z -= 5.5 * u_w
                fl_p = fr_p = 28.0 * u_w
                bl_p = br_p = 22.0 * u_w
            elif e_data["lunge_timer"] > 0.0:
                u_l = e_data["lunge_timer"] / 0.22
                pitch += 22.0 * u_l
                fl_p = fr_p = 42.0 * u_l
                bl_p = br_p = -34.0 * u_l

            smc.set_relative_rotation(unreal.Rotator(roll=roll, pitch=pitch, yaw=0.0), False, False)
            smc.set_relative_location(unreal.Vector(0.0, 0.0, z_off + bob_z), False, False)

            for leg_c, lp_val, s_rl in (
                (e_data.get("leg_fl_smc"), fl_p, -3.0),
                (e_data.get("leg_fr_smc"), fr_p,  3.0),
                (e_data.get("leg_bl_smc"), bl_p, -2.5),
                (e_data.get("leg_br_smc"), br_p,  2.5),
            ):
                if leg_c:
                    leg_c.set_relative_rotation(unreal.Rotator(roll=s_rl, pitch=lp_val, yaw=0.0), False, False)

            head_smc = e_data.get("head_smc")
            if head_smc:
                h_yaw = float(e_data.get("player_yaw_rel", 0.0)) * 0.75
                h_pitch = -pitch * 0.55 + math.sin(ph * 0.9) * 4.5
                h_roll = -bank * 0.4 + math.sin(ph * 0.6) * 6.0
                if wup > 0.0 or e_data["lunge_timer"] > 0.0:
                    h_roll += 18.0
                head_smc.set_relative_rotation(unreal.Rotator(roll=h_roll, pitch=h_pitch, yaw=h_yaw), False, False)
            return

        # --- B. PERSONAJES REALES DE MIXAMO CON ANIMACIONES ESQUELETALES NATIVAS ---
        mix_skm = e_data.get("mixamo_skm")
        if (not e_data.get("is_beast")) and self._is_live_comp(mix_skm):
            var_m = e_data.get("variant", "standard")
            sub_m = e_data.get("sub_arch", "mechanic")
            base_rt = float(e_data.get("mixamo_rate", 1.0))

            # Zombis que se arrastran (walk_crawl): JAMAS se levantan al recibir disparos, atacar o acercarse!
            if e_data.get("walk_anim_key") == "walk_crawl" and "walk_crawl" in self.mixamo_anims:
                c_roll = bank * 0.35
                c_pitch = 0.0
                if e_data.get("flinch_timer", 0.0) > 0.0:
                    fl_u = e_data.get("flinch_timer", 0.0) / 0.25
                    self._play_mixamo_anim(e_data, "walk_crawl", looping=True, play_rate=0.20)
                    c_roll += float(e_data.get("flinch_side", 1.0)) * 18.0 * fl_u
                    c_pitch = 6.0 * fl_u
                elif wup > 0.0 or e_data.get("lunge_timer", 0.0) > 0.0:
                    self._play_mixamo_anim(e_data, "walk_crawl", looping=True, play_rate=2.45 * base_rt)
                    c_pitch = -10.0
                elif moving:
                    self._play_mixamo_anim(e_data, "walk_crawl", looping=True, play_rate=1.42 * base_rt, randomize_start=True)
                else:
                    self._play_mixamo_anim(e_data, "walk_crawl", looping=True, play_rate=0.22)
                try:
                    mix_skm.set_relative_rotation(unreal.Rotator(roll=c_roll, pitch=c_pitch, yaw=-90.0), False, False)
                except Exception:
                    pass
                return

            is_fast_m = (var_m == "dwarf") or (sub_m == "guard") or (float(e_data.get("dist_to_player", 600.0)) < 250.0 and var_m != "fat")
            if e_data.get("flinch_timer", 0.0) > 0.0:
                hit_k = "agonize" if (var_m == "fat" and "agonize" in self.mixamo_anims) else "hit"
                self._play_mixamo_anim(e_data, hit_k, looping=False, play_rate=1.45)
            elif wup > 0.0 or e_data.get("lunge_timer", 0.0) > 0.0:
                if var_m == "fat" and "boss_swipe" in self.mixamo_anims:
                    atk_k = "boss_swipe"
                elif (sub_m in ("hazmat", "guard") or var_m == "dwarf") and "punch" in self.mixamo_anims:
                    atk_k = "punch"
                else:
                    atk_k = "attack"
                self._play_mixamo_anim(e_data, atk_k, looping=False, play_rate=1.55)
            elif moving and is_fast_m:
                rk = e_data.get("run_anim_key", "run")
                if rk not in self.mixamo_anims:
                    rk = "run"
                self._play_mixamo_anim(e_data, rk, looping=True, play_rate=base_rt * (1.30 if var_m == "dwarf" else 1.08), randomize_start=True)
            elif moving:
                wk = e_data.get("walk_anim_key", "walk")
                if wk not in self.mixamo_anims:
                    wk = "walk"
                w_spd_m = 0.88 if var_m == "fat" else 1.12
                self._play_mixamo_anim(e_data, wk, looping=True, play_rate=base_rt * w_spd_m, randomize_start=True)
            else:
                idle_k = "idle" if "idle" in self.mixamo_anims else "walk"
                self._play_mixamo_anim(e_data, idle_k, looping=True, play_rate=0.90 if idle_k == "idle" else 0.28)
            try:
                mix_skm.set_relative_rotation(unreal.Rotator(roll=bank * 0.35, pitch=0.0, yaw=-90.0), False, False)
            except Exception:
                pass
            return

        # --- B2. FALLBACK PROCEDURAL + MOCAP BVH ---
        # NOTA UE5: En FRotator sobre malla vertical (+Z arriba, +X frente):
        #   - pitch NEGATIVO (< 0) inclina el torso HACIA ADELANTE (+X, encorvado/embestida)!
        #   - pitch POSITIVO (> 0) empuja el torso HACIA ATRAS (-X, flinch por disparo)!
        #   - Sobre brazos/piernas colgantes (-Z abajo): pitch POSITIVO (> 0) los levanta HACIA ADELANTE (+X)!
        var = e_data.get("variant", "standard")
        sub_arch = e_data.get("sub_arch", "mechanic")
        gstyle = e_data.get("gait_style", "limp_left")
        hp_frac_z = max(0.0, min(1.0, float(e_data.get("hp", 100.0)) / max(1.0, float(e_data.get("max_hp", 100.0)))))
        wound_w = max(0.0, (0.45 - hp_frac_z) / 0.45)
        dist_pl = float(e_data.get("dist_to_player", 600.0))
        prox_hunger = max(0.0, min(1.0, (360.0 - dist_pl) / 210.0))  # Al acercarse estiran los brazos con hambre!

        is_stalker = (var == "standard" and sub_arch == "guard")
        is_fat = (var == "fat")
        is_imp = (var == "dwarf")

        # Fase deformada asimetrica + muestreo real de captura de movimiento optica (.BVH) especifica por arquetipo!
        limp_sign = -1.0 if gstyle == "limp_right" else 1.0
        asym_k = 0.08 if is_imp else (0.18 if (is_fat or is_stalker) else (0.36 + 0.20 * wound_w))
        ph_w = ph + limp_sign * asym_k * math.sin(ph)
        s_walk = math.sin(ph_w)
        c_walk = math.cos(ph_w)

        if is_stalker:
            mocap_key = "stalker_prowl"
        elif is_fat:
            mocap_key = "fat_brute_stomp"
        elif is_imp:
            mocap_key = "dwarf_skitter"
        elif wound_w > 0.22 or gstyle == "limp_right":
            mocap_key = "injured_limp"
        else:
            mocap_key = "shambler_walk"
        mc_z = _sample_mocap(mocap_key, ph_w, cyclic=True)

        # Inclinacion frontal natural hacia adelante (pitch negativo en UE5!) + transferencia de peso mocap real
        hunch_fwd = (17.5 if is_stalker else (5.5 if is_fat else (8.5 if is_imp else 10.5))) + 8.5 * wound_w + 4.5 * prox_hunger
        sh_droop = 0.0 if (is_fat or is_imp) else float(e_data.get("shoulder_droop", 5.0))
        roll_amp = (11.5 if is_fat else (4.8 if is_imp else (7.2 if is_stalker else 8.2))) + 3.0 * wound_w

        if moving:
            m_tr = (mc_z["torso_roll"] * 0.55) if mc_z else 0.0
            m_tp = (mc_z["torso_pitch"] * 0.55) if mc_z else 0.0
            m_ty = (mc_z["torso_yaw"] * 0.62) if mc_z else 0.0
            m_bz = (mc_z["bob_z"] * 0.58) if mc_z else 0.0
            roll = bank + sh_droop + s_walk * roll_amp * 0.65 + m_tr
            pitch = -hunch_fwd - abs(s_walk) * (3.2 if not is_fat else 2.0) - abs(m_tp) * 0.45
            torso_yaw = -s_walk * (8.5 if is_stalker else (6.5 if not is_imp else 4.5)) + m_ty
            if is_fat:
                bob_z = -abs(c_walk) * 4.6 + m_bz * 0.5
            elif is_stalker:
                bob_z = -4.2 + abs(s_walk) * 4.2 + m_bz * 0.55
            else:
                bob_z = abs(s_walk) * 3.4 - max(0.0, -s_walk * limp_sign) * 2.8 + m_bz * 0.55
        else:
            roll = sh_droop * 0.7 + math.sin(ph * 0.35) * 2.2
            pitch = -hunch_fwd * 0.65 + math.sin(ph * 0.45) * 1.8
            torso_yaw = math.cos(ph * 0.30) * 3.5
            bob_z = math.sin(ph * 0.45) * 1.2

        # Poses especiales al emerger de alcantarilla de suelo o caer desde ducto de techo
        if em_tmr > 0.0:
            edur = max(0.1, float(e_data.get("emerge_dur", 0.92)))
            u_e = 1.0 - (em_tmr / edur)
            if estyle == "FLOOR_CLAW":
                pitch = -24.0 * (1.0 - u_e) - hunch_fwd * u_e
            elif estyle == "CEILING_DROP" and u_e >= 0.68:
                crouch = math.sin(((u_e - 0.68) / 0.32) * math.pi)
                bob_z -= 22.0 * crouch
                pitch -= 22.0 * crouch

        # Reaccion fisica con mocap real al recibir disparos (hit_stagger) y ataque cuerpo a cuerpo (melee_slash)
        mc_flinch = None
        mc_attack = None
        if e_data["flinch_timer"] > 0.0:
            fl_t = e_data["flinch_timer"] / 0.26
            mc_flinch = _sample_mocap("hit_stagger", 1.0 - fl_t, cyclic=False)
            pitch += e_data["flinch_power"] * fl_t + (abs(mc_flinch["torso_pitch"]) * 0.35 * fl_t if mc_flinch else 0.0)
            f_side = float(e_data.get("flinch_side", 1.0))
            roll += f_side * 11.0 * fl_t + (mc_flinch["torso_roll"] * 0.35 * fl_t if mc_flinch else 0.0)
            torso_yaw += f_side * 20.0 * fl_t + (mc_flinch["torso_yaw"] * 0.35 * fl_t if mc_flinch else 0.0)
        elif wup > 0.0:
            u_w = wup / 0.20
            mc_attack = _sample_mocap("melee_slash", (1.0 - u_w) * 0.42, cyclic=False)
            pitch += 11.0 * u_w
        elif e_data["lunge_timer"] > 0.0:
            u_l = e_data["lunge_timer"] / 0.22
            mc_attack = _sample_mocap("melee_slash", 0.42 + (1.0 - u_l) * 0.58, cyclic=False)
            pitch -= 24.0 * u_l

        smc.set_relative_rotation(unreal.Rotator(roll=roll, pitch=pitch, yaw=torso_yaw), False, False)
        smc.set_relative_location(unreal.Vector(0.0, 0.0, z_off + bob_z), False, False)

        # Piernas articuladas conducidas por curvas mocap reales + asimetria de cojera
        leg_l = e_data.get("leg_l_smc")
        leg_r = e_data.get("leg_r_smc")
        if leg_l or leg_r:
            stride_deg = (24.0 if is_fat else (34.0 if is_imp else (36.0 if is_stalker else 29.0))) if moving else 2.0
            drag_l = 0.58 if (not is_imp and not is_stalker and limp_sign > 0) else 1.0
            drag_r = 0.58 if (not is_imp and not is_stalker and limp_sign < 0) else 1.0
            if moving and mc_z:
                ll_pitch = (0.48 * s_walk * stride_deg + 0.52 * mc_z["leg_l_pitch"]) * drag_l
                lr_pitch = (-0.48 * s_walk * stride_deg + 0.52 * mc_z["leg_r_pitch"]) * drag_r
            else:
                ll_pitch = s_walk * stride_deg * drag_l
                lr_pitch = -s_walk * stride_deg * drag_r
            if em_tmr > 0.0 and estyle == "CEILING_DROP":
                ll_pitch, lr_pitch = 24.0, -18.0
            splay = 4.5 if is_fat else 2.0
            if leg_l:
                leg_l.set_relative_rotation(unreal.Rotator(roll=-roll * 0.30 - splay, pitch=ll_pitch, yaw=0.0), False, False)
            if leg_r:
                leg_r.set_relative_rotation(unreal.Rotator(roll=-roll * 0.30 + splay, pitch=lr_pitch, yaw=0.0), False, False)

        # Cabeza expresiva con inercia mocap + espasmos nerviosos en el Enano y mirada fija al jugador!
        head_smc = e_data.get("head_smc")
        if head_smc:
            cock = float(e_data.get("head_cock_roll", 15.0))
            mh_r = (mc_z["head_roll"] * 0.45) if (moving and mc_z) else 0.0
            mh_p = (mc_z["head_pitch"] * 0.40) if (moving and mc_z) else 0.0
            if is_imp:
                tw_wave = math.sin(self.anim_clock * 3.7 + e_data.get("phase", 0.0))
                twitch = (math.sin(self.anim_clock * 34.0) * 19.0) if tw_wave > 0.84 else 0.0
                h_roll = cock * 0.35 + math.sin(ph * 0.5) * 5.0 + mh_r + twitch
                h_yaw = float(e_data.get("player_yaw_rel", 0.0)) * 0.88 + twitch * 0.5
                h_pitch = -pitch * 0.65 + math.cos(ph * 0.9) * 3.5 + mh_p
            elif is_stalker:
                h_roll = cock * 0.30 + s_walk * 4.5 + mh_r
                h_yaw = float(e_data.get("player_yaw_rel", 0.0)) * 0.80
                h_pitch = -pitch * 0.72 + 4.0 + mh_p
            elif is_fat:
                h_roll = -s_walk * 5.5 + mh_r
                h_yaw = float(e_data.get("player_yaw_rel", 0.0)) * 0.65
                h_pitch = -pitch * 0.55 + abs(s_walk) * 4.0 + mh_p
            else:
                h_roll = cock + math.sin(ph * 0.5 - 0.4) * 7.5 + mh_r
                h_yaw = float(e_data.get("player_yaw_rel", 0.0)) * 0.76 + math.cos(ph * 0.5) * 5.5
                h_pitch = -pitch * 0.55 + math.sin(ph - 0.5) * 4.5 + mh_p
            if e_data["flinch_timer"] > 0.0:
                h_pitch += 26.0 * (e_data["flinch_timer"] / 0.26)
                h_roll += float(e_data.get("flinch_side", 1.0)) * 18.0 * (e_data["flinch_timer"] / 0.26)
            head_smc.set_relative_rotation(unreal.Rotator(roll=h_roll, pitch=h_pitch, yaw=h_yaw), False, False)

        # Brazos articulados conducidos por mocap real + hambre de proximidad + ataque melee_slash!
        arm_l = e_data.get("arm_l_smc")
        arm_r = e_data.get("arm_r_smc")
        if arm_l or arm_r:
            arm_lag = math.sin(ph_w - 0.58)
            mal_p = (mc_z["arm_l_pitch"] * 0.55) if (moving and mc_z) else 0.0
            mar_p = (mc_z["arm_r_pitch"] * 0.55) if (moving and mc_z) else 0.0
            mal_r = (mc_z["arm_l_roll"] * 0.45) if (moving and mc_z) else 0.0
            mar_r = (mc_z["arm_r_roll"] * 0.45) if (moving and mc_z) else 0.0
            if is_stalker:
                reach_l = 18.0 + arm_lag * 18.0 + mal_p + prox_hunger * 26.0
                reach_r = 22.0 - arm_lag * 15.0 + mar_p + prox_hunger * 18.0
                roll_l, roll_r = -14.0 + mal_r, 12.0 + mar_r
            elif is_fat:
                reach_l = 8.0 - arm_lag * 13.0 + mal_p + prox_hunger * 28.0
                reach_r = 8.0 + arm_lag * 13.0 + mar_p + prox_hunger * 28.0
                roll_l, roll_r = -15.0 + mal_r, 15.0 + mar_r
            elif is_imp:
                jit = math.sin(self.anim_clock * 22.0 + e_data.get("phase", 0.0)) * 5.5 * prox_hunger
                reach_l = 12.0 - arm_lag * 14.0 + mal_p + prox_hunger * 44.0 + jit
                reach_r = 12.0 + arm_lag * 14.0 + mar_p + prox_hunger * 44.0 - jit
                roll_l, roll_r = -7.0 + mal_r, 7.0 + mar_r
            else:
                asym_l = 18.0 if limp_sign > 0 else 6.0
                asym_r = 6.0 if limp_sign > 0 else 20.0
                reach_l = asym_l - arm_lag * 12.0 + mal_p + prox_hunger * 42.0
                reach_r = asym_r + arm_lag * 12.0 + mar_p + prox_hunger * 36.0
                roll_l, roll_r = -6.0 + mal_r, 6.0 + mar_r

            yaw_l = math.cos(ph_w - 0.5) * 8.0 + prox_hunger * 8.0
            yaw_r = -math.cos(ph_w - 0.5) * 8.0 - prox_hunger * 8.0

            if em_tmr > 0.0 and estyle == "FLOOR_CLAW":
                reach_l = reach_r = 95.0
            elif em_tmr > 0.0 and estyle == "BARRICADE_SMASH":
                reach_l, reach_r = 72.0, 24.0
            elif wup > 0.0:
                u_w = wup / 0.20
                sl_boost = abs(mc_attack["arm_r_pitch"]) * 0.22 if mc_attack else 0.0
                if is_stalker:
                    reach_l, reach_r = 45.0 * u_w, (102.0 + sl_boost) * u_w
                else:
                    reach_l = reach_r = (88.0 + sl_boost) * u_w
            elif e_data["lunge_timer"] > 0.0:
                u_l = 1.0 - (e_data["lunge_timer"] / 0.22)
                slash_p = 88.0 - 76.0 * u_l + (mc_attack["arm_r_pitch"] * 0.18 if mc_attack else 0.0)
                reach_l = (32.0 if is_stalker else slash_p)
                reach_r = slash_p
            elif e_data["flinch_timer"] > 0.0:
                fl_u = e_data["flinch_timer"] / 0.26
                reach_l -= 24.0 * fl_u + (abs(mc_flinch["arm_l_pitch"]) * 0.35 * fl_u if mc_flinch else 0.0)
                reach_r -= 24.0 * fl_u + (abs(mc_flinch["arm_r_pitch"]) * 0.35 * fl_u if mc_flinch else 0.0)
                roll_l -= 22.0 * fl_u
                roll_r += 22.0 * fl_u

            if arm_l:
                arm_l.set_relative_rotation(unreal.Rotator(roll=roll_l, pitch=reach_l, yaw=yaw_l), False, False)
            if arm_r:
                arm_r.set_relative_rotation(unreal.Rotator(roll=roll_r, pitch=reach_r, yaw=yaw_r), False, False)

    # #########################################################################
    #  [SECCION 15] DESPLOMES AL MORIR Y RECICLAJE AL OBJECT POOL
    #  Anima la caida de zombis, perros (3 estilos) y crawlers (sin levantarse),
    #  y al terminar oculta el actor y lo devuelve al pool para reutilizarlo.
    # #########################################################################
    def _update_dying_enemies(self, dt):
        if not self.dying_enemies:
            return
        rem = []
        for de in self.dying_enemies:
            act = de["actor"]
            de["timer"] -= dt
            if not act or de["timer"] <= 0.0:
                if act:
                    act.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                    self._set_enemy_hitflash(act, 0.0)
                    self._hide_pooled_actor(act, 10)
                continue
            p = max(0.0, min(1.0, 1.0 - (de["timer"] / max(0.1, de["dur"]))))
            mix_skm_d = de.get("mixamo_skm")
            if self._is_live_comp(mix_skm_d):
                # Animacion esqueletal real de muerte + desplome fisico variado para perros!
                self._set_enemy_hitflash(act, max(0.0, 1.0 - p * 3.5))
                if de.get("is_beast"):
                    ease_b = 1.0 - (1.0 - min(1.0, p * 1.45)) ** 2.4
                    dstyle_b = de.get("death_style", "crumple_side")
                    dside_b = float(de.get("death_side", 1.0))
                    b_role_d = de.get("mixamo_role", "beast")
                    base_yaw_b = float(self.mixamo_cfg.get("characters", {}).get(b_role_d, {}).get("yaw_offset", 0.0))
                    z0_b = float(de.get("mixamo_z_off", -88.0))
                    twitch_b = math.sin(p * 28.0) * 5.0 * (1.0 - p) if p > 0.45 else 0.0
                    if dstyle_b == "fall_back_spin":
                        b_roll = dside_b * 108.0 * ease_b + twitch_b
                        b_pitch = -34.0 * math.sin(min(1.0, p * 1.6) * math.pi)
                        b_yaw = base_yaw_b + dside_b * 42.0 * ease_b
                        b_z = z0_b - 24.0 * ease_b
                    elif dstyle_b == "fall_fwd":
                        b_roll = dside_b * 82.0 * ease_b + twitch_b
                        b_pitch = 26.0 * ease_b
                        b_yaw = base_yaw_b - dside_b * 22.0 * ease_b
                        b_z = z0_b - 28.0 * ease_b
                    else:
                        b_roll = dside_b * 90.0 * ease_b + twitch_b
                        b_pitch = 8.0 * ease_b
                        b_yaw = base_yaw_b + dside_b * 16.0 * ease_b
                        b_z = z0_b - 26.0 * ease_b
                    try:
                        mix_skm_d.set_relative_rotation(unreal.Rotator(roll=b_roll, pitch=b_pitch, yaw=b_yaw), False, False)
                        mix_skm_d.set_relative_location(unreal.Vector(0.0, 0.0, b_z), False, False)
                    except Exception:
                        pass
                elif de.get("is_crawler"):
                    # Desplome en el suelo del zombi que se arrastra (sin levantarse jamas!)
                    ease_c = 1.0 - (1.0 - min(1.0, p * 1.5)) ** 2.2
                    dside_c = float(de.get("death_side", 1.0))
                    z0_c = float(de.get("mixamo_z_off", -88.0))
                    try:
                        mix_skm_d.set_play_rate(max(0.0, 0.08 * (1.0 - ease_c)))
                        mix_skm_d.set_relative_rotation(unreal.Rotator(roll=dside_c * 68.0 * ease_c, pitch=12.0 * ease_c, yaw=-90.0 + dside_c * 14.0 * ease_c), False, False)
                        mix_skm_d.set_relative_location(unreal.Vector(0.0, 0.0, z0_c - 14.0 * ease_c), False, False)
                    except Exception:
                        pass
                if p > 0.80:
                    sc = max(0.08, 1.0 - (p - 0.80) / 0.20 * 0.92)
                    act.set_actor_scale3d(unreal.Vector(sc, sc, sc))
                rem.append(de)
                continue
            ease = 1.0 - (1.0 - p) ** 2.4
            mc_d = _sample_mocap("death_crumple", p, cyclic=False)
            dstyle = de.get("death_style", "fall_fwd")
            dside = float(de.get("death_side", 1.0))
            if de["vis_smc"]:
                m_dr = (mc_d["torso_roll"] * 0.30) if mc_d else 0.0
                m_dy = (mc_d["torso_yaw"] * 0.35) if mc_d else 0.0
                if dstyle == "fall_back_spin":
                    dpitch = 84.0 * ease
                    droll = dside * 22.0 * ease + m_dr
                    dyaw = dside * 48.0 * ease + m_dy
                elif dstyle == "crumple_side":
                    dpitch = -32.0 * ease
                    droll = dside * 84.0 * ease + m_dr
                    dyaw = -dside * 28.0 * ease + m_dy
                else:
                    dpitch = -85.0 * ease
                    droll = dside * 16.0 * ease + m_dr
                    dyaw = dside * 18.0 * ease + m_dy
                de["vis_smc"].set_relative_rotation(unreal.Rotator(roll=droll, pitch=dpitch, yaw=dyaw), False, False)
                de["vis_smc"].set_relative_location(unreal.Vector(0.0, 0.0, de["z_off"] - 14.0 * ease), False, False)
            arm_p = (78.0 if dstyle != "fall_back_spin" else 115.0) * ease
            leg_buckle = (mc_d["leg_l_pitch"] * 0.45) if mc_d else 0.0
            if de.get("arm_l_smc"):
                de["arm_l_smc"].set_relative_rotation(unreal.Rotator(roll=-32.0 * ease, pitch=arm_p, yaw=-20.0 * ease), False, False)
            if de.get("arm_r_smc"):
                de["arm_r_smc"].set_relative_rotation(unreal.Rotator(roll=32.0 * ease, pitch=arm_p, yaw=20.0 * ease), False, False)
            if de.get("leg_l_smc"):
                de["leg_l_smc"].set_relative_rotation(unreal.Rotator(roll=-14.0 * ease, pitch=18.0 * ease + leg_buckle, yaw=0.0), False, False)
            if de.get("leg_r_smc"):
                de["leg_r_smc"].set_relative_rotation(unreal.Rotator(roll=14.0 * ease, pitch=-14.0 * ease - leg_buckle, yaw=0.0), False, False)
            self._set_enemy_hitflash(act, max(0.0, 1.0 - p * 3.0))
            if p > 0.72:
                sc = max(0.15, 1.0 - (p - 0.72) / 0.28 * 0.85)
                act.set_actor_scale3d(unreal.Vector(sc, sc, sc))
            rem.append(de)
        self.dying_enemies = rem

    def _acquire_free_boss_orb(self):
        busy = {bp["actor"] for bp in self.active_boss_projectiles} | {bm["actor"] for bm in self.active_boss_bombs if bm.get("actor")}
        for b_act in self.pool_boss_orbs:
            if b_act and unreal.SystemLibrary.is_valid(b_act) and b_act not in busy:
                return b_act
        return None

    def _acquire_free_boss_bomb(self):
        busy = {bp["actor"] for bp in self.active_boss_projectiles} | {bm["actor"] for bm in self.active_boss_bombs if bm.get("actor")}
        for bb_act in self.pool_boss_bombs:
            if bb_act and unreal.SystemLibrary.is_valid(bb_act) and bb_act not in busy:
                return bb_act
        return self._acquire_free_boss_orb()

    def _spawn_boss_ranged_orb(self, world, boss_loc, player_loc):
        start = boss_loc + unreal.Vector(0, 0, 55.0)
        diff = (player_loc + unreal.Vector(0, 0, 20.0)) - start
        dist = diff.length()
        if dist <= 1.0:
            return
        pst = BOSS_PHASE_STATS[self.boss_phase]
        base_dir = diff / dist
        base_yaw = math.atan2(base_dir.y, base_dir.x)
        horiz = max(1e-4, math.hypot(base_dir.x, base_dir.y))
        spread_degs = pst["orb_spread"]
        dmg = pst["orb_dmg"]
        fired = False
        for idx_o, deg in enumerate(spread_degs):
            orb = self._acquire_free_boss_orb()
            if not orb:
                break
            ang = base_yaw + math.radians(deg)
            dir_v = unreal.Vector(math.cos(ang) * horiz, math.sin(ang) * horiz, base_dir.z)
            dlen = dir_v.length()
            if dlen > 1e-4:
                dir_v = dir_v / dlen
            orb.set_actor_location(start, False, True)
            orb.set_actor_scale3d(unreal.Vector(1.06, 1.06, 1.06))
            orb.set_actor_hidden_in_game(False)
            orb.set_actor_enable_collision(True)
            self.active_boss_projectiles.append({"actor": orb, "dir": dir_v, "damage": dmg, "life": 3.5, "phase": idx_o * 1.1})
            fired = True
        if fired:
            self.play_sfx(world, "SFX_Gunshot_Heavy", pitch=0.72)
            self._spawn_explosion_fx(world, start + base_dir * 48.0, radius=130.0, is_boss_bomb=True)

    def _start_boss_laser(self, world, boss_loc, player_loc):
        """Inicia telegrafo y barrido termico de laser del Jefe Final (calibrado por fase)."""
        pst = BOSS_PHASE_STATS[self.boss_phase]
        dx = player_loc.x - boss_loc.x
        dy = player_loc.y - boss_loc.y
        base_yaw = math.atan2(dy, dx)
        dist_2d = max(120.0, math.hypot(dx, dy))
        pitch = math.atan2((player_loc.z + 18.0) - (boss_loc.z + 58.0), dist_2d)
        sweep_sign = 1.0 if random.random() < 0.5 else -1.0
        half_arc = pst["laser_arc"]
        charge_t = pst["laser_charge"]
        self.boss_laser = {
            "state": "CHARGING",
            "timer": charge_t,
            "charge_dur": charge_t,
            "fire_dur": 1.35,
            "start_ang": base_yaw - sweep_sign * half_arc,
            "end_ang": base_yaw + sweep_sign * half_arc,
            "pitch": pitch,
            "hit_cd": 0.0,
            "scorch_cd": 0.0,
        }
        self.play_sfx(world, "SFX_Boss_LaserCharge", vol_mult=1.0, pitch=1.0)
        self.show_banner("⚠ ¡RAYO TERMICO ENTRANTE - CUBRETE TRAS LOS PILARES!", 1.8)

    def _update_boss_laser(self, world, pawn, ignore_world, dt):
        ls = self.boss_laser
        if not ls or not self.boss_actor or self.boss_actor not in self.active_enemies:
            self.boss_laser = None
            if self.boss_laser_actor:
                self._hide_pooled_actor(self.boss_laser_actor, 94)
            return
        boss_loc = self.boss_actor.get_actor_location()
        beam_start = boss_loc + unreal.Vector(0.0, 0.0, 58.0)
        if pawn and ls["state"] == "FIRING":
            pl_now = pawn.get_actor_location()
            d2_now = max(120.0, math.hypot(pl_now.x - boss_loc.x, pl_now.y - boss_loc.y))
            ls["pitch"] = math.atan2((pl_now.z + 18.0) - (boss_loc.z + 58.0), d2_now)
        cos_p = math.cos(ls["pitch"])
        sin_p = math.sin(ls["pitch"])

        def _show_3d_beam(end_pt, radius_sc):
            if not self.boss_laser_actor or not unreal.SystemLibrary.is_valid(self.boss_laser_actor):
                return
            blen = max(40.0, (end_pt - beam_start).length())
            brot = unreal.MathLibrary.find_look_at_rotation(beam_start, end_pt)
            self.boss_laser_actor.set_actor_location_and_rotation(beam_start, brot, False, False)
            self.boss_laser_actor.set_actor_scale3d(unreal.Vector(blen / 100.0, radius_sc, radius_sc))
            self.boss_laser_actor.set_actor_hidden_in_game(False)

        if ls["state"] == "CHARGING":
            ls["timer"] -= dt
            ang = ls["start_ang"]
            bdir = unreal.Vector(math.cos(ang) * cos_p, math.sin(ang) * cos_p, sin_p)
            warn_end = beam_start + bdir * 2400.0
            try:
                hr_w = unreal.SystemLibrary.line_trace_single(
                    world, beam_start, warn_end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                    False, ignore_world, unreal.DrawDebugTrace.NONE, True
                )
                if hr_w and hr_w.to_tuple()[0]:
                    warn_end = hr_w.to_tuple()[5]
            except Exception:
                pass
            _show_3d_beam(warn_end, 0.30 + 0.14 * abs(math.sin(self.anim_clock * 24.0)))
            if ls["timer"] <= 0.0:
                ls["state"] = "FIRING"
                ls["timer"] = ls["fire_dur"]
                self.play_sfx(world, "SFX_Boss_LaserFire", vol_mult=1.0, pitch=1.0)
            return

        # Estado FIRING: barrido lineal 3D solido ocluido por pilares/paredes/bastiones + chispas de plasma en el punto de impacto
        ls["timer"] -= dt
        ls["hit_cd"] = max(0.0, ls["hit_cd"] - dt)
        ls["scorch_cd"] = max(0.0, ls.get("scorch_cd", 0.0) - dt)
        prog = max(0.0, min(1.0, 1.0 - (ls["timer"] / max(0.05, ls["fire_dur"]))))
        ang = ls["start_ang"] + (ls["end_ang"] - ls["start_ang"]) * prog
        bdir = unreal.Vector(math.cos(ang) * cos_p, math.sin(ang) * cos_p, sin_p)
        trace_end = beam_start + bdir * 3200.0
        beam_end = trace_end

        try:
            hr = unreal.SystemLibrary.line_trace_single(
                world, beam_start, trace_end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                False, ignore_world, unreal.DrawDebugTrace.NONE, True
            )
            if hr:
                ht = hr.to_tuple()
                if ht[0]:
                    beam_end = ht[5]
        except Exception:
            pass

        _show_3d_beam(beam_end, 1.75 + 0.32 * math.sin(self.anim_clock * 36.0))
        if ls["scorch_cd"] <= 0.0:
            ls["scorch_cd"] = 0.18
            self._spawn_explosion_fx(world, beam_end, radius=135.0, is_boss_bomb=True)

        if pawn and ls["hit_cd"] <= 0.0:
            p_center = pawn.get_actor_location() + unreal.Vector(0.0, 0.0, 20.0)
            ab = beam_end - beam_start
            ab2 = ab.x * ab.x + ab.y * ab.y + ab.z * ab.z
            if ab2 > 1.0:
                ap = p_center - beam_start
                t_seg = max(0.0, min(1.0, (ap.x * ab.x + ap.y * ab.y + ap.z * ab.z) / ab2))
                closest = beam_start + ab * t_seg
                if (p_center - closest).length() < 68.0:
                    ls["hit_cd"] = 0.18
                    self.apply_damage_to_player(world, BOSS_PHASE_STATS[self.boss_phase]["laser_dmg"], pawn, attacker_loc=beam_start)

        if ls["timer"] <= 0.0:
            self.boss_laser = None
            if self.boss_laser_actor:
                self._hide_pooled_actor(self.boss_laser_actor, 94)

    def _acquire_free_warn_ring(self):
        busy = {bm.get("ring_actor") for bm in self.active_boss_bombs if bm.get("ring_actor")}
        for wr in self.pool_warn_rings:
            if wr and unreal.SystemLibrary.is_valid(wr) and wr not in busy:
                return wr
        return None

    def _launch_boss_bombs(self, world, boss_loc, player_loc):
        """Lanza bombas de mortero de plasma con prediccion de carrera y anillos 3D pulsantes en Sala 5."""
        pst = BOSS_PHASE_STATS[self.boss_phase]
        count = pst["bomb_count"]
        start = boss_loc + unreal.Vector(0.0, 0.0, 95.0)
        pawn = unreal.GameplayStatics.get_player_pawn(world, 0) if world else None
        p_vel = pawn.get_velocity() if pawn else unreal.Vector(0.0, 0.0, 0.0)
        v_spd = math.hypot(p_vel.x, p_vel.y)
        v_ang = math.atan2(p_vel.y, p_vel.x) if v_spd > 40.0 else random.uniform(0.0, 2.0 * math.pi)
        self._spawn_explosion_fx(world, start + unreal.Vector(0.0, 0.0, 25.0), radius=150.0, is_boss_bomb=True)

        for i in range(count):
            if i == 0:
                # Bomba 0 directo a la posicion actual (cubre objetivos quietos o que frenan)
                bx_t, by_t = player_loc.x, player_loc.y
            elif i == 1 and v_spd > 55.0:
                # Bomba 1 predice la trayectoria de sprint del jugador para interceptarlo si solo corre!
                bx_t = player_loc.x + p_vel.x * 0.68
                by_t = player_loc.y + p_vel.y * 0.68
            else:
                # Bombas de flanqueo que cierran la ruta de escape lateral
                flank_ang = v_ang + (0.85 if (i % 2 == 0) else -0.85) + random.uniform(-0.22, 0.22)
                r_off = random.uniform(190.0, 320.0)
                bx_t = player_loc.x + p_vel.x * 0.35 + math.cos(flank_ang) * r_off
                by_t = player_loc.y + p_vel.y * 0.35 + math.sin(flank_ang) * r_off
            tx = max(7850.0, min(10350.0, bx_t))
            ty = max(-920.0, min(920.0, by_t))
            target = unreal.Vector(tx, ty, 6.0)
            radius = 290.0
            bomb_act = self._acquire_free_boss_bomb()
            if bomb_act:
                bomb_act.set_actor_location(start, False, True)
                bomb_act.set_actor_scale3d(unreal.Vector(1.15, 1.15, 1.15))
                bomb_act.set_actor_hidden_in_game(False)
                bomb_act.set_actor_enable_collision(False)
            ring = self._acquire_free_warn_ring()
            if ring:
                ring.set_actor_location_and_rotation(unreal.Vector(tx, ty, 3.0), unreal.Rotator(0.0, 0.0, 0.0), False, True)
                rsc = radius / 100.0
                ring.set_actor_scale3d(unreal.Vector(rsc, rsc, 1.0))
                ring.set_actor_hidden_in_game(False)
            self.active_boss_bombs.append({
                "actor": bomb_act,
                "ring_actor": ring,
                "start": start,
                "target": target,
                "dur": 1.08,
                "timer": 1.08,
                "radius": radius,
                "damage": pst["bomb_dmg"],
            })
        self.play_sfx(world, "SFX_Boss_BombLaunch", vol_mult=0.95, pitch=1.0)

    def _update_boss_bombs(self, world, pawn, dt):
        if not self.active_boss_bombs:
            return
        p_loc = pawn.get_actor_location() if pawn else unreal.Vector(0, 0, 0)
        rem = []
        for bm in self.active_boss_bombs:
            bm["timer"] -= dt
            t_rem = bm["timer"]
            dur = max(0.1, bm["dur"])
            u = max(0.0, min(1.0, 1.0 - (t_rem / dur)))
            s = bm["start"]
            tgt = bm["target"]
            cur_x = s.x + (tgt.x - s.x) * u
            cur_y = s.y + (tgt.y - s.y) * u
            cur_z = s.z + (tgt.z - s.z) * u + 460.0 * 4.0 * u * (1.0 - u)
            cur_pos = unreal.Vector(cur_x, cur_y, cur_z)
            b_act = bm.get("actor")
            if b_act and unreal.SystemLibrary.is_valid(b_act):
                # Orientar la ojiva SM_Boss_MortarBomb (+X nariz) exactamente a lo largo de la tangente parabolica!
                vx = (tgt.x - s.x) / dur
                vy = (tgt.y - s.y) / dur
                vz = ((tgt.z - s.z) + 460.0 * 4.0 * (1.0 - 2.0 * u)) / dur
                v_horiz = max(1e-4, math.hypot(vx, vy))
                yaw_b = math.degrees(math.atan2(vy, vx))
                pitch_b = math.degrees(math.atan2(vz, v_horiz))
                roll_b = (self.anim_clock * 540.0) % 360.0
                sc_b = 1.12 + 0.12 * math.sin(u * math.pi * 4.0)
                b_act.set_actor_scale3d(unreal.Vector(sc_b, sc_b, sc_b))
                b_act.set_actor_location_and_rotation(
                    cur_pos,
                    unreal.Rotator(roll=roll_b, pitch=pitch_b, yaw=yaw_b),
                    False, False,
                )
            r_act = bm.get("ring_actor")

            if t_rem > 0.0:
                if r_act and unreal.SystemLibrary.is_valid(r_act):
                    base_r = bm["radius"] / 100.0
                    urgency = 14.0 + 18.0 * u
                    pulse_r = base_r * (0.84 + 0.18 * abs(math.sin(self.anim_clock * urgency)))
                    r_act.set_actor_scale3d(unreal.Vector(pulse_r, pulse_r, 1.0))
                    r_act.set_actor_rotation(unreal.Rotator(0.0, 0.0, (self.anim_clock * (110.0 + 140.0 * u)) % 360.0), False)
                rem.append(bm)
            else:
                if b_act:
                    b_act.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                    self._hide_pooled_actor(b_act, 88)
                if r_act:
                    self._hide_pooled_actor(r_act, 92)
                self.play_sfx_3d(world, "SFX_Explosion", tgt, vol_mult=0.98, pitch=random.uniform(0.88, 1.04))
                self._spawn_explosion_fx(world, tgt, radius=bm["radius"] * 1.12, is_boss_bomb=True)
                self.cam_shake_timer = max(self.cam_shake_timer, 0.24)
                if pawn:
                    d_pl = (unreal.Vector(p_loc.x, p_loc.y, tgt.z) - tgt).length()
                    if d_pl <= bm["radius"]:
                        falloff = max(0.48, 1.0 - 0.52 * (d_pl / bm["radius"]))
                        self.apply_damage_to_player(world, bm["damage"] * falloff, pawn, attacker_loc=tgt)
        self.active_boss_bombs = rem

    def _refresh_hud_widgets(self):
        if not self.hud_refs:
            return

        def set_txt(name, val):
            if self.last_hud_cache.get(name) == val:
                return
            self.last_hud_cache[name] = val
            w = self.hud_refs.get(name)
            if w:
                w.set_text(unreal.Text(val))

        def set_bar(name, pct):
            clamped = round(max(0.0, min(1.0, pct)), 3)
            if self.last_hud_cache.get(name) == clamped:
                return
            self.last_hud_cache[name] = clamped
            w = self.hud_refs.get(name)
            if w:
                w.set_percent(clamped)

        def set_img_alpha(name, rgba):
            key = f"_img_{name}"
            val = (round(rgba[0], 2), round(rgba[1], 2), round(rgba[2], 2), round(rgba[3], 2))
            if self.last_hud_cache.get(key) == val:
                return
            self.last_hud_cache[key] = val
            img = self.hud_refs.get(name)
            if img:
                vis = unreal.SlateVisibility.HIT_TEST_INVISIBLE if val[3] > 0.01 else unreal.SlateVisibility.COLLAPSED
                img.set_visibility(vis)
                img.set_color_and_opacity(unreal.LinearColor(*val))

        def set_img_tex(name, weapon_id):
            key = f"_tex_{name}"
            if self.last_hud_cache.get(key) == weapon_id:
                return
            self.last_hud_cache[key] = weapon_id
            img = self.hud_refs.get(name)
            tex = self._get_weapon_tex(weapon_id)
            if img and tex:
                img.set_brush_from_texture(tex, False)

        # 1. Daño recibido (viñeta roja + alerta roja Jefe Final + blackout al morir + bordes + escudo)
        low_hp_pulse = (0.20 + 0.14 * math.sin(self.anim_clock * 6.5)) if (0.0 < self.hp <= 35.0) else 0.0
        boss_alert_pulse = (0.24 + 0.24 * abs(math.sin(self.anim_clock * 9.0))) if self.boss_alert_timer > 0.0 else 0.0
        death_prog = max(0.0, min(1.0, 1.0 - (self.player_death_timer / max(0.1, self.player_death_dur)))) if self.state == "DYING" else 0.0
        death_vignette = (0.55 + 0.42 * death_prog) if self.state == "DYING" else 0.0
        dmg_a = max(low_hp_pulse, boss_alert_pulse, death_vignette, min(0.88, (self.dmg_flash_timer / 0.75) * 0.88))
        set_img_alpha("Img_DamageVignette", (1.0, 1.0, 1.0, dmg_a))
        hl_a = min(0.82, (self.heal_flash_timer / 0.95) * 0.82) * (0.75 + 0.25 * abs(math.sin(self.anim_clock * 14.0))) if self.heal_flash_timer > 0.0 else 0.0
        set_img_alpha("Img_HealVignette", (0.12, 1.0, 0.48, hl_a))
        sh_a = min(0.75, (self.shield_flash_timer / 0.50) * 0.75)
        set_img_alpha("Img_ShieldVignette", (0.15, 0.75, 1.0, sh_a))

        # Visor Hexagonal Perimetral de Escudo en Pantalla Completa + Visor Telescopico Mil-Dot en ADS!
        sh_hex_base = (0.30 + 0.08 * math.sin(self.anim_clock * 4.5)) if (self.shield_active and self.shield_timer > 0.0) else 0.0
        sh_hex_hit = min(0.92, (self.shield_flash_timer / 0.50) * 0.92)
        set_img_alpha("Img_ShieldScreenHex", (0.55, 0.96, 1.0, max(sh_hex_base, sh_hex_hit)))

        act_sl_now = self.slots[self.active_slot]
        act_ws_now = WEAPONS_DB[act_sl_now["id"]]
        _, _, _, is_scope_now = self._ads_optic_spec(act_sl_now["id"], act_ws_now)
        scope_a = max(0.0, min(0.98, (self.ads_alpha - 0.72) / 0.22)) if (is_scope_now and self.state == "PLAYING" and not self.is_reloading) else 0.0
        set_img_alpha("Img_ScopeOverlay", (1.0, 1.0, 1.0, scope_a))

        set_img_alpha("Img_DmgTop",    (1.0, 1.0, 1.0, min(0.95, self.dir_dmg["top"])))
        set_img_alpha("Img_DmgBottom", (1.0, 1.0, 1.0, min(0.95, self.dir_dmg["bottom"])))
        set_img_alpha("Img_DmgLeft",   (1.0, 1.0, 1.0, min(0.95, self.dir_dmg["left"])))
        set_img_alpha("Img_DmgRight",  (1.0, 1.0, 1.0, min(0.95, self.dir_dmg["right"])))

        # 2. Vida Bio-Monitor AAA + Rastro de dano diferido + Escudo Hexagonal Reactivo + Puntos + Sector
        hp_frac = max(0.0, min(1.0, self.hp / max(1.0, self.max_hp)))
        hp_tr_frac = max(hp_frac, min(1.0, self.hp_trail / max(1.0, self.max_hp)))
        set_txt("Txt_HPLabel", "0 / 100 HP · SIN PULSO" if self.state == "DYING" else f"{int(math.ceil(self.hp))} / {int(self.max_hp)} HP")
        set_bar("Bar_HP", hp_frac)
        set_bar("Bar_HP_Trail", hp_tr_frac)
        bar_hp = self.hud_refs.get("Bar_HP")
        if bar_hp:
            if self.heal_flash_timer > 0.0:
                hp_rgba = (0.38, 1.0, 0.72, 1.0)
            elif hp_frac <= 0.30:
                pulse_hp = 0.72 + 0.28 * abs(math.sin(self.anim_clock * 9.0))
                hp_rgba = (1.0, 0.14 * pulse_hp, 0.16 * pulse_hp, 1.0)
            elif hp_frac <= 0.60:
                hp_rgba = (0.98, 0.68, 0.14, 1.0)
            else:
                hp_rgba = (0.16, 0.94, 0.44, 1.0)
            bar_hp.set_fill_color_and_opacity(unreal.LinearColor(*hp_rgba))
            set_img_alpha("Img_BioMonitor", hp_rgba)

        if self.shield_active and self.shield_timer > 0.0:
            sh_pct = int(round((self.shield_hp / 100.0) * 100))
            sh_frac = max(0.0, min(1.0, self.shield_timer / max(1.0, self.shield_max_duration)))
            set_txt("Txt_ShieldLabel", f"ESCUDO REACTIVO: {sh_pct}% [{self.shield_timer:.1f}s]")
            set_bar("Bar_Shield", sh_frac)
            set_bar("Bar_Shield_Trail", max(sh_frac, self.shield_trail))
            set_img_alpha("Img_ShieldIcon", (0.38, 0.90, 1.0, 1.0))
        else:
            set_txt("Txt_ShieldLabel", "ESCUDO REACTIVO: INACTIVO")
            set_bar("Bar_Shield", 0.0)
            set_bar("Bar_Shield_Trail", self.shield_trail)
            set_img_alpha("Img_ShieldIcon", (0.28, 0.55, 0.72, 0.45))

        set_txt("Txt_Points", f"PUNTOS: {self.points} pts")
        r_short = ROOMS_CONFIG.get(self.current_room, {}).get("short_name", "")
        set_txt("Txt_RoomInfo", f"SALA {self.current_room}/5 · {r_short.upper()}" if r_short else f"SALA {self.current_room}/5")
        sec_col = SECTOR_HUD_COLORS.get(self.current_room, (1.0, 0.85, 0.35, 1.0))
        if self.last_hud_cache.get("_sec_col_room") != self.current_room:
            self.last_hud_cache["_sec_col_room"] = self.current_room
            s_strip = self.hud_refs.get("SectorColorStrip")
            if s_strip:
                s_strip.set_brush_color(unreal.LinearColor(*sec_col))
            r_txt_w = self.hud_refs.get("Txt_RoomInfo")
            if r_txt_w:
                try:
                    sc_sl = unreal.SlateColor()
                    sc_sl.set_editor_property("specified_color", unreal.LinearColor(*sec_col))
                    r_txt_w.set_color_and_opacity(sc_sl)
                except Exception:
                    pass
        if self.current_room < 5:
            rem = max(0, self.room_total_enemies - self.room_killed_count)
            set_txt("Txt_EnemiesLeft", f"Enemigos restantes: {rem}/{self.room_total_enemies}")
        else:
            minions_alive = sum(1 for d in self.active_enemies.values() if d.get("is_boss_minion"))
            if self.boss_hp <= 0.0:
                set_txt("Txt_EnemiesLeft", "NUCLEO PURGADO")
            elif minions_alive > 0:
                set_txt("Txt_EnemiesLeft", f"JEFE FASE {self.boss_phase} + {minions_alive} SABUESOS")
            else:
                set_txt("Txt_EnemiesLeft", f"JEFE FINAL · FASE {self.boss_phase} / 3")

        # 3. Alerta de Llave (alerta central breve de 2.2s + indicador fijo discreto arriba a la derecha)
        key_box = self.hud_refs.get("KeyAlertBox")
        show_key_alert = (self.key_alert_timer > 0.0)
        if self.has_room_key:
            set_txt("Txt_KeyStatus", f"LLAVE SECTOR {self.current_room}: OBTENIDA")
            set_txt("Txt_KeyBannerBig", f"LLAVE SECTOR {self.current_room} OBTENIDA -> VE A LA PUERTA [E]" if show_key_alert else "")
            if key_box:
                key_box.set_brush_color(unreal.LinearColor(0.10, 0.42, 0.16, 0.90) if show_key_alert else unreal.LinearColor(0.0, 0.0, 0.0, 0.0))
        elif self.key_on_ground_actor is not None:
            set_txt("Txt_KeyStatus", "LLAVE EN EL SUELO!")
            set_txt("Txt_KeyBannerBig", "CAYO LA LLAVE DORADA -> RECOGELA!" if show_key_alert else "")
            if key_box:
                key_box.set_brush_color(unreal.LinearColor(0.45, 0.32, 0.06, 0.90) if show_key_alert else unreal.LinearColor(0.0, 0.0, 0.0, 0.0))
        else:
            set_txt("Txt_KeyStatus", "LLAVE: EN EL ULTIMO ENEMIGO")
            set_txt("Txt_KeyBannerBig", "")
            if key_box:
                key_box.set_brush_color(unreal.LinearColor(0.0, 0.0, 0.0, 0.0))

        # 4. Reticula Dinamica Reactiva (4 pips moviles + punto central + anillo de escopeta) + Tarjeta de Sector!
        s_intro_bg = self.hud_refs.get("SectorIntroBg")
        s_intro_ln = self.hud_refs.get("SectorIntroLine")
        s_intro_ti = self.hud_refs.get("Txt_SectorIntroTitle")
        s_intro_su = self.hud_refs.get("Txt_SectorIntroSub")
        if self.sector_intro_timer > 0.0 and self.current_room < 5:
            u_si = 1.0 - (self.sector_intro_timer / max(0.1, self.sector_intro_dur))
            si_a = min(1.0, u_si * 4.5) * (1.0 if u_si < 0.72 else max(0.0, (1.0 - u_si) / 0.28))
            for _sw in (s_intro_bg, s_intro_ln, s_intro_ti, s_intro_su):
                if _sw:
                    _sw.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
            if s_intro_bg:
                s_intro_bg.set_brush_color(unreal.LinearColor(0.02, 0.04, 0.07, 0.88 * si_a))
            if s_intro_ln:
                s_intro_ln.set_brush_color(unreal.LinearColor(sec_col[0], sec_col[1], sec_col[2], 0.96 * si_a))
            set_txt("Txt_SectorIntroTitle", self.sector_intro_title)
            set_txt("Txt_SectorIntroSub", self.sector_intro_sub)
        else:
            if self.last_hud_cache.get("_sec_intro_vis") is not False:
                self.last_hud_cache["_sec_intro_vis"] = False
                for _sw in (s_intro_bg, s_intro_ln, s_intro_ti, s_intro_su):
                    if _sw:
                        _sw.set_visibility(unreal.SlateVisibility.COLLAPSED)
        if self.sector_intro_timer > 0.0 and self.current_room < 5:
            self.last_hud_cache["_sec_intro_vis"] = True

        # Emblema Emergente de Power-Up / Plus (MAX AMMO!, VIDA, ESCUDO, PUNTOS!)
        pb_card = self.hud_refs.get("PickupBadgeCard")
        pb_icon = self.hud_refs.get("Img_PickupBadgeIcon")
        pb_tit = self.hud_refs.get("Txt_PickupBadgeTitle")
        pb_sub = self.hud_refs.get("Txt_PickupBadgeSub")
        if self.pickup_badge_timer > 0.0 and self.pickup_badge_tex:
            u_pb = 1.0 - (self.pickup_badge_timer / max(0.1, self.pickup_badge_dur))
            pb_a = min(1.0, u_pb * 6.0) * (1.0 if u_pb < 0.78 else max(0.0, (1.0 - u_pb) / 0.22))
            for _pw in (pb_card, pb_icon, pb_tit, pb_sub):
                if _pw:
                    _pw.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
            if pb_card:
                c_pb = self.pickup_badge_col
                pb_card.set_brush_color(unreal.LinearColor(0.04 + c_pb[0] * 0.14, 0.05 + c_pb[1] * 0.14, 0.08 + c_pb[2] * 0.14, 0.92 * pb_a))
            if pb_icon:
                if self.last_hud_cache.get("_pb_tex") != self.pickup_badge_tex:
                    self.last_hud_cache["_pb_tex"] = self.pickup_badge_tex
                    tp_b = f"/Game/Textures/{self.pickup_badge_tex}"
                    tx_b = self.tex_cache.get(tp_b) or unreal.load_object(None, f"{tp_b}.{self.pickup_badge_tex}") or unreal.load_asset(tp_b)
                    if tx_b:
                        self.tex_cache[tp_b] = tx_b
                        pb_icon.set_brush_from_texture(tx_b, False)
                pb_pulse = 0.88 + 0.12 * abs(math.sin(self.anim_clock * 10.0))
                pb_icon.set_color_and_opacity(unreal.LinearColor(pb_pulse, pb_pulse, pb_pulse, pb_a))
            set_txt("Txt_PickupBadgeTitle", self.pickup_badge_title)
            set_txt("Txt_PickupBadgeSub", self.pickup_badge_sub)
            self.last_hud_cache["_pb_vis"] = True
        elif self.last_hud_cache.get("_pb_vis") is not False:
            self.last_hud_cache["_pb_vis"] = False
            for _pw in (pb_card, pb_icon, pb_tit, pb_sub):
                if _pw:
                    _pw.set_visibility(unreal.SlateVisibility.COLLAPSED)

        act_sl = self.slots[self.active_slot]
        act_ws = WEAPONS_DB[act_sl["id"]]
        is_shotgun_xh = (act_ws.get("pellets", 1) > 1)
        if act_ws["is_melee"]:
            xh_rgba = (0.92, 0.96, 1.0, 0.55)
        elif self.kill_flash_timer > 0.0:
            xh_rgba = (1.0, 0.86, 0.20, 0.98) if self.hitmarker_is_headshot else (1.0, 0.30, 0.22, 0.98)
        elif self.is_reloading or act_sl["mag"] <= 0:
            pulse_x = 0.65 + 0.35 * abs(math.sin(self.anim_clock * 11.0))
            xh_rgba = (1.0, 0.20 * pulse_x, 0.16 * pulse_x, 0.96)
        elif act_sl["mag"] <= max(1, int(math.ceil(act_ws["mag_size"] * 0.25))):
            xh_rgba = (1.0, 0.76, 0.18, 0.95)
        elif self.ads_alpha > 0.25:
            xh_rgba = (0.38, 0.98, 0.88, 0.94)
        else:
            xh_rgba = (0.92, 1.0, 0.94, 0.90)

        # Apertura dinamica en pixeles segun dispersion del arma, velocidad, carrera, retroceso y ADS!
        base_gap = 8.0 if act_ws["is_melee"] else (10.0 + float(act_ws.get("spread", 0.5)) * (4.2 if is_shotgun_xh else 6.8))
        dyn_bloom = (10.0 * self.move_speed_alpha + 14.0 * self.sprint_alpha + 15.0 * self.recoil_pos) * (1.0 - 0.65 * self.ads_alpha)
        tgt_gap = max(6.5, (base_gap + dyn_bloom) * (1.0 - 0.52 * self.ads_alpha))
        self.xh_spread_px += (tgt_gap - self.xh_spread_px) * 0.34
        gap = round(self.xh_spread_px, 1)

        hide_xh = (scope_a > 0.35) or (self.state != "PLAYING")
        pip_a = 0.0 if (hide_xh or act_ws["is_melee"]) else (xh_rgba[3] * (0.35 if is_shotgun_xh else (1.0 - 0.30 * self.ads_alpha)))
        dot_a = 0.0 if (hide_xh or act_ws["is_melee"]) else xh_rgba[3]
        sg_a = 0.0 if (hide_xh or not is_shotgun_xh) else xh_rgba[3] * 0.92

        set_img_alpha("XH_CenterDot",   (xh_rgba[0], xh_rgba[1], xh_rgba[2], dot_a))
        set_img_alpha("XH_Top",         (xh_rgba[0], xh_rgba[1], xh_rgba[2], pip_a))
        set_img_alpha("XH_Bottom",      (xh_rgba[0], xh_rgba[1], xh_rgba[2], pip_a))
        set_img_alpha("XH_Left",        (xh_rgba[0], xh_rgba[1], xh_rgba[2], pip_a))
        set_img_alpha("XH_Right",       (xh_rgba[0], xh_rgba[1], xh_rgba[2], pip_a))
        set_img_alpha("XH_ShotgunRing", (xh_rgba[0], xh_rgba[1], xh_rgba[2], sg_a))

        if not hide_xh and self.last_hud_cache.get("_xh_gap") != gap:
            self.last_hud_cache["_xh_gap"] = gap
            for wn_p, px_o, py_o in (
                ("XH_Top", 0.0, -gap),
                ("XH_Bottom", 0.0, gap),
                ("XH_Left", -gap, 0.0),
                ("XH_Right", gap, 0.0),
            ):
                wp = self.hud_refs.get(wn_p)
                if wp and wp.slot:
                    try:
                        wp.slot.set_position(unreal.Vector2D(px_o, py_o))
                    except Exception:
                        pass
            if is_shotgun_xh:
                wsg = self.hud_refs.get("XH_ShotgunRing")
                if wsg and wsg.slot:
                    try:
                        ring_sz = max(36.0, min(132.0, gap * 2.55))
                        wsg.slot.set_size(unreal.Vector2D(ring_sz, ring_sz))
                    except Exception:
                        pass

        if self.hitmarker_timer > 0.0:
            hm_col = (1.0, 0.85, 0.15, 1.0) if self.hitmarker_is_headshot else (1.0, 0.25, 0.18, 0.95)
            set_img_alpha("Img_HitMarker", hm_col)
            set_img_alpha("Img_HeadshotIcon", (1.0, 0.85, 0.15, 0.98) if self.hitmarker_is_headshot else (1.0, 1.0, 1.0, 0.0))
        else:
            set_img_alpha("Img_HitMarker", (1.0, 1.0, 1.0, 0.0))
            set_img_alpha("Img_HeadshotIcon", (1.0, 1.0, 1.0, 0.0))
        set_txt("Txt_HitMarker", "")
        set_txt("Txt_HitInfo", self.hitinfo_text)

        # 5. Tarjeta Visual de 4 Barras + Comparador de Ranuras [1]/[2] de la Caja Militar de Armas!
        loc_frame = self.hud_refs.get("LockerOfferFrame")
        loc_card = self.hud_refs.get("LockerOfferCard")
        loc_vbg = self.hud_refs.get("LockerVitrinaBg")
        loc_bar = self.hud_refs.get("Bar_LockerTimer")
        loc_rbadge = self.hud_refs.get("LockerRarityBadge")
        loc_mbadge = self.hud_refs.get("LockerModeBadge")
        loc_pill = self.hud_refs.get("LockerActionPillBg")
        loc_bdmg = self.hud_refs.get("Bar_LockerDmg")
        loc_brate = self.hud_refs.get("Bar_LockerRate")
        loc_bacc = self.hud_refs.get("Bar_LockerAcc")
        loc_bammo = self.hud_refs.get("Bar_LockerAmmo")
        loc_s1p = self.hud_refs.get("LockerSlot1Pill")
        loc_s2p = self.hud_refs.get("LockerSlot2Pill")

        def _set_locker_vis(is_vis):
            if self.last_hud_cache.get("_loc_vis") == is_vis:
                return
            self.last_hud_cache["_loc_vis"] = is_vis
            v_mode = unreal.SlateVisibility.HIT_TEST_INVISIBLE if is_vis else unreal.SlateVisibility.COLLAPSED
            for w_obj in (
                loc_frame, loc_card, loc_vbg, loc_bar, loc_rbadge, loc_mbadge, loc_pill,
                loc_bdmg, loc_brate, loc_bacc, loc_bammo, loc_s1p, loc_s2p,
            ):
                if w_obj:
                    w_obj.set_visibility(v_mode)
            for t_name in (
                "Txt_LockerTitle", "Txt_LockerRarity", "Txt_LockerMode", "Txt_LockerWeaponArt",
                "Txt_LockerDmgLbl", "Txt_LockerDmgVal", "Txt_LockerRateLbl", "Txt_LockerRateVal",
                "Txt_LockerAccLbl", "Txt_LockerAccVal", "Txt_LockerAmmoLbl", "Txt_LockerAmmoVal",
                "Txt_LockerSlot1Cmp", "Txt_LockerSlot2Cmp", "Txt_LockerActions",
            ):
                t_obj = self.hud_refs.get(t_name)
                if t_obj:
                    t_obj.set_visibility(v_mode)

        def _set_locker_frame_tex(tex_key):
            if self.last_hud_cache.get("_loc_ftex") == tex_key or not loc_frame:
                return
            self.last_hud_cache["_loc_ftex"] = tex_key
            t_path = f"/Game/Textures/{tex_key}"
            tex_o = self.tex_cache.get(t_path)
            if not tex_o:
                tex_o = unreal.load_object(None, f"{t_path}.{tex_key}") or unreal.load_asset(t_path)
                if tex_o:
                    self.tex_cache[t_path] = tex_o
            if tex_o:
                loc_frame.set_brush_from_texture(tex_o)

        def _weapon_visual_metrics(wid, w_sp):
            if wid in ("RayGun", "Railgun", "PlasmaRifle", "GaussGatling"):
                t_lbl, t_col = "★ PROTOTIPO", (0.14, 0.82, 1.00)
            elif wid in ("RocketLauncher", "Minigun", "HeavySniper", "GrenadeLauncher", "Crossbow", "LMG"):
                t_lbl, t_col = "◆ PESADA", (0.98, 0.46, 0.14)
            elif wid in ("AA12", "CombatShotgun", "SCAR_H", "AK47", "VectorSMG", "BurstRifle", "TacticalCarbine", "SniperDMR", "DesertEagle"):
                t_lbl, t_col = "▲ TACTICA", (0.16, 0.86, 0.50)
            else:
                t_lbl, t_col = "● ESTANDAR", (0.30, 0.58, 0.88)

            pellets = max(1, int(w_sp.get("pellets", 1)))
            shot_dmg = float(w_sp["damage"]) * pellets
            dmg_pct = max(0.12, min(1.0, shot_dmg / 290.0))
            fr = max(0.048, float(w_sp.get("fire_rate", 0.25)))
            rps = 1.0 / fr
            rate_pct = max(0.12, min(1.0, rps / 16.0))
            sp_deg = float(w_sp.get("spread", 0.5))
            acc_pct = max(0.16, min(1.0, 1.0 - (sp_deg / 6.8)))
            mag_n = int(w_sp.get("mag_size", 0))
            res_n = int(w_sp.get("reserve_max", 0))
            ammo_pct = max(0.14, min(1.0, mag_n / 80.0))

            if float(w_sp.get("aoe_radius", 0.0)) > 0.0:
                m_tag = "💥 EXPLOSIVA"
            elif pellets > 1:
                m_tag = f"❖ PERDIGONES x{pellets}"
            elif int(w_sp.get("burst_count", 1)) > 1:
                m_tag = f"⚡ RAFAGA x{w_sp['burst_count']}"
            elif w_sp.get("auto"):
                m_tag = "⚡ AUTOMATICA"
            else:
                m_tag = "🎯 SEMIAUTOMATICA"
            return t_lbl, t_col, shot_dmg, rps, acc_pct, ammo_pct, dmg_pct, rate_pct, mag_n, res_n, m_tag

        def _populate_locker_card(wid, is_offer):
            w_sp = WEAPONS_DB[wid]
            t_lbl, t_col, shot_dmg, rps, acc_p, ammo_p, dmg_p, rate_p, mag_n, res_n, m_tag = _weapon_visual_metrics(wid, w_sp)
            cur_eq_sp = WEAPONS_DB[self.slots[self.active_slot]["id"]]
            cur_eq_dmg = float(cur_eq_sp["damage"]) * max(1, int(cur_eq_sp.get("pellets", 1)))
            cur_eq_rps = 1.0 / max(0.048, float(cur_eq_sp.get("fire_rate", 0.34)))

            diff_d = int(round(shot_dmg - cur_eq_dmg))
            d_arrow = f" ▲+{diff_d}" if diff_d > 2 else (f" ▼{diff_d}" if diff_d < -2 else "")
            r_arrow = " ▲" if (rps > cur_eq_rps + 0.4) else (" ▼" if (rps < cur_eq_rps - 0.4) else "")

            if loc_vbg:
                loc_vbg.set_brush_color(unreal.LinearColor(0.02, 0.04, 0.07, 0.82))
            if loc_rbadge:
                loc_rbadge.set_brush_color(unreal.LinearColor(t_col[0], t_col[1], t_col[2], 0.95))
            if loc_mbadge:
                loc_mbadge.set_brush_color(unreal.LinearColor(0.06, 0.12, 0.20, 0.92))
            set_txt("Txt_LockerRarity", t_lbl)
            set_txt("Txt_LockerMode", m_tag)
            set_txt("Txt_LockerWeaponArt", w_sp["name"])

            set_txt("Txt_LockerDmgLbl", "DAÑO POR TIRO")
            set_txt("Txt_LockerDmgVal", f"{int(round(shot_dmg))}{d_arrow}")
            set_bar("Bar_LockerDmg", dmg_p)
            if loc_bdmg:
                loc_bdmg.set_fill_color_and_opacity(unreal.LinearColor(1.0, 0.56, 0.16, 0.98))

            set_txt("Txt_LockerRateLbl", "CADENCIA")
            set_txt("Txt_LockerRateVal", f"{rps:.1f}/s{r_arrow}")
            set_bar("Bar_LockerRate", rate_p)
            if loc_brate:
                loc_brate.set_fill_color_and_opacity(unreal.LinearColor(0.22, 0.86, 1.0, 0.98))

            set_txt("Txt_LockerAccLbl", "PRECISION / CRIT")
            set_txt("Txt_LockerAccVal", f"x{w_sp['headshot_mult']:.1f} CABEZA")
            set_bar("Bar_LockerAcc", acc_p)
            if loc_bacc:
                loc_bacc.set_fill_color_and_opacity(unreal.LinearColor(0.22, 0.94, 0.56, 0.98))

            set_txt("Txt_LockerAmmoLbl", "MUNICION")
            set_txt("Txt_LockerAmmoVal", f"{mag_n} / {res_n}")
            set_bar("Bar_LockerAmmo", ammo_p)
            if loc_bammo:
                loc_bammo.set_fill_color_and_opacity(unreal.LinearColor(0.98, 0.80, 0.22, 0.98))

            for seg_n in ("Img_LockerDmgSeg", "Img_LockerRateSeg", "Img_LockerAccSeg", "Img_LockerAmmoSeg", "Img_LockerTimerSeg"):
                set_img_alpha(seg_n, (1.0, 1.0, 1.0, 0.88))

            s1_n = WEAPONS_DB[self.slots[1]["id"]]["name"]
            s2_n = WEAPONS_DB[self.slots[2]["id"]]["name"]
            if self.active_slot == 1:
                if loc_s1p:
                    loc_s1p.set_brush_color(unreal.LinearColor(0.55, 0.30, 0.06, 0.94))
                if loc_s2p:
                    loc_s2p.set_brush_color(unreal.LinearColor(0.05, 0.12, 0.18, 0.84))
                set_txt("Txt_LockerSlot1Cmp", f"⟳ REEMPLAZAS [1]: {s1_n}")
                set_txt("Txt_LockerSlot2Cmp", f"✔ CONSERVAS [2]: {s2_n}")
            else:
                if loc_s1p:
                    loc_s1p.set_brush_color(unreal.LinearColor(0.05, 0.12, 0.18, 0.84))
                if loc_s2p:
                    loc_s2p.set_brush_color(unreal.LinearColor(0.55, 0.30, 0.06, 0.94))
                set_txt("Txt_LockerSlot1Cmp", f"✔ CONSERVAS [1]: {s1_n}")
                set_txt("Txt_LockerSlot2Cmp", f"⟳ REEMPLAZAS [2]: {s2_n}")
            return t_col

        if self.locker_state == "SPINNING":
            _set_locker_vis(True)
            _set_locker_frame_tex("T_UI_LockerCard_Spin")
            if loc_card:
                loc_card.set_brush_color(unreal.LinearColor(0.02, 0.02, 0.04, 0.62))
            if loc_frame:
                loc_frame.set_brush_color(unreal.LinearColor(1.0, 0.96, 0.90, 0.98))
            spin_wid = LOCKER_POOL[self.locker_spin_idx]
            t_col = _populate_locker_card(spin_wid, is_offer=False)
            sp_pulse = 0.65 + 0.35 * abs(math.sin(self.anim_clock * 14.0))
            set_img_alpha("LockerWeaponSpot", (1.0, 0.78, 0.24, 0.85 * sp_pulse))
            set_img_tex("Img_LockerWeapon", spin_wid)
            set_img_alpha("Img_LockerWeapon", (1.0, 1.0, 1.0, 1.0))
            set_txt("Txt_LockerTitle", "★  CAJA DE INTERROGACION  //  SORTEANDO ARMA...  ★")
            if loc_bar:
                loc_bar.set_fill_color_and_opacity(unreal.LinearColor(1.0, 0.76, 0.18, 1.0))
            set_bar("Bar_LockerTimer", max(0.0, min(1.0, 1.0 - (self.locker_timer / 2.20))))
            if loc_pill:
                loc_pill.set_brush_color(unreal.LinearColor(0.32, 0.22, 0.04, 0.88))
            set_txt("Txt_LockerActions", f"GIRANDO RULETA... ({self.locker_timer:.1f}s)  ·  PULSA [1] O [2] PARA ELEGIR RANURA")
        elif self.locker_state == "OFFERING" and self.locker_offered_weapon:
            _set_locker_vis(True)
            _set_locker_frame_tex("T_UI_LockerCard_Offer")
            if loc_card:
                loc_card.set_brush_color(unreal.LinearColor(0.01, 0.03, 0.04, 0.68))
            if loc_frame:
                loc_frame.set_brush_color(unreal.LinearColor(1.0, 1.0, 1.0, 0.98))
            off_wid = self.locker_offered_weapon
            t_col = _populate_locker_card(off_wid, is_offer=True)
            gl_p = 0.74 + 0.26 * math.sin(self.anim_clock * 5.0)
            set_img_alpha("LockerWeaponSpot", (t_col[0], t_col[1], t_col[2], 0.92 * gl_p))
            set_img_tex("Img_LockerWeapon", off_wid)
            set_img_alpha("Img_LockerWeapon", (1.0, 1.0, 1.0, 1.0))
            set_txt("Txt_LockerTitle", f"★  ARMA LISTA PARA EQUIPAR  //  EXPIRA EN {self.locker_timer:.1f}s  ★")
            t_frac = max(0.0, min(1.0, self.locker_timer / 10.0))
            if loc_bar:
                bar_col = (0.98, 0.22, 0.18, 1.0) if t_frac < 0.30 else ((1.0, 0.76, 0.18, 1.0) if t_frac < 0.60 else (0.20, 0.92, 0.52, 1.0))
                loc_bar.set_fill_color_and_opacity(unreal.LinearColor(*bar_col))
            set_bar("Bar_LockerTimer", t_frac)
            if loc_pill:
                loc_pill.set_brush_color(unreal.LinearColor(0.06, 0.32, 0.18, 0.94))
            set_txt("Txt_LockerActions", f"▶ [ E ] EQUIPAR EN RANURA [{self.active_slot}]    |    [1]/[2] CAMBIAR RANURA    |    [ X ] RECHAZAR")
        else:
            _set_locker_vis(False)
            for seg_n in ("LockerWeaponSpot", "Img_LockerWeapon", "Img_LockerDmgSeg", "Img_LockerRateSeg", "Img_LockerAccSeg", "Img_LockerAmmoSeg", "Img_LockerTimerSeg"):
                set_img_alpha(seg_n, (1.0, 1.0, 1.0, 0.0))

        # 6. Jefe Final (3 Fases con marcas 60%/10%) + Alerta Roja Cinematica de Sala 5
        is_boss_room = (self.current_room == 5)
        if self.last_hud_cache.get("_boss_vis") != is_boss_room:
            self.last_hud_cache["_boss_vis"] = is_boss_room
            boss_vis = unreal.SlateVisibility.VISIBLE if is_boss_room else unreal.SlateVisibility.COLLAPSED
            for bname in ("BossHPFrame", "Txt_BossName", "Bar_BossHP", "BossPhaseMark60", "BossPhaseMark10"):
                bw = self.hud_refs.get(bname)
                if bw:
                    bw.set_visibility(boss_vis)
        if is_boss_room:
            bfrm = self.hud_refs.get("BossHPFrame")
            bbar_hp = self.hud_refs.get("Bar_BossHP")
            if self.boss_phase >= 3:
                p3p = 0.5 + 0.5 * math.sin(self.anim_clock * 14.0)
                if bfrm:
                    bfrm.set_brush_color(unreal.LinearColor(0.32 + 0.14 * p3p, 0.04, 0.04, 0.94))
                if bbar_hp:
                    bbar_hp.set_fill_color_and_opacity(unreal.LinearColor(1.0, 0.14 + 0.56 * p3p, 0.12 + 0.44 * p3p, 1.0))
                ph_lbl = "FASE 3: FRENESI CRITICO"
            elif self.boss_phase == 2:
                if bfrm:
                    bfrm.set_brush_color(unreal.LinearColor(0.24, 0.06, 0.04, 0.90))
                if bbar_hp:
                    bbar_hp.set_fill_color_and_opacity(unreal.LinearColor(1.0, 0.36, 0.10, 1.0))
                ph_lbl = "FASE 2: FURIA REGULADA"
            else:
                if bfrm:
                    bfrm.set_brush_color(unreal.LinearColor(0.14, 0.04, 0.06, 0.84))
                if bbar_hp:
                    bbar_hp.set_fill_color_and_opacity(unreal.LinearColor(0.90, 0.14, 0.22, 1.0))
                ph_lbl = "FASE 1: INICIO TACTICO"
            set_txt("Txt_BossName", f"JEFE FINAL NUCLEO OMEGA-09 [{ph_lbl}] ({int(self.boss_hp)} / {int(self.boss_max_hp)} HP)")
            set_bar("Bar_BossHP", self.boss_hp / self.boss_max_hp)

        show_boss_alert = (is_boss_room and self.boss_alert_timer > 0.0)
        baf = self.hud_refs.get("BossAlertFrame")
        if show_boss_alert:
            ap = 0.78 + 0.22 * abs(math.sin(self.anim_clock * 12.0))
            if baf:
                baf.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
                baf.set_brush_color(unreal.LinearColor(1.0, 0.92, 0.92, ap))
            set_img_alpha("Img_BossAlertSkullL", (1.0, 1.0, 1.0, ap))
            set_img_alpha("Img_BossAlertSkullR", (1.0, 1.0, 1.0, ap))
            set_txt("Txt_BossAlertTitle", "☠  FINAL BOSS  //  OMEGA-09  ☠")
            set_txt("Txt_BossAlertSub", "¡EMERGIENDO FRENTE A TI!  ·  PLUS DE VIDA AL 100% DETRAS DEL JEFE")
        else:
            if baf:
                baf.set_visibility(unreal.SlateVisibility.COLLAPSED)
            set_img_alpha("Img_BossAlertSkullL", (1.0, 1.0, 1.0, 0.0))
            set_img_alpha("Img_BossAlertSkullR", (1.0, 1.0, 1.0, 0.0))
            set_txt("Txt_BossAlertTitle", "")
            set_txt("Txt_BossAlertSub", "")

        # 7. Ranuras [1] y [2] abajo a la derecha con mini-iconos reales
        s1 = self.slots[1]
        s2 = self.slots[2]
        w1_spec = WEAPONS_DB[s1["id"]]
        w2_spec = WEAPONS_DB[s2["id"]]
        set_img_tex("Img_Slot1Weapon", s1["id"])
        set_img_tex("Img_Slot2Weapon", s2["id"])

        c1 = self.hud_refs.get("Slot1Card")
        c2 = self.hud_refs.get("Slot2Card")
        s1_upg = bool(s1.get("upgraded", False))
        s2_upg = bool(s2.get("upgraded", False))
        s1_pap = bool(s1.get("in_pap", False))
        s2_pap = bool(s2.get("in_pap", False))
        if c1:
            if s1_pap:
                c1.set_brush_color(unreal.LinearColor(0.28, 0.16, 0.04, 0.72))
            elif self.active_slot == 1:
                c1.set_brush_color(unreal.LinearColor(0.10, 0.34, 0.44, 0.94) if s1_upg else unreal.LinearColor(0.14, 0.28, 0.18, 0.90))
            else:
                c1.set_brush_color(unreal.LinearColor(0.06, 0.16, 0.24, 0.80) if s1_upg else unreal.LinearColor(0.05, 0.06, 0.09, 0.72))
        if c2:
            if s2_pap:
                c2.set_brush_color(unreal.LinearColor(0.28, 0.16, 0.04, 0.72))
            elif self.active_slot == 2:
                c2.set_brush_color(unreal.LinearColor(0.10, 0.34, 0.44, 0.94) if s2_upg else unreal.LinearColor(0.14, 0.28, 0.18, 0.90))
            else:
                c2.set_brush_color(unreal.LinearColor(0.06, 0.16, 0.24, 0.80) if s2_upg else unreal.LinearColor(0.05, 0.06, 0.09, 0.72))

        if s1_pap:
            set_txt("Txt_Slot1State", "[1] ⚡ EN PACK-A-PUNCH")
            set_txt("Txt_Slot1Ammo", "★ LISTA [E/X]" if self.upgrade_state == "READY" else "MEJORANDO...")
        else:
            set_txt("Txt_Slot1State", f"{'▶ ' if self.active_slot == 1 else ''}[1] {'★ ' if s1_upg else ''}{w1_spec['name']}")
            if w1_spec["is_melee"]:
                set_txt("Txt_Slot1Ammo", "ELITE CUERPO A CUERPO" if s1_upg else "CUERPO A CUERPO")
            elif self.active_slot == 1 and self.is_reloading:
                set_txt("Txt_Slot1Ammo", f"RECARGANDO {self.reload_timer:.1f}s")
            else:
                set_txt("Txt_Slot1Ammo", f"{s1['mag']} / {s1['reserve']}")

        if s2_pap:
            set_txt("Txt_WeaponEquipped", "[2] ⚡ EN PACK-A-PUNCH")
            set_txt("Txt_AmmoCounter", "★ LISTA [E/X]" if self.upgrade_state == "READY" else "MEJORANDO...")
        else:
            set_txt("Txt_WeaponEquipped", f"{'▶ ' if self.active_slot == 2 else ''}[2] {'★ ' if s2_upg else ''}{w2_spec['name']}")
            if w2_spec["is_melee"]:
                set_txt("Txt_AmmoCounter", "ELITE CUERPO A CUERPO" if s2_upg else "CUERPO A CUERPO")
            elif self.active_slot == 2 and self.is_reloading:
                set_txt("Txt_AmmoCounter", f"RECARGANDO {self.reload_timer:.1f}s")
            else:
                set_txt("Txt_AmmoCounter", f"{s2['mag']} / {s2['reserve']}")

        set_txt("Txt_InteractPrompt", self.interact_prompt)
        ip_card = self.hud_refs.get("InteractPromptCard")
        if ip_card:
            has_p = bool(self.interact_prompt)
            ip_card.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE if has_p else unreal.SlateVisibility.COLLAPSED)
            ip_card.set_brush_color(unreal.LinearColor(0.95, 0.85, 0.35, 0.92) if has_p else unreal.LinearColor(0.0, 0.0, 0.0, 0.0))

        # Notificaciones Toast con barra de acento codificada por categoria
        bcard = self.hud_refs.get("BannerCardBg")
        bbar = self.hud_refs.get("BannerAccentBar")
        has_ban = bool(self.banner_text)
        set_txt("Txt_EventBanner", self.banner_text)
        if bcard and bbar:
            if has_ban:
                fade_b = max(0.35, min(1.0, self.banner_timer * 2.5))
                tu = self.banner_text.upper()
                if any(k in tu for k in ("ALERTA", "OMEGA", "RAYO", "BOMBAS", "SOBRECARGADO", "SIN MUNICION")):
                    ac = (1.0, 0.22, 0.18, fade_b)
                elif any(k in tu for k in ("ESCUDO", "SUMINISTRO", "ARMADO")):
                    ac = (0.20, 0.78, 1.0, fade_b)
                elif any(k in tu for k in ("CAJA", "EQUIPADA", "PTS")):
                    ac = (1.0, 0.82, 0.24, fade_b)
                else:
                    ac = (0.26, 0.92, 0.52, fade_b)
                bcard.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
                bbar.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
                bcard.set_brush_color(unreal.LinearColor(0.95, 0.98, 1.0, 0.92 * fade_b))
                bbar.set_brush_color(unreal.LinearColor(*ac))
            else:
                bcard.set_visibility(unreal.SlateVisibility.COLLAPSED)
                bbar.set_visibility(unreal.SlateVisibility.COLLAPSED)


_session = ZompickGameSession()


def on_runtime_tick(delta_time):
    try:
        editor_sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        pie_world = editor_sub.get_game_world()
        if not pie_world:
            if _session.active_world_name is not None:
                _session.active_world_name = None
                _session.hud_initialized = False
                _session.active_enemies.clear()
                _session.dying_enemies.clear()
                _session.active_drops.clear()
                _session.active_boss_projectiles.clear()
                _session.active_boss_bombs.clear()
                _session.active_explosions.clear()
                _session.active_blood_pools.clear()
                _session.active_smoke_puffs.clear()
                _session.active_gore_chunks.clear()
                _session.active_dmg_nums.clear()
                _session.ambient_embers.clear()
                _session.spark_emitters.clear()
                _session.steam_emitters.clear()
                _session.master_ppv = None
                _session.boss_laser = None
                _session.boss_phase = 1
                _session.boss_phase2 = False
                _session.boss_phase3 = False
                _session.boss_p2_hounds_queue.clear()
                _session.boss_intro_timer = 0.0
                _session.boss_alert_timer = 0.0
                _session.boss_death_timer = 0.0
                _session.boss_death_actor = None
                _session.victory_menu_timer = 0.0
                _session.burst_shots_left = 0
                _session.enemy_dmi_cache.clear()
                _session.enemy_dmi_info.clear()
                _session.boss_core_dmis.clear()
                _session.boss_visor_dmis.clear()
                _session.mesh_cache.clear()
                _session.menu_diorama_active = False
                _session.flicker_lights.clear()
                _session.horror_beacons.clear()
                _session.boss_menu_limbs.clear()
                _session.gameover_music_comp = None
            return

        w_path = pie_world.get_path_name()
        if _session.active_world_name != w_path:
            _session.init_pie_world(pie_world)

        _session.tick(pie_world, min(delta_time, 0.1))
    except Exception:
        unreal.log_error("[Zompick Runtime Error]\n" + traceback.format_exc())


# #############################################################################
#  [SECCION 16] REGISTRO DEL MOTOR RUNTIME EN UNREAL ENGINE 5.7
#  Conecta la funcion de tick global (unreal._zompick_runtime_tick) llamada
#  cada fotograma desde Content/Python/init_unreal.py.
# #############################################################################
def register_runtime():
    unreal._zompick_runtime_tick = on_runtime_tick
    unreal.log("[Zompick Runtime v2] Motor v2 activo: Puertas Animadas, Brechas, Raycast Sin Autoapuntado + Headshots, Caja Militar, Daño Visual.")
