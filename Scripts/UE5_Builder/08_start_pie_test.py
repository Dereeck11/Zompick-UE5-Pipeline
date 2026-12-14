# -*- coding: utf-8 -*-
import os
import sys
import unreal
import importlib

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

import zompick_runtime
importlib.reload(zompick_runtime)
zompick_runtime.register_runtime()

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not les.is_in_play_in_editor():
    les.editor_request_begin_play()
    globals().get("zlog", unreal.log)("[PIE Test] Solicitud de inicio de Play-In-Editor (PIE) enviada.")
else:
    globals().get("zlog", unreal.log)("[PIE Test] PIE ya estaba en ejecucion.")
