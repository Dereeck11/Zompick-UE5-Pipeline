# -*- coding: utf-8 -*-
"""
gen_02_weapons.py - Delegado al motor AAA de alta definicion (gen_16_aaa_all_weapons_and_arms).
El original low-poly se conserva intacto en backup_lowpoly/gen_02_weapons.py.
"""
import gen_16_aaa_all_weapons_and_arms as g16


def build_knife(output_dir):
    return g16.build_knife(output_dir)


def build_pistol(output_dir):
    return g16.build_pistol(output_dir)


def build_heavy_pistol(output_dir):
    return g16.build_heavy_pistol(output_dir)


def build_smg(output_dir):
    return g16.build_smg(output_dir)


def build_shotgun(output_dir):
    return g16.build_shotgun(output_dir)


def build_rifle(output_dir):
    return g16.build_rifle(output_dir)
