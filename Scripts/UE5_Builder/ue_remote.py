# -*- coding: utf-8 -*-
"""
Conector directo a Unreal Engine 5.7 (Dual Mode: File Bridge + UDP/TCP 239.0.0.1:6766).
Permite ejecutar codigo Python y scripts completos dentro del Editor activo de Zompick.
"""
import sys
import os
import json
import uuid
import time
import socket
import base64

PROTOCOL_VERSION = 1
PROTOCOL_MAGIC = 'ue_py'
TYPE_PING = 'ping'
TYPE_PONG = 'pong'
TYPE_OPEN_CONNECTION = 'open_connection'
TYPE_CLOSE_CONNECTION = 'close_connection'
TYPE_COMMAND = 'command'
TYPE_COMMAND_RESULT = 'command_result'

MODE_EXEC_FILE = 'ExecuteFile'
MODE_EXEC_STATEMENT = 'ExecuteStatement'
MODE_EVAL_STATEMENT = 'EvaluateStatement'

MULTICAST_GROUP = ('239.0.0.1', 6766)
COMMAND_ENDPOINT = ('127.0.0.1', 6776)
BUFFER_SIZE = 65536

BUILDER_DIR = os.path.dirname(os.path.abspath(__file__))
QUEUE_DIR = os.path.join(BUILDER_DIR, ".cmd_queue")
REQ_FILE = os.path.join(QUEUE_DIR, "request.json")
RES_FILE = os.path.join(QUEUE_DIR, "response.json")


def try_file_bridge(script_path=None, code=None, timeout=180.0):
    os.makedirs(QUEUE_DIR, exist_ok=True)
    req_id = str(uuid.uuid4())
    if os.path.exists(RES_FILE):
        try:
            os.remove(RES_FILE)
        except Exception:
            pass

    req_payload = {
        "id": req_id,
        "script_path": script_path,
        "code": code,
    }
    tmp_req = REQ_FILE + ".tmp"
    with open(tmp_req, "w", encoding="utf-8") as f:
        json.dump(req_payload, f, ensure_ascii=False)
    os.replace(tmp_req, REQ_FILE)

    ack_deadline = time.time() + 10.0
    acked = False
    while time.time() < ack_deadline:
        if not os.path.exists(REQ_FILE) or os.path.exists(RES_FILE):
            acked = True
            break
        time.sleep(0.05)

    if not acked:
        try:
            os.remove(REQ_FILE)
        except Exception:
            pass
        return None

    res_deadline = time.time() + timeout
    while time.time() < res_deadline:
        if os.path.exists(RES_FILE):
            try:
                with open(RES_FILE, "r", encoding="utf-8") as rf:
                    res = json.load(rf)
                if res.get("id") == req_id:
                    return res
            except Exception:
                pass
        time.sleep(0.05)
    return None


def make_msg(msg_type, source_id, dest_id=None, data=None):
    obj = {
        'version': PROTOCOL_VERSION,
        'magic': PROTOCOL_MAGIC,
        'type': msg_type,
        'source': source_id,
    }
    if dest_id:
        obj['dest'] = dest_id
    if data:
        obj['data'] = data
    return json.dumps(obj, ensure_ascii=False).encode('utf-8')


def parse_msg(raw_bytes):
    try:
        obj = json.loads(raw_bytes.decode('utf-8'))
        if obj.get('version') == PROTOCOL_VERSION and obj.get('magic') == PROTOCOL_MAGIC:
            return obj
    except Exception:
        pass
    return None


class UERemoteClient:
    def __init__(self, cmd_port=6776):
        self.node_id = str(uuid.uuid4())
        self.cmd_endpoint = ('127.0.0.1', cmd_port)
        self.udp_sock = None
        self.tcp_listen = None
        self.tcp_conn = None
        self.remote_node_id = None
        self.remote_node_data = None

    def connect(self, timeout=1.5):
        for bind_ip in ['0.0.0.0', '127.0.0.1']:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind((bind_ip, MULTICAST_GROUP[1]))
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 1)
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
                if bind_ip != '0.0.0.0':
                    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(bind_ip))
                mreq = socket.inet_aton(MULTICAST_GROUP[0]) + socket.inet_aton(bind_ip)
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
                sock.settimeout(0.15)
                self.udp_sock = sock

                deadline = time.time() + timeout
                while time.time() < deadline:
                    ping_bytes = make_msg(TYPE_PING, self.node_id)
                    self.udp_sock.sendto(ping_bytes, MULTICAST_GROUP)
                    try:
                        while True:
                            data, _ = self.udp_sock.recvfrom(BUFFER_SIZE)
                            msg = parse_msg(data)
                            if msg and msg.get('source') != self.node_id and msg.get('type') == TYPE_PONG:
                                self.remote_node_id = msg['source']
                                self.remote_node_data = msg.get('data', {})
                                break
                    except socket.timeout:
                        pass
                    if self.remote_node_id:
                        break
                if self.remote_node_id:
                    break
                else:
                    self.udp_sock.close()
                    self.udp_sock = None
            except Exception:
                if self.udp_sock:
                    self.udp_sock.close()
                    self.udp_sock = None

        if not self.remote_node_id:
            raise RuntimeError("No se encontró una instancia activa de Unreal Engine 5.7 en 239.0.0.1:6766.")

        self.tcp_listen = socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP)
        self.tcp_listen.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.tcp_listen.bind(self.cmd_endpoint)
        self.tcp_listen.listen(1)
        self.tcp_listen.settimeout(2.0)

        for _ in range(5):
            open_msg = make_msg(TYPE_OPEN_CONNECTION, self.node_id, self.remote_node_id, {
                'command_ip': self.cmd_endpoint[0],
                'command_port': self.cmd_endpoint[1],
            })
            self.udp_sock.sendto(open_msg, MULTICAST_GROUP)
            try:
                conn, _ = self.tcp_listen.accept()
                conn.settimeout(60.0)
                self.tcp_conn = conn
                return self.remote_node_data
            except socket.timeout:
                continue

        raise RuntimeError("Unreal Engine respondió al PING pero no abrió el canal TCP de comandos.")

    def run_command(self, raw_python_code, exec_mode=MODE_EXEC_FILE, unattended=True):
        # Envolver en base64 evita que el parser C++ de UE5 confunda ocurrencias de '.py' con rutas de archivo
        b64_payload = base64.b64encode(raw_python_code.encode('utf-8')).decode('ascii')
        safe_cmd = f"import base64\nexec(compile(base64.b64decode('{b64_payload}').decode('utf-8'), '<zompick_builder>', 'exec'), globals())"
        cmd_msg = make_msg(TYPE_COMMAND, self.node_id, self.remote_node_id, {
            'command': safe_cmd,
            'unattended': unattended,
            'exec_mode': exec_mode,
        })
        self.tcp_conn.sendall(cmd_msg)

        chunks = b''
        while True:
            part = self.tcp_conn.recv(BUFFER_SIZE)
            if not part:
                break
            chunks += part
            msg = parse_msg(chunks)
            if msg and msg.get('type') == TYPE_COMMAND_RESULT:
                return msg.get('data', {})
        raise RuntimeError("Error al recibir el resultado del comando desde Unreal Engine.")

    def close(self):
        try:
            if self.udp_sock and self.remote_node_id:
                close_msg = make_msg(TYPE_CLOSE_CONNECTION, self.node_id, self.remote_node_id)
                self.udp_sock.sendto(close_msg, MULTICAST_GROUP)
        except Exception:
            pass
        for s in (self.tcp_conn, self.tcp_listen, self.udp_sock):
            if s:
                try:
                    s.close()
                except Exception:
                    pass


def execute_python_in_ue(raw_code, exec_mode=MODE_EXEC_FILE):
    client = UERemoteClient()
    try:
        node_info = client.connect()
        result = client.run_command(raw_code, exec_mode=exec_mode, unattended=True)
        return node_info, result
    finally:
        client.close()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Uso: python ue_remote.py <archivo.py | -c 'codigo'>")
        sys.exit(1)

    script_file = None
    if sys.argv[1] == '-c':
        cmd = sys.argv[2]
    else:
        script_file = os.path.abspath(sys.argv[1]).replace('\\', '/')
        with open(script_file, 'r', encoding='utf-8') as f:
            cmd = f.read()

    # 1. Intentar por File Bridge (funciona en Sandbox sin requerir red)
    bridge_res = try_file_bridge(script_path=script_file, code=cmd if not script_file else None, timeout=180.0)
    if bridge_res is not None:
        print("[UE5 File Bridge] Comando ejecutado en Unreal Engine 5.7")
        for line in bridge_res.get("logs", []):
            print(f"[Log] {line}")
        if not bridge_res.get("success", False):
            print(f"[ERROR]\n{bridge_res.get('error')}")
            sys.exit(1)
        print("[SUCCESS] Ejecución completada.")
        sys.exit(0)

    # 2. Fallback por UDP/TCP Remote Execution (239.0.0.1:6766)
    info, res = execute_python_in_ue(cmd, exec_mode=MODE_EXEC_FILE)
    print(f"[UE5 Node] {info.get('project_name')} ({info.get('engine_version')}) - {info.get('machine')}")
    for out in res.get('output', []):
        print(f"[{out.get('type', 'INFO')}] {out.get('output', '').rstrip()}")
    if not res.get('success', False):
        print(f"[ERROR] {res.get('result')}")
        sys.exit(1)
    else:
        print(f"[SUCCESS] Result: {res.get('result')}")
