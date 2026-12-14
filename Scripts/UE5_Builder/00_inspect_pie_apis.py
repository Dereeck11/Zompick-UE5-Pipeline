# -*- coding: utf-8 -*-
import unreal

zlog_fn = globals().get("zlog", unreal.log)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
zlog_fn("LevelEditorSubsystem methods: " + str([m for m in dir(les) if not m.startswith("_")]))
