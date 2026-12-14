# -*- coding: utf-8 -*-
"""
gen_03_enemies_and_boss.py - Delegado al motor AAA 2K PBR (gen_14 y gen_15).
El original low-poly se conserva intacto en backup_lowpoly/gen_03_enemies_and_boss.py.
"""
import os
import gen_14_aaa_boss_and_projectiles as g14
import gen_15_aaa_zombies_and_dogs as g15


def build_zombie_slow(output_dir):
    g15.build_standard_zombie_family(output_dir)
    return os.path.join(output_dir, "SM_ZombieSlow.fbx")


def build_beast_fast(output_dir):
    g15.build_zombie_dog_family(output_dir)
    return os.path.join(output_dir, "SM_BeastFast.fbx")


def build_final_boss(output_dir):
    g14.build_boss_orb_projectile(output_dir)
    g14.build_boss_mortar_bomb(output_dir)
    g14.build_all_omega09_boss_assets(output_dir)
    return os.path.join(output_dir, "SM_FinalBoss.fbx")
