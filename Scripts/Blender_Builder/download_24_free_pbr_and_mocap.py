# -*- coding: utf-8 -*-
"""
download_24_free_pbr_and_mocap.py
Descarga recursos reales 100% gratuitos (CC0 / Dominio Publico / Open Motion Dataset sin login) desde multiples paginas:
1. AmbientCG (CC0 2K PNG): Piel/corteza necrotica estriada, dermis agrietada, sarga militar, mezclilla rota,
   Kevlar tactico balistico, acero mecanizado CNC, corrosion profunda y nogal de culata.
2. Poly Haven API (CC0 2K PNG): Texturas escaneadas adicionales de tela arpillera/denim, metal oxidado y corteza organica.
3. Librerias Publicas de Captura de Movimiento (.BVH) en GitHub (Bandai Namco Open Motion Dataset / CMU Motion Capture):
   Descarga archivos .bvh reales de locomocion zombi/herido/pesado/agil, ataques cuerpo a cuerpo, impacto y caida,
   parsea sus curvas de articulaciones (Hips, Spine, Head, Arms, Legs) y genera Scripts/UE5_Builder/mocap_curves.py.
"""
import os
import sys
import json
import math
import zipfile
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PBR_LIB_DIR = os.path.join(SCRIPT_DIR, "pbr_library")
MOCAP_LIB_DIR = os.path.join(SCRIPT_DIR, "mocap_library")
UE5_BUILDER_DIR = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder")

UA_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ZompickAssetFetcher/1.0",
    "Accept": "application/json, text/plain, */*",
}

# 1. Pagina Gratuita #1: AmbientCG (CC0 2K PNG)
AMBIENTCG_SLOTS = {
    "NecroticHide":    ["Bark014", "Bark012", "Bark007", "Ground054"],
    "CrackedDermis":   ["Leather037", "Leather026", "Leather011", "Leather034D"],
    "MilitaryTwill":   ["Fabric061", "Fabric051", "Fabric038", "Fabric030"],
    "RippedDenim":     ["Fabric026", "Fabric045", "Fabric029", "Fabric030"],
    "TacticalKevlar":  ["Fabric048", "Fabric063", "Leather026", "Plastic013A"],
    "CrackedMudSkin":  ["Ground068", "Ground037", "Rock035", "Ground054"],
    "ScarredGunmetal": ["Metal046B", "Metal038", "Metal049A"],
    "DeepCorrosion":   ["Rust009", "Rust006", "Rust004"],
    "GunstockWalnut":  ["Wood051", "Wood049", "Wood066"],
}

# 2. Pagina Gratuita #2: Poly Haven (CC0 2K PNG via api.polyhaven.com)
POLYHAVEN_SLOTS = {
    "PH_Denim":       ["denim_fabric", "fabric_pattern_07", "fabric_leather_02"],
    "PH_Burlap":      ["burlap", "hessian_230", "fabric_pattern_05"],
    "PH_RustArmor":   ["rusty_metal_02", "corrugated_iron", "damaged_plaster"],
    "PH_MonsterBark": ["bark_willow", "bark_brown_02", "mud_cracked_dry_03"],
}


def _http_get_bytes(url, timeout=75):
    req = urllib.request.Request(url, headers=UA_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _http_download_file(url, dest_path, timeout=95):
    req = urllib.request.Request(url, headers=UA_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(dest_path, "wb") as wf:
        while True:
            chunk = resp.read(262144)
            if not chunk:
                break
            wf.write(chunk)


def download_ambientcg_sets():
    os.makedirs(PBR_LIB_DIR, exist_ok=True)
    resolved = {}
    for slot, candidates in AMBIENTCG_SLOTS.items():
        chosen = None
        for cid in candidates:
            dest_dir = os.path.join(PBR_LIB_DIR, cid)
            if os.path.isdir(dest_dir) and any(f.lower().endswith((".png", ".jpg")) for f in os.listdir(dest_dir)):
                print(f"[AmbientCG Cache OK] {slot} -> {cid}")
                chosen = cid
                break
            url = f"https://ambientcg.com/get?file={cid}_2K-PNG.zip"
            zip_path = os.path.join(PBR_LIB_DIR, f"{cid}_2K.zip")
            try:
                print(f"[AmbientCG Descargando 2K] {slot}: {cid} <- {url}")
                _http_download_file(url, zip_path, timeout=90)
                os.makedirs(dest_dir, exist_ok=True)
                with zipfile.ZipFile(zip_path, "r") as zf:
                    for member in zf.namelist():
                        low = member.lower()
                        if low.endswith((".png", ".jpg")):
                            zf.extract(member, dest_dir)
                try:
                    os.remove(zip_path)
                except Exception:
                    pass
                if any(f.lower().endswith((".png", ".jpg")) for f in os.listdir(dest_dir)):
                    print(f"[AmbientCG Extraido] {slot} -> {cid} ({len(os.listdir(dest_dir))} mapas)")
                    chosen = cid
                    break
            except Exception as exc:
                print(f"[WARN AmbientCG] {cid} fallo ({exc}), probando siguiente...")
                try:
                    if os.path.exists(zip_path):
                        os.remove(zip_path)
                except Exception:
                    pass
        if chosen:
            resolved[slot] = chosen
    return resolved


def _extract_ph_2k_url(files_json, keys_priority):
    for k in keys_priority:
        if k in files_json and isinstance(files_json[k], dict):
            res_block = files_json[k].get("2k") or files_json[k].get("1k")
            if isinstance(res_block, dict):
                for fmt in ("png", "jpg"):
                    if fmt in res_block and "url" in res_block[fmt]:
                        return res_block[fmt]["url"], fmt
    return None, None


def download_polyhaven_sets():
    os.makedirs(PBR_LIB_DIR, exist_ok=True)
    resolved = {}
    for slot, slugs in POLYHAVEN_SLOTS.items():
        dest_dir = os.path.join(PBR_LIB_DIR, slot)
        if os.path.isdir(dest_dir) and any("color" in f.lower() for f in os.listdir(dest_dir)):
            print(f"[PolyHaven Cache OK] {slot}")
            resolved[slot] = slot
            continue
        for slug in slugs:
            api_url = f"https://api.polyhaven.com/files/{slug}"
            try:
                raw = _http_get_bytes(api_url, timeout=45)
                data = json.loads(raw.decode("utf-8"))
                u_col, f_col = _extract_ph_2k_url(data, ["Diffuse", "col", "Color"])
                u_nor, f_nor = _extract_ph_2k_url(data, ["nor_gl", "Normal"])
                u_rgh, f_rgh = _extract_ph_2k_url(data, ["Rough", "roughness"])
                u_ao,  f_ao  = _extract_ph_2k_url(data, ["AO", "ao"])
                u_dsp, f_dsp = _extract_ph_2k_url(data, ["Displacement", "disp"])
                if not u_col:
                    continue
                os.makedirs(dest_dir, exist_ok=True)
                print(f"[PolyHaven Descargando 2K] {slot} ({slug})...")
                _http_download_file(u_col, os.path.join(dest_dir, f"{slug}_2K_Color.{f_col}"), timeout=75)
                if u_nor:
                    _http_download_file(u_nor, os.path.join(dest_dir, f"{slug}_2K_NormalGL.{f_nor}"), timeout=75)
                if u_rgh:
                    _http_download_file(u_rgh, os.path.join(dest_dir, f"{slug}_2K_Roughness.{f_rgh}"), timeout=75)
                if u_ao:
                    _http_download_file(u_ao, os.path.join(dest_dir, f"{slug}_2K_AmbientOcclusion.{f_ao}"), timeout=75)
                if u_dsp:
                    _http_download_file(u_dsp, os.path.join(dest_dir, f"{slug}_2K_Displacement.{f_dsp}"), timeout=75)
                resolved[slot] = slot
                print(f"[PolyHaven OK] {slot} -> {slug} ({len(os.listdir(dest_dir))} mapas 2K)")
                break
            except Exception as exc:
                print(f"[WARN PolyHaven] {slug} fallo ({exc}), probando siguiente...")
    return resolved


# =============================================================================
# 3. DESCARGA Y PARSEO DE ARCHIVOS REALES DE CAPTURA DE MOVIMIENTO (.BVH)
# =============================================================================
def discover_and_download_bvh_mocap():
    os.makedirs(MOCAP_LIB_DIR, exist_ok=True)
    downloaded = {}

    # Repositorios abiertos de captura de movimiento optica (.bvh):
    # A) Bandai Namco Research Open Motion Dataset (contiene estilos exhausted, old, zombie/limp, run, slash, damage!)
    # B) CMU Graphics Lab Motion Capture BVH mirror (Shriinivas/cmubvh)
    # C) Mirrors adicionales de respaldo con .bvh publicos
    bvh_catalog = []

    repos_to_probe = [
        ("BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset-1", "master"),
        ("Shriinivas/cmubvh", "master"),
        ("20tab/bvh-python", "master"),
    ]

    for repo, branch in repos_to_probe:
        tree_url = f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1"
        try:
            raw = _http_get_bytes(tree_url, timeout=35)
            tree = json.loads(raw.decode("utf-8")).get("tree", [])
            bvh_paths = [item["path"] for item in tree if item.get("path", "").lower().endswith(".bvh")]
            print(f"[Mocap Repo OK] {repo}: {len(bvh_paths)} archivos .bvh encontrados")
            for p in bvh_paths:
                bvh_catalog.append((repo, branch, p))
        except Exception as exc:
            print(f"[WARN Mocap Repo] {repo} ({exc})")

    # Seleccionar clips reales especificos para cada rol de Zompick:
    desired_clips = {
        "shambler_walk":   ["exhausted", "old", "tired", "zombie", "drunk", "91_", "137_", "walk"],
        "injured_limp":    ["injured", "limp", "sad", "depressed", "weak", "142_", "55_", "walk"],
        "stalker_prowl":   ["sneak", "crouch", "prowl", "monkey", "cat", "hurry", "07_", "run"],
        "fat_brute_stomp": ["heavy", "giant", "proud", "sumo", "march", "stomp", "16_", "54_", "walk"],
        "dwarf_skitter":   ["child", "joy", "skip", "hop", "quick", "energetic", "35_", "02_03", "run"],
        "melee_slash":     ["slash", "attack", "punch", "strike", "kick", "fight", "13_", "75_"],
        "hit_stagger":     ["damage", "hit", "knock", "stagger", "react", "pain", "80_"],
        "death_crumple":   ["fall", "die", "down", "collapse", "faint", "49_"],
        "boss_colossus":   ["angry", "active", "strong", "march", "stomp", "boss", "15_"],
        "fp_tactical_jog": ["jog", "brisk", "normal", "run", "16_", "02_01", "walk"],
    }

    used_paths = set()
    for clip_key, keywords in desired_clips.items():
        local_bvh = os.path.join(MOCAP_LIB_DIR, f"{clip_key}.bvh")
        if os.path.exists(local_bvh) and os.path.getsize(local_bvh) > 1024:
            print(f"[BVH Cache OK] {clip_key}.bvh ({os.path.getsize(local_bvh) // 1024} KB)")
            downloaded[clip_key] = local_bvh
            continue

        chosen_entry = None
        for kw in keywords:
            kw_l = kw.lower()
            matches = [
                e for e in bvh_catalog
                if kw_l in e[2].lower() and e[2] not in used_paths
            ]
            if matches:
                # Elegir un clip de longitud moderada/representativa
                chosen_entry = matches[min(len(matches) - 1, len(clip_key) % len(matches))]
                break
        if not chosen_entry and bvh_catalog:
            unused = [e for e in bvh_catalog if e[2] not in used_paths]
            chosen_entry = unused[0] if unused else bvh_catalog[0]

        if chosen_entry:
            repo, branch, rel_path = chosen_entry
            used_paths.add(rel_path)
            # Codificar espacios si los hubiera
            safe_rel = "/".join(urllib.request.quote(seg) for seg in rel_path.split("/"))
            raw_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{safe_rel}"
            try:
                print(f"[Descargando Mocap BVH] {clip_key} <- {repo}/{rel_path}")
                _http_download_file(raw_url, local_bvh, timeout=60)
                if os.path.exists(local_bvh) and os.path.getsize(local_bvh) > 512:
                    downloaded[clip_key] = local_bvh
                    print(f"[BVH OK] {clip_key} ({os.path.getsize(local_bvh) // 1024} KB)")
            except Exception as exc:
                print(f"[WARN BVH] Fallo descarga {raw_url}: {exc}")

    return downloaded


def parse_bvh_file(filepath):
    """
    Parsea un archivo .BVH estandar (HIERARCHY + MOTION) y devuelve:
    joints: lista de dicts {name, channels, chan_start}
    frame_time: float
    frames: lista de listas de floats
    """
    with open(filepath, "r", encoding="utf-8", errors="ignore") as rf:
        lines = [ln.strip() for ln in rf if ln.strip()]

    joints = []
    stack = []
    chan_cursor = 0
    in_motion = False
    frame_time = 1.0 / 30.0
    frames = []

    i = 0
    n = len(lines)
    while i < n:
        ln = lines[i]
        if not in_motion:
            toks = ln.split()
            head = toks[0].upper()
            if head in ("ROOT", "JOINT"):
                jname = toks[1] if len(toks) > 1 else f"Joint_{len(joints)}"
                jobj = {"name": jname, "parent": stack[-1]["name"] if stack else None, "channels": [], "chan_start": chan_cursor}
                joints.append(jobj)
                stack.append(jobj)
            elif head == "END":
                stack.append({"name": "_EndSite", "parent": stack[-1]["name"] if stack else None, "channels": [], "chan_start": chan_cursor})
            elif head == "CHANNELS" and stack:
                cnt = int(toks[1])
                chans = toks[2:2 + cnt]
                stack[-1]["channels"] = chans
                stack[-1]["chan_start"] = chan_cursor
                chan_cursor += cnt
            elif ln == "}":
                if stack:
                    stack.pop()
            elif head == "MOTION":
                in_motion = True
        else:
            low = ln.lower()
            if low.startswith("frames:"):
                pass
            elif low.startswith("frame time:"):
                try:
                    frame_time = float(ln.split(":", 1)[1].strip())
                except Exception:
                    frame_time = 1.0 / 30.0
            else:
                vals = [float(x) for x in ln.split()]
                if vals:
                    frames.append(vals)
        i += 1

    return joints, frame_time, frames


def _find_joint(joints, aliases):
    for al in aliases:
        al_l = al.lower()
        for j in joints:
            if j["name"].lower() == al_l and j["channels"]:
                return j
    for al in aliases:
        al_l = al.lower()
        for j in joints:
            if al_l in j["name"].lower() and j["channels"]:
                return j
    return None


def _get_chan_series(joint, frames, chan_substr):
    if not joint:
        return [0.0] * len(frames)
    cs = joint["chan_start"]
    for idx, ch in enumerate(joint["channels"]):
        if chan_substr.lower() in ch.lower():
            col = cs + idx
            return [fr[col] if col < len(fr) else 0.0 for fr in frames]
    return [0.0] * len(frames)


def _resample_series(arr, out_len=32, zero_mean=True, loop_smooth=True):
    if not arr:
        return [0.0] * out_len
    n = len(arr)
    # Recortar T-pose inicial si el archivo tiene >45 frames (muchos BVH tienen 10-20 frames de T-pose al inicio)
    start_idx = min(n // 5, 18) if n > 50 else 0
    end_idx = max(start_idx + 8, n - (min(n // 8, 10) if n > 60 else 0))
    sub = arr[start_idx:end_idx]
    m = len(sub)
    if m < 2:
        return [0.0] * out_len

    out = []
    for k in range(out_len):
        u = (k / float(out_len - (0 if loop_smooth else 1))) * (m - 1)
        u = min(m - 1.0001, max(0.0, u))
        i0 = int(math.floor(u))
        i1 = min(m - 1, i0 + 1)
        f = u - i0
        out.append(sub[i0] * (1.0 - f) + sub[i1] * f)

    if zero_mean:
        mean_v = sum(out) / len(out)
        out = [v - mean_v for v in out]
    else:
        base_v = out[0]
        out = [v - base_v for v in out]

    if loop_smooth and out_len >= 8:
        # Cierre ciclico suave C1 en los ultimos 4 samples para cero salto al repetir el ciclo
        gap = out[-1] - out[0]
        for k in range(out_len):
            u_c = k / float(out_len - 1)
            out[k] -= gap * u_c

    return [round(v, 3) for v in out]


def _normalize_peak(series, target_peak, min_src_peak=2.5):
    pk = max(max(abs(v) for v in series), 1e-4)
    if pk < min_src_peak:
        scale = target_peak / max(pk, 1.0)
        scale = min(scale, 2.2)
    else:
        scale = target_peak / pk
    return [round(v * scale, 3) for v in series]


def build_mocap_curves_module(downloaded_bvhs):
    """
    Extrae curvas reales de rotacion/traslacion de los .bvh descargados y escribe
    Scripts/UE5_Builder/mocap_curves.py listo para evaluar en 60 FPS sin costo de CPU.
    """
    clips_out = {}
    clip_specs = {
        # (loop_cyclic, target_peaks: torso_roll, torso_pitch, torso_yaw, bob_z, leg_pitch, arm_pitch, head_roll)
        "shambler_walk":   (True,  9.5,  5.0, 10.5, 4.8, 30.0, 22.0,  9.0),
        "injured_limp":    (True, 12.5,  6.5, 12.0, 5.6, 28.0, 24.0, 11.5),
        "stalker_prowl":   (True,  8.5,  6.0, 13.5, 5.8, 38.0, 32.0,  7.0),
        "fat_brute_stomp": (True, 13.5,  4.2,  8.5, 6.2, 25.0, 22.0,  7.5),
        "dwarf_skitter":   (True,  6.5,  4.8,  8.0, 4.5, 36.0, 26.0,  8.5),
        "melee_slash":     (False, 9.0, 22.0, 18.0, 4.0, 18.0, 82.0, 12.0),
        "hit_stagger":     (False,12.0, 24.0, 20.0, 3.0, 14.0, 28.0, 18.0),
        "death_crumple":   (False,22.0, 84.0, 32.0,14.0, 22.0, 78.0, 24.0),
        "boss_colossus":   (True,  8.5,  5.2,  9.5, 7.2, 26.0, 28.0,  6.5),
        "fp_tactical_jog": (True,  2.2,  1.6,  2.0, 1.8, 24.0, 14.0,  1.5),
    }

    for cname, (is_loop, pk_tr, pk_tp, pk_ty, pk_bz, pk_leg, pk_arm, pk_hr) in clip_specs.items():
        bvh_path = downloaded_bvhs.get(cname)
        if not bvh_path or not os.path.exists(bvh_path):
            continue
        joints, ftime, frames = parse_bvh_file(bvh_path)
        if len(frames) < 6:
            continue

        j_hips  = _find_joint(joints, ["Hips", "Pelvis", "root", "hip"])
        j_spine = _find_joint(joints, ["Spine1", "Chest", "Spine", "UpperBack", "thorax", "lowerback"])
        j_head  = _find_joint(joints, ["Head", "Neck", "neck1"])
        j_leg_l = _find_joint(joints, ["LeftUpLeg", "LeftHip", "UpperLeg_L", "lfemur", "L_Hip", "LeftLeg"])
        j_leg_r = _find_joint(joints, ["RightUpLeg", "RightHip", "UpperLeg_R", "rfemur", "R_Hip", "RightLeg"])
        j_shin_l = _find_joint(joints, ["LeftLeg", "LeftKnee", "LowerLeg_L", "ltibia"])
        j_shin_r = _find_joint(joints, ["RightLeg", "RightKnee", "LowerLeg_R", "rtibia"])
        j_arm_l = _find_joint(joints, ["LeftArm", "LeftShoulder", "UpperArm_L", "lhumerus", "L_Arm"])
        j_arm_r = _find_joint(joints, ["RightArm", "RightShoulder", "UpperArm_R", "rhumerus", "R_Arm"])

        # En BVH estandar Y-up: Yposition es altura vertical, Xrotation es pitch sagital, Zrotation es roll lateral, Yrotation es yaw
        raw_bob   = _get_chan_series(j_hips, frames, "Yposition")
        raw_t_pit = [a + b for a, b in zip(_get_chan_series(j_hips, frames, "Xrotation"), _get_chan_series(j_spine, frames, "Xrotation"))]
        raw_t_rol = [a + b for a, b in zip(_get_chan_series(j_hips, frames, "Zrotation"), _get_chan_series(j_spine, frames, "Zrotation"))]
        raw_t_yaw = [a + b for a, b in zip(_get_chan_series(j_hips, frames, "Yrotation"), _get_chan_series(j_spine, frames, "Yrotation"))]

        raw_h_rol = _get_chan_series(j_head, frames, "Zrotation")
        raw_h_pit = _get_chan_series(j_head, frames, "Xrotation")
        raw_h_yaw = _get_chan_series(j_head, frames, "Yrotation")

        raw_ll = [u + 0.35 * k for u, k in zip(_get_chan_series(j_leg_l, frames, "Xrotation"), _get_chan_series(j_shin_l, frames, "Xrotation"))]
        raw_lr = [u + 0.35 * k for u, k in zip(_get_chan_series(j_leg_r, frames, "Xrotation"), _get_chan_series(j_shin_r, frames, "Xrotation"))]

        # En BVH brazos tienen Xrotation o Zrotation dominante segun T-pose; combinar ambos ejes para capturar swing sagital real
        al_x, al_z, al_y = _get_chan_series(j_arm_l, frames, "Xrotation"), _get_chan_series(j_arm_l, frames, "Zrotation"), _get_chan_series(j_arm_l, frames, "Yrotation")
        ar_x, ar_z, ar_y = _get_chan_series(j_arm_r, frames, "Xrotation"), _get_chan_series(j_arm_r, frames, "Zrotation"), _get_chan_series(j_arm_r, frames, "Yrotation")
        raw_al_p = [x + 0.55 * y for x, y in zip(al_x, al_y)]
        raw_ar_p = [x - 0.55 * y for x, y in zip(ar_x, ar_y)]

        ns = 32
        c_bob = _normalize_peak(_resample_series(raw_bob,   ns, zero_mean=is_loop, loop_smooth=is_loop), pk_bz, min_src_peak=0.5)
        c_tr  = _normalize_peak(_resample_series(raw_t_rol, ns, zero_mean=is_loop, loop_smooth=is_loop), pk_tr)
        c_tp  = _normalize_peak(_resample_series(raw_t_pit, ns, zero_mean=is_loop, loop_smooth=is_loop), pk_tp)
        c_ty  = _normalize_peak(_resample_series(raw_t_yaw, ns, zero_mean=is_loop, loop_smooth=is_loop), pk_ty)
        c_hr  = _normalize_peak(_resample_series(raw_h_rol, ns, zero_mean=is_loop, loop_smooth=is_loop), pk_hr)
        c_hp  = _normalize_peak(_resample_series(raw_h_pit, ns, zero_mean=is_loop, loop_smooth=is_loop), pk_hr * 0.75)
        c_hy  = _normalize_peak(_resample_series(raw_h_yaw, ns, zero_mean=is_loop, loop_smooth=is_loop), pk_hr * 0.90)
        c_ll  = _normalize_peak(_resample_series(raw_ll,    ns, zero_mean=is_loop, loop_smooth=is_loop), pk_leg)
        c_lr  = _normalize_peak(_resample_series(raw_lr,    ns, zero_mean=is_loop, loop_smooth=is_loop), pk_leg)
        c_alp = _normalize_peak(_resample_series(raw_al_p,  ns, zero_mean=is_loop, loop_smooth=is_loop), pk_arm)
        c_arp = _normalize_peak(_resample_series(raw_ar_p,  ns, zero_mean=is_loop, loop_smooth=is_loop), pk_arm)
        c_alr = _normalize_peak(_resample_series(al_z,      ns, zero_mean=is_loop, loop_smooth=is_loop), 9.5)
        c_arr = _normalize_peak(_resample_series(ar_z,      ns, zero_mean=is_loop, loop_smooth=is_loop), 9.5)

        clips_out[cname] = {
            "source_bvh": os.path.basename(bvh_path),
            "raw_frames": len(frames),
            "fps": round(1.0 / max(1e-4, ftime), 1),
            "loop": is_loop,
            "bob_z": c_bob,
            "torso_roll": c_tr,
            "torso_pitch": c_tp,
            "torso_yaw": c_ty,
            "head_roll": c_hr,
            "head_pitch": c_hp,
            "head_yaw": c_hy,
            "leg_l_pitch": c_ll,
            "leg_r_pitch": c_lr,
            "arm_l_pitch": c_alp,
            "arm_r_pitch": c_arp,
            "arm_l_roll": c_alr,
            "arm_r_roll": c_arr,
        }
        print(f"[Mocap Curvas Extraidas] {cname}: {len(frames)} frames @ {clips_out[cname]['fps']} FPS -> 32 muestras reales")

    out_py = os.path.join(UE5_BUILDER_DIR, "mocap_curves.py")
    code = [
        "# -*- coding: utf-8 -*-",
        '"""',
        "mocap_curves.py - Generado automaticamente desde archivos reales de captura de movimiento optica (.BVH).",
        "Contiene tablas de 32 muestras por clip (locomocion zombi, cojera, acechador, gordo, enano, jefe final,",
        "ataque cuerpo a cuerpo, impacto, caida mortal y trote tactico FPS) para interpolacion O(1) a 60 FPS en UE5.",
        '"""',
        "import math",
        "",
        f"MOCAP_CLIPS = {repr(clips_out)}",
        "",
        "",
        "def sample_mocap_clip(clip_name, phase_or_u, cyclic=True):",
        '    """',
        "    Si cyclic=True: phase_or_u es fase en radianes (0..2*pi repite el ciclo real capturado).",
        "    Si cyclic=False: phase_or_u es progreso normalizado [0.0 .. 1.0].",
        "    Devuelve dict con angulos interpolados linealmente.",
        '    """',
        "    clip = MOCAP_CLIPS.get(clip_name)",
        "    if not clip:",
        "        return None",
        "    n = 32",
        "    if cyclic:",
        "        u = (phase_or_u / (2.0 * math.pi)) % 1.0",
        "        pos = u * n",
        "        i0 = int(pos) % n",
        "        i1 = (i0 + 1) % n",
        "        f = pos - int(pos)",
        "    else:",
        "        u = max(0.0, min(1.0, float(phase_or_u)))",
        "        pos = u * (n - 1)",
        "        i0 = min(n - 1, int(pos))",
        "        i1 = min(n - 1, i0 + 1)",
        "        f = pos - i0",
        "    omf = 1.0 - f",
        "    return {",
        '        "bob_z":       clip["bob_z"][i0] * omf + clip["bob_z"][i1] * f,',
        '        "torso_roll":  clip["torso_roll"][i0] * omf + clip["torso_roll"][i1] * f,',
        '        "torso_pitch": clip["torso_pitch"][i0] * omf + clip["torso_pitch"][i1] * f,',
        '        "torso_yaw":   clip["torso_yaw"][i0] * omf + clip["torso_yaw"][i1] * f,',
        '        "head_roll":   clip["head_roll"][i0] * omf + clip["head_roll"][i1] * f,',
        '        "head_pitch":  clip["head_pitch"][i0] * omf + clip["head_pitch"][i1] * f,',
        '        "head_yaw":    clip["head_yaw"][i0] * omf + clip["head_yaw"][i1] * f,',
        '        "leg_l_pitch": clip["leg_l_pitch"][i0] * omf + clip["leg_l_pitch"][i1] * f,',
        '        "leg_r_pitch": clip["leg_r_pitch"][i0] * omf + clip["leg_r_pitch"][i1] * f,',
        '        "arm_l_pitch": clip["arm_l_pitch"][i0] * omf + clip["arm_l_pitch"][i1] * f,',
        '        "arm_r_pitch": clip["arm_r_pitch"][i0] * omf + clip["arm_r_pitch"][i1] * f,',
        '        "arm_l_roll":  clip["arm_l_roll"][i0] * omf + clip["arm_l_roll"][i1] * f,',
        '        "arm_r_roll":  clip["arm_r_roll"][i0] * omf + clip["arm_r_roll"][i1] * f,',
        "    }",
        "",
    ]
    with open(out_py, "w", encoding="utf-8") as wf:
        wf.write("\n".join(code))
    print(f"[Mocap Module Guardado] {out_py} ({len(clips_out)} clips reales)")
    return clips_out


def main():
    acg = download_ambientcg_sets()
    ph = download_polyhaven_sets()
    bvhs = discover_and_download_bvh_mocap()
    clips = build_mocap_curves_module(bvhs)
    manifest = {
        "ambientcg_resolved": acg,
        "polyhaven_resolved": ph,
        "bvh_clips": list(clips.keys()),
    }
    man_path = os.path.join(PBR_LIB_DIR, "step24_downloaded_sources.json")
    with open(man_path, "w", encoding="utf-8") as wf:
        json.dump(manifest, wf, indent=2)
    print(f"=== DESCARGA MULTI-FUENTE COMPLETADA: {len(acg)} AmbientCG + {len(ph)} PolyHaven + {len(clips)} BVH Mocap ===")


if __name__ == "__main__":
    main()
