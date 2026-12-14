# -*- coding: utf-8 -*-
import unreal
import zompick_runtime

zlog_fn = globals().get("zlog", unreal.log)
editor_sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
pie_world = editor_sub.get_game_world()

sess = zompick_runtime._session
if pie_world:
    # Iniciar partida desde el menu para que spawneen los enemigos
    sess.start_from_main_menu()
    sess.tick(pie_world, 0.1)
    for idx, (e_act, e_data) in enumerate(list(sess.active_enemies.items()), start=1):
        arot = e_act.get_actor_rotation()
        aloc = e_act.get_actor_location()
        zlog_fn(f"PIE Enemy #{idx} {e_act.get_name()}: ActorLoc=({aloc.x:.1f},{aloc.y:.1f},{aloc.z:.1f}) ActorRot=(r={arot.roll:.1f}, p={arot.pitch:.1f}, y={arot.yaw:.1f})")
        for c in e_act.get_components_by_class(unreal.MeshComponent):
            wrot = c.get_world_rotation()
            rrot = c.get_editor_property("relative_rotation")
            zlog_fn(f"  MeshComp {c.get_name()} ({c.get_class().get_name()}): vis={c.is_visible()}, hig={c.get_editor_property('hidden_in_game')}, RelRot=(r={rrot.roll:.1f},p={rrot.pitch:.1f},y={rrot.yaw:.1f}), WorldRot=(r={wrot.roll:.1f},p={wrot.pitch:.1f},y={wrot.yaw:.1f})")

les.editor_request_end_play()
