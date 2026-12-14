# -*- coding: utf-8 -*-
"""
download_and_prepare_pbr_2k.py
Ejecutado dentro de Blender 4.2 LTS (--background --python):
1. Descarga 10 sets PBR reales escaneados CC0 en 2K PNG desde AmbientCG hacia Scripts/Blender_Builder/pbr_library/.
2. Compone y empaqueta mapas PBR 2048x2048 (_D, _N, _ORM) listos para Unreal Engine 5.7 en Scripts/Texture_Builder/out/
   combinando los escaneos reales 2K con desgaste balistico, sangre visceral, piel necrotica, pelaje apelmazado y oxido.
"""
import os
import sys
import json
import zipfile
import urllib.request
import bpy
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PBR_LIB_DIR = os.path.join(SCRIPT_DIR, "pbr_library")
TEX_OUT_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

AMBIENTCG_2K_SETS = {
    "Metal049A":   "https://ambientcg.com/get?file=Metal049A_2K-PNG.zip",
    "Metal032":    "https://ambientcg.com/get?file=Metal032_2K-PNG.zip",
    "Metal055A":   "https://ambientcg.com/get?file=Metal055A_2K-PNG.zip",
    "Rust004":     "https://ambientcg.com/get?file=Rust004_2K-PNG.zip",
    "Wood066":     "https://ambientcg.com/get?file=Wood066_2K-PNG.zip",
    "Fabric030":   "https://ambientcg.com/get?file=Fabric030_2K-PNG.zip",
    "Leather034D": "https://ambientcg.com/get?file=Leather034D_2K-PNG.zip",
    "Plastic013A": "https://ambientcg.com/get?file=Plastic013A_2K-PNG.zip",
    "Rock035":     "https://ambientcg.com/get?file=Rock035_2K-PNG.zip",
    "Ground054":   "https://ambientcg.com/get?file=Ground054_2K-PNG.zip",
}


def download_all_sets():
    os.makedirs(PBR_LIB_DIR, exist_ok=True)
    for name, url in AMBIENTCG_2K_SETS.items():
        dest_dir = os.path.join(PBR_LIB_DIR, name)
        if os.path.isdir(dest_dir) and any(f.lower().endswith(".png") for f in os.listdir(dest_dir)):
            print(f"[PBR Cache OK] {name}")
            continue
        os.makedirs(dest_dir, exist_ok=True)
        zip_path = os.path.join(PBR_LIB_DIR, f"{name}_2K.zip")
        print(f"[Descargando 2K PBR] {name} <- {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        with urllib.request.urlopen(req, timeout=90) as resp, open(zip_path, "wb") as wf:
            while True:
                chunk = resp.read(262144)
                if not chunk:
                    break
                wf.write(chunk)
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.namelist():
                low = member.lower()
                if low.endswith(".png") or low.endswith(".jpg"):
                    zf.extract(member, dest_dir)
        try:
            os.remove(zip_path)
        except Exception:
            pass
        print(f"[PBR Extraido] {name} ({len(os.listdir(dest_dir))} mapas)")


def _load_png_array(filepath, res=2048, is_srgb=False):
    """Carga una imagen via bpy.data.images en resolucion (res, res, 3) float32 [0..1]."""
    img = bpy.data.images.load(filepath, check_existing=False)
    img.colorspace_settings.name = 'sRGB' if is_srgb else 'Non-Color'
    if img.size[0] != res or img.size[1] != res:
        img.scale(res, res)
    w, h = img.size[0], img.size[1]
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    arr = arr.reshape((h, w, 4))[..., :3]
    if is_srgb:
        # En Blender pixels devuelve linear cuando colorspace='sRGB'; convertir a sRGB [0..1] para guardar directo
        arr = np.clip(arr, 0.0, 1.0)
        arr = np.where(arr <= 0.0031308, arr * 12.92, 1.055 * (np.power(arr, 1.0 / 2.4)) - 0.055)
    return np.clip(arr, 0.0, 1.0)


def _save_png_array(arr_rgb_01, filepath):
    """Guarda un array (H, W, 3) en [0..1] exactamente byte-exact (sin curva adicional de Color Management)."""
    h, w, _ = arr_rgb_01.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(arr_rgb_01, 0.0, 1.0)
    scene = bpy.context.scene
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'

    img = bpy.data.images.new("_tmp_save", width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = filepath
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def _find_maps(set_name, res=2048):
    folder = os.path.join(PBR_LIB_DIR, set_name)
    files = os.listdir(folder)
    maps = {}
    for f in files:
        low = f.lower()
        p = os.path.join(folder, f)
        if "color" in low:
            maps["d"] = _load_png_array(p, res=res, is_srgb=True)
        elif "normalgl" in low:
            maps["n"] = _load_png_array(p, res=res, is_srgb=False)
        elif "roughness" in low:
            maps["r"] = _load_png_array(p, res=res, is_srgb=False)[..., 0]
        elif "metalness" in low:
            maps["m"] = _load_png_array(p, res=res, is_srgb=False)[..., 0]
        elif "ambientocclusion" in low:
            maps["ao"] = _load_png_array(p, res=res, is_srgb=False)[..., 0]
    if "ao" not in maps:
        maps["ao"] = np.ones((res, res), dtype=np.float32)
    if "m" not in maps:
        maps["m"] = np.full((res, res), 0.03, dtype=np.float32)
    if "r" not in maps:
        maps["r"] = np.full((res, res), 0.65, dtype=np.float32)
    if "n" not in maps:
        n_def = np.zeros((res, res, 3), dtype=np.float32)
        n_def[..., 0] = 0.5
        n_def[..., 1] = 0.5
        n_def[..., 2] = 1.0
        maps["n"] = n_def
    return maps


def _periodic_fbm(res, freq, octaves, rng):
    acc = np.zeros((res, res), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    f = freq
    for _ in range(octaves):
        g = min(f, res // 2)
        grid = rng.random((g, g), dtype=np.float32)
        ys = (np.arange(res, dtype=np.float32) / res) * g
        xs = (np.arange(res, dtype=np.float32) / res) * g
        y0 = np.floor(ys).astype(np.int32) % g
        x0 = np.floor(xs).astype(np.int32) % g
        y1 = (y0 + 1) % g
        x1 = (x0 + 1) % g
        fy = (ys - np.floor(ys))
        fx = (xs - np.floor(xs))
        fy = (fy * fy * (3.0 - 2.0 * fy))[:, None]
        fx = (fx * fx * (3.0 - 2.0 * fx))[None, :]
        val = (grid[y0[:, None], x0[None, :]] * (1.0 - fx) + grid[y0[:, None], x1[None, :]] * fx) * (1.0 - fy) + \
              (grid[y1[:, None], x0[None, :]] * (1.0 - fx) + grid[y1[:, None], x1[None, :]] * fx) * fy
        acc += amp * val
        norm += amp
        amp *= 0.52
        f *= 2
    return acc / max(1e-6, norm)


def _blend_normals(n1, n2, weight2=0.5):
    """Mezcla RNM/UDN de dos mapas de normales en [0..1] y re-normaliza."""
    a = n1 * 2.0 - 1.0
    b = n2 * 2.0 - 1.0
    nx = a[..., 0] + b[..., 0] * weight2
    ny = a[..., 1] + b[..., 1] * weight2
    nz = a[..., 2]
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)


def build_2k_ue5_pbr_sets(res=2048):
    os.makedirs(TEX_OUT_DIR, exist_ok=True)
    rng = np.random.default_rng(20261126)

    m_worn = _find_maps("Metal049A", res)
    m_dark = _find_maps("Metal032", res)
    m_brass = _find_maps("Metal055A", res)
    m_rust = _find_maps("Rust004", res)
    m_wood = _find_maps("Wood066", res)
    m_fab = _find_maps("Fabric030", res)
    m_leath = _find_maps("Leather034D", res)
    m_poly = _find_maps("Plastic013A", res)
    m_rock = _find_maps("Rock035", res)
    m_gnd = _find_maps("Ground054", res)

    outputs = {}

    # 1. T_Wpn_SteelWorn (Acero balistico cepillado/desgastado 2K real)
    outputs["T_Wpn_SteelWorn"] = (
        np.clip(m_worn["d"] * np.array([0.88, 0.90, 0.94], dtype=np.float32), 0.0, 1.0),
        m_worn["n"],
        np.stack([m_worn["ao"], np.clip(m_worn["r"] * 0.95, 0.12, 0.88), np.clip(m_worn["m"], 0.72, 1.0)], axis=-1),
    )

    # 2. T_Wpn_SteelDark (Acero pavonado oscuro de armamento militar 2K real)
    outputs["T_Wpn_SteelDark"] = (
        np.clip(m_dark["d"] * np.array([0.46, 0.48, 0.53], dtype=np.float32) + m_worn["d"] * 0.08, 0.0, 1.0),
        _blend_normals(m_dark["n"], m_worn["n"], 0.35),
        np.stack([m_dark["ao"], np.clip(m_dark["r"] * 0.92, 0.16, 0.82), np.clip(m_dark["m"], 0.78, 1.0)], axis=-1),
    )

    # 3. T_Wpn_Polymer (Polimero tactico negro mate texturizado 2K real)
    outputs["T_Wpn_Polymer"] = (
        np.clip(m_poly["d"] * np.array([0.38, 0.39, 0.42], dtype=np.float32) + 0.04, 0.0, 1.0),
        m_poly["n"],
        np.stack([m_poly["ao"], np.clip(m_poly["r"] * 1.05, 0.38, 0.94), np.full((res, res), 0.05, dtype=np.float32)], axis=-1),
    )

    # 4. T_Wpn_Olive (Polimero / Cerakote verde oliva militar con desgaste sutil 2K)
    wear_ol = np.clip((_periodic_fbm(res, 8, 4, rng) - 0.62) * 2.6, 0.0, 1.0)[..., None]
    ol_d = m_poly["d"] * np.array([0.34, 0.44, 0.28], dtype=np.float32) + 0.08 * np.array([0.28, 0.34, 0.22], dtype=np.float32)
    ol_d = ol_d * (1.0 - wear_ol * 0.35) + m_worn["d"] * (wear_ol * 0.35)
    outputs["T_Wpn_Olive"] = (
        np.clip(ol_d, 0.0, 1.0),
        _blend_normals(m_poly["n"], m_worn["n"], 0.30),
        np.stack([m_poly["ao"], np.clip(m_poly["r"] * (1.0 - wear_ol[..., 0] * 0.3), 0.24, 0.90), np.clip(0.06 + wear_ol[..., 0] * 0.55, 0.04, 0.85)], axis=-1),
    )

    # 5. T_Wpn_Wood (Nogal aceitado de culata 2K real)
    outputs["T_Wpn_Wood"] = (
        np.clip(m_wood["d"] * np.array([0.78, 0.58, 0.44], dtype=np.float32), 0.0, 1.0),
        m_wood["n"],
        np.stack([m_wood["ao"], np.clip(m_wood["r"] * 0.88, 0.25, 0.84), np.full((res, res), 0.03, dtype=np.float32)], axis=-1),
    )

    # 6. T_Wpn_Brass (Laton balistico envejecido 2K real)
    outputs["T_Wpn_Brass"] = (
        np.clip(m_brass["d"] * np.array([1.02, 0.86, 0.48], dtype=np.float32), 0.0, 1.0),
        m_brass["n"],
        np.stack([m_brass["ao"], np.clip(m_brass["r"] * 0.95, 0.16, 0.78), np.clip(m_brass["m"], 0.82, 1.0)], axis=-1),
    )

    # 7. T_Boss_Armor (Blindaje pesado de hierro forjado rayado con oxido 2K real)
    rust_mask = np.clip((_periodic_fbm(res, 7, 4, rng) - 0.54) * 2.8, 0.0, 1.0)
    ba_d = m_dark["d"] * np.array([0.42, 0.43, 0.48], dtype=np.float32) * (1.0 - rust_mask[..., None] * 0.45) + \
           m_rust["d"] * np.array([0.72, 0.34, 0.28], dtype=np.float32) * (rust_mask[..., None] * 0.45)
    outputs["T_Boss_Armor"] = (
        np.clip(ba_d, 0.0, 1.0),
        _blend_normals(m_dark["n"], m_rust["n"], 0.45),
        np.stack([
            np.minimum(m_dark["ao"], m_rust["ao"]),
            np.clip(m_dark["r"] * (1.0 - rust_mask * 0.4) + m_rust["r"] * (rust_mask * 0.4), 0.18, 0.90),
            np.clip(0.88 - rust_mask * 0.50, 0.22, 0.96),
        ], axis=-1),
    )

    # 8. T_Boss_Rust (Hierro oxidado carmesi / escoria vulcanica del Jefe Final 2K real)
    scuff = np.clip((_periodic_fbm(res, 9, 4, rng) - 0.58) * 3.0, 0.0, 1.0)
    br_d = m_rust["d"] * np.array([0.86, 0.32, 0.24], dtype=np.float32) * (1.0 - scuff[..., None] * 0.42) + \
           m_worn["d"] * (scuff[..., None] * 0.42)
    outputs["T_Boss_Rust"] = (
        np.clip(br_d, 0.0, 1.0),
        _blend_normals(m_rust["n"], m_worn["n"], 0.40),
        np.stack([
            m_rust["ao"],
            np.clip(m_rust["r"] * (1.0 - scuff * 0.48) + 0.22 * scuff, 0.20, 0.92),
            np.clip(0.28 + scuff * 0.62, 0.18, 0.95),
        ], axis=-1),
    )

    # 9. T_Zombie_Skin (Piel necrotica realista 2K: dermis poros Leather034D + venas oscuras + llagas sangrientas)
    veins = np.clip(1.0 - np.abs(_periodic_fbm(res, 10, 4, rng) - 0.5) / 0.022, 0.0, 1.0)
    sores = np.clip((_periodic_fbm(res, 6, 4, rng) - 0.64) * 3.6, 0.0, 1.0)
    bruise = np.clip((0.46 - _periodic_fbm(res, 5, 3, rng)) * 2.4, 0.0, 1.0)
    derm = 0.55 * m_leath["d"] + 0.45 * m_gnd["d"]
    lum = np.mean(derm, axis=-1, keepdims=True)
    z_skin_d = np.concatenate([
        lum * 0.88 - bruise[..., None] * 0.08 - veins[..., None] * 0.14,
        lum * 0.96 - bruise[..., None] * 0.14 - veins[..., None] * 0.16,
        lum * 0.78 + bruise[..., None] * 0.03 - veins[..., None] * 0.08,
    ], axis=-1)
    sore_col = np.array([0.36, 0.04, 0.03], dtype=np.float32)
    z_skin_d = z_skin_d * (1.0 - sores[..., None] * 0.82) + sore_col * (sores[..., None] * 0.82)
    outputs["T_Zombie_Skin"] = (
        np.clip(z_skin_d + 0.12 * np.array([0.22, 0.25, 0.20], dtype=np.float32), 0.0, 1.0),
        _blend_normals(m_leath["n"], m_gnd["n"], 0.55),
        np.stack([
            np.clip(m_leath["ao"] * (1.0 - sores * 0.25 - veins * 0.12), 0.35, 1.0),
            np.clip(m_leath["r"] * 0.92 * (1.0 - sores * 0.65) + sores * 0.18, 0.16, 0.90),
            np.full((res, res), 0.03, dtype=np.float32),
        ], axis=-1),
    )

    # 10. T_Zombie_Cloth (Tela rasgada realista 2K Fabric030 + barro y manchas de sangre seca)
    blood_c = np.clip((_periodic_fbm(res, 5, 4, rng) - 0.60) * 3.2, 0.0, 1.0)
    grime_c = np.clip((0.48 - _periodic_fbm(res, 7, 3, rng)) * 2.2, 0.0, 1.0)
    zc_d = m_fab["d"] * np.array([0.66, 0.62, 0.56], dtype=np.float32) * (1.0 - grime_c[..., None] * 0.38)
    zc_d = zc_d * (1.0 - blood_c[..., None] * 0.72) + np.array([0.22, 0.025, 0.020], dtype=np.float32) * (blood_c[..., None] * 0.72)
    outputs["T_Zombie_Cloth"] = (
        np.clip(zc_d, 0.0, 1.0),
        _blend_normals(m_fab["n"], m_gnd["n"], 0.30),
        np.stack([
            np.clip(m_fab["ao"] * (1.0 - grime_c * 0.22), 0.38, 1.0),
            np.clip(m_fab["r"] * (1.0 - blood_c * 0.35), 0.42, 0.96),
            np.full((res, res), 0.02, dtype=np.float32),
        ], axis=-1),
    )

    # 11. T_Beast_Fur (Pelaje sucio apelmazado con sarna y cicatrices 2K)
    scars_b = np.clip((_periodic_fbm(res, 6, 4, rng) - 0.63) * 3.5, 0.0, 1.0)
    fur_d = (0.55 * m_gnd["d"] + 0.45 * m_fab["d"]) * np.array([0.46, 0.38, 0.34], dtype=np.float32)
    fur_d = fur_d * (1.0 - scars_b[..., None] * 0.75) + np.array([0.38, 0.07, 0.06], dtype=np.float32) * (scars_b[..., None] * 0.75)
    outputs["T_Beast_Fur"] = (
        np.clip(fur_d, 0.0, 1.0),
        _blend_normals(m_gnd["n"], m_fab["n"], 0.65),
        np.stack([
            np.clip(m_gnd["ao"] * (1.0 - scars_b * 0.2), 0.35, 1.0),
            np.clip(0.86 * (1.0 - scars_b * 0.55) + scars_b * 0.22, 0.22, 0.94),
            np.full((res, res), 0.03, dtype=np.float32),
        ], axis=-1),
    )

    # 12. T_Beast_Flesh (Carne viva desgarrada humeda 2K)
    clot_b = _periodic_fbm(res, 9, 4, rng)
    fl_lum = np.mean(m_rock["d"] * 0.5 + m_leath["d"] * 0.5, axis=-1, keepdims=True)
    flesh_d = np.concatenate([
        0.24 + fl_lum * 0.58 - (1.0 - clot_b[..., None]) * 0.10,
        0.02 + fl_lum * 0.14,
        0.02 + fl_lum * 0.12,
    ], axis=-1)
    outputs["T_Beast_Flesh"] = (
        np.clip(flesh_d, 0.0, 1.0),
        _blend_normals(m_rock["n"], m_leath["n"], 0.60),
        np.stack([
            np.clip(m_rock["ao"], 0.40, 1.0),
            np.clip(0.14 + m_leath["r"] * 0.28, 0.12, 0.46),
            np.full((res, res), 0.05, dtype=np.float32),
        ], axis=-1),
    )

    # 13. T_Bone (Hueso anatomico, costillas, dientes y colmillos manchados 2K)
    b_stain = np.clip((0.52 - _periodic_fbm(res, 7, 4, rng)) * 2.2, 0.0, 1.0)
    b_lum = np.mean(m_rock["d"], axis=-1, keepdims=True)
    bone_d = np.concatenate([
        0.52 + b_lum * 0.42 - b_stain[..., None] * 0.18,
        0.46 + b_lum * 0.38 - b_stain[..., None] * 0.22,
        0.35 + b_lum * 0.30 - b_stain[..., None] * 0.24,
    ], axis=-1)
    outputs["T_Bone"] = (
        np.clip(bone_d, 0.0, 1.0),
        m_rock["n"],
        np.stack([
            np.clip(m_rock["ao"], 0.48, 1.0),
            np.clip(0.34 + m_rock["r"] * 0.38, 0.26, 0.78),
            np.full((res, res), 0.02, dtype=np.float32),
        ], axis=-1),
    )

    # 14. T_Leather_Tactical (Cuero gastado de botas, correas y cartucheras 2K real)
    outputs["T_Leather_Tactical"] = (
        np.clip(m_leath["d"] * np.array([0.62, 0.44, 0.32], dtype=np.float32), 0.0, 1.0),
        m_leath["n"],
        np.stack([m_leath["ao"], np.clip(m_leath["r"] * 0.92, 0.28, 0.86), np.full((res, res), 0.04, dtype=np.float32)], axis=-1),
    )

    manifest = {}
    man_path = os.path.join(TEX_OUT_DIR, "textures_v3_polish_manifest.json")
    if os.path.exists(man_path):
        try:
            with open(man_path, "r", encoding="utf-8") as rf:
                manifest.update(json.load(rf))
        except Exception:
            pass

    for base_name, (d_arr, n_arr, orm_arr) in outputs.items():
        d_f = f"{base_name}_D.png"
        n_f = f"{base_name}_N.png"
        o_f = f"{base_name}_ORM.png"
        _save_png_array(d_arr, os.path.join(TEX_OUT_DIR, d_f))
        _save_png_array(n_arr, os.path.join(TEX_OUT_DIR, n_f))
        _save_png_array(orm_arr, os.path.join(TEX_OUT_DIR, o_f))
        manifest[d_f] = "tiling_albedo"
        manifest[n_f] = "tiling_normal"
        manifest[o_f] = "tiling_orm"
        print(f"[2K PBR Ready] {base_name} (2048x2048 D+N+ORM)")

    with open(man_path, "w", encoding="utf-8") as wf:
        json.dump(manifest, wf, indent=2)
    print(f"[download_and_prepare_pbr_2k] {len(outputs)} sets PBR 2048x2048 guardados en {TEX_OUT_DIR}")


if __name__ == "__main__":
    download_all_sets()
    build_2k_ue5_pbr_sets(res=2048)
