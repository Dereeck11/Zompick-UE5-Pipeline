# -*- coding: utf-8 -*-
"""
build_all_models.py - Script maestro para Blender (--background --python) que construye y exporta
todos los modelos 3D Low-Poly de Zompick en formato .fbx hacia Content/Models/.
"""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "Content", "Models")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import gen_01_player_and_arms as g1
import gen_02_weapons as g2
import gen_03_enemies_and_boss as g3
import gen_04_interactables_and_props as g4


def main():
    print("=================================================================")
    print("  INICIANDO GENERACION 3D LOW-POLY EN BLENDER PARA ZOMPICK")
    print(f"  Directorio destino: {OUTPUT_DIR}")
    print("=================================================================")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 1. Personaje con Traje Tactico y Brazos en Primera Persona
    g1.build_player_character(OUTPUT_DIR)
    g1.build_first_person_arms(OUTPUT_DIR)

    # 2. Armas (Pivote en empunadura 0,0,0 y canon hacia +X)
    g2.build_knife(OUTPUT_DIR)
    g2.build_pistol(OUTPUT_DIR)
    g2.build_heavy_pistol(OUTPUT_DIR)
    g2.build_smg(OUTPUT_DIR)
    g2.build_shotgun(OUTPUT_DIR)
    g2.build_rifle(OUTPUT_DIR)

    # 3. Enemigos y Jefe Final (Pivote en planta de los pies Z=0)
    g3.build_zombie_slow(OUTPUT_DIR)
    g3.build_beast_fast(OUTPUT_DIR)
    g3.build_final_boss(OUTPUT_DIR)

    # 4. Interactuables y Entorno
    g4.build_weapon_locker(OUTPUT_DIR)
    g4.build_room_key(OUTPUT_DIR)
    g4.build_spawn_window(OUTPUT_DIR)
    g4.build_room_door(OUTPUT_DIR)

    print("=================================================================")
    print("  15 MODELOS .FBX EXPORTADOS EXITOSAMENTE EN CONTENT/MODELS/")
    print("=================================================================")


if __name__ == "__main__":
    main()
