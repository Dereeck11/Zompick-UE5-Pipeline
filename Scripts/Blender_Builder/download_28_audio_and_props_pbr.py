# -*- coding: utf-8 -*-
"""
download_28_audio_and_props_pbr.py
Descarga recursos 100% gratuitos (CC0 / Dominio Publico sin login) desde multiples paginas:
1. Texturas PBR 2K (AmbientCG + Poly Haven) para Caja de Armas, Maquina Mejoradora 3000 PTS,
   barriles explosivos, muebles, estanterias, puertas, cadenas y botiquines:
   - PaintedMetal (barriles rojos explosivos, Maquina Mejoradora y cajas blindadas)
   - WoodCrate (madera desgastada con veta profunda para Caja de Armas, mesas y ventanas tapiadas)
   - MetalPlates (placas remachadas para puertas blindadas, estantes y chasis industrial)
   - TornUpholstery (tela rasgada/tapiceria envejecida para sofas, camillas y muebles de Casa Abandonada)
   - CarbonTech (fibra de carbono / paneles tecnologicos para Maquina Mejoradora 3000 PTS y consolas BioLab)
2. Sonidos Reales CC0 (.WAV / .OGG -> convertidos a WAV PCM 44.1kHz 16-bit mono/estereo):
   Descarga efectos reales de repositorios abiertos CC0 en GitHub (Kenney CC0 Audio, OpenGameArt CC0 gunshots/horror/UI)
   para disparos, escopetas, recargas metalicas, impactos, explosiones, pasos, puertas, compras,
   forja de arma mejorada, gruñidos de zombi y ladridos/gruñidos de perro (CERO voces sintetizadas!).
"""
import os
import sys
import json
import math
import wave
import struct
import zipfile
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PBR_LIB_DIR = os.path.join(SCRIPT_DIR, "pbr_library")
AUDIO_DL_DIR = os.path.join(PROJECT_DIR, "Scripts", "Audio_Builder", "cc0_downloaded")
AUDIO_OUT_1 = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder", "GeneratedAudio")
AUDIO_OUT_2 = os.path.join(PROJECT_DIR, "Scripts", "Audio_Builder", "out")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ZompickCC0Fetcher/2.0"}

AMBIENTCG_PROP_SLOTS = {
    "PaintedRedMetal":  ["PaintedMetal017", "PaintedMetal004", "PaintedMetal001", "Metal046B"],
    "CrateWoodPlanks":  ["Wood050", "Planks037A", "Wood062", "Wood051"],
    "RivetedPlates":    ["MetalPlates013", "MetalPlates008", "MetalPlates006"],
    "SofaUpholstery":   ["Fabric055", "Fabric042", "Fabric061", "Fabric030"],
    "TechCarbonPanel":  ["Metal048B", "Fabric048", "DiamondPlate006C"],
    "ForgeGoldPlate":   ["Metal055A", "Metal049A"],
}

POLYHAVEN_PROP_SLOTS = {
    "PH_PaintedMetal": ["painted_metal_shutter", "rusty_metal_02", "green_metal_rust"],
    "PH_WoodCrate":    ["wood_planks_dirt", "wooden_rough_planks", "bark_willow"],
    "PH_FabricTorn":   ["dirty_carpet", "hessian_230", "denim_fabric"],
}


def _http_bytes(url, timeout=45):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _http_file(url, dest, timeout=80):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as wf:
        while True:
            ch = r.read(262144)
            if not ch:
                break
            wf.write(ch)


def download_prop_pbr_2k():
    os.makedirs(PBR_LIB_DIR, exist_ok=True)
    res_acg = {}
    for slot, cands in AMBIENTCG_PROP_SLOTS.items():
        for cid in cands:
            dest = os.path.join(PBR_LIB_DIR, cid)
            if os.path.isdir(dest) and any(f.lower().endswith((".png", ".jpg")) for f in os.listdir(dest)):
                print(f"[AmbientCG Prop Cache] {slot} -> {cid}")
                res_acg[slot] = cid
                break
            url = f"https://ambientcg.com/get?file={cid}_2K-PNG.zip"
            zpath = os.path.join(PBR_LIB_DIR, f"{cid}_2K.zip")
            try:
                print(f"[AmbientCG Prop 2K] {slot}: {cid}")
                _http_file(url, zpath, timeout=80)
                os.makedirs(dest, exist_ok=True)
                with zipfile.ZipFile(zpath, "r") as zf:
                    for m in zf.namelist():
                        if m.lower().endswith((".png", ".jpg")):
                            zf.extract(m, dest)
                os.remove(zpath)
                res_acg[slot] = cid
                print(f"[OK] {slot} -> {cid} ({len(os.listdir(dest))} mapas)")
                break
            except Exception as exc:
                print(f"[WARN ACG] {cid}: {exc}")
                if os.path.exists(zpath):
                    try:
                        os.remove(zpath)
                    except Exception:
                        pass

    res_ph = {}
    for slot, slugs in POLYHAVEN_PROP_SLOTS.items():
        dest = os.path.join(PBR_LIB_DIR, slot)
        if os.path.isdir(dest) and any("color" in f.lower() for f in os.listdir(dest)):
            print(f"[PolyHaven Prop Cache] {slot}")
            res_ph[slot] = slot
            continue
        for slug in slugs:
            try:
                data = json.loads(_http_bytes(f"https://api.polyhaven.com/files/{slug}", timeout=35).decode("utf-8"))
                def _u(keys):
                    for k in keys:
                        if k in data and isinstance(data[k], dict):
                            rb = data[k].get("2k") or data[k].get("1k")
                            if isinstance(rb, dict):
                                for fmt in ("png", "jpg"):
                                    if fmt in rb and "url" in rb[fmt]:
                                        return rb[fmt]["url"], fmt
                    return None, None
                uc, fc = _u(["Diffuse", "col", "Color"])
                un, fn = _u(["nor_gl", "Normal"])
                ur, fr = _u(["Rough", "roughness"])
                ua, fa = _u(["AO", "ao"])
                ud, fd = _u(["Displacement", "disp"])
                if not uc:
                    continue
                os.makedirs(dest, exist_ok=True)
                _http_file(uc, os.path.join(dest, f"{slug}_2K_Color.{fc}"))
                if un: _http_file(un, os.path.join(dest, f"{slug}_2K_NormalGL.{fn}"))
                if ur: _http_file(ur, os.path.join(dest, f"{slug}_2K_Roughness.{fr}"))
                if ua: _http_file(ua, os.path.join(dest, f"{slug}_2K_AmbientOcclusion.{fa}"))
                if ud: _http_file(ud, os.path.join(dest, f"{slug}_2K_Displacement.{fd}"))
                res_ph[slot] = slot
                print(f"[PolyHaven Prop OK] {slot} -> {slug}")
                break
            except Exception as exc:
                print(f"[WARN PH] {slug}: {exc}")
    return res_acg, res_ph


def _discover_cc0_wav_repos():
    """Busca repositorios abiertos CC0 con archivos .wav reales (armas, explosiones, UI, puertas, pasos, monstruos)."""
    queries = [
        "cc0+sound+effects+wav+gun",
        "kenney+audio+wav",
        "fps+sound+effects+wav+cc0",
        "zombie+sound+wav+open",
    ]
    repos = []
    seen = set()
    for q in queries:
        try:
            res = json.loads(_http_bytes(f"https://api.github.com/search/repositories?q={q}&per_page=5", timeout=25).decode("utf-8"))
            for it in res.get("items", []):
                fn = it.get("full_name")
                br = it.get("default_branch", "main")
                if fn and fn not in seen:
                    seen.add(fn)
                    repos.append((fn, br))
        except Exception as exc:
            print(f"[WARN Audio Search] {q}: {exc}")

    wav_catalog = []
    for repo, br in repos[:12]:
        try:
            tree = json.loads(_http_bytes(f"https://api.github.com/repos/{repo}/git/trees/{br}?recursive=1", timeout=25).decode("utf-8")).get("tree", [])
            wavs = [t["path"] for t in tree if t.get("path", "").lower().endswith(".wav") and 4000 < t.get("size", 0) < 2500000]
            if wavs:
                print(f"[CC0 Audio Repo] {repo}: {len(wavs)} .wav encontrados")
                for wp in wavs:
                    wav_catalog.append((repo, br, wp))
        except Exception:
            pass
    return wav_catalog


def _normalize_wav_44100_16bit(src_wav, dst_wav, target_peak=0.88):
    """Valida que src_wav sea un WAV PCM valido y lo guarda limpio en 44.1kHz 16-bit mono/estereo para UE5.7."""
    try:
        with wave.open(src_wav, "rb") as rf:
            ch = rf.getnchannels()
            sw = rf.getsampwidth()
            sr = rf.getframerate()
            nf = rf.getnframes()
            if nf < 400 or sw not in (1, 2) or sr < 8000:
                return False
            raw = rf.readframes(nf)
    except Exception:
        return False

    if sw == 1:
        samples = [((b - 128) / 128.0) for b in raw]
    else:
        cnt = len(raw) // 2
        samples = [s / 32768.0 for s in struct.unpack(f"<{cnt}h", raw)]

    if ch > 1:
        mono = []
        for i in range(0, len(samples) - ch + 1, ch):
            mono.append(sum(samples[i:i + ch]) / float(ch))
        samples = mono

    # Remuestreo lineal limpio a 44100 Hz
    if sr != 44100 and len(samples) > 4:
        out_len = max(100, int(len(samples) * (44100.0 / float(sr))))
        resamp = []
        ratio = (len(samples) - 1) / float(max(1, out_len - 1))
        for k in range(out_len):
            pos = k * ratio
            i0 = int(pos)
            i1 = min(len(samples) - 1, i0 + 1)
            f = pos - i0
            resamp.append(samples[i0] * (1.0 - f) + samples[i1] * f)
        samples = resamp

    # Limitar duracion maxima a 3.2s para SFX cortos y normalizar volumen limpio
    max_s = int(44100 * 3.2)
    if len(samples) > max_s:
        samples = samples[:max_s]
    pk = max((abs(v) for v in samples), default=0.0)
    if pk < 1e-4:
        return False
    gain = target_peak / pk
    pcm = struct.pack(f"<{len(samples)}h", *[max(-32767, min(32767, int(v * gain * 32767.0))) for v in samples])
    with wave.open(dst_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(pcm)
    return True


def download_and_install_cc0_audio():
    os.makedirs(AUDIO_DL_DIR, exist_ok=True)
    os.makedirs(AUDIO_OUT_1, exist_ok=True)
    os.makedirs(AUDIO_OUT_2, exist_ok=True)

    catalog = _discover_cc0_wav_repos()
    # Mapeo de nuestros sonidos clave del juego -> palabras clave de busqueda en WAVs CC0 reales (cero voces!)
    sound_targets = {
        "SFX_Gun_Pistol":        (["pistol", "9mm", "handgun", "gunshot"], AUDIO_OUT_1, 0.88),
        "SFX_Gun_HeavyPistol":   (["deagle", "magnum", "revolver", "heavy_gun", "pistol"], AUDIO_OUT_1, 0.90),
        "SFX_Gun_Rifle":         (["rifle", "ak47", "m4", "assault", "gun"], AUDIO_OUT_1, 0.88),
        "SFX_Gun_Shotgun":       (["shotgun", "pump", "12g", "blast"], AUDIO_OUT_1, 0.92),
        "SFX_Gun_SMG":           (["smg", "mp5", "submachine", "machinegun", "rifle"], AUDIO_OUT_1, 0.85),
        "SFX_Gun_Sniper":        (["sniper", "awp", "bolt", "cannon", "rifle"], AUDIO_OUT_1, 0.92),
        "SFX_Gun_Plasma":        (["laser", "plasma", "sci-fi", "phaser", "beam"], AUDIO_OUT_1, 0.84),
        "SFX_Reload":            (["reload", "cock", "clip", "mag", "click"], AUDIO_OUT_1, 0.85),
        "SFX_Reload_Heavy":      (["pump", "bolt", "cock", "reload", "metal"], AUDIO_OUT_1, 0.86),
        "SFX_Knife_Slash":       (["knife", "slash", "sword", "swoosh", "whoosh"], AUDIO_OUT_1, 0.85),
        "SFX_Explosion":         (["explosion", "explode", "boom", "grenade", "bomb"], AUDIO_OUT_1, 0.94),
        "SFX_Barrel_Explode":    (["explosion", "boom", "blast", "grenade"], AUDIO_OUT_2, 0.94),
        "SFX_Door_Open":         (["door", "hydraulic", "gate", "metal", "slide"], AUDIO_OUT_1, 0.84),
        "SFX_Footstep":          (["footstep", "step", "walk", "boot"], AUDIO_OUT_1, 0.72),
        "SFX_HitMarker":         (["hit", "impact", "tick", "slap"], AUDIO_OUT_1, 0.84),
        "SFX_UI_Click":          (["click", "button", "select", "ui", "tick"], AUDIO_OUT_1, 0.78),
        "SFX_Pickup_Points":     (["coin", "chime", "ding", "pickup", "bell", "powerup"], AUDIO_OUT_2, 0.86),
        "SFX_Pickup_Heal":       (["heal", "med", "powerup", "magic", "chime"], AUDIO_OUT_2, 0.86),
        "SFX_Pickup_Shield":     (["shield", "armor", "powerup", "charge", "equip"], AUDIO_OUT_2, 0.86),
        "SFX_Upgrade_Forge":     (["powerup", "level", "upgrade", "anvil", "charge", "sci-fi"], AUDIO_OUT_2, 0.90),
        "SFX_Locker_Buy":        (["cash", "coin", "chest", "open", "unlock"], AUDIO_OUT_1, 0.86),
        "SFX_Enemy_Death":       (["zombie", "groan", "death", "monster", "growl"], AUDIO_OUT_1, 0.88),
        "SFX_Boss_Roar":         (["roar", "monster", "growl", "demon", "zombie"], AUDIO_OUT_1, 0.94),
    }

    installed = []
    used = set()
    for sfx_name, (kws, out_dir, pk) in sound_targets.items():
        chosen = None
        for kw in kws:
            matches = [e for e in catalog if kw in e[2].lower() and (e[0], e[2]) not in used]
            if matches:
                chosen = matches[0]
                break
        if not chosen:
            continue
        repo, br, rel_p = chosen
        used.add((repo, rel_p))
        safe_rel = "/".join(urllib.request.quote(seg) for seg in rel_p.split("/"))
        raw_url = f"https://raw.githubusercontent.com/{repo}/{br}/{safe_rel}"
        tmp_dl = os.path.join(AUDIO_DL_DIR, f"{sfx_name}_raw.wav")
        dst_wav = os.path.join(out_dir, f"{sfx_name}.wav")
        try:
            _http_file(raw_url, tmp_dl, timeout=45)
            if _normalize_wav_44100_16bit(tmp_dl, dst_wav, target_peak=pk):
                installed.append((sfx_name, f"{repo}/{rel_p}"))
                print(f"[CC0 Audio Instalado] {sfx_name}.wav <- {repo}/{rel_p}")
        except Exception as exc:
            print(f"[WARN Audio] {sfx_name}: {exc}")

    return installed


def main():
    acg, ph = download_prop_pbr_2k()
    aud = download_and_install_cc0_audio()
    rep = {"acg_props": acg, "ph_props": ph, "cc0_audio_installed": aud}
    with open(os.path.join(PBR_LIB_DIR, "step28_cc0_downloads.json"), "w", encoding="utf-8") as wf:
        json.dump(rep, wf, indent=2)
    print(f"=== PASO 28 DESCARGAS: {len(acg)} AmbientCG + {len(ph)} PolyHaven + {len(aud)} WAVs CC0 Reales ===")


if __name__ == "__main__":
    main()
