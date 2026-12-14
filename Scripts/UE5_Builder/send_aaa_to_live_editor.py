# -*- coding: utf-8 -*-
"""
send_aaa_to_live_editor.py
Envia los 7 pasos modulares anti-TDR de 17_apply_aaa_realistic_overhaul.py al puente en vivo
de Unreal Engine 5.7 (Scripts/UE5_Builder/.cmd_queue) y verifica cada respuesta.
"""
import os
import sys
import json
import time
import uuid

BUILDER_DIR = os.path.dirname(os.path.abspath(__file__))
QUEUE_DIR = os.path.join(BUILDER_DIR, ".cmd_queue")
REQ_FILE = os.path.join(QUEUE_DIR, "request.json")
RES_FILE = os.path.join(QUEUE_DIR, "response.json")

STEPS = [
    "TEXTURES",
    "MATERIALS",
    "MODELS_1",
    "MODELS_2",
    "MODELS_3",
    "MODELS_4",
    "BLUEPRINTS_AND_LEVEL",
]


def send_step(step_name, timeout_sec=180.0):
    os.makedirs(QUEUE_DIR, exist_ok=True)
    if os.path.exists(RES_FILE):
        try:
            os.remove(RES_FILE)
        except OSError:
            pass

    req_id = f"aaa_{step_name.lower()}_{uuid.uuid4().hex[:8]}"
    code = (
        "import importlib, sys\n"
        f"if r'{BUILDER_DIR}' not in sys.path: sys.path.insert(0, r'{BUILDER_DIR}')\n"
        "m17 = importlib.import_module('17_apply_aaa_realistic_overhaul')\n"
        "importlib.reload(m17)\n"
        f"m17.run_step('{step_name}', zlog_fn=zlog)\n"
    )
    payload = {"id": req_id, "code": code}
    tmp_req = REQ_FILE + ".tmp"
    with open(tmp_req, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp_req, REQ_FILE)
    print(f"[Bridge -> UE5] Enviado paso {step_name} (id={req_id})...", flush=True)

    t0 = time.time()
    while time.time() - t0 < timeout_sec:
        if os.path.exists(RES_FILE):
            time.sleep(0.08)
            with open(RES_FILE, "r", encoding="utf-8") as rf:
                res = json.load(rf)
            if res.get("id") == req_id:
                for line in res.get("logs", []):
                    print("  ", line, flush=True)
                if not res.get("success"):
                    print(f"[ERROR en {step_name}]:\n{res.get('error')}", file=sys.stderr, flush=True)
                    sys.exit(1)
                print(f"[OK] Paso {step_name} completado en {time.time() - t0:.1f}s\n", flush=True)
                time.sleep(0.35)
                return
        time.sleep(0.25)

    print(f"[TIMEOUT] Unreal Editor no respondio al paso {step_name} en {timeout_sec}s.", file=sys.stderr, flush=True)
    sys.exit(2)


def main():
    for st in STEPS:
        send_step(st)
    print("=== TODOS LOS 7 PASOS AAA APLICADOS EN UNREAL ENGINE 5.7 EN VIVO ===", flush=True)


if __name__ == "__main__":
    main()
