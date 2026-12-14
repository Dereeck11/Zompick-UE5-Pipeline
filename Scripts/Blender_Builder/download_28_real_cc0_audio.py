# -*- coding: utf-8 -*-
"""
download_28_real_cc0_audio.py
Convierte mediante Blender `aud` los 159 sonidos reales gratuitos descargados (OpenGameArt CC0 + CC-BY 3.0)
a WAV PCM 44.1kHz 16-bit mono con asignacion EXACTA y curada para los 58 efectos SFX de Zompick (CERO voces!).
"""
import os
import json
import wave
import struct
import aud

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
DL_DIR = os.path.join(PROJECT_DIR, "Scripts", "Audio_Builder", "cc0_downloaded")
EXTRACT_DIR = os.path.join(DL_DIR, "extracted")
AUDIO_OUT_1 = os.path.join(PROJECT_DIR, "Scripts", "UE5_Builder", "GeneratedAudio")
AUDIO_OUT_2 = os.path.join(PROJECT_DIR, "Scripts", "Audio_Builder", "out")


def _convert_to_ue5_wav(src_path, dst_wav, target_peak=0.88, max_dur_s=2.6, pitch_mul=1.0):
    tmp_wav = dst_wav + ".tmp.wav"
    try:
        snd = aud.Sound(src_path)
        if abs(pitch_mul - 1.0) > 0.01:
            snd = snd.pitch(float(pitch_mul))
        snd = snd.rechannel(1)
        snd = snd.resample(44100, False)
        snd.write(tmp_wav, rate=44100, channels=1, format=aud.FORMAT_S16, container=aud.CONTAINER_WAV, codec=aud.CODEC_PCM)
        if not os.path.exists(tmp_wav) or os.path.getsize(tmp_wav) < 800:
            return False
        with wave.open(tmp_wav, "rb") as rf:
            raw = rf.readframes(rf.getnframes())
        os.remove(tmp_wav)
        cnt = len(raw) // 2
        if cnt < 300:
            return False
        samples = list(struct.unpack(f"<{cnt}h", raw))
        pk_raw = max((abs(v) for v in samples), default=0)
        if pk_raw < 50:
            return False
        thr = int(pk_raw * 0.02)
        start_i = 0
        for idx, v in enumerate(samples):
            if abs(v) >= thr:
                start_i = max(0, idx - 50)
                break
        max_len = int(44100 * max_dur_s)
        samples = samples[start_i:start_i + max_len]
        if len(samples) < 300:
            return False
        fade_n = min(900, len(samples) // 5)
        for k in range(fade_n):
            samples[-1 - k] = int(samples[-1 - k] * (k / float(fade_n)))
        pk = max((abs(v) for v in samples), default=1)
        gain = (target_peak * 32767.0) / float(pk)
        pcm = struct.pack(f"<{len(samples)}h", *[max(-32767, min(32767, int(v * gain))) for v in samples])
        with wave.open(dst_wav, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(44100)
            wf.writeframes(pcm)
        return True
    except Exception as exc:
        print(f"[WARN Conv] {os.path.basename(src_path)} -> {os.path.basename(dst_wav)}: {exc}")
        if os.path.exists(tmp_wav):
            try:
                os.remove(tmp_wav)
            except Exception:
                pass
        return False


def main():
    os.makedirs(AUDIO_OUT_1, exist_ok=True)
    os.makedirs(AUDIO_OUT_2, exist_ok=True)

    # Mapeo curado 1:1 (cero errores de coincidencia!) sobre los 159 archivos reales descargados
    exact_map = [
        # --- ARMAS DE FUEGO (Q009 Real FPS Weapons + 100 CC0 SFX) ---
        ("SFX_Gun_Pistol",        "oga_q009_wpns", "pistol.ogg",                AUDIO_OUT_1, 0.90, 1.2, 1.00),
        ("SFX_Gunshot_Pistol",    "oga_q009_wpns", "pistol2.ogg",               AUDIO_OUT_1, 0.88, 1.2, 1.04),
        ("SFX_Gun_HeavyPistol",   "oga_q009_wpns", "pistol3.ogg",               AUDIO_OUT_1, 0.92, 1.4, 0.84),
        ("SFX_Gun_Deagle",        "oga_q009_wpns", "pistol3.ogg",               AUDIO_OUT_1, 0.94, 1.5, 0.74),
        ("SFX_Gun_Revolver",      "oga_q009_wpns", "pistol2.ogg",               AUDIO_OUT_1, 0.92, 1.4, 0.80),
        ("SFX_Gun_Shotgun",       "oga_q009_wpns", "shotgun.ogg",               AUDIO_OUT_1, 0.95, 1.6, 1.00),
        ("SFX_Gun_DoubleBarrel",  "oga_q009_wpns", "shotgun2.ogg",              AUDIO_OUT_1, 0.96, 1.8, 0.84),
        ("SFX_Gun_CombatShotgun", "oga_q009_wpns", "shotgun3.ogg",              AUDIO_OUT_1, 0.94, 1.5, 1.06),
        ("SFX_Gun_AA12",          "oga_q009_wpns", "shotgun3.ogg",              AUDIO_OUT_1, 0.92, 1.2, 1.16),
        ("SFX_Gun_SawedOff",      "oga_q009_wpns", "shotgun2.ogg",              AUDIO_OUT_1, 0.95, 1.6, 0.94),
        ("SFX_Gun_Rifle",         "oga_q009_wpns", "rifle.ogg",                 AUDIO_OUT_1, 0.90, 1.3, 1.00),
        ("SFX_Gun_AK47",          "oga_q009_wpns", "rifle2.ogg",                AUDIO_OUT_1, 0.92, 1.4, 0.92),
        ("SFX_Gun_SCAR",          "oga_q009_wpns", "rifle3.ogg",                AUDIO_OUT_1, 0.92, 1.4, 0.86),
        ("SFX_Gun_BurstRifle",    "oga_q009_wpns", "rifle.ogg",                 AUDIO_OUT_1, 0.88, 1.2, 1.08),
        ("SFX_Gun_Carbine",       "oga_q009_wpns", "rifle2.ogg",                AUDIO_OUT_1, 0.88, 1.2, 1.12),
        ("SFX_Gun_SMG",           "oga_q009_wpns", "minigun.ogg",               AUDIO_OUT_1, 0.86, 0.9, 1.20),
        ("SFX_Gun_MP7",           "oga_q009_wpns", "minigun2.ogg",              AUDIO_OUT_1, 0.86, 0.9, 1.28),
        ("SFX_Gun_PDW",           "oga_q009_wpns", "minigun3.ogg",              AUDIO_OUT_1, 0.86, 0.9, 1.16),
        ("SFX_Gun_Vector",        "oga_q009_wpns", "pistol.ogg",                AUDIO_OUT_1, 0.85, 0.8, 1.36),
        ("SFX_Gun_LMG",           "oga_q009_wpns", "minigun.ogg",               AUDIO_OUT_1, 0.92, 1.3, 0.84),
        ("SFX_Gun_Minigun",       "oga_q009_wpns", "minigun2.ogg",              AUDIO_OUT_1, 0.90, 0.9, 1.05),
        ("SFX_Gun_Sniper",        "oga_q009_wpns", "rifle3.ogg",                AUDIO_OUT_1, 0.95, 1.8, 0.72),
        ("SFX_Gun_HeavySniper",   "oga_q009_wpns", "shotgun.ogg",               AUDIO_OUT_1, 0.96, 2.0, 0.66),
        ("SFX_Gunshot_Heavy",     "oga_q009_wpns", "shotgun.ogg",               AUDIO_OUT_1, 0.94, 1.6, 0.78),
        ("SFX_Gun_Crossbow",      "oga_100cc0",    "spring_03.ogg",             AUDIO_OUT_1, 0.88, 0.8, 1.28),
        ("SFX_Gun_Launcher",      "oga_q009_wpns", "glauncher.ogg",             AUDIO_OUT_1, 0.92, 1.5, 1.00),
        ("SFX_Gun_Rocket",        "oga_q009_wpns", "rlauncher.ogg",             AUDIO_OUT_1, 0.95, 1.8, 0.95),
        # --- ARMAS DE ENERGIA / PLASMA / RAILGUN / RAYGUN ---
        ("SFX_Gun_Plasma",        "oga_q009_wpns", "quaddamage_shoot.ogg",      AUDIO_OUT_1, 0.90, 1.2, 1.12),
        ("SFX_Gun_RayGun",        "oga_q009_wpns", "ren.ogg",                   AUDIO_OUT_1, 0.90, 1.1, 1.25),
        ("SFX_Gun_Railgun",       "oga_q009_wpns", "quaddamage_shoot.ogg",      AUDIO_OUT_1, 0.94, 1.6, 0.72),
        ("SFX_Gun_Gauss",         "oga_q009_wpns", "ren2.ogg",                  AUDIO_OUT_1, 0.90, 0.9, 1.02),
        # --- RECARGAS, CUCHILLO, EXPLOSIONES, PUERTAS, CAJA Y FORJA 3000 PTS ---
        ("SFX_Reload",            "oga_reloads",   "assaultriflereload1_0.wav", AUDIO_OUT_1, 0.88, 1.6, 1.00),
        ("SFX_Reload_Heavy",      "oga_reloads",   "shotguncock_0.wav",         AUDIO_OUT_1, 0.90, 1.4, 0.96),
        ("SFX_Reload_Energy",     "oga_q009_wpns", "quaddamage_out.ogg",        AUDIO_OUT_1, 0.86, 1.4, 1.12),
        ("SFX_Knife_Slash",       "oga_q009_wpns", "weapswitch.ogg",            AUDIO_OUT_1, 0.88, 0.7, 1.32),
        ("SFX_Explosion",         "oga_q009_wpns", "explosion.ogg",             AUDIO_OUT_1, 0.96, 2.4, 0.96),
        ("SFX_Barrel_Explode",    "oga_100cc0",    "explosion.ogg",             AUDIO_OUT_2, 0.96, 2.4, 0.90),
        ("SFX_Fat_Pop",           "oga_100cc0",    "splash_01.ogg",             AUDIO_OUT_2, 0.92, 1.2, 0.78),
        ("SFX_Door_Open",         "oga_100cc0",    "door_open.ogg",             AUDIO_OUT_1, 0.90, 2.0, 0.82),
        ("SFX_Footstep",          "oga_100cc0",    "wooden_02.ogg",             AUDIO_OUT_1, 0.68, 0.45, 0.92),
        ("SFX_HitMarker",         "oga_100cc0",    "hit_01.ogg",                AUDIO_OUT_1, 0.86, 0.28, 1.45),
        ("SFX_UI_Click",          "oga_100cc0",    "switch_01.ogg",             AUDIO_OUT_1, 0.80, 0.35, 1.12),
        ("SFX_Pickup",            "oga_100cc0",    "key_open_01.ogg",           AUDIO_OUT_1, 0.86, 0.9, 1.10),
        ("SFX_Pickup_Points",     "oga_100cc0",    "bell_01.ogg",               AUDIO_OUT_2, 0.86, 1.0, 1.24),
        ("SFX_Pickup_Heal",       "oga_100cc0",    "bell_02.ogg",               AUDIO_OUT_2, 0.86, 1.1, 1.08),
        ("SFX_Pickup_Shield",     "oga_100cc0",    "metal_04.ogg",              AUDIO_OUT_2, 0.88, 1.0, 1.15),
        ("SFX_Locker_Buy",        "oga_100cc0",    "wooded_box_open.ogg",       AUDIO_OUT_1, 0.90, 1.6, 1.00),
        ("SFX_Upgrade_Forge",     "oga_q009_wpns", "teleport.ogg",              AUDIO_OUT_2, 0.94, 2.4, 1.06),
        ("SFX_Horror_Creak",      "oga_100cc0",    "door_01.ogg",               AUDIO_OUT_1, 0.78, 2.0, 0.76),
        ("SFX_Shield_Break",      "oga_100cc0",    "glass_02.ogg",              AUDIO_OUT_1, 0.92, 1.3, 0.95),
        ("SFX_Player_Hurt",       "oga_100cc0",    "hit_02.ogg",                AUDIO_OUT_1, 0.88, 0.8, 0.85),
        # --- ZOMBIS Y JEFE FINAL OMEGA-09 (24 grabaciones reales CC0 de zombis/monstruos, CERO voces!) ---
        ("SFX_Enemy_Death",       "oga_zombies",   "zombie-10.wav",             AUDIO_OUT_1, 0.90, 1.8, 1.00),
        ("SFX_Boss_Roar",         "oga_zombies",   "zombie-16.wav",             AUDIO_OUT_1, 0.96, 2.4, 0.62),
        ("SFX_Boss_Awaken",       "oga_zombies",   "zombie-20.wav",             AUDIO_OUT_1, 0.95, 2.5, 0.56),
        ("SFX_Boss_Stagger",      "oga_zombies",   "zombie-14.wav",             AUDIO_OUT_1, 0.92, 1.8, 0.68),
        ("SFX_Boss_LaserCharge",  "oga_q009_wpns", "jumppad.ogg",               AUDIO_OUT_1, 0.90, 2.0, 0.76),
        ("SFX_Boss_LaserFire",    "oga_q009_wpns", "quaddamage_shoot.ogg",      AUDIO_OUT_1, 0.95, 2.0, 0.62),
        ("SFX_Boss_BombLaunch",   "oga_q009_wpns", "glauncher2.ogg",            AUDIO_OUT_1, 0.92, 1.4, 0.82),
    ]

    installed = []
    for sfx_name, tag, fname, out_dir, pk, mdur, pitch in exact_map:
        src_fp = os.path.join(EXTRACT_DIR, tag, fname)
        if not os.path.exists(src_fp):
            print(f"[MISSING SRC] {sfx_name}: {src_fp}")
            continue
        dst_wav = os.path.join(out_dir, f"{sfx_name}.wav")
        if _convert_to_ue5_wav(src_fp, dst_wav, target_peak=pk, max_dur_s=mdur, pitch_mul=pitch):
            installed.append({"sfx": sfx_name, "source": tag, "file": fname, "dst": dst_wav})
            print(f"[SFX Curado OK] {sfx_name}.wav <- [{tag}] {fname}")

    credits_lines = [
        "ZOMPICK - FREE OPEN-LICENSE AUDIO CREDITS (CC0 / CC-BY 3.0)",
        "=" * 62,
        "- OpenGameArt 'Zombies Sound Pack' by artisticdude (CC0 1.0 Public Domain)",
        "- OpenGameArt '100 CC0 SFX' by OwlishMedia (CC0 1.0 Public Domain)",
        "- OpenGameArt 'Q009's Weapon Sounds' by Q009 (CC-BY 3.0)",
        "- OpenGameArt 'Gun Reload Sounds' (CC0 / CC-BY)",
        f"Total curated real 44.1kHz WAV SFX installed: {len(installed)}/{len(exact_map)}",
    ]
    with open(os.path.join(PROJECT_DIR, "CREDITS_AUDIO.txt"), "w", encoding="utf-8") as cf:
        cf.write("\n".join(credits_lines) + "\n")

    with open(os.path.join(DL_DIR, "step28_audio_manifest.json"), "w", encoding="utf-8") as mf:
        json.dump({"installed": installed}, mf, indent=2)

    print(f"=== AUDIO REAL CURADO COMPLETO: {len(installed)}/{len(exact_map)} WAVs 44.1kHz instalados ===")


if __name__ == "__main__":
    main()
