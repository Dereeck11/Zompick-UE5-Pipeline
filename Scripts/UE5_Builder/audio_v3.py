# -*- coding: utf-8 -*-
"""
audio_v3.py
Sintetizador balistico DSP de alta definicion (44100 Hz, PCM 16-bit) para Zompick:
- Filtrado espectral limpio por FFT (pendiente nitida, sin zumbidos sinteticos)
- Onda N supersonica de boca de canon + resonancia metalica de tubo/recamara
- Compresion suave de transitorios (preserva golpe real sin saturacion cuadrada)
- Convolucion difusa multi-tap de bunker en hormigon + mecanismo metalico real (cerrojo/bomba/corredera)
- Pistas cinematicas de derrota (SFX_GameOver) y victoria (SFX_Victory)
"""
import os
import wave
import numpy as np

SAMPLE_RATE = 44100


def _write_wav(filepath, samples):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    peak = float(np.max(np.abs(samples))) if len(samples) > 0 else 1.0
    if peak > 1e-6:
        # Normaliza limpio con margen para mantener dinamica realista
        samples = samples * min(1.0, 0.94 / max(peak, 0.94))
    pcm = np.clip(samples * 32767.0, -32768.0, 32767.0).astype("<i2")
    with wave.open(filepath, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def _fft_bandpass(x, low_hz, high_hz, order=2.0):
    n = len(x)
    if n == 0:
        return x
    freqs = np.fft.rfftfreq(n, 1.0 / SAMPLE_RATE)
    spec = np.fft.rfft(x)
    lo = max(15.0, float(low_hz))
    hi = min(SAMPLE_RATE * 0.48, float(high_hz))
    hp = 1.0 / np.sqrt(1.0 + (lo / np.maximum(freqs, 1.0)) ** (2.0 * order))
    lp = 1.0 / np.sqrt(1.0 + (freqs / hi) ** (2.0 * order))
    return np.fft.irfft(spec * hp * lp, n=n).astype(np.float32)


def _fft_lowpass(x, cutoff_hz, order=2.0):
    n = len(x)
    if n == 0:
        return x
    freqs = np.fft.rfftfreq(n, 1.0 / SAMPLE_RATE)
    spec = np.fft.rfft(x)
    lp = 1.0 / np.sqrt(1.0 + (freqs / max(40.0, float(cutoff_hz))) ** (2.0 * order))
    return np.fft.irfft(spec * lp, n=n).astype(np.float32)


def _soft_limit(x, thresh=0.72, ratio=3.5):
    """Limitador suave de rodilla blanda para conservar pegada sin sonar a onda cuadrada."""
    ax = np.abs(x)
    over = np.maximum(0.0, ax - thresh)
    shaped = np.where(ax > thresh, np.sign(x) * (thresh + np.tanh(over * ratio) * (1.0 - thresh)), x)
    return shaped.astype(np.float32)


def _diffuse_bunker_reverb(sig, seed=99, tail_s=0.38, wet_mix=0.34, decay_rate=9.5, lpf_hz=1750.0):
    rng = np.random.default_rng(seed)
    sr = SAMPLE_RATE
    ir_len = int(sr * tail_s)
    t_ir = np.arange(ir_len, dtype=np.float32) / sr
    # Respuesta impulsional de bunker: reflexiones tempranas discretas + cola difusa gris
    ir = rng.normal(0.0, 1.0, ir_len).astype(np.float32) * np.exp(-t_ir * decay_rate)
    ir[:int(sr * 0.008)] = 0.0
    # Ecos tempranos de paredes de concreto
    for ms, g in ((9.5, 0.75), (16.2, 0.55), (27.4, 0.42), (41.0, 0.30), (63.5, 0.18), (98.0, 0.10)):
        idx = int(sr * ms / 1000.0)
        if idx < ir_len:
            ir[idx] += g
    ir = _fft_lowpass(ir, lpf_hz, order=1.5)
    norm = float(np.sqrt(np.sum(ir * ir)) + 1e-6)
    ir = ir / max(norm * 0.75, 1e-6)

    n_conv = len(sig) + ir_len
    n_fft = 1 << int(np.ceil(np.log2(max(n_conv, 2))))
    wet = np.fft.irfft(np.fft.rfft(sig, n=n_fft) * np.fft.rfft(ir, n=n_fft), n=n_fft)[:n_conv].astype(np.float32)
    dry = np.pad(sig, (0, ir_len))
    return (dry + wet * wet_mix).astype(np.float32)


def _gunshot_synth(seed, dur_s, sub_hi, sub_lo, crack_band, hiss_band, decay_punch, decay_crack, drive, tail_mix,
                   tail_s=0.36, tail_decay=10.5, barrel_ms=1.8, action_events=None):
    rng = np.random.default_rng(seed)
    sr = SAMPLE_RATE
    n = int(sr * dur_s)
    t = np.arange(n, dtype=np.float32) / sr

    # 1. Impulso N-wave balistico real (0..3 ms) - ataque seco instantaneo
    attack = (1.0 - np.exp(-t * 14000.0))
    nwave = np.where(t < 0.0012, 1.0 - (t / 0.0006), -np.exp(-(t - 0.0012) * 1600.0) * 0.55)
    nwave *= np.exp(-t * 1100.0)

    # 2. Presion sub-grave en el pecho (golpe de polvora y expansion)
    freq_sw = sub_lo + (sub_hi - sub_lo) * np.exp(-t * 115.0)
    ph = 2.0 * np.pi * np.cumsum(freq_sw) / sr
    chest = np.sin(ph) * attack * np.exp(-t * decay_punch)

    # 3. Estallido de polvora en 3 bandas espectrales limpias
    n1 = rng.normal(0.0, 1.0, n).astype(np.float32)
    n2 = rng.normal(0.0, 1.0, n).astype(np.float32)
    low_boom = _fft_bandpass(n1, 75.0, 360.0, order=2.0) * attack * np.exp(-t * (decay_crack * 0.65))
    mid_crack = _fft_bandpass(n1, crack_band[0], crack_band[1], order=2.5) * attack * np.exp(-t * decay_crack)
    air_snap = _fft_bandpass(n2, hiss_band[0], hiss_band[1], order=2.0) * attack * np.exp(-t * (decay_crack * 1.85))

    dry_blast = nwave * 0.72 + chest * 0.92 + low_boom * 1.15 + mid_crack * 1.35 + air_snap * 0.85

    # 4. Micro-resonancia metalica de canon/recamara (filtro peine corto realista)
    d_idx = max(8, int(sr * barrel_ms / 1000.0))
    if d_idx < n:
        comb = np.zeros_like(dry_blast)
        comb[d_idx:] = dry_blast[:-d_idx] * 0.30
        if d_idx * 2 < n:
            comb[d_idx * 2:] += dry_blast[:-d_idx * 2] * 0.14
        dry_blast += _fft_bandpass(comb, 450.0, 3800.0, order=1.5)

    # 5. Eventos mecanicos reales (corredera, cerrojo, cinta de balas, bomba escopeta)
    if action_events:
        for ev_t, ev_amp, ev_lo, ev_hi, ev_decay in action_events:
            m_mask = (t >= ev_t).astype(np.float32)
            et = np.maximum(0.0, t - ev_t)
            clack_n = _fft_bandpass(rng.normal(0.0, 1.0, n).astype(np.float32), ev_lo, ev_hi, order=2.0)
            dry_blast += clack_n * np.exp(-et * ev_decay) * m_mask * ev_amp

    shaped = _soft_limit(dry_blast * drive, thresh=0.72, ratio=2.8)
    with_room = _diffuse_bunker_reverb(shaped, seed=seed + 500, tail_s=tail_s, wet_mix=tail_mix, decay_rate=tail_decay)
    return _soft_limit(with_room * 0.92, thresh=0.86, ratio=3.5)


def generate_all_v3_audio(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    rng = np.random.default_rng(101)

    # 1. Armas de fuego realistas por calibre
    pistol = _gunshot_synth(11, 0.28, 225, 52, (620, 3400), (3200, 10500), 34.0, 29.0, 1.15, 0.30,
                            tail_s=0.30, tail_decay=11.0, barrel_ms=1.4,
                            action_events=[(0.036, 0.32, 2400, 6200, 135.0)])
    _write_wav(os.path.join(out_dir, "SFX_Gun_Pistol.wav"), pistol)
    _write_wav(os.path.join(out_dir, "SFX_Gunshot_Pistol.wav"), pistol)

    magnum = _gunshot_synth(12, 0.42, 195, 42, (380, 2900), (2600, 9500), 22.0, 18.0, 1.38, 0.42,
                            tail_s=0.45, tail_decay=7.5, barrel_ms=2.3,
                            action_events=[(0.058, 0.35, 1900, 5200, 95.0)])
    _write_wav(os.path.join(out_dir, "SFX_Gun_HeavyPistol.wav"), magnum)
    _write_wav(os.path.join(out_dir, "SFX_Gunshot_Heavy.wav"), magnum)

    _write_wav(os.path.join(out_dir, "SFX_Gun_SMG.wav"),
               _gunshot_synth(13, 0.22, 245, 64, (780, 4200), (3800, 11500), 38.0, 34.0, 1.12, 0.24,
                              tail_s=0.25, tail_decay=13.0, barrel_ms=1.2,
                              action_events=[(0.025, 0.30, 2800, 6800, 150.0)]))

    _write_wav(os.path.join(out_dir, "SFX_Gun_PDW.wav"),
               _gunshot_synth(14, 0.20, 280, 72, (980, 5200), (4500, 13000), 42.0, 38.0, 1.15, 0.22,
                              tail_s=0.22, tail_decay=14.0, barrel_ms=1.1,
                              action_events=[(0.020, 0.34, 3200, 7600, 165.0)]))

    _write_wav(os.path.join(out_dir, "SFX_Gun_Shotgun.wav"),
               _gunshot_synth(15, 0.50, 170, 34, (260, 2200), (2000, 8200), 17.5, 13.5, 1.45, 0.48,
                              tail_s=0.52, tail_decay=6.5, barrel_ms=3.1,
                              action_events=[(0.155, 0.38, 1300, 4200, 72.0), (0.245, 0.42, 1600, 4800, 82.0)]))

    _write_wav(os.path.join(out_dir, "SFX_Gun_DoubleBarrel.wav"),
               _gunshot_synth(16, 0.56, 155, 30, (210, 2000), (1800, 8800), 14.5, 11.5, 1.58, 0.54,
                              tail_s=0.62, tail_decay=5.6, barrel_ms=3.4,
                              action_events=[(0.045, 0.26, 800, 2400, 55.0)]))

    _write_wav(os.path.join(out_dir, "SFX_Gun_Rifle.wav"),
               _gunshot_synth(17, 0.34, 215, 48, (540, 4100), (3400, 12000), 27.0, 22.0, 1.28, 0.36,
                              tail_s=0.40, tail_decay=8.5, barrel_ms=1.9,
                              action_events=[(0.042, 0.36, 2600, 6800, 120.0)]))

    _write_wav(os.path.join(out_dir, "SFX_Gun_LMG.wav"),
               _gunshot_synth(18, 0.36, 195, 44, (440, 3500), (2800, 10500), 24.0, 19.5, 1.34, 0.35,
                              tail_s=0.38, tail_decay=8.8, barrel_ms=2.1,
                              action_events=[(0.022, 0.36, 3000, 7200, 110.0), (0.052, 0.28, 2200, 5800, 95.0)]))

    _write_wav(os.path.join(out_dir, "SFX_Gun_Sniper.wav"),
               _gunshot_synth(19, 0.65, 240, 36, (480, 4800), (3200, 13000), 18.0, 13.0, 1.50, 0.56,
                              tail_s=0.72, tail_decay=4.8, barrel_ms=2.8,
                              action_events=[(0.26, 0.42, 1800, 5600, 85.0), (0.37, 0.34, 2400, 6400, 105.0)]))

    # M79 Grenade Launcher: golpe hueco de tubo 40mm ("THOOMP")
    n_gl = int(SAMPLE_RATE * 0.42)
    t_gl = np.arange(n_gl, dtype=np.float32) / SAMPLE_RATE
    f_gl = 62.0 + 165.0 * np.exp(-t_gl * 36.0)
    ph_gl = 2.0 * np.pi * np.cumsum(f_gl) / SAMPLE_RATE
    gl_thump = (np.sin(ph_gl) + np.sin(ph_gl * 2.15) * 0.32) * (1.0 - np.exp(-t_gl * 2500.0)) * np.exp(-t_gl * 11.5)
    gl_puff = _fft_bandpass(rng.normal(0.0, 1.0, n_gl).astype(np.float32), 160.0, 1150.0) * np.exp(-t_gl * 14.0) * 0.72
    gl_latch = _fft_bandpass(rng.normal(0.0, 1.0, n_gl).astype(np.float32), 1800.0, 4800.0) * np.exp(-np.maximum(0.0, t_gl - 0.04) * 90.0) * (t_gl >= 0.04) * 0.25
    _write_wav(os.path.join(out_dir, "SFX_Gun_Launcher.wav"),
               _diffuse_bunker_reverb(_soft_limit(gl_thump * 0.95 + gl_puff + gl_latch, 0.75, 2.5), seed=41, tail_s=0.45, wet_mix=0.38))

    # 1b. 10 Nuevas Armas de la Caja
    _write_wav(os.path.join(out_dir, "SFX_Gun_Revolver.wav"),
               _gunshot_synth(21, 0.46, 205, 44, (410, 3400), (2800, 11200), 21.0, 17.5, 1.44, 0.46,
                              tail_s=0.52, tail_decay=6.8, barrel_ms=2.6,
                              action_events=[(0.065, 0.34, 2400, 6500, 110.0)]))

    _write_wav(os.path.join(out_dir, "SFX_Gun_Vector.wav"),
               _gunshot_synth(22, 0.19, 260, 74, (840, 4400), (3600, 11800), 46.0, 40.0, 1.10, 0.21,
                              tail_s=0.20, tail_decay=15.0, barrel_ms=1.0,
                              action_events=[(0.018, 0.32, 3400, 8200, 160.0)]))

    _write_wav(os.path.join(out_dir, "SFX_Gun_CombatShotgun.wav"),
               _gunshot_synth(23, 0.44, 175, 36, (280, 2400), (2200, 8800), 19.5, 15.0, 1.40, 0.45,
                              tail_s=0.46, tail_decay=7.2, barrel_ms=2.8,
                              action_events=[(0.048, 0.40, 1800, 5400, 95.0)]))

    _write_wav(os.path.join(out_dir, "SFX_Gun_BurstRifle.wav"),
               _gunshot_synth(24, 0.30, 235, 56, (640, 4600), (3800, 12800), 31.0, 25.0, 1.24, 0.32,
                              tail_s=0.34, tail_decay=9.5, barrel_ms=1.7,
                              action_events=[(0.032, 0.34, 2900, 7400, 130.0)]))

    # Carabina silenciada: impacto amortiguado + cierre mecanico seco
    _write_wav(os.path.join(out_dir, "SFX_Gun_Carbine.wav"),
               _gunshot_synth(25, 0.22, 165, 62, (320, 1850), (1400, 4200), 36.0, 28.0, 1.05, 0.20,
                              tail_s=0.22, tail_decay=13.5, barrel_ms=1.5,
                              action_events=[(0.024, 0.42, 2200, 6200, 125.0)]))

    # Rifle Antimaterial .50 BMG
    _write_wav(os.path.join(out_dir, "SFX_Gun_HeavySniper.wav"),
               _gunshot_synth(26, 0.78, 190, 28, (320, 3900), (2600, 13200), 13.5, 9.5, 1.65, 0.68,
                              tail_s=0.85, tail_decay=3.9, barrel_ms=3.6,
                              action_events=[(0.12, 0.42, 1400, 4200, 78.0), (0.38, 0.45, 1900, 5800, 95.0)]))

    # Minigun rotativa con zumbido de motor
    n_mg = int(SAMPLE_RATE * 0.24)
    t_mg = np.arange(n_mg, dtype=np.float32) / SAMPLE_RATE
    mg_shot = _gunshot_synth(27, 0.24, 220, 58, (580, 4200), (3200, 11400), 35.0, 28.0, 1.25, 0.32,
                             tail_s=0.24, tail_decay=12.0, barrel_ms=1.6,
                             action_events=[(0.016, 0.30, 3100, 7200, 150.0)])[:n_mg]
    mg_whir = np.sin(2.0 * np.pi * 420.0 * t_mg) * 0.08 * np.exp(-t_mg * 5.0)
    _write_wav(os.path.join(out_dir, "SFX_Gun_Minigun.wav"), _soft_limit(mg_shot + mg_whir, 0.78, 2.8))

    # Ballesta tactica: golpe de cuerda compuesta + vibracion armonica
    n_cb = int(SAMPLE_RATE * 0.32)
    t_cb = np.arange(n_cb, dtype=np.float32) / SAMPLE_RATE
    cb_snap = _fft_bandpass(rng.normal(0.0, 1.0, n_cb).astype(np.float32), 750.0, 3600.0) * np.exp(-t_cb * 28.0) * 0.85
    cb_twang = (np.sin(2.0 * np.pi * (195.0 - 45.0 * t_cb) * t_cb) + 0.45 * np.sin(2.0 * np.pi * 410.0 * t_cb)) * np.exp(-t_cb * 14.0) * 0.62
    cb_whip = _fft_bandpass(rng.normal(0.0, 1.0, n_cb).astype(np.float32), 2600.0, 8200.0) * np.exp(-t_cb * 22.0) * 0.45
    _write_wav(os.path.join(out_dir, "SFX_Gun_Crossbow.wav"),
               _diffuse_bunker_reverb(_soft_limit(cb_snap + cb_twang + cb_whip, 0.78, 2.5), seed=28, tail_s=0.28, wet_mix=0.28))

    # Rifle de Plasma: descarga capacitiva descendente + zumbido magnetico
    n_pl = int(SAMPLE_RATE * 0.34)
    t_pl = np.arange(n_pl, dtype=np.float32) / SAMPLE_RATE
    f_pl = 180.0 + 2100.0 * np.exp(-t_pl * 26.0)
    pl_chirp = np.sin(2.0 * np.pi * np.cumsum(f_pl) / SAMPLE_RATE) * np.exp(-t_pl * 11.0) * 0.75
    pl_ion = _fft_bandpass(rng.normal(0.0, 1.0, n_pl).astype(np.float32), 2200.0, 9600.0) * np.exp(-t_pl * 16.0) * 0.55
    pl_sub = np.sin(2.0 * np.pi * 95.0 * t_pl) * np.exp(-t_pl * 15.0) * 0.65
    _write_wav(os.path.join(out_dir, "SFX_Gun_Plasma.wav"),
               _diffuse_bunker_reverb(_soft_limit(pl_chirp + pl_ion + pl_sub, 0.78, 2.5), seed=29, tail_s=0.35, wet_mix=0.36))

    # Lanzacohetes M202: ignicion presurizada + silbido de propulsion
    n_rk = int(SAMPLE_RATE * 0.62)
    t_rk = np.arange(n_rk, dtype=np.float32) / SAMPLE_RATE
    rk_pop = np.sin(2.0 * np.pi * np.cumsum(48.0 + 185.0 * np.exp(-t_rk * 28.0)) / SAMPLE_RATE) * np.exp(-t_rk * 9.5) * 0.85
    rk_whoosh = _fft_bandpass(rng.normal(0.0, 1.0, n_rk).astype(np.float32), 280.0, 2600.0) * (1.0 - np.exp(-t_rk * 35.0)) * np.exp(-t_rk * 4.5) * 1.15
    rk_hiss = _fft_bandpass(rng.normal(0.0, 1.0, n_rk).astype(np.float32), 2800.0, 7400.0) * np.exp(-t_rk * 5.2) * 0.42
    _write_wav(os.path.join(out_dir, "SFX_Gun_Rocket.wav"),
               _diffuse_bunker_reverb(_soft_limit(rk_pop + rk_whoosh + rk_hiss, 0.78, 2.8), seed=30, tail_s=0.55, wet_mix=0.40))

    # 9 nuevas armas V5: Desert Eagle .50, MP7, AA-12, AK-47, SCAR-H, Railgun, Sawed-Off, Raygun MK-II, Gauss Gatling
    _write_wav(os.path.join(out_dir, "SFX_Gun_Deagle.wav"),
               _gunshot_synth(seed=41, dur_s=0.36, sub_hi=175.0, sub_lo=38.0, crack_band=(1350.0, 4800.0), hiss_band=(2600.0, 6800.0), decay_punch=20.0, decay_crack=32.0, drive=2.6, tail_mix=0.38))
    _write_wav(os.path.join(out_dir, "SFX_Gun_MP7.wav"),
               _gunshot_synth(seed=42, dur_s=0.14, sub_hi=290.0, sub_lo=75.0, crack_band=(1900.0, 5600.0), hiss_band=(3600.0, 7800.0), decay_punch=42.0, decay_crack=64.0, drive=1.9, tail_mix=0.22))
    _write_wav(os.path.join(out_dir, "SFX_Gun_AA12.wav"),
               _gunshot_synth(seed=43, dur_s=0.32, sub_hi=135.0, sub_lo=30.0, crack_band=(850.0, 3400.0), hiss_band=(1900.0, 6200.0), decay_punch=18.0, decay_crack=26.0, drive=2.9, tail_mix=0.36))
    _write_wav(os.path.join(out_dir, "SFX_Gun_AK47.wav"),
               _gunshot_synth(seed=44, dur_s=0.26, sub_hi=195.0, sub_lo=44.0, crack_band=(1100.0, 4100.0), hiss_band=(2200.0, 6500.0), decay_punch=26.0, decay_crack=38.0, drive=2.5, tail_mix=0.32))
    _write_wav(os.path.join(out_dir, "SFX_Gun_SCAR.wav"),
               _gunshot_synth(seed=45, dur_s=0.28, sub_hi=180.0, sub_lo=40.0, crack_band=(1250.0, 4400.0), hiss_band=(2500.0, 6900.0), decay_punch=24.0, decay_crack=36.0, drive=2.4, tail_mix=0.33))
    _write_wav(os.path.join(out_dir, "SFX_Gun_SawedOff.wav"),
               _gunshot_synth(seed=46, dur_s=0.40, sub_hi=125.0, sub_lo=26.0, crack_band=(750.0, 3200.0), hiss_band=(1800.0, 5800.0), decay_punch=15.0, decay_crack=22.0, drive=3.2, tail_mix=0.42))

    # Railgun XR: descarga electromagnetica + latigazo supersonico
    n_rg = int(SAMPLE_RATE * 0.44)
    t_rg = np.arange(n_rg, dtype=np.float32) / SAMPLE_RATE
    rg_zap = np.sin(2.0 * np.pi * np.cumsum(2600.0 * np.exp(-t_rg * 10.5) + 140.0) / SAMPLE_RATE) * np.exp(-t_rg * 9.0) * 0.65
    rg_boom = np.sin(2.0 * np.pi * np.cumsum(42.0 + 180.0 * np.exp(-t_rg * 22.0)) / SAMPLE_RATE) * np.exp(-t_rg * 11.0) * 0.85
    rg_snap = _fft_bandpass(rng.normal(0.0, 1.0, n_rg).astype(np.float32), 2000.0, 7400.0) * np.exp(-t_rg * 28.0) * 0.85
    _write_wav(os.path.join(out_dir, "SFX_Gun_Railgun.wav"),
               _diffuse_bunker_reverb(_soft_limit(rg_zap + rg_boom + rg_snap, 0.80, 2.7), seed=47, tail_s=0.42, wet_mix=0.38))

    # Raygun MK-II: pulso alienigena retro-futurista caracteristico (chirp descendente resonante + brillo agudo)
    n_ry = int(SAMPLE_RATE * 0.34)
    t_ry = np.arange(n_ry, dtype=np.float32) / SAMPLE_RATE
    ry_f = 1950.0 * np.exp(-t_ry * 7.2) + 210.0 + 95.0 * np.sin(2.0 * np.pi * 42.0 * t_ry)
    ry_sig = (np.sin(2.0 * np.pi * np.cumsum(ry_f) / SAMPLE_RATE) + 0.38 * np.sin(4.0 * np.pi * np.cumsum(ry_f) / SAMPLE_RATE)) * np.exp(-t_ry * 8.5) * 0.72
    ry_pop = _fft_bandpass(rng.normal(0.0, 1.0, n_ry).astype(np.float32), 900.0, 3800.0) * np.exp(-t_ry * 35.0) * 0.55
    _write_wav(os.path.join(out_dir, "SFX_Gun_RayGun.wav"),
               _diffuse_bunker_reverb(_soft_limit(ry_sig + ry_pop, 0.78, 2.4), seed=48, tail_s=0.36, wet_mix=0.38))

    # Canon Gauss: impulso magnetico rapido + zumbido agudo metalico
    n_gs = int(SAMPLE_RATE * 0.18)
    t_gs = np.arange(n_gs, dtype=np.float32) / SAMPLE_RATE
    gs_w = np.sin(2.0 * np.pi * np.cumsum(1450.0 * np.exp(-t_gs * 14.0) + 190.0) / SAMPLE_RATE) * np.exp(-t_gs * 16.0) * 0.65
    gs_cr = _fft_bandpass(rng.normal(0.0, 1.0, n_gs).astype(np.float32), 1400.0, 5600.0) * np.exp(-t_gs * 38.0) * 0.72
    _write_wav(os.path.join(out_dir, "SFX_Gun_Gauss.wav"), _soft_limit(gs_w + gs_cr, 0.78, 2.5))

    # Explosion M79
    n_ex = int(SAMPLE_RATE * 0.95)
    t_ex = np.arange(n_ex, dtype=np.float32) / SAMPLE_RATE
    ex_noise = rng.normal(0.0, 1.0, n_ex).astype(np.float32)
    ex_sub = np.sin(2.0 * np.pi * np.cumsum(34.0 + 105.0 * np.exp(-t_ex * 16.0)) / SAMPLE_RATE) * np.exp(-t_ex * 4.5)
    ex_roar = _fft_lowpass(ex_noise, 780.0, order=2.0) * np.exp(-t_ex * 4.2) * 1.25
    ex_crack = _fft_bandpass(ex_noise, 850.0, 4800.0, order=2.0) * np.exp(-t_ex * 12.0) * 0.85
    _write_wav(os.path.join(out_dir, "SFX_Explosion.wav"), _soft_limit(ex_sub + ex_roar + ex_crack, 0.78, 3.0))

    # Cuchillo realista
    n_kn = int(SAMPLE_RATE * 0.16)
    t_kn = np.arange(n_kn, dtype=np.float32) / SAMPLE_RATE
    kn_whoosh = _fft_bandpass(rng.normal(0.0, 1.0, n_kn).astype(np.float32), 1200.0, 5600.0) * np.sin(np.pi * (t_kn / 0.16)) ** 1.3
    kn_ring = np.sin(2.0 * np.pi * 3400.0 * t_kn) * np.exp(-t_kn * 35.0) * 0.15
    _write_wav(os.path.join(out_dir, "SFX_Knife_Slash.wav"), kn_whoosh * 0.88 + kn_ring)

    # Recarga metalica + variantes Heavy / Energy
    n_rl = int(SAMPLE_RATE * 0.42)
    t_rl = np.arange(n_rl, dtype=np.float32) / SAMPLE_RATE
    rn = rng.normal(0.0, 1.0, n_rl).astype(np.float32)
    metal_hi = _fft_bandpass(rn, 1600.0, 6200.0)
    metal_lo = _fft_bandpass(rn, 350.0, 1400.0)
    e1 = np.exp(-((t_rl - 0.04) / 0.014) ** 2)
    e2 = np.exp(-((t_rl - 0.19) / 0.018) ** 2)
    e3 = np.exp(-((t_rl - 0.30) / 0.020) ** 2)
    _write_wav(os.path.join(out_dir, "SFX_Reload.wav"), metal_lo * (e1 * 0.55 + e2 * 0.95) + metal_hi * (e1 * 0.65 + e3 * 0.90))

    n_rh = int(SAMPLE_RATE * 0.55)
    t_rh = np.arange(n_rh, dtype=np.float32) / SAMPLE_RATE
    rh_n = rng.normal(0.0, 1.0, n_rh).astype(np.float32)
    rh_lo = _fft_bandpass(rh_n, 180.0, 920.0) * (np.exp(-((t_rh - 0.08) / 0.024) ** 2) * 0.95 + np.exp(-((t_rh - 0.34) / 0.028) ** 2) * 1.15)
    rh_hi = _fft_bandpass(rh_n, 1400.0, 4800.0) * np.exp(-((t_rh - 0.36) / 0.018) ** 2) * 0.72
    _write_wav(os.path.join(out_dir, "SFX_Reload_Heavy.wav"), _soft_limit(rh_lo + rh_hi, 0.80, 2.5))

    n_re = int(SAMPLE_RATE * 0.48)
    t_re = np.arange(n_re, dtype=np.float32) / SAMPLE_RATE
    re_hiss = _fft_bandpass(rng.normal(0.0, 1.0, n_re).astype(np.float32), 1800.0, 6800.0) * np.exp(-t_re * 9.0) * 0.48
    re_whir = np.sin(2.0 * np.pi * np.cumsum(320.0 + 720.0 * (t_re / 0.48)) / SAMPLE_RATE) * np.exp(-((t_re - 0.28) / 0.14) ** 2) * 0.55
    _write_wav(os.path.join(out_dir, "SFX_Reload_Energy.wav"), _soft_limit(re_hiss + re_whir, 0.80, 2.5))

    # Boss Fase 5: Carga de laser termico, rayo continuo y mortero de bombas
    n_lc = int(SAMPLE_RATE * 1.05)
    t_lc = np.arange(n_lc, dtype=np.float32) / SAMPLE_RATE
    lc_f = 120.0 + 980.0 * (t_lc / 1.05) ** 1.8
    lc_tone = np.sin(2.0 * np.pi * np.cumsum(lc_f) / SAMPLE_RATE) * (0.25 + 0.75 * (t_lc / 1.05)) * 0.65
    lc_buzz = _fft_bandpass(rng.normal(0.0, 1.0, n_lc).astype(np.float32), 900.0, 4200.0) * (t_lc / 1.05) * 0.45
    _write_wav(os.path.join(out_dir, "SFX_Boss_LaserCharge.wav"), _soft_limit(lc_tone + lc_buzz, 0.80, 2.5))

    n_lf = int(SAMPLE_RATE * 1.35)
    t_lf = np.arange(n_lf, dtype=np.float32) / SAMPLE_RATE
    lf_saw = (np.sin(2.0 * np.pi * 115.0 * t_lf) + 0.5 * np.sin(2.0 * np.pi * 230.0 * t_lf) + 0.35 * np.sin(2.0 * np.pi * 57.5 * t_lf))
    lf_crack = _fft_bandpass(rng.normal(0.0, 1.0, n_lf).astype(np.float32), 650.0, 5200.0) * 0.55
    lf_env = np.minimum(1.0, t_lf * 25.0) * np.minimum(1.0, np.maximum(0.0, (1.35 - t_lf) * 6.0))
    _write_wav(os.path.join(out_dir, "SFX_Boss_LaserFire.wav"), _soft_limit((lf_saw * 0.52 + lf_crack) * lf_env, 0.78, 2.8))

    n_bm = int(SAMPLE_RATE * 0.55)
    t_bm = np.arange(n_bm, dtype=np.float32) / SAMPLE_RATE
    bm_thump = np.sin(2.0 * np.pi * np.cumsum(42.0 + 140.0 * np.exp(-t_bm * 22.0)) / SAMPLE_RATE) * np.exp(-t_bm * 8.0) * 0.85
    bm_whist = np.sin(2.0 * np.pi * np.cumsum(1150.0 - 480.0 * (t_bm / 0.55)) / SAMPLE_RATE) * np.exp(-np.maximum(0.0, t_bm - 0.08) * 3.5) * (t_bm >= 0.08) * 0.35
    _write_wav(os.path.join(out_dir, "SFX_Boss_BombLaunch.wav"), _diffuse_bunker_reverb(_soft_limit(bm_thump + bm_whist, 0.80, 2.5), seed=55, tail_s=0.4, wet_mix=0.35))

    # Boss Fase 5: Alarma roja al entrar, despertar hidraulico del nucleo, telemetria de fijado y pasos tacticos
    n_al = int(SAMPLE_RATE * 1.25)
    t_al = np.arange(n_al, dtype=np.float32) / SAMPLE_RATE
    al_sweep = 480.0 + 360.0 * (0.5 - 0.5 * np.cos(2.0 * np.pi * 2.2 * t_al))
    al_siren = (np.sin(2.0 * np.pi * np.cumsum(al_sweep) / SAMPLE_RATE) + 0.45 * np.sin(2.0 * np.pi * np.cumsum(al_sweep * 1.5) / SAMPLE_RATE)) * 0.48
    al_sub = np.sin(2.0 * np.pi * 55.0 * t_al) * np.exp(-t_al * 2.4) * 0.65
    al_env = np.minimum(1.0, t_al * 20.0) * np.minimum(1.0, np.maximum(0.0, (1.25 - t_al) * 6.0))
    _write_wav(os.path.join(out_dir, "SFX_Boss_Alert.wav"), _diffuse_bunker_reverb(_soft_limit((al_siren + al_sub) * al_env, 0.80, 2.6), seed=808, tail_s=0.45, wet_mix=0.38))

    n_aw = int(SAMPLE_RATE * 1.45)
    t_aw = np.arange(n_aw, dtype=np.float32) / SAMPLE_RATE
    aw_hiss = _fft_bandpass(rng.normal(0.0, 1.0, n_aw).astype(np.float32), 700.0, 3800.0) * np.exp(-t_aw * 3.8) * 0.55
    aw_spin = np.sin(2.0 * np.pi * np.cumsum(80.0 + 310.0 * np.minimum(1.0, t_aw / 1.1)) / SAMPLE_RATE) * 0.52 * np.minimum(1.0, t_aw * 5.0)
    aw_slam = np.sin(2.0 * np.pi * np.cumsum(38.0 + 160.0 * np.exp(-np.maximum(0.0, t_aw - 0.92) * 18.0)) / SAMPLE_RATE) * np.exp(-np.maximum(0.0, t_aw - 0.92) * 5.5) * (t_aw >= 0.92) * 0.95
    _write_wav(os.path.join(out_dir, "SFX_Boss_Awaken.wav"), _diffuse_bunker_reverb(_soft_limit(aw_hiss + aw_spin + aw_slam, 0.80, 2.5), seed=909, tail_s=0.45, wet_mix=0.35))

    n_tg = int(SAMPLE_RATE * 0.30)
    t_tg = np.arange(n_tg, dtype=np.float32) / SAMPLE_RATE
    tg_p = (np.sin(2.0 * np.pi * 1240.0 * t_tg) * np.exp(-t_tg * 22.0) + np.sin(2.0 * np.pi * 1760.0 * np.maximum(0.0, t_tg - 0.09)) * np.exp(-np.maximum(0.0, t_tg - 0.09) * 26.0) * (t_tg >= 0.09)) * 0.45
    _write_wav(os.path.join(out_dir, "SFX_Boss_Telegraph.wav"), _soft_limit(tg_p, 0.78, 2.4))

    n_fs = int(SAMPLE_RATE * 0.11)
    t_fs = np.arange(n_fs, dtype=np.float32) / SAMPLE_RATE
    fs_thud = np.sin(2.0 * np.pi * np.cumsum(46.0 + 75.0 * np.exp(-t_fs * 45.0)) / SAMPLE_RATE) * np.exp(-t_fs * 34.0) * 0.62
    fs_grit = _fft_bandpass(rng.normal(0.0, 1.0, n_fs).astype(np.float32), 450.0, 2200.0) * np.exp(-t_fs * 38.0) * 0.42
    _write_wav(os.path.join(out_dir, "SFX_Footstep.wav"), _soft_limit(fs_thud + fs_grit, 0.72, 2.4))

    # HitMarker seco
    n_hm = int(SAMPLE_RATE * 0.08)
    t_hm = np.arange(n_hm, dtype=np.float32) / SAMPLE_RATE
    hm_n = _fft_bandpass(rng.normal(0.0, 1.0, n_hm).astype(np.float32), 950.0, 3800.0) * np.exp(-t_hm * 65.0)
    hm_th = np.sin(2.0 * np.pi * 240.0 * t_hm) * np.exp(-t_hm * 55.0) * 0.48
    _write_wav(os.path.join(out_dir, "SFX_HitMarker.wav"), _soft_limit(hm_n * 0.95 + hm_th, 0.8, 2.5))

    # Muerte de zombi / dano / puerta / caja / pickup / click UI
    n_ed = int(SAMPLE_RATE * 0.28)
    t_ed = np.arange(n_ed, dtype=np.float32) / SAMPLE_RATE
    ed_n = _fft_lowpass(rng.normal(0.0, 1.0, n_ed).astype(np.float32), 620.0) * np.exp(-t_ed * 11.0)
    ed_g = np.sin(2.0 * np.pi * (140.0 * np.exp(-t_ed * 4.5)) * t_ed) * np.exp(-t_ed * 9.0) * 0.55
    _write_wav(os.path.join(out_dir, "SFX_Enemy_Death.wav"), _soft_limit(ed_n + ed_g, 0.8, 2.5))

    n_ph = int(SAMPLE_RATE * 0.24)
    t_ph = np.arange(n_ph, dtype=np.float32) / SAMPLE_RATE
    ph_th = np.sin(2.0 * np.pi * 82.0 * t_ph) * np.exp(-t_ph * 14.0) * 0.85
    ph_cr = _fft_bandpass(rng.normal(0.0, 1.0, n_ph).astype(np.float32), 550.0, 2600.0) * np.exp(-t_ph * 26.0) * 0.55
    _write_wav(os.path.join(out_dir, "SFX_Player_Hurt.wav"), _soft_limit(ph_th + ph_cr, 0.8, 2.5))

    n_dr = int(SAMPLE_RATE * 0.65)
    t_dr = np.arange(n_dr, dtype=np.float32) / SAMPLE_RATE
    dr_hiss = _fft_bandpass(rng.normal(0.0, 1.0, n_dr).astype(np.float32), 500.0, 3200.0) * np.exp(-t_dr * 5.0) * 0.45
    dr_clank = _fft_bandpass(rng.normal(0.0, 1.0, n_dr).astype(np.float32), 180.0, 900.0) * np.exp(-((t_dr - 0.05) / 0.03) ** 2) * 0.9
    dr_hum = np.sin(2.0 * np.pi * 75.0 * t_dr) * np.exp(-t_dr * 3.5) * 0.35
    _write_wav(os.path.join(out_dir, "SFX_Door_Open.wav"), _soft_limit(dr_hiss + dr_clank + dr_hum, 0.8, 2.5))

    n_ui = int(SAMPLE_RATE * 0.045)
    t_ui = np.arange(n_ui, dtype=np.float32) / SAMPLE_RATE
    _write_wav(os.path.join(out_dir, "SFX_UI_Click.wav"),
               (_fft_bandpass(rng.normal(0.0, 1.0, n_ui).astype(np.float32), 1500.0, 4400.0) * 0.45 + np.sin(2.0 * np.pi * 960.0 * t_ui) * 0.30) * np.exp(-t_ui * 90.0))

    n_pk = int(SAMPLE_RATE * 0.22)
    t_pk = np.arange(n_pk, dtype=np.float32) / SAMPLE_RATE
    pk_f = np.where(t_pk < 0.09, 520.0, 780.0)
    _write_wav(os.path.join(out_dir, "SFX_Pickup.wav"),
               np.sin(2.0 * np.pi * np.cumsum(pk_f) / SAMPLE_RATE) * np.exp(-(t_pk % 0.11) * 20.0) * 0.50)

    n_lb = int(SAMPLE_RATE * 0.35)
    t_lb = np.arange(n_lb, dtype=np.float32) / SAMPLE_RATE
    lb_c = _fft_bandpass(rng.normal(0.0, 1.0, n_lb).astype(np.float32), 400.0, 1800.0) * np.exp(-t_lb * 20.0) * 0.55
    lb_m = np.sin(2.0 * np.pi * np.where(t_lb < 0.16, 380.0, 570.0) * t_lb) * np.exp(-t_lb * 9.0) * 0.42
    _write_wav(os.path.join(out_dir, "SFX_Locker_Buy.wav"), lb_c + lb_m)

    # Melodia estilo Call of Duty Caja Misteriosa (cajita musical tenebrosa en Re menor al abrir + pestillo + eco oscuro)
    n_jn = int(SAMPLE_RATE * 2.35)
    t_jn = np.arange(n_jn, dtype=np.float32) / SAMPLE_RATE
    # Pestillo pesado de madera/hierro al instante 0.0
    jn_latch = _fft_bandpass(rng.normal(0.0, 1.0, n_jn).astype(np.float32), 320.0, 2100.0) * np.exp(-t_jn * 28.0) * 0.72
    jn_latch += np.sin(2.0 * np.pi * 115.0 * t_jn) * np.exp(-t_jn * 18.0) * 0.55
    # Secuencia arpegiada inquietante de carillon/caja musical (D5-A5-F5-E5-D5-Bb5-A5-G5-F5-E5-C#5-D5 + acento agudo final)
    notes_jn = [
        (0.06, 587.33, 0.36), (0.21, 880.00, 0.38), (0.36, 698.46, 0.34), (0.51, 659.25, 0.34),
        (0.66, 587.33, 0.36), (0.82, 932.33, 0.40), (0.98, 880.00, 0.36), (1.14, 783.99, 0.34),
        (1.30, 698.46, 0.34), (1.46, 659.25, 0.34), (1.62, 554.37, 0.38), (1.78, 587.33, 0.44),
        (1.94, 1174.66, 0.50),
    ]
    jn_mel = np.zeros(n_jn, dtype=np.float32)
    for t0, freq, amp in notes_jn:
        m = (t_jn >= t0)
        lt = np.maximum(0.0, t_jn - t0)
        # Timbre metalico de lengueta de caja musical con ligero desafinado fantasmagorico + vibrato sutil
        wob = 1.0 + 0.004 * np.sin(2.0 * np.pi * 5.2 * lt)
        bell = (
            np.sin(2.0 * np.pi * freq * wob * lt)
            + 0.45 * np.sin(2.0 * np.pi * (freq * 2.003) * lt) * np.exp(-lt * 8.0)
            + 0.22 * np.sin(2.0 * np.pi * (freq * 0.500) * lt)
        )
        env = (1.0 - np.exp(-lt * 160.0)) * np.exp(-lt * 5.2) * m
        jn_mel += bell * env * amp * 0.48
    # Pedestal subgrave misterioso de fondo (Re2 = 73.42 Hz -> Do#2 = 69.3 Hz -> Re2)
    jn_pad_f = np.where(t_jn < 1.55, 73.42, np.where(t_jn < 1.78, 69.30, 73.42))
    jn_pad = np.sin(2.0 * np.pi * np.cumsum(jn_pad_f) / SAMPLE_RATE) * np.minimum(1.0, t_jn * 4.0) * np.exp(-np.maximum(0.0, t_jn - 1.6) * 2.2) * 0.22
    _write_wav(
        os.path.join(out_dir, "SFX_Locker_Jingle.wav"),
        _diffuse_bunker_reverb(_soft_limit(jn_latch + jn_mel + jn_pad, 0.80, 2.3), seed=777, tail_s=0.45, wet_mix=0.42),
    )

    # Sonido cinematico de Derrota (impacto subgrave + acorde menor descendente oscuro + pulso monitor apagandose)
    n_go = int(SAMPLE_RATE * 2.15)
    t_go = np.arange(n_go, dtype=np.float32) / SAMPLE_RATE
    go_drop = np.sin(2.0 * np.pi * np.cumsum(30.0 + 95.0 * np.exp(-t_go * 5.5)) / SAMPLE_RATE) * (1.0 - np.exp(-t_go * 250.0)) * np.exp(-t_go * 2.1) * 0.88
    # Tres notas menores descendentes: La2 (110 Hz) -> Fa2 (87.31 Hz) -> Do#2/Mi2 sombrio (69.3 Hz)
    c1 = np.sin(2.0 * np.pi * 110.0 * t_go) + 0.45 * np.sin(2.0 * np.pi * 220.0 * t_go) + 0.25 * np.sin(2.0 * np.pi * 164.81 * t_go)
    c2 = np.sin(2.0 * np.pi * 87.31 * t_go) + 0.45 * np.sin(2.0 * np.pi * 174.61 * t_go) + 0.25 * np.sin(2.0 * np.pi * 130.81 * t_go)
    c3 = np.sin(2.0 * np.pi * 65.41 * t_go) + 0.42 * np.sin(2.0 * np.pi * 98.00 * t_go) + 0.28 * np.sin(2.0 * np.pi * 77.78 * t_go)
    w1 = np.exp(-((t_go - 0.18) / 0.28) ** 2) * (t_go < 0.72)
    w2 = np.exp(-((t_go - 0.68) / 0.32) ** 2) * (t_go >= 0.42)
    w3 = np.exp(-((t_go - 1.25) / 0.55) ** 2) * (t_go >= 0.90)
    horn_chord = _fft_lowpass(c1 * w1 + c2 * w2 + c3 * w3, 950.0, order=1.5) * 0.45
    flatline = np.sin(2.0 * np.pi * 880.0 * t_go) * np.exp(-np.maximum(0.0, t_go - 0.45) * 1.45) * (t_go >= 0.45) * 0.10
    rumble = _fft_lowpass(rng.normal(0.0, 1.0, n_go).astype(np.float32), 260.0) * np.exp(-t_go * 1.8) * 0.30
    go_mix = _diffuse_bunker_reverb(go_drop + horn_chord + flatline + rumble, seed=606, tail_s=0.55, wet_mix=0.45, decay_rate=5.0, lpf_hz=1200.0)
    _write_wav(os.path.join(out_dir, "SFX_GameOver.wav"), _soft_limit(go_mix * 0.92, 0.80, 2.5))

    # Sonido cinematico de Victoria
    n_vc = int(SAMPLE_RATE * 1.80)
    t_vc = np.arange(n_vc, dtype=np.float32) / SAMPLE_RATE
    v_notes = ((t_vc < 0.28) * 261.63 + ((t_vc >= 0.28) & (t_vc < 0.56)) * 329.63 + (t_vc >= 0.56) * 523.25)
    v_tone = (np.sin(2.0 * np.pi * np.cumsum(v_notes) / SAMPLE_RATE) + 0.35 * np.sin(2.0 * np.pi * np.cumsum(v_notes * 1.5) / SAMPLE_RATE)) * np.exp(-t_vc * 1.55) * 0.48
    _write_wav(os.path.join(out_dir, "SFX_Victory.wav"), _diffuse_bunker_reverb(v_tone, seed=707, tail_s=0.45, wet_mix=0.40, decay_rate=5.5))

    # Rugido bio-mecanico de transicion de fase del Jefe Final (Fase 2 Furia y Fase 3 Frenesi)
    n_br = int(SAMPLE_RATE * 1.48)
    t_br = np.arange(n_br, dtype=np.float32) / SAMPLE_RATE
    br_env = (1.0 - np.exp(-t_br * 28.0)) * np.exp(-np.maximum(0.0, t_br - 0.52) * 2.4)
    br_f = 58.0 + 115.0 * np.exp(-t_br * 1.6) + 18.0 * np.sin(2.0 * np.pi * 16.0 * t_br)
    br_ph = 2.0 * np.pi * np.cumsum(br_f) / SAMPLE_RATE
    br_growl = np.tanh((np.sin(br_ph) + 0.65 * np.sin(br_ph * 2.01) + 0.38 * np.sin(br_ph * 3.03)) * 2.6) * 0.56
    br_rasp = _fft_bandpass(rng.normal(0.0, 1.0, n_br).astype(np.float32), 260.0, 1350.0, order=1.8) * (0.45 + 0.55 * np.abs(np.sin(2.0 * np.pi * 24.0 * t_br))) * 0.58
    br_sub = np.sin(2.0 * np.pi * np.cumsum(38.0 + 48.0 * np.exp(-t_br * 3.2)) / SAMPLE_RATE) * 0.45
    br_mix = (br_growl + br_rasp + br_sub) * br_env
    _write_wav(os.path.join(out_dir, "SFX_Boss_Roar.wav"), _diffuse_bunker_reverb(_soft_limit(br_mix, 0.85, 2.8), seed=808, tail_s=0.52, wet_mix=0.48, decay_rate=5.2, lpf_hz=1900.0))

    # Retroceso metalico pesado / stagger del Jefe Final al recibir daño fuerte
    n_bs = int(SAMPLE_RATE * 0.52)
    t_bs = np.arange(n_bs, dtype=np.float32) / SAMPLE_RATE
    bs_crunch = _fft_bandpass(rng.normal(0.0, 1.0, n_bs).astype(np.float32), 450.0, 3200.0) * np.exp(-t_bs * 18.0) * 0.72
    bs_servo = np.sin(2.0 * np.pi * np.cumsum(155.0 + 440.0 * np.exp(-t_bs * 7.0)) / SAMPLE_RATE) * np.exp(-t_bs * 6.5) * 0.50
    bs_thud = np.sin(2.0 * np.pi * np.cumsum(42.0 + 95.0 * np.exp(-t_bs * 14.0)) / SAMPLE_RATE) * np.exp(-t_bs * 11.0) * 0.65
    _write_wav(os.path.join(out_dir, "SFX_Boss_Stagger.wav"), _diffuse_bunker_reverb(_soft_limit(bs_crunch + bs_servo + bs_thud, 0.84, 2.5), seed=809, tail_s=0.30, wet_mix=0.34))

    # Ruptura energetica de Escudo Matrix (estallido cristalino + caida electromagnetica)
    n_sb = int(SAMPLE_RATE * 0.58)
    t_sb = np.arange(n_sb, dtype=np.float32) / SAMPLE_RATE
    sb_shatter = _fft_bandpass(rng.normal(0.0, 1.0, n_sb).astype(np.float32), 2600.0, 11500.0) * np.exp(-t_sb * 14.0) * 0.78
    sb_glass = (
        np.sin(2.0 * np.pi * 2480.0 * t_sb) * np.exp(-t_sb * 19.0)
        + np.sin(2.0 * np.pi * 3390.0 * t_sb) * np.exp(-t_sb * 22.0)
        + np.sin(2.0 * np.pi * 1720.0 * t_sb) * np.exp(-t_sb * 15.0)
    ) * 0.34
    sb_down = np.sin(2.0 * np.pi * np.cumsum(980.0 * np.exp(-t_sb * 6.5) + 95.0) / SAMPLE_RATE) * np.exp(-t_sb * 5.2) * 0.56
    _write_wav(os.path.join(out_dir, "SFX_Shield_Break.wav"), _diffuse_bunker_reverb(_soft_limit(sb_shatter + sb_glass + sb_down, 0.82, 2.4), seed=810, tail_s=0.28, wet_mix=0.32))

    # Crujido metalico / madera lejano de terror (para audio espacial 3D aleatorio en rincones)
    n_hc = int(SAMPLE_RATE * 1.65)
    t_hc = np.arange(n_hc, dtype=np.float32) / SAMPLE_RATE
    hc_env = (1.0 - np.exp(-t_hc * 6.0)) * np.exp(-np.maximum(0.0, t_hc - 0.65) * 2.6)
    hc_f = 135.0 + 68.0 * np.sin(2.0 * np.pi * 0.85 * t_hc) + 14.0 * np.sin(2.0 * np.pi * 6.5 * t_hc)
    hc_ph = 2.0 * np.pi * np.cumsum(hc_f) / SAMPLE_RATE
    hc_scrape = np.tanh((np.sin(hc_ph) + 0.55 * np.sin(hc_ph * 2.47) + 0.30 * np.sin(hc_ph * 4.13)) * 1.9) * 0.36
    hc_wind = _fft_bandpass(rng.normal(0.0, 1.0, n_hc).astype(np.float32), 160.0, 620.0, order=2.0) * 0.42
    _write_wav(os.path.join(out_dir, "SFX_Horror_Creak.wav"), _diffuse_bunker_reverb(_soft_limit((hc_scrape + hc_wind) * hc_env, 0.72, 2.0), seed=811, tail_s=0.65, wet_mix=0.58, decay_rate=3.8, lpf_hz=1450.0))

    # Latido cardiaco tenso (lub-dub) para vida critica <= 35%
    n_hb = int(SAMPLE_RATE * 0.68)
    t_hb = np.arange(n_hb, dtype=np.float32) / SAMPLE_RATE
    hb1 = np.exp(-((t_hb - 0.08) / 0.042) ** 2) * np.sin(2.0 * np.pi * (46.0 + 26.0 * np.exp(-t_hb * 12.0)) * t_hb) * 0.85
    hb2 = np.exp(-((t_hb - 0.27) / 0.036) ** 2) * np.sin(2.0 * np.pi * (52.0 + 22.0 * np.exp(-np.maximum(0.0, t_hb - 0.20) * 14.0)) * t_hb) * 0.64
    _write_wav(os.path.join(out_dir, "SFX_LowHP_Heartbeat.wav"), _soft_limit(hb1 + hb2, 0.80, 1.8))

    # Musica tenebrosa de Derrota (10.8s): monitor cardiaco flatline -> melodia lugubre menor + drone subgrave de terror
    dur_gom = 10.8
    n_gom = int(SAMPLE_RATE * dur_gom)
    t_gom = np.arange(n_gom, dtype=np.float32) / SAMPLE_RATE
    gom = np.zeros(n_gom, dtype=np.float32)

    # 1) Monitor cardiaco plano (flatline) que agoniza al inicio (0.0s..2.4s)
    fl_env = (1.0 - np.exp(-t_gom * 35.0)) * np.exp(-np.maximum(0.0, t_gom - 1.05) * 2.1)
    flatline = (np.sin(2.0 * np.pi * 880.0 * t_gom) + 0.18 * np.sin(2.0 * np.pi * 1760.0 * t_gom)) * fl_env * 0.24
    gom += flatline

    # 2) Drone subgrave tembloroso y disonante en Re menor (D1=36.7Hz + Eb1=38.9Hz batimiento siniestro + A1=55Hz)
    dr_env = (1.0 - np.exp(-t_gom * 1.4)) * np.exp(-np.maximum(0.0, t_gom - 8.2) * 0.85)
    drone = (
        np.sin(2.0 * np.pi * 36.71 * t_gom) * 0.42
        + np.sin(2.0 * np.pi * 38.20 * t_gom) * 0.22
        + np.sin(2.0 * np.pi * 55.00 * t_gom + 0.4 * np.sin(2.0 * np.pi * 0.35 * t_gom)) * 0.24
        + np.sin(2.0 * np.pi * 73.42 * t_gom) * 0.14
    ) * dr_env
    # Viento metalico oscuro de fondo
    wind_dark = _fft_bandpass(rng.normal(0.0, 1.0, n_gom).astype(np.float32), 110.0, 440.0, order=2.0) * dr_env * 0.18
    gom += drone + wind_dark

    # 3) Melodia lugubre de caja musical / piano funebre de terror (D minor -> Bb -> Gm -> C# dim -> D)
    dirge_notes = [
        (0.95, 293.66, 1.55, 0.34),  # D4
        (1.90, 349.23, 1.45, 0.30),  # F4
        (2.80, 329.63, 1.40, 0.28),  # E4
        (3.65, 277.18, 1.65, 0.32),  # C#4 (disonancia de terror!)
        (4.75, 293.66, 1.80, 0.34),  # D4
        (5.85, 233.08, 1.70, 0.32),  # Bb3
        (6.95, 220.00, 1.85, 0.30),  # A3
        (8.05, 196.00, 1.65, 0.26),  # G3
        (8.90, 146.83, 1.85, 0.38),  # D3 final funebre
    ]
    for st_s, freq_n, dur_n, amp_n in dirge_notes:
        i0 = int(st_s * SAMPLE_RATE)
        ln = min(n_gom - i0, int(dur_n * SAMPLE_RATE))
        if ln <= 0:
            continue
        tn = np.arange(ln, dtype=np.float32) / SAMPLE_RATE
        # Vibrato muy tenue + inarmonicidad de piano abandonado / caja musical embrujada
        vib = 1.0 + 0.004 * np.sin(2.0 * np.pi * 4.2 * tn)
        env_n = (1.0 - np.exp(-tn * 95.0)) * np.exp(-tn * 1.95)
        sig_n = (
            np.sin(2.0 * np.pi * freq_n * vib * tn)
            + 0.42 * np.sin(2.0 * np.pi * (freq_n * 2.006) * tn) * np.exp(-tn * 2.8)
            + 0.20 * np.sin(2.0 * np.pi * (freq_n * 3.015) * tn) * np.exp(-tn * 4.5)
            + 0.10 * np.sin(2.0 * np.pi * (freq_n * 0.5) * tn)
        ) * env_n * amp_n
        gom[i0:i0 + ln] += sig_n

    # 4) Acorde profundo de golpe funebre en t=4.75s y t=8.90s
    for hit_t in (4.75, 8.90):
        i0 = int(hit_t * SAMPLE_RATE)
        ln = min(n_gom - i0, int(1.4 * SAMPLE_RATE))
        if ln > 0:
            th = np.arange(ln, dtype=np.float32) / SAMPLE_RATE
            boom = np.sin(2.0 * np.pi * np.cumsum(44.0 + 50.0 * np.exp(-th * 9.0)) / SAMPLE_RATE) * np.exp(-th * 2.4) * 0.48
            gom[i0:i0 + ln] += boom

    gom_wet = _diffuse_bunker_reverb(_soft_limit(gom, 0.86, 2.2), seed=812, tail_s=0.95, wet_mix=0.55, decay_rate=2.9, lpf_hz=2600.0)
    _write_wav(os.path.join(out_dir, "SFX_GameOver_Music.wav"), gom_wet)

    print(f"[AUDIO V3] Generados todos los WAV 44.1kHz en {out_dir}")


if __name__ == "__main__":
    stage_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "GeneratedAudio")
    generate_all_v3_audio(stage_dir)
