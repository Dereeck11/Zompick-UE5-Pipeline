# -*- coding: utf-8 -*-
"""
gen_01_player_and_arms.py - Delegado al motor AAA de alta definicion (gen_16_aaa_all_weapons_and_arms).
El original low-poly se conserva intacto en backup_lowpoly/gen_01_player_and_arms.py.
"""
import gen_16_aaa_all_weapons_and_arms as g16


def build_player_character(output_dir):
    return g16.build_player_character(output_dir)


def build_first_person_arms(output_dir):
    return g16.build_first_person_arms(output_dir)
