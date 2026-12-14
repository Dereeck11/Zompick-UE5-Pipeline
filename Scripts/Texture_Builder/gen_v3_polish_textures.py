# -*- coding: utf-8 -*-
"""
gen_v3_polish_textures.py
Genera texturas PBR 100% tileables (512x512 Albedo + Normal) para:
- Perros/Sabuesos infectados (T_Beast_Fur_D/N, T_Beast_Flesh_D/N, T_Bone_D/N)
- Todas las armas de fuego y cuchillo (T_Wpn_SteelWorn_D/N, T_Wpn_SteelDark_D/N,
  T_Wpn_Polymer_D/N, T_Wpn_Wood_D/N, T_Wpn_Olive_D/N, T_Wpn_Brass_D/N)
"""
import os
import json
import numpy as np
from gen_textures import periodic_fbm, periodic_noise_2d, height_to_normal, save_rgb, OUT_DIR


def _aniso_streak(size, rng, scale_x=4.0, scale_y=48.0, octaves=3):
    """Genera estrias direccionales tileables (pelaje, acero cepillado o veta de madera)."""
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        gx = max(2, int(scale_x * (2 ** o)))
        gy = max(4, min(size // 2, int(scale_y * (2 ** o))))
        grid = rng.random((gy, gx), dtype=np.float32)
        ys = (np.arange(size, dtype=np.float32) / size) * gy
        xs = (np.arange(size, dtype=np.float32) / size) * gx
        y0 = np.floor(ys).astype(np.int32) % gy
        x0 = np.floor(xs).astype(np.int32) % gx
        y1 = (y0 + 1) % gy
        x1 = (x0 + 1) % gx
        fy = ys - np.floor(ys)
        fx = xs - np.floor(xs)
        fy = fy * fy * (3.0 - 2.0 * fy)
        fx = fx * fx * (3.0 - 2.0 * fx)
        v00 = grid[y0[:, None], x0[None, :]]
        v10 = grid[y0[:, None], x1[None, :]]
        v01 = grid[y1[:, None], x0[None, :]]
        v11 = grid[y1[:, None], x1[None, :]]
        val = (v00 * (1.0 - fx) + v10 * fx) * (1.0 - fy) + (v01 * (1.0 - fx) + v11 * fx) * fy
        acc += amp * val
        norm += amp
        amp *= 0.55
    return acc / max(norm, 1e-6)


def gen_beast_fur(rng, size=512):
    # Pelaje oscuro apelmazado con mechones direccionales, cicatrices y costra (rango sRGB legible en Unreal PBR)
    fur1 = _aniso_streak(size, rng, scale_x=18, scale_y=5, octaves=4)
    fur2 = _aniso_streak(size, rng, scale_x=36, scale_y=10, octaves=3)
    mange = periodic_fbm(size, 6, 4, rng)
    scars = np.clip(1.0 - np.abs(periodic_fbm(size, 7, 3, rng) - 0.5) / 0.032, 0.0, 1.0)
    spots = np.clip((mange - 0.54) * 2.8, 0.0, 1.0)

    tufts = fur1 * 0.62 + fur2 * 0.38
    base = 0.24 + tufts * 0.28 - spots * 0.06
    r = base * 1.18 + scars * 0.28 + spots * 0.10
    g = base * 0.90 + scars * 0.07
    b = base * 0.78 + scars * 0.05

    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = tufts * 0.75 + mange * 0.25 - scars * 0.38
    normal = height_to_normal(height, strength=5.8)
    ao = np.clip(0.68 + tufts * 0.32 - scars * 0.24, 0.35, 1.0)
    rough = np.clip(0.86 - tufts * 0.12 - scars * 0.38, 0.28, 0.96)
    metal = np.full_like(ao, 0.03)
    orm = np.stack([ao, rough, metal], axis=-1) * 255.0
    return albedo, normal, orm


def gen_beast_flesh(rng, size=512):
    # Tejido muscular vivo, venas oscuras y brillo humedo sangriento
    fiber = _aniso_streak(size, rng, scale_x=14, scale_y=4, octaves=3)
    veins = np.clip(1.0 - np.abs(periodic_fbm(size, 8, 4, rng) - 0.5) / 0.035, 0.0, 1.0)
    clot = periodic_fbm(size, 10, 4, rng)

    r = 0.48 + fiber * 0.34 - veins * 0.20 + (clot - 0.5) * 0.12
    g = 0.11 + fiber * 0.10 - veins * 0.05
    b = 0.10 + fiber * 0.08 - veins * 0.04

    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = fiber * 0.45 + clot * 0.35 + veins * 0.25
    normal = height_to_normal(height, strength=5.4)
    ao = np.clip(0.72 + fiber * 0.26 - veins * 0.18, 0.42, 1.0)
    rough = np.clip(0.20 + clot * 0.22 - veins * 0.06, 0.14, 0.52)
    metal = np.full_like(ao, 0.05)
    orm = np.stack([ao, rough, metal], axis=-1) * 255.0
    return albedo, normal, orm


def gen_bone(rng, size=512):
    grain = _aniso_streak(size, rng, scale_x=4, scale_y=18, octaves=3)
    stain = periodic_fbm(size, 8, 4, rng)
    r = 0.72 + grain * 0.14 - (1.0 - stain) * 0.14
    g = 0.66 + grain * 0.12 - (1.0 - stain) * 0.16
    b = 0.52 + grain * 0.10 - (1.0 - stain) * 0.18
    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = grain * 0.4 + stain * 0.6
    normal = height_to_normal(height, strength=3.6)
    ao = np.clip(0.76 + stain * 0.24, 0.50, 1.0)
    rough = np.clip(0.46 + (1.0 - stain) * 0.26 - grain * 0.08, 0.30, 0.78)
    metal = np.full_like(ao, 0.03)
    orm = np.stack([ao, rough, metal], axis=-1) * 255.0
    return albedo, normal, orm


def gen_weapon_steel(rng, size=512, dark=False):
    brush = _aniso_streak(size, rng, scale_x=3, scale_y=42, octaves=4)
    pits = periodic_fbm(size, 16, 4, rng)
    scratch = np.clip(1.0 - np.abs(periodic_fbm(size, 9, 3, rng) - 0.5) / 0.015, 0.0, 1.0) * (pits > 0.36)
    # Desgaste organico de aristas/roces metalicos 100% tileable (sin costuras en rejilla en vigas/armas)
    rub_mask = np.clip((periodic_fbm(size, 6, 4, rng) - 0.56) * 3.0, 0.0, 1.0)
    edge_wear = np.clip(rub_mask * (0.55 + 0.45 * brush) + scratch * 0.95, 0.0, 1.0)
    grime = np.clip((0.48 - pits) * 2.1, 0.0, 1.0) * (1.0 - edge_wear * 0.80)

    if dark:
        base = 0.24 + (brush - 0.5) * 0.14 + (pits - 0.5) * 0.09 + edge_wear * 0.26 - grime * 0.08
        r, g, b = base * 0.96, base * 1.00, base * 1.08
        rough = np.clip(0.46 - edge_wear * 0.28 + grime * 0.30 + (0.5 - brush) * 0.08, 0.14, 0.86)
        metal = np.clip(0.76 + edge_wear * 0.22 - grime * 0.34, 0.32, 0.98)
    else:
        base = 0.46 + (brush - 0.5) * 0.18 + (pits - 0.5) * 0.10 + edge_wear * 0.28 - grime * 0.10
        r, g, b = base * 0.98, base * 1.00, base * 1.05
        rough = np.clip(0.42 - edge_wear * 0.26 + grime * 0.34 + (0.5 - brush) * 0.10, 0.12, 0.84)
        metal = np.clip(0.74 + edge_wear * 0.24 - grime * 0.36, 0.30, 0.98)

    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = 0.55 + brush * 0.25 + pits * 0.20 - scratch * 0.28 + edge_wear * 0.06
    normal = height_to_normal(height, strength=4.2)
    ao = np.clip(0.84 + brush * 0.16 - grime * 0.30 - scratch * 0.12, 0.48, 1.0)
    orm = np.stack([ao, rough, metal], axis=-1) * 255.0
    return albedo, normal, orm


def gen_weapon_polymer(rng, size=512, olive=False):
    # Stippling / moleteado tactico tipo diamante en polimero con brillo leve en crestas gastadas
    yy, xx = np.mgrid[0:size, 0:size]
    u = (xx + yy) * (np.pi / 6.0)
    v = (xx - yy) * (np.pi / 6.0)
    knurl = (np.sin(u) * np.sin(v)) * 0.5 + 0.5
    wear = periodic_fbm(size, 12, 3, rng)
    rub = np.clip((wear - 0.55) * 2.5, 0.0, 1.0)

    if olive:
        r = 0.26 + wear * 0.09 + knurl * 0.07 + rub * 0.05
        g = 0.34 + wear * 0.11 + knurl * 0.09 + rub * 0.06
        b = 0.20 + wear * 0.07 + knurl * 0.05 + rub * 0.04
    else:
        base = 0.20 + wear * 0.09 + knurl * 0.10 + rub * 0.05
        r, g, b = base * 0.98, base * 1.00, base * 1.05

    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = 0.45 + knurl * 0.40 + wear * 0.15
    normal = height_to_normal(height, strength=4.8)
    ao = np.clip(0.70 + knurl * 0.28, 0.52, 1.0)
    rough = np.clip(0.84 - knurl * 0.18 - rub * 0.24, 0.38, 0.94)
    metal = np.clip(0.04 + rub * 0.06, 0.02, 0.14)
    orm = np.stack([ao, rough, metal], axis=-1) * 255.0
    return albedo, normal, orm


def gen_weapon_wood(rng, size=512):
    # Nogal aceitado para escopeta / doble canon / M79 / AK47
    grain_warp = periodic_fbm(size, 5, 3, rng)
    rings = np.sin((_aniso_streak(size, rng, 3, 24, 3) * 14.0 + grain_warp * 6.0)) * 0.5 + 0.5
    fine = _aniso_streak(size, rng, 4, 48, 3)

    v = rings * 0.55 + fine * 0.45
    r = 0.34 + v * 0.30
    g = 0.17 + v * 0.17
    b = 0.08 + v * 0.08
    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = v * 0.65 + grain_warp * 0.35
    normal = height_to_normal(height, strength=3.8)
    ao = np.clip(0.75 + v * 0.25, 0.55, 1.0)
    rough = np.clip(0.68 - v * 0.22 + (1.0 - grain_warp) * 0.10, 0.36, 0.84)
    metal = np.full_like(ao, 0.02)
    orm = np.stack([ao, rough, metal], axis=-1) * 255.0
    return albedo, normal, orm


def gen_weapon_brass(rng, size=512):
    brush = _aniso_streak(size, rng, scale_x=4, scale_y=36, octaves=3)
    patina = periodic_fbm(size, 10, 4, rng)
    tarnish = np.clip((0.46 - patina) * 2.4, 0.0, 1.0)
    r = 0.66 + brush * 0.20 - tarnish * 0.24
    g = 0.51 + brush * 0.16 - tarnish * 0.18
    b = 0.20 + brush * 0.08 - tarnish * 0.04
    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = brush * 0.4 + patina * 0.6
    normal = height_to_normal(height, strength=3.4)
    ao = np.clip(0.80 + patina * 0.20 - tarnish * 0.22, 0.48, 1.0)
    rough = np.clip(0.28 + tarnish * 0.44 + (0.5 - brush) * 0.10, 0.18, 0.82)
    metal = np.clip(0.92 - tarnish * 0.42, 0.35, 0.98)
    orm = np.stack([ao, rough, metal], axis=-1) * 255.0
    return albedo, normal, orm


def gen_zombie_skin(rng, size=512):
    """Piel necrotica estilizada low-poly con manchas, poros, venas apagadas y rugosidad organica."""
    mottle = periodic_fbm(size, 7, 4, rng)
    pores = periodic_fbm(size, 26, 3, rng)
    veins = np.clip(1.0 - np.abs(periodic_fbm(size, 9, 3, rng) - 0.5) / 0.026, 0.0, 1.0)
    bruise = np.clip((0.44 - mottle) * 2.2, 0.0, 1.0)

    r = 0.40 + mottle * 0.18 + (pores - 0.5) * 0.06 - bruise * 0.06 - veins * 0.09
    g = 0.46 + mottle * 0.19 + (pores - 0.5) * 0.06 - bruise * 0.09 - veins * 0.04
    b = 0.36 + mottle * 0.15 + (pores - 0.5) * 0.05 + bruise * 0.02 - veins * 0.05
    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = mottle * 0.45 + pores * 0.35 + veins * 0.20
    normal = height_to_normal(height, strength=3.8)
    ao = np.clip(0.74 + mottle * 0.24 - veins * 0.12, 0.48, 1.0)
    rough = np.clip(0.72 - bruise * 0.22 + (pores - 0.5) * 0.14, 0.40, 0.88)
    metal = np.full_like(ao, 0.02)
    orm = np.stack([ao, rough, metal], axis=-1) * 255.0
    return albedo, normal, orm


def gen_zombie_cloth(rng, size=512):
    """Tela raida mate con tramado textil, dobleces y manchas de polvo/barro."""
    warp = _aniso_streak(size, rng, scale_x=48, scale_y=6, octaves=2)
    weft = _aniso_streak(size, rng, scale_x=6, scale_y=48, octaves=2)
    weave = warp * 0.5 + weft * 0.5
    folds = periodic_fbm(size, 6, 4, rng)
    dirt = np.clip((0.46 - folds) * 2.0, 0.0, 1.0)

    base = 0.32 + folds * 0.20 + (weave - 0.5) * 0.10 - dirt * 0.08
    r = base * 1.06 + dirt * 0.05
    g = base * 1.00 + dirt * 0.02
    b = base * 0.92
    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = folds * 0.62 + weave * 0.38
    normal = height_to_normal(height, strength=4.2)
    ao = np.clip(0.68 + folds * 0.30 - dirt * 0.18, 0.42, 1.0)
    rough = np.clip(0.84 + dirt * 0.12 - (weave - 0.5) * 0.08, 0.72, 0.96)
    metal = np.full_like(ao, 0.02)
    orm = np.stack([ao, rough, metal], axis=-1) * 255.0
    return albedo, normal, orm


def gen_boss_armor(rng, size=512, rusty=False):
    """Blindaje forjado de hierro oscuro u oxido carmesi con aristas metalicas rayadas (100% tileable sin rejilla)."""
    brush = _aniso_streak(size, rng, scale_x=6, scale_y=36, octaves=4)
    plates = periodic_fbm(size, 8, 4, rng)
    scratch = np.clip(1.0 - np.abs(periodic_fbm(size, 11, 3, rng) - 0.5) / 0.016, 0.0, 1.0)
    scuff = np.clip((periodic_fbm(size, 7, 3, rng) - 0.58) * 3.0, 0.0, 1.0)
    wear = np.clip(scuff * 0.72 + scratch * 0.90, 0.0, 1.0)

    if rusty:
        ox = np.clip((plates - 0.36) * 2.0, 0.0, 1.0) * (1.0 - wear * 0.7)
        r = 0.34 + ox * 0.24 + wear * 0.26
        g = 0.12 + ox * 0.06 + wear * 0.24
        b = 0.10 + ox * 0.03 + wear * 0.26
        rough = np.clip(0.72 - wear * 0.44 + ox * 0.16, 0.20, 0.90)
        metal = np.clip(0.45 + wear * 0.48 - ox * 0.28, 0.18, 0.96)
    else:
        base = 0.20 + brush * 0.12 + plates * 0.08 + wear * 0.28
        r, g, b = base * 0.96, base * 0.98, base * 1.06
        rough = np.clip(0.50 - wear * 0.30 + (1.0 - plates) * 0.16, 0.16, 0.80)
        metal = np.clip(0.80 + wear * 0.18 - (1.0 - plates) * 0.14, 0.55, 0.98)

    albedo = np.stack([r, g, b], axis=-1) * 255.0
    height = 0.5 + brush * 0.22 + plates * 0.28 - scratch * 0.22
    normal = height_to_normal(height, strength=4.5)
    ao = np.clip(0.78 + plates * 0.22 - scratch * 0.12, 0.48, 1.0)
    orm = np.stack([ao, rough, metal], axis=-1) * 255.0
    return albedo, normal, orm


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rng = np.random.default_rng(772026)

    gens = {
        "T_Beast_Fur":      gen_beast_fur(rng, 512),
        "T_Beast_Flesh":    gen_beast_flesh(rng, 512),
        "T_Bone":           gen_bone(rng, 512),
        "T_Wpn_SteelWorn":  gen_weapon_steel(rng, 512, dark=False),
        "T_Wpn_SteelDark":  gen_weapon_steel(rng, 512, dark=True),
        "T_Wpn_Polymer":    gen_weapon_polymer(rng, 512, olive=False),
        "T_Wpn_Olive":      gen_weapon_polymer(rng, 512, olive=True),
        "T_Wpn_Wood":       gen_weapon_wood(rng, 512),
        "T_Wpn_Brass":      gen_weapon_brass(rng, 512),
        "T_Zombie_Skin":    gen_zombie_skin(rng, 512),
        "T_Zombie_Cloth":   gen_zombie_cloth(rng, 512),
        "T_Boss_Armor":     gen_boss_armor(rng, 512, rusty=False),
        "T_Boss_Rust":      gen_boss_armor(rng, 512, rusty=True),
    }
    manifest = {}
    for base_name, (alb, nrm, orm) in gens.items():
        d_file = f"{base_name}_D.png"
        n_file = f"{base_name}_N.png"
        o_file = f"{base_name}_ORM.png"
        save_rgb(alb, d_file)
        save_rgb(nrm, n_file)
        save_rgb(orm, o_file)
        manifest[d_file] = "tiling_albedo"
        manifest[n_file] = "tiling_normal"
        manifest[o_file] = "tiling_orm"

    man_path = os.path.join(OUT_DIR, "textures_v3_polish_manifest.json")
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[gen_v3_polish_textures] Generadas {len(manifest)} texturas PBR (D+N+ORM) en {OUT_DIR}")


if __name__ == "__main__":
    main()
