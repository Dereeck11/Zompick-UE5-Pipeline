# -*- coding: utf-8 -*-
"""
15_upgrade_v2_world_and_assets.py
Orquestador limpio v2 de Zompick en Unreal Engine 5.7.
Delega la ejecucion modular a `v2_setup` (texturas, materiales, FBX v2,
Blueprints reconstruidos sin duplicados y decoracion/iluminacion de Lvl_FirstPerson).
"""
import os
import sys
import importlib
import unreal

BUILDER_DIR = os.path.dirname(os.path.abspath(__file__))
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import v2_setup
importlib.reload(v2_setup)


def run_v2_upgrade(zlog_fn=None):
    """Ejecuta de punta a punta la reconstruccion v2 por lotes seguros (anti-TDR)."""
    log_fn = zlog_fn or unreal.log
    v2_setup.step_textures(zlog_fn=log_fn)
    v2_setup.step_materials(zlog_fn=log_fn)
    v2_setup.step_models(v2_setup.V2_STRUCT_MODELS, zlog_fn=log_fn)
    v2_setup.step_models(v2_setup.V2_ITEM_MODELS + ["SM_Prop_Crate", "SM_Prop_CrateSmall", "SM_Prop_Barrel", "SM_Prop_Pilaster"], zlog_fn=log_fn)
    v2_setup.step_models(["SM_Prop_CeilingLamp", "SM_Prop_PipeRun", "SM_Trim_Base", "SM_Trim_Top", "SM_Floor_Hazard", "SM_Prop_WallPanelLight"], zlog_fn=log_fn)
    v2_setup.step_blueprints(zlog_fn=log_fn)
    v2_setup.step_level(zlog_fn=log_fn)
    v2_setup.step_apply_visual_fixes(zlog_fn=log_fn)
    log_fn("[15_upgrade_v2] Actualizacion v2 completada.")


if __name__ == "__main__":
    run_v2_upgrade(globals().get("zlog", unreal.log))
