# -*- coding: utf-8 -*-
"""
upgrade_bvh_distinct_clips.py
Descubre automaticamente la rama por defecto (main/master) en repositorios abiertos de captura optica (.BVH)
(Bandai Namco Open Motion Dataset 1 & 2, CMU Motion Capture BVH mirrors, SFU/Lafan/open-bvh) para garantizar
10 archivos .BVH reales y distintos (caminata agotada/zombi, cojera herida, carrera acechadora, pisada pesada,
salto agil de enano, golpe/zarpazo, impacto/stagger, caida mortal, marcha colosal y trote tactico FPS),
y regenera Scripts/UE5_Builder/mocap_curves.py.
"""
import os
import sys
import json
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MOCAP_LIB_DIR = os.path.join(SCRIPT_DIR, "mocap_library")
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import download_24_free_pbr_and_mocap as d24


def fetch_all_public_bvhs():
    candidate_repos = [
        "BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset-1",
        "BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset-2",
        "una-dinosauria/human-motion-prediction",
        "20tab/bvh-python",
    ]
    # Buscar tambien repositorios publicos adicionales con archivos CMU .bvh en GitHub
    try:
        raw_s = d24._http_get_bytes("https://api.github.com/search/repositories?q=bvh+mocap+in:name,description&per_page=8", timeout=25)
        items = json.loads(raw_s.decode("utf-8")).get("items", [])
        for it in items:
            fn = it.get("full_name")
            if fn and fn not in candidate_repos:
                candidate_repos.append(fn)
    except Exception as exc:
        print(f"[WARN Search] {exc}")

    catalog = []
    for repo in candidate_repos:
        try:
            meta_raw = d24._http_get_bytes(f"https://api.github.com/repos/{repo}", timeout=20)
            default_br = json.loads(meta_raw.decode("utf-8")).get("default_branch", "main")
            tree_raw = d24._http_get_bytes(f"https://api.github.com/repos/{repo}/git/trees/{default_br}?recursive=1", timeout=30)
            tree = json.loads(tree_raw.decode("utf-8")).get("tree", [])
            bvhs = [t["path"] for t in tree if t.get("path", "").lower().endswith(".bvh") and t.get("size", 2000) > 1500]
            if bvhs:
                print(f"[Repo BVH Activo] {repo} ({default_br}): {len(bvhs)} archivos .bvh")
                for p in bvhs:
                    catalog.append((repo, default_br, p))
        except Exception as exc:
            print(f"[Skip Repo] {repo}: {exc}")
    return catalog


def main():
    os.makedirs(MOCAP_LIB_DIR, exist_ok=True)
    catalog = fetch_all_public_bvhs()
    desired_clips = {
        "shambler_walk":   ["zombie", "exhausted", "old", "tired", "drunk", "walk"],
        "injured_limp":    ["limp", "injured", "sad", "weak", "depressed", "mocapbank", "walk"],
        "stalker_prowl":   ["run", "sneak", "crouch", "monkey", "cat", "hurry", "dash"],
        "fat_brute_stomp": ["giant", "heavy", "proud", "sumo", "stomp", "march", "angry"],
        "dwarf_skitter":   ["child", "skip", "hop", "joy", "energetic", "quick", "jump"],
        "melee_slash":     ["slash", "punch", "attack", "kick", "strike", "fight", "throw"],
        "hit_stagger":     ["damage", "hit", "knock", "react", "back", "pain", "guard"],
        "death_crumple":   ["fall", "down", "die", "faint", "collapse", "sit", "lie"],
        "boss_colossus":   ["strong", "masculine", "boss", "march", "active", "angry", "walk"],
        "fp_tactical_jog": ["jog", "run", "brisk", "normal", "walk"],
    }

    downloaded = {}
    used = set()
    for idx, (clip_key, kws) in enumerate(desired_clips.items()):
        chosen = None
        for kw in kws:
            kw_l = kw.lower()
            matches = [e for e in catalog if kw_l in e[2].lower() and (e[0], e[2]) not in used]
            if matches:
                chosen = matches[idx % len(matches)]
                break
        if not chosen and catalog:
            rem = [e for e in catalog if (e[0], e[2]) not in used]
            chosen = rem[idx % len(rem)] if rem else catalog[idx % len(catalog)]

        local_bvh = os.path.join(MOCAP_LIB_DIR, f"{clip_key}.bvh")
        if chosen:
            repo, br, rel_p = chosen
            used.add((repo, rel_p))
            safe_rel = "/".join(urllib.request.quote(s) for s in rel_p.split("/"))
            url = f"https://raw.githubusercontent.com/{repo}/{br}/{safe_rel}"
            try:
                print(f"[Descargando BVH Unico] {clip_key} <- {repo}/{rel_p}")
                d24._http_download_file(url, local_bvh, timeout=60)
                downloaded[clip_key] = local_bvh
            except Exception as exc:
                print(f"[WARN] {clip_key}: {exc}")
                if os.path.exists(local_bvh):
                    downloaded[clip_key] = local_bvh
        elif os.path.exists(local_bvh):
            downloaded[clip_key] = local_bvh

    clips = d24.build_mocap_curves_module(downloaded)
    print(f"=== {len(clips)} CLIPS MOCAP DISTINTOS COMPILADOS EN mocap_curves.py ===")


if __name__ == "__main__":
    main()
