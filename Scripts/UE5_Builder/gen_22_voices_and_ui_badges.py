# -*- coding: utf-8 -*-
"""
gen_22_voices_and_ui_badges.py
Genera:
1. Voces de locutor estilo Arcade-Zombies procesadas con DSP (pitch grave + sub-octava + radio/reverb de bunker):
   - SFX_Voice_MaxAmmo.wav   ("MAX AMMO!")
   - SFX_Voice_FinalBoss.wav ("WARNING... FINAL BOSS!")
   - SFX_Voice_DoublePts.wav ("BONUS POINTS!")
2. Efectos de sonido distintivos de alta claridad para cada Plus / Power-Up y Barriles Explosivos:
   - SFX_Pickup_Points.wav   (Campanilla metalica dorada 'TING!' cristalina)
   - SFX_Pickup_Shield.wav   (Activacion energetica hexagonal sci-fi)
   - SFX_Pickup_Heal.wav     (Acorde vital de bio-regeneracion medica)
   - SFX_Barrel_Explode.wav  (Estallido pesado de barril de combustible)
3. Iconos / Emblemas RGBA 512x512 de alta definicion para notificaciones visuales del HUD:
   - T_UI_Badge_MaxAmmo.png  (Emblema dorado de balas / municion maxima)
   - T_UI_Badge_Heal.png     (Emblema esmeralda de curacion vital)
   - T_UI_Badge_Shield.png   (Emblema cian de escudo reactivo)
   - T_UI_Badge_Points.png   (Moneda / estrella dorada de puntos extra)
   - T_UI_Badge_FinalBoss.png (Emblema carmesi de peligro extremo / Jefe Final)
"""
import os
import sys
import wave
import math
import subprocess
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
AUDIO_DIR = os.path.join(PROJECT_DIR, "Scripts", "Audio_Builder", "out")
TEX_DIR = os.path.join(PROJECT_DIR, "Scripts", "Texture_Builder", "out")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import audio_v3 as av3

SR = 44100


def _read_any_wav_mono_44k(path):
    with wave.open(path, "rb") as wf:
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        fr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif sw == 1:
        arr = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        arr = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    if nch > 1:
        arr = arr.reshape(-1, nch).mean(axis=1)
    if fr != SR and len(arr) > 4:
        new_len = int(round(len(arr) * (SR / float(fr))))
        x_old = np.linspace(0.0, 1.0, len(arr), dtype=np.float32)
        x_new = np.linspace(0.0, 1.0, new_len, dtype=np.float32)
        arr = np.interp(x_new, x_old, arr).astype(np.float32)
    return arr


def _pitch_resample(sig, factor):
    """factor < 1.0 hace la voz mas grave e imponente."""
    if len(sig) < 8:
        return sig
    new_len = max(8, int(round(len(sig) / factor)))
    x_old = np.linspace(0.0, 1.0, len(sig), dtype=np.float32)
    x_new = np.linspace(0.0, 1.0, new_len, dtype=np.float32)
    return np.interp(x_new, x_old, sig).astype(np.float32)


def _biquad_bandpass(x, f0, bw, sr=SR):
    """Resonador vocal de Klatt de 2do orden (polo conjugado exacto)."""
    r = math.exp(-math.pi * bw / sr)
    theta = 2.0 * math.pi * f0 / sr
    a1 = 2.0 * r * math.cos(theta)
    a2 = -(r * r)
    b0 = 1.0 - r
    y = np.zeros_like(x, dtype=np.float32)
    y1 = 0.0
    y2 = 0.0
    for i in range(len(x)):
        yn = b0 * float(x[i]) + a1 * y1 + a2 * y2
        y[i] = yn
        y2 = y1
        y1 = yn
    return y


def _klatt_phoneme_seg(dur_s, f0_start, f0_end, formants, voice_amp=1.0, fric_band=None, fric_amp=0.0, nasal=False, seed=7):
    """Genera un segmento fonetico realista combinando pulso glotal Rosenberg + formantes F1..F4 + friccion."""
    n = max(16, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(seed)

    # Fuente glotal rica en armonicos (diente de sierra suavizado + vibrato grave de locutor)
    f0_curve = np.linspace(f0_start, f0_end, n, dtype=np.float32) * (1.0 + 0.012 * np.sin(2.0 * np.pi * 5.5 * t))
    ph = np.cumsum(f0_curve / SR)
    cyc = ph - np.floor(ph)
    glot = np.where(cyc < 0.42, np.sin(np.pi * cyc / 0.42), -0.38 * np.exp(-(cyc - 0.42) * 7.5)).astype(np.float32)
    # Pre-enfasis glotal natural (+6dB/octava)
    glot_d = np.diff(glot, prepend=glot[0]) * 3.2 + glot * 0.45

    out = np.zeros(n, dtype=np.float32)
    if voice_amp > 0.01 and formants:
        # Soportar formantes fijos [(f1,bw1), ...] o diptongos [((f1a,f1b), bw1), ...]
        v_sig = np.zeros(n, dtype=np.float32)
        gains = [1.0, 0.72, 0.42, 0.22]
        for idx_f, (f_spec, bw) in enumerate(formants):
            g = gains[idx_f] if idx_f < len(gains) else 0.15
            if isinstance(f_spec, tuple):
                fa, fb = f_spec
                s_a = _biquad_bandpass(glot_d, fa, bw)
                s_b = _biquad_bandpass(glot_d, fb, bw)
                w_ab = np.clip(t / max(0.01, dur_s), 0.0, 1.0)
                v_sig += (s_a * (1.0 - w_ab) + s_b * w_ab) * g
            else:
                v_sig += _biquad_bandpass(glot_d, f_spec, bw) * g
        if nasal:
            v_sig = av3._fft_lowpass(v_sig, 1450.0, order=2.0) * 0.85
        out += v_sig * voice_amp

    if fric_band is not None and fric_amp > 0.01:
        nz = rng.normal(0.0, 1.0, n).astype(np.float32)
        out += av3._fft_bandpass(nz, fric_band[0], fric_band[1], order=2.5) * fric_amp

    # Envolvente suave anti-click en bordes del fonema
    fade = min(int(0.012 * SR), n // 4)
    if fade > 2:
        env = np.ones(n, dtype=np.float32)
        env[:fade] = np.linspace(0.15, 1.0, fade, dtype=np.float32)
        env[-fade:] = np.linspace(1.0, 0.15, fade, dtype=np.float32)
        out *= env
    return out


def _synth_klatt_phrase(phrase_key):
    """Sintetiza locuciones inteligibles e imponentes estilo Arcade-Zombies ('MAX AMMO!', 'FINAL BOSS!', 'BONUS POINTS!')."""
    if phrase_key == "MAX_AMMO":
        # M - AE - K - S  ...  AE - M - OW !
        segs = [
            _klatt_phoneme_seg(0.085, 108, 114, [(280, 70), (980, 110), (2200, 160)], voice_amp=0.75, nasal=True, seed=1),
            _klatt_phoneme_seg(0.195, 118, 106, [(740, 80), (1680, 110), (2450, 150), (3300, 220)], voice_amp=1.25, seed=2),
            _klatt_phoneme_seg(0.035, 100, 100, [], voice_amp=0.0, seed=3),
            _klatt_phoneme_seg(0.042, 100, 100, [], voice_amp=0.0, fric_band=(1400, 3600), fric_amp=0.75, seed=4),
            _klatt_phoneme_seg(0.115, 100, 100, [], voice_amp=0.0, fric_band=(4200, 8800), fric_amp=0.82, seed=5),
            _klatt_phoneme_seg(0.045, 100, 100, [], voice_amp=0.0, seed=6),
            _klatt_phoneme_seg(0.185, 122, 110, [(750, 80), (1660, 110), (2420, 150), (3300, 220)], voice_amp=1.28, seed=7),
            _klatt_phoneme_seg(0.090, 108, 100, [(280, 70), (960, 110), (2200, 160)], voice_amp=0.82, nasal=True, seed=8),
            _klatt_phoneme_seg(0.320, 104,  76, [((540, 360), 75), ((980, 700), 105), (2350, 150)], voice_amp=1.25, seed=9),
        ]
    elif phrase_key == "FINAL_BOSS":
        # F - AY - N - AH - L  ...  B - AO - S !
        segs = [
            _klatt_phoneme_seg(0.095, 105, 105, [], voice_amp=0.0, fric_band=(1700, 7200), fric_amp=0.55, seed=11),
            _klatt_phoneme_seg(0.220, 118, 108, [((760, 420), 80), ((1220, 2020), 110), (2550, 160)], voice_amp=1.25, seed=12),
            _klatt_phoneme_seg(0.075, 106, 102, [(290, 70), (1580, 110), (2450, 160)], voice_amp=0.78, nasal=True, seed=13),
            _klatt_phoneme_seg(0.085, 102,  96, [(520, 80), (1180, 110), (2400, 160)], voice_amp=0.95, seed=14),
            _klatt_phoneme_seg(0.095,  96,  90, [(360, 75), (960, 110), (2580, 160)], voice_amp=0.88, seed=15),
            _klatt_phoneme_seg(0.055,  90,  90, [], voice_amp=0.0, seed=16),
            _klatt_phoneme_seg(0.045,  98, 104, [(220, 65), (820, 110)], voice_amp=0.55, fric_band=(400, 1800), fric_amp=0.45, seed=17),
            _klatt_phoneme_seg(0.280, 112,  74, [(560, 78), (860, 105), (2400, 155), (3250, 220)], voice_amp=1.32, seed=18),
            _klatt_phoneme_seg(0.185,  74,  74, [], voice_amp=0.0, fric_band=(3800, 8600), fric_amp=0.85, seed=19),
        ]
    else:
        # B - OW - N - AH - S !
        segs = [
            _klatt_phoneme_seg(0.045, 108, 112, [(240, 65), (850, 110)], voice_amp=0.55, fric_band=(450, 1900), fric_amp=0.42, seed=21),
            _klatt_phoneme_seg(0.200, 118, 106, [((520, 380), 75), ((960, 740), 105), (2380, 150)], voice_amp=1.22, seed=22),
            _klatt_phoneme_seg(0.075, 104, 100, [(290, 70), (1540, 110), (2420, 160)], voice_amp=0.78, nasal=True, seed=23),
            _klatt_phoneme_seg(0.110, 100,  88, [(530, 80), (1220, 110), (2400, 160)], voice_amp=1.02, seed=24),
            _klatt_phoneme_seg(0.150,  88,  88, [], voice_amp=0.0, fric_band=(4000, 8600), fric_amp=0.80, seed=25),
        ]
    raw_v = np.concatenate(segs)
    pk = max(1e-5, float(np.max(np.abs(raw_v))))
    raw_v = (raw_v / pk) * 0.85
    # Capa sub-armonica demoniaca + saturacion calida de radio militar + reverb de bunker!
    sub_v = _pitch_resample(raw_v, 0.75)
    L = max(len(raw_v), len(sub_v))
    mix = np.zeros(L, dtype=np.float32)
    mix[:len(raw_v)] += raw_v * 1.15
    mix[:len(sub_v)] += av3._fft_lowpass(sub_v, 850.0, order=2.0) * 0.36
    mix = np.tanh(mix * 1.55).astype(np.float32)
    return av3._diffuse_bunker_reverb(mix, seed=77, tail_s=0.40, wet_mix=0.36, decay_rate=6.8, lpf_hz=2800.0)


def _synth_announcer_voice(phrase, out_wav, pitch_factor=0.80, add_dread_horn=False, add_ammo_rack=False):
    os.makedirs(os.path.dirname(out_wav), exist_ok=True)
    pkey = "MAX_AMMO" if "Ammo" in phrase else ("FINAL_BOSS" if "Boss" in phrase else "BONUS")
    voiced = _synth_klatt_phrase(pkey)

    if add_ammo_rack:
        # Clack metalico de cerrojo/cargador justo al inicio de "MAX AMMO!"
        rng = np.random.default_rng(404)
        pre_n = int(0.16 * SR)
        tp = np.arange(pre_n, dtype=np.float32) / SR
        clack1 = av3._fft_bandpass(rng.normal(0, 1, pre_n).astype(np.float32), 1400.0, 6500.0) * np.exp(-tp * 55.0) * 0.85
        clack2 = np.roll(av3._fft_bandpass(rng.normal(0, 1, pre_n).astype(np.float32), 2200.0, 7800.0) * np.exp(-tp * 65.0) * 0.90, int(0.075 * SR))
        chime = (np.sin(2 * np.pi * 880.0 * tp) + 0.5 * np.sin(2 * np.pi * 1318.5 * tp)) * np.exp(-tp * 14.0) * 0.35
        full = np.concatenate([clack1 + clack2 + chime, voiced])
    elif add_dread_horn:
        # Cuerno grave apocaliptico de terror bajo "FINAL BOSS!"
        L = len(voiced) + int(0.35 * SR)
        th = np.arange(L, dtype=np.float32) / SR
        env_h = np.minimum(1.0, th / 0.08) * np.exp(-np.maximum(0.0, th - 0.55) * 2.2)
        horn = (
            np.sin(2 * np.pi * 55.0 * th) * 0.65
            + np.sin(2 * np.pi * 110.0 * th + 0.4 * np.sin(2 * np.pi * 55.0 * th)) * 0.48
            + np.sin(2 * np.pi * 164.8 * th) * 0.25
        ) * env_h * 0.55
        full = horn.copy()
        off = int(0.14 * SR)
        full[off:off + len(voiced)] += voiced * 1.15
    else:
        full = voiced

    av3._write_wav(out_wav, av3._soft_limit(full, thresh=0.80, ratio=3.2))


def _generate_pickup_and_hazard_sfx():
    os.makedirs(AUDIO_DIR, exist_ok=True)
    rng = np.random.default_rng(2026)

    # 1. SFX_Pickup_Points.wav — "TING!" cristalino de moneda/oro (ataque metalico brillante + cola armonica)
    n_pt = int(SR * 0.55)
    t = np.arange(n_pt, dtype=np.float32) / SR
    atk = 1.0 - np.exp(-t * 4500.0)
    ting1 = (
        np.sin(2 * np.pi * 2093.0 * t) * np.exp(-t * 9.5) * 0.55
        + np.sin(2 * np.pi * 3136.0 * t) * np.exp(-t * 12.0) * 0.48
        + np.sin(2 * np.pi * 4186.0 * t) * np.exp(-t * 16.0) * 0.30
        + np.sin(2 * np.pi * 6272.0 * t) * np.exp(-t * 28.0) * 0.18
    ) * atk
    # Segundo micro-ting a los 65ms (efecto doble moneda clasico super satisfactorio!)
    t2 = np.maximum(0.0, t - 0.068)
    m2 = (t >= 0.068).astype(np.float32)
    ting2 = (
        np.sin(2 * np.pi * 2637.0 * t2) * np.exp(-t2 * 8.0) * 0.62
        + np.sin(2 * np.pi * 3951.0 * t2) * np.exp(-t2 * 11.0) * 0.42
        + np.sin(2 * np.pi * 5274.0 * t2) * np.exp(-t2 * 18.0) * 0.24
    ) * m2
    av3._write_wav(os.path.join(AUDIO_DIR, "SFX_Pickup_Points.wav"), ting1 + ting2)

    # 2. SFX_Pickup_Shield.wav — Barrera Matrix Cian desplegandose (sweep ascendente + pulso cristalino)
    n_sh = int(SR * 0.68)
    ts = np.arange(n_sh, dtype=np.float32) / SR
    f_sw = 180.0 + 740.0 * (1.0 - np.exp(-ts * 7.5))
    ph_s = 2 * np.pi * np.cumsum(f_sw) / SR
    sh_sig = (
        np.sin(ph_s) * 0.55
        + np.sin(ph_s * 1.5) * 0.35
        + np.sin(2 * np.pi * 1568.0 * ts) * np.exp(-np.maximum(0.0, ts - 0.12) * 8.5) * (ts >= 0.12) * 0.38
    ) * np.minimum(1.0, ts / 0.015) * np.exp(-ts * 4.2)
    av3._write_wav(os.path.join(AUDIO_DIR, "SFX_Pickup_Shield.wav"), av3._diffuse_bunker_reverb(sh_sig, seed=31, tail_s=0.25, wet_mix=0.25))

    # 3. SFX_Pickup_Heal.wav — Bio-regeneracion medica calida (arpegio vital ascendente + latido suave)
    n_hl = int(SR * 0.72)
    th = np.arange(n_hl, dtype=np.float32) / SR
    heal_sig = np.zeros(n_hl, dtype=np.float32)
    for delay_s, freq_h, amp_h in ((0.00, 523.25, 0.45), (0.07, 659.25, 0.45), (0.14, 783.99, 0.48), (0.22, 1046.50, 0.56)):
        td = np.maximum(0.0, th - delay_s)
        mk = (th >= delay_s).astype(np.float32)
        heal_sig += (np.sin(2 * np.pi * freq_h * td) + 0.35 * np.sin(2 * np.pi * freq_h * 2.0 * td)) * np.exp(-td * 6.5) * mk * amp_h
    pulse_sub = np.sin(2 * np.pi * 92.0 * th) * np.exp(-th * 11.0) * 0.40
    av3._write_wav(os.path.join(AUDIO_DIR, "SFX_Pickup_Heal.wav"), av3._diffuse_bunker_reverb(heal_sig + pulse_sub, seed=42, tail_s=0.28, wet_mix=0.28))

    # 4. SFX_Barrel_Explode.wav — Estallido contundente de barril explosivo con resonancia metalica!
    barrel_boom = av3._gunshot_synth(
        seed=88, dur_s=0.95, sub_hi=145.0, sub_lo=28.0,
        crack_band=(120.0, 1800.0), hiss_band=(1400.0, 6800.0),
        decay_punch=7.5, decay_crack=6.2, drive=1.65, tail_mix=0.58,
        tail_s=0.72, tail_decay=4.8, barrel_ms=4.6,
        action_events=[(0.06, 0.45, 650.0, 2900.0, 22.0)],
    )
    av3._write_wav(os.path.join(AUDIO_DIR, "SFX_Barrel_Explode.wav"), barrel_boom)

    # 5. Voces reales procesadas con DSP!
    _synth_announcer_voice("Max Ammo!", os.path.join(AUDIO_DIR, "SFX_Voice_MaxAmmo.wav"), pitch_factor=0.80, add_ammo_rack=True)
    _synth_announcer_voice("Warning! Final Boss!", os.path.join(AUDIO_DIR, "SFX_Voice_FinalBoss.wav"), pitch_factor=0.75, add_dread_horn=True)
    _synth_announcer_voice("Bonus Points!", os.path.join(AUDIO_DIR, "SFX_Voice_DoublePts.wav"), pitch_factor=0.82)


def _save_rgba_png_via_zlib(filepath, rgba_uint8):
    """Guarda un array HxWx4 uint8 como PNG RGBA limpio usando solo libreria estandar (struct + zlib)."""
    import struct
    import zlib
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    h, w, _ = rgba_uint8.shape
    raw_rows = b"".join(b"\x00" + rgba_uint8[y].tobytes() for y in range(h))

    def _chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png_bytes = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(raw_rows, 6)) + _chunk(b"IEND", b"")
    with open(filepath, "wb") as f:
        f.write(png_bytes)


def _generate_hud_badges_512():
    os.makedirs(TEX_DIR, exist_ok=True)
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cx = cy = (S - 1) * 0.5
    nx = (xx - cx) / (S * 0.5)
    ny = (yy - cy) / (S * 0.5)
    rr = np.hypot(nx, ny)
    ang = np.arctan2(ny, nx)

    def _base_medallion(rim_rgb, bg_rgb, glow_rgb):
        img = np.zeros((S, S, 4), dtype=np.float32)
        # Halo exterior suave
        halo = np.clip((0.96 - rr) / 0.24, 0.0, 1.0) ** 2 * 0.65
        for c in range(3):
            img[:, :, c] = glow_rgb[c] * halo
        img[:, :, 3] = halo

        # Escudo octogonal / circular biselado
        oct_r = np.cos(np.pi / 8.0) / np.maximum(1e-4, np.cos(((ang + np.pi / 8.0) % (np.pi / 4.0)) - np.pi / 8.0))
        d_oct = rr / oct_r
        inside = d_oct <= 0.78
        rim = (d_oct > 0.66) & (d_oct <= 0.78)
        bevel = 0.75 + 0.35 * (-nx * 0.6 - ny * 0.8)
        for c in range(3):
            img[:, :, c] = np.where(inside, bg_rgb[c] * (1.15 - 0.45 * d_oct), img[:, :, c])
            img[:, :, c] = np.where(rim, np.clip(rim_rgb[c] * bevel, 0.0, 1.0), img[:, :, c])
        img[:, :, 3] = np.where(inside, 0.96, img[:, :, 3])
        return img

    # 1. T_UI_Badge_MaxAmmo.png — 3 Cartuchos de Laton / Cobre brillantes en abanico sobre escudo dorado!
    b_ammo = _base_medallion((1.0, 0.82, 0.22), (0.14, 0.10, 0.03), (1.0, 0.76, 0.14))
    for ox, rot_a in ((-0.20, -0.16), (0.0, 0.0), (0.20, 0.16)):
        ca, sa = math.cos(rot_a), math.sin(rot_a)
        ux = (nx - ox) * ca + ny * sa
        uy = -(nx - ox) * sa + ny * ca
        case_m = (np.abs(ux) <= 0.068) & (uy >= -0.06) & (uy <= 0.34)
        rim_b = (np.abs(ux) <= 0.076) & (uy > 0.31) & (uy <= 0.355)
        neck_m = (np.abs(ux) <= 0.052) & (uy >= -0.15) & (uy < -0.06)
        tip_w = np.maximum(0.0, 0.052 * (1.0 - np.maximum(0.0, (-0.15 - uy) / 0.22) ** 1.35))
        tip_m = (uy >= -0.37) & (uy < -0.15) & (np.abs(ux) <= tip_w)
        cyl_shade = np.clip(1.12 - 9.5 * (ux ** 2), 0.45, 1.15)
        for c, br_c, cp_c in ((0, 1.00, 0.98), (1, 0.80, 0.52), (2, 0.24, 0.22)):
            b_ammo[:, :, c] = np.where(case_m | rim_b | neck_m, np.clip(br_c * cyl_shade, 0.0, 1.0), b_ammo[:, :, c])
            b_ammo[:, :, c] = np.where(tip_m, np.clip(cp_c * cyl_shade, 0.0, 1.0), b_ammo[:, :, c])
        b_ammo[:, :, 3] = np.where(case_m | rim_b | neck_m | tip_m, 1.0, b_ammo[:, :, 3])
    _save_rgba_png_via_zlib(os.path.join(TEX_DIR, "T_UI_Badge_MaxAmmo.png"), (np.clip(b_ammo, 0.0, 1.0) * 255).astype(np.uint8))

    # 2. T_UI_Badge_Heal.png — Cruz Bio-Medica Esmeralda Luminosa!
    b_heal = _base_medallion((0.25, 1.0, 0.55), (0.03, 0.15, 0.08), (0.15, 1.0, 0.45))
    cross = ((np.abs(nx) <= 0.14) & (np.abs(ny) <= 0.40)) | ((np.abs(ny) <= 0.14) & (np.abs(nx) <= 0.40))
    inner_c = ((np.abs(nx) <= 0.09) & (np.abs(ny) <= 0.35)) | ((np.abs(ny) <= 0.09) & (np.abs(nx) <= 0.35))
    for c, col_o, col_i in ((0, 0.20, 0.72), (1, 0.96, 1.00), (2, 0.48, 0.82)):
        b_heal[:, :, c] = np.where(cross, col_o, b_heal[:, :, c])
        b_heal[:, :, c] = np.where(inner_c, col_i, b_heal[:, :, c])
    b_heal[:, :, 3] = np.where(cross, 1.0, b_heal[:, :, 3])
    _save_rgba_png_via_zlib(os.path.join(TEX_DIR, "T_UI_Badge_Heal.png"), (np.clip(b_heal, 0.0, 1.0) * 255).astype(np.uint8))

    # 3. T_UI_Badge_Shield.png — Escudo Hexagonal Cian Reactivo!
    b_sh = _base_medallion((0.25, 0.88, 1.0), (0.03, 0.10, 0.18), (0.15, 0.82, 1.0))
    sh_shape = (ny >= -0.36) & (ny <= 0.40) & (np.abs(nx) <= np.where(ny < 0.04, 0.32, np.maximum(0.0, 0.32 * (1.0 - (ny - 0.04) / 0.38))))
    sh_core = (ny >= -0.26) & (ny <= 0.28) & (np.abs(nx) <= np.where(ny < 0.02, 0.21, np.maximum(0.0, 0.21 * (1.0 - (ny - 0.02) / 0.28))))
    for c, co, ci in ((0, 0.18, 0.68), (1, 0.82, 0.96), (2, 1.00, 1.00)):
        b_sh[:, :, c] = np.where(sh_shape, co, b_sh[:, :, c])
        b_sh[:, :, c] = np.where(sh_core, ci, b_sh[:, :, c])
    _save_rgba_png_via_zlib(os.path.join(TEX_DIR, "T_UI_Badge_Shield.png"), (np.clip(b_sh, 0.0, 1.0) * 255).astype(np.uint8))

    # 4. T_UI_Badge_Points.png — Estrella / Moneda Dorada Brillante!
    b_pt = _base_medallion((1.0, 0.86, 0.24), (0.16, 0.11, 0.02), (1.0, 0.82, 0.18))
    star_r = 0.25 + 0.13 * np.cos(ang * 5.0 - np.pi * 0.5)
    star_m = rr <= star_r
    for c, cv in enumerate((1.0, 0.88, 0.28)):
        b_pt[:, :, c] = np.where(star_m, np.clip(cv * (1.15 - 0.5 * rr), 0.0, 1.0), b_pt[:, :, c])
    _save_rgba_png_via_zlib(os.path.join(TEX_DIR, "T_UI_Badge_Points.png"), (np.clip(b_pt, 0.0, 1.0) * 255).astype(np.uint8))

    # 5. T_UI_Badge_FinalBoss.png — Calavera / Nucleo Omega Carmesi de Peligro Mortal!
    b_bs = _base_medallion((1.0, 0.18, 0.14), (0.16, 0.02, 0.02), (1.0, 0.12, 0.08))
    cranium = (np.hypot(nx * 1.1, (ny + 0.08) * 1.05) <= 0.31)
    jaw = (np.abs(nx) <= 0.16) & (ny >= 0.08) & (ny <= 0.30)
    eye_l = np.hypot(nx + 0.11, ny + 0.06) <= 0.075
    eye_r = np.hypot(nx - 0.11, ny + 0.06) <= 0.075
    nose_h = (np.abs(nx) <= 0.038) & (ny >= 0.02) & (ny <= 0.11)
    teeth_g = (ny >= 0.18) & (ny <= 0.28) & ((np.abs(nx * 24.0) % 1.0) < 0.32) & (np.abs(nx) <= 0.14)
    skull = (cranium | jaw) & ~(eye_l | eye_r | nose_h | teeth_g)
    for c, sc_v, ey_v in ((0, 0.96, 1.0), (1, 0.90, 0.22), (2, 0.86, 0.10)):
        b_bs[:, :, c] = np.where(skull, sc_v, b_bs[:, :, c])
        b_bs[:, :, c] = np.where(eye_l | eye_r, ey_v, b_bs[:, :, c])
    _save_rgba_png_via_zlib(os.path.join(TEX_DIR, "T_UI_Badge_FinalBoss.png"), (np.clip(b_bs, 0.0, 1.0) * 255).astype(np.uint8))


def main():
    _generate_pickup_and_hazard_sfx()
    _generate_hud_badges_512()
    print("=== VOCES ANNOUNCER, SFX DE PLUS Y 5 EMBLEMAS HUD 512x512 GENERADOS EXITOSAMENTE ===")


if __name__ == "__main__":
    main()
