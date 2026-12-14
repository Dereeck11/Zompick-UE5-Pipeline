# -*- coding: utf-8 -*-
"""
build_aaa_overhaul.py
Script maestro unificado en Blender 4.2 LTS (Cycles OptiX GPU) para Zompick AAA:
1. Prepara sets PBR 2K escaneados (download_and_prepare_pbr_2k.py)
2. Construye y hornea en 2K al Jefe Final OMEGA-09 + Orbe de Plasma + Bomba de Mortero + FX (gen_14)
3. Construye y hornea en 2K las 3 variantes de Zombis + Perro Zombi (gen_15)
4. Construye las 30 Armas HD + Brazos FPS + Personaje + 30 Iconos RGBA 512x256 (gen_16)
5. Renderiza las 3 laminas de verificacion visual Studio PBR 1600x900 (render_aaa_previews.py)
"""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import gen_14_aaa_boss_and_projectiles as g14
import gen_15_aaa_zombies_and_dogs as g15
import gen_16_aaa_all_weapons_and_arms as g16
import render_aaa_previews as prev


def main():
    g14.main()
    g15.main()
    g16.main()
    os.makedirs(prev.PREVIEWS_DIR, exist_ok=True)
    prev.render_boss_and_projectiles()
    prev.render_zombies_and_dogs()
    prev.render_weapons_showcase()
    print("=== PIPELINE COMPLETO AAA BLENDER 4.2 FINALIZADO ===")


if __name__ == "__main__":
    main()
