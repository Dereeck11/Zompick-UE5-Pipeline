# -*- coding: utf-8 -*-
"""
init_unreal.py - Inicializador automatico de Zompick en Unreal Engine 5.7.
Se ejecuta automaticamente al abrir el Editor de Unreal Engine 5.7.
1. Inicia el puente de automatizacion por archivos (Scripts/UE5_Builder/.cmd_queue)
2. Carga y registra el motor runtime de Zompick (60 FPS) para Play-In-Editor (PIE)
3. Aplica automaticamente las correcciones pendientes de camara FPS, HUD unico e iluminacion.
"""
import os
import sys
import json
import traceback
import unreal

# #############################################################################
#  [SECCION 1] RUTAS Y CONFIGURACION INICIAL DEL PROYECTO EN UE 5.7
# #############################################################################
PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")
QUEUE_DIR = os.path.join(BUILDER_DIR, ".cmd_queue")
REQ_FILE = os.path.join(QUEUE_DIR, "request.json")
RES_FILE = os.path.join(QUEUE_DIR, "response.json")
V11_FLAG = os.path.join(QUEUE_DIR, "v11_applied.flag")
V22_FLAG = os.path.join(QUEUE_DIR, "step22_report.txt")
V23_FLAG = os.path.join(QUEUE_DIR, "step23_report.txt")
V24_FLAG = os.path.join(QUEUE_DIR, "step24_report.txt")
V25_FLAG = os.path.join(QUEUE_DIR, "step25_report.txt")
V26_FLAG = os.path.join(QUEUE_DIR, "step26_report.txt")
V27_FLAG = os.path.join(QUEUE_DIR, "step27_report.txt")
V28_FLAG = os.path.join(QUEUE_DIR, "step28_report.txt")

if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

os.makedirs(QUEUE_DIR, exist_ok=True)

try:
    perf = unreal.get_default_object(unreal.EditorPerformanceSettings)
    perf.set_editor_property("throttle_cpu_when_not_foreground", False)
except Exception:
    pass


# #############################################################################
#  [SECCION 2] PUENTE DEL EDITOR Y CALLBACK DE TICK (ZompickEditorBridge)
#  Engancha _on_tick al bucle de Slate de UE5 para ejecutar el motor del juego
#  cada fotograma sin necesidad de compilar C++.
# #############################################################################
class ZompickEditorBridge:
    def __init__(self):
        self.handle = None
        self.last_req_id = None
        self.tick_count = 0

    def start(self):
        if hasattr(unreal, "_zompick_bridge_handle") and unreal._zompick_bridge_handle:
            try:
                unreal.unregister_slate_post_tick_callback(unreal._zompick_bridge_handle)
            except Exception:
                pass
        self.handle = unreal.register_slate_post_tick_callback(self._on_tick)
        unreal._zompick_bridge_handle = self.handle
        unreal.log("[Zompick] Editor Automation Bridge activo en Scripts/UE5_Builder/.cmd_queue")

    def _on_tick(self, delta_time):
        self.tick_count += 1

        # Aplicar correcciones pendientes (v11) una vez que el mundo del editor este listo
        if self.tick_count == 15 and not os.path.exists(V11_FLAG):
            fix11_path = os.path.join(BUILDER_DIR, "11_fix_camera_hud_lighting_fps.py")
            if os.path.exists(fix11_path):
                try:
                    with open(V11_FLAG, "w", encoding="utf-8") as fl:
                        fl.write("done")
                    with open(fix11_path, "r", encoding="utf-8") as ff:
                        exec(compile(ff.read(), fix11_path, "exec"), {"__name__": "__main__", "unreal": unreal})
                except Exception:
                    unreal.log_error(traceback.format_exc())

        # Aplicar mejoras v22 automaticamente si aun no estan guardadas en disco
        if self.tick_count == 18 and not os.path.exists(V22_FLAG):
            fix22_path = os.path.join(BUILDER_DIR, "22_apply_polish_bossdoor_voices_and_zombies.py")
            if os.path.exists(fix22_path):
                try:
                    with open(fix22_path, "r", encoding="utf-8") as ff22:
                        exec(compile(ff22.read(), fix22_path, "exec"), {"__name__": "__main__", "unreal": unreal})
                except Exception:
                    unreal.log_error(traceback.format_exc())

        if self.tick_count == 20 and not os.path.exists(V23_FLAG):
            fix23_path = os.path.join(BUILDER_DIR, "23_apply_upgrade_machine_and_fixes.py")
            if os.path.exists(fix23_path):
                try:
                    with open(fix23_path, "r", encoding="utf-8") as ff23:
                        exec(compile(ff23.read(), fix23_path, "exec"), {"__name__": "__main__", "unreal": unreal})
                except Exception:
                    unreal.log_error(traceback.format_exc())

        if self.tick_count == 22 and not os.path.exists(V24_FLAG):
            fix24_path = os.path.join(BUILDER_DIR, "24_apply_downloaded_pbr_and_mocap.py")
            if os.path.exists(fix24_path):
                try:
                    with open(fix24_path, "r", encoding="utf-8") as ff24:
                        exec(compile(ff24.read(), fix24_path, "exec"), {"__name__": "__main__", "unreal": unreal})
                except Exception:
                    unreal.log_error(traceback.format_exc())

        if self.tick_count == 24 and not os.path.exists(V25_FLAG):
            fix25_path = os.path.join(BUILDER_DIR, "25_fix_orm_shaders_and_s4_cage.py")
            if os.path.exists(fix25_path):
                try:
                    with open(fix25_path, "r", encoding="utf-8") as ff25:
                        exec(compile(ff25.read(), fix25_path, "exec"), {"__name__": "__main__", "unreal": unreal})
                except Exception:
                    unreal.log_error(traceback.format_exc())

        if self.tick_count == 26 and not os.path.exists(V26_FLAG):
            fix26_path = os.path.join(BUILDER_DIR, "26_import_and_wire_mixamo_zombies.py")
            if os.path.exists(fix26_path):
                try:
                    with open(fix26_path, "r", encoding="utf-8") as ff26:
                        exec(compile(ff26.read(), fix26_path, "exec"), {"__name__": "__main__", "unreal": unreal})
                except Exception:
                    unreal.log_error(traceback.format_exc())

        if self.tick_count == 28 and not os.path.exists(V27_FLAG):
            fix27_path = os.path.join(BUILDER_DIR, "27_import_hellhound_and_weapon_upgrades.py")
            if os.path.exists(fix27_path):
                try:
                    with open(fix27_path, "r", encoding="utf-8") as ff27:
                        exec(compile(ff27.read(), fix27_path, "exec"), {"__name__": "__main__", "unreal": unreal})
                except Exception:
                    unreal.log_error(traceback.format_exc())

        if self.tick_count == 30 and not os.path.exists(V28_FLAG):
            fix28_path = os.path.join(BUILDER_DIR, "28_apply_visibility_fix_audio_anims_and_props.py")
            if os.path.exists(fix28_path):
                try:
                    with open(fix28_path, "r", encoding="utf-8") as ff28:
                        exec(compile(ff28.read(), fix28_path, "exec"), {"__name__": "__main__", "unreal": unreal})
                except Exception:
                    unreal.log_error(traceback.format_exc())

        if os.path.exists(REQ_FILE):
            try:
                les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
                if les and les.is_in_play_in_editor():
                    les.editor_request_end_play()
                    return
                with open(REQ_FILE, "r", encoding="utf-8-sig") as f:
                    req = json.load(f)
                try:
                    os.remove(REQ_FILE)
                except Exception:
                    pass
                req_id = req.get("id")
                if req_id and req_id != self.last_req_id:
                    self.last_req_id = req_id
                    script_path = req.get("script_path")
                    code = req.get("code")
                    logs = []

                    def log_capture(msg):
                        logs.append(str(msg))
                        unreal.log(str(msg))

                    ns = {
                        "__name__": "__main__",
                        "unreal": unreal,
                        "PROJECT_DIR": PROJECT_DIR,
                        "BUILDER_DIR": BUILDER_DIR,
                        "zlog": log_capture,
                    }
                    success = True
                    err_msg = ""
                    try:
                        if script_path and os.path.exists(script_path):
                            with open(script_path, "r", encoding="utf-8") as sf:
                                src = sf.read()
                            exec(compile(src, script_path, "exec"), ns)
                        elif code:
                            exec(compile(code, "<bridge_cmd>", "exec"), ns)
                    except Exception:
                        success = False
                        err_msg = traceback.format_exc()
                        unreal.log_error(err_msg)

                    res_data = {
                        "id": req_id,
                        "success": success,
                        "logs": logs,
                        "error": err_msg,
                    }
                    tmp_res = RES_FILE + ".tmp"
                    with open(tmp_res, "w", encoding="utf-8") as rf:
                        json.dump(res_data, rf, ensure_ascii=False, indent=2)
                    os.replace(tmp_res, RES_FILE)
            except Exception:
                pass

        if hasattr(unreal, "_zompick_runtime_tick") and callable(unreal._zompick_runtime_tick):
            try:
                unreal._zompick_runtime_tick(delta_time)
            except Exception:
                unreal.log_error(traceback.format_exc())


# #############################################################################
#  [SECCION 3] ARRANQUE Y CARGA DEL MOTOR RUNTIME (zompick_runtime.py)
# #############################################################################
_bridge = ZompickEditorBridge()
_bridge.start()

runtime_path = os.path.join(BUILDER_DIR, "zompick_runtime.py")
if os.path.exists(runtime_path):
    try:
        import importlib
        import zompick_runtime
        importlib.reload(zompick_runtime)
        zompick_runtime.register_runtime()
    except Exception as e:
        unreal.log_warning(f"[Zompick] Runtime aun en construccion: {e}")
