"""Lightweight pure-NumPy + FFmpeg broadcast audio & rich cinematic SFX engine for Majalengkalogi
(zero PyTorch/OpenVoice overhead):
- WAV read/write & MP3 encoding
- Warm chill lo-fi Rhodes documentary BGM (84 BPM, Fmaj7-Dm7-Bbmaj7-C6, auto-ducked under VO)
- Rich Cinematic Map Documentary SFX Suite so every zoom, pin drop, radar ring,
  glowing route, historical reveal, wind breeze, and stat popup feels genuinely ALIVE!
"""
from __future__ import annotations

import math
import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "public" / "audio"
SR = 48000


def write_wav(path: Path, samples: np.ndarray, sr: int = SR) -> None:
    arr = np.asarray(samples, dtype=np.float64)
    peak = float(np.max(np.abs(arr))) + 1e-9
    norm = arr / max(1.0, peak)
    pcm = (np.clip(norm, -0.98, 0.98) * 32767.0).astype(np.int16)
    channels = 2 if arr.ndim == 2 and arr.shape[1] == 2 else 1
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def read_wav_float(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32767.0


def wav_to_mp3(wav_path: Path, mp3_path: Path, af: str = "", sr: int = SR, channels: int = 1) -> None:
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(wav_path)]
    if af:
        cmd += ["-af", af]
    cmd += ["-ar", str(sr), "-ac", str(channels), "-b:a", "192k", str(mp3_path)]
    subprocess.run(cmd, check=True)


def _moving_avg(x: np.ndarray, win: int) -> np.ndarray:
    if win <= 1:
        return x
    cs = np.cumsum(np.insert(x, 0, 0.0))
    out = (cs[win:] - cs[:-win]) / win
    return np.pad(out, (0, len(x) - len(out)))


def gen_chill_doc_bgm(dur: float, timeline: list[dict], tmp: Path, out_dir: Path = AUDIO_DIR) -> None:
    """Warm, laid-back documentary lo-fi Rhodes / acoustic pulse (84 BPM, Fmaj7 - Dm7 - Bbmaj7 - C6)
    matching a relaxed, warm, smooth local-documentary atmosphere."""
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(42026)

    bpm = 84.0
    beat_sec = 60.0 / bpm
    bar_sec = beat_sec * 4.0

    chords = [
        [174.61, 220.00, 261.63, 329.63, 440.00],  # Fmaj7
        [146.83, 220.00, 261.63, 349.23, 440.00],  # Dm7
        [116.54, 174.61, 220.00, 293.66, 349.23],  # Bbmaj7
        [130.81, 196.00, 261.63, 329.63, 440.00],  # C6/9
    ]
    melody = [523.25, 440.00, 392.00, 349.23, 329.63, 349.23, 440.00, 523.25]

    rhodes = np.zeros(n, dtype=np.float64)
    bass = np.zeros(n, dtype=np.float64)
    perc = np.zeros(n, dtype=np.float64)
    plucks = np.zeros(n, dtype=np.float64)

    n_bars = int(math.ceil(dur / bar_sec))
    for bar in range(n_bars):
        ch = chords[bar % len(chords)]
        t0 = bar * bar_sec
        idx0 = int(t0 * SR)
        ln = min(int(bar_sec * SR), n - idx0)
        if ln <= 0:
            break
        lt = np.arange(ln) / SR

        env = (1.0 - np.exp(-lt * 10.0)) * np.exp(-lt * 0.48)
        pad = np.zeros(ln, dtype=np.float64)
        for fi, f in enumerate(ch):
            trem = 1.0 + 0.06 * np.sin(2 * math.pi * 2.4 * lt + fi)
            tone = (
                np.sin(2 * math.pi * f * lt)
                + 0.25 * np.sin(2 * math.pi * f * 2.0 * lt) * np.exp(-lt * 3.5)
                + 0.08 * np.sin(2 * math.pi * f * 4.0 * lt) * np.exp(-lt * 12.0)
            )
            pad += (0.28 if fi == 0 else 0.16) * tone * trem
        rhodes[idx0 : idx0 + ln] += pad * env * 0.34

        for b_step, amp in [(0, 0.34), (2.5, 0.20)]:
            bi = int((t0 + b_step * beat_sec) * SR)
            bln = min(int(1.2 * SR), n - bi)
            if bln <= 0:
                break
            bt = np.arange(bln) / SR
            bf = ch[0] * 0.5
            bwave = np.sin(2 * math.pi * bf * bt) * (1.0 - np.exp(-bt * 45.0)) * np.exp(-bt * 2.4)
            bass[bi : bi + bln] += bwave * amp

        for step in range(8):
            si = int((t0 + step * beat_sec * 0.5) * SR)
            if step in (0, 4):
                kln = min(int(0.14 * SR), n - si)
                if kln > 0:
                    kt = np.arange(kln) / SR
                    kick = np.sin(2 * math.pi * (82.0 * np.exp(-kt * 26.0) + 42.0) * kt) * np.exp(-kt * 18.0)
                    perc[si : si + kln] += kick * 0.20
            elif step in (2, 6):
                rln = min(int(0.045 * SR), n - si)
                if rln > 0:
                    rt = np.arange(rln) / SR
                    rim = (np.sin(2 * math.pi * 680.0 * rt) + 0.5 * rng.normal(0, 0.3, rln)) * np.exp(-rt * 75.0)
                    perc[si : si + rln] += rim * 0.09
            else:
                sln = min(int(0.03 * SR), n - si)
                if sln > 0:
                    st = np.arange(sln) / SR
                    shk = rng.normal(0, 0.25, sln) * np.exp(-st * 90.0)
                    perc[si : si + sln] += shk * 0.045

        for m_i, beat_pos in enumerate([0.5, 1.5, 2.5, 3.5]):
            pi = int((t0 + beat_pos * beat_sec) * SR)
            pln = min(int(0.85 * SR), n - pi)
            if pln <= 0:
                break
            pt = np.arange(pln) / SR
            mf = melody[(bar * 2 + m_i) % len(melody)]
            note = (
                (np.sin(2 * math.pi * mf * pt) + 0.18 * np.sin(2 * math.pi * mf * 2 * pt) * np.exp(-pt * 8.0))
                * np.exp(-pt * 3.8)
                * (1.0 - np.exp(-pt * 180.0))
            )
            plucks[pi : pi + pln] += note * 0.10

    vo_duck = np.ones(n, dtype=np.float64)
    for s in timeline:
        if s["voEndSec"] <= s["voStartSec"]:
            continue
        s0, s1 = s["voStartSec"], s["voEndSec"]
        in_vo = np.clip((t - s0) / 0.15, 0.0, 1.0) * (1.0 - np.clip((t - s1) / 0.28, 0.0, 1.0))
        vo_duck *= 1.0 - 0.38 * in_vo

    fade = np.clip(t / 0.45, 0.0, 1.0) * np.clip((dur - t) / 1.5, 0.0, 1.0)
    mix = (rhodes + bass + perc + plucks) * vo_duck * fade

    raw_wav = tmp / "bgm_chill.wav"
    write_wav(raw_wav, mix)
    wav_to_mp3(raw_wav, out_dir / "bgm_chill.mp3", af="lowpass=f=4800,acompressor=threshold=-16dB:ratio=2.0,volume=0.85")


def gen_clean_sfx(tmp: Path, out_dir: Path = AUDIO_DIR) -> None:
    """Synthesize a rich, alive Cinematic Map Documentary SFX Library (48 kHz)."""
    rng = np.random.default_rng(202612)
    out_dir.mkdir(parents=True, exist_ok=True)

    def save_sfx(name: str, samples: np.ndarray, af: str = "", channels: int = 1) -> None:
        w = tmp / f"{name}.wav"
        write_wav(w, samples)
        wav_to_mp3(w, out_dir / f"{name}.mp3", af=af, channels=channels)

    # 1. Soft velvety map glide whoosh (0.78s)
    d = 0.78
    t = np.arange(int(d * SR)) / SR
    env = (np.sin(math.pi * t / d) ** 1.45)
    n_s = _moving_avg(rng.normal(0, 1.0, len(t)), 22)
    sub = np.sin(2 * math.pi * (62.0 + 38.0 * np.sin(math.pi * t / d)) * t) * 0.42
    save_sfx("sfx_whoosh_soft", (n_s * 0.95 + sub) * env, af="highpass=f=45,lowpass=f=2400")

    # 2. Cinematic satellite ZOOM IN dive (0.95s)
    d = 0.95
    t = np.arange(int(d * SR)) / SR
    p = t / d
    env_air = (p ** 1.6) * ((1.0 - p) ** 0.75) * 4.5
    air_n = _moving_avg(rng.normal(0, 1.0, len(t)), 14)
    freq_rise = 85.0 + 260.0 * (p ** 2.2)
    phase_rise = np.cumsum(2 * math.pi * freq_rise / SR)
    sweep_tone = np.sin(phase_rise) * 0.24 * env_air
    tl = np.maximum(0.0, t - 0.62)
    land_mask = (t >= 0.62).astype(np.float64)
    sub_hit = np.sin(2 * math.pi * (78.0 * np.exp(-tl * 11.0) + 38.0) * tl) * np.exp(-tl * 8.5) * land_mask * 0.65
    sig = air_n * env_air * 0.55 + sweep_tone + sub_hit
    save_sfx("sfx_whoosh_zoom_in", sig, af="highpass=f=35,lowpass=f=3200,aecho=0.6:0.4:45:0.18")

    # 3. Cinematic ZOOM OUT pullback (0.95s)
    d = 0.95
    t = np.arange(int(d * SR)) / SR
    p = t / d
    env = np.sin(math.pi * p) ** 1.25 * np.exp(-p * 0.6)
    air_n = _moving_avg(rng.normal(0, 1.0, len(t)), 18)
    freq_fall = 320.0 * np.exp(-p * 1.9) + 52.0
    phase_fall = np.cumsum(2 * math.pi * freq_fall / SR)
    sig = (air_n * 0.75 + np.sin(phase_fall) * 0.34) * env
    save_sfx("sfx_whoosh_zoom_out", sig, af="highpass=f=40,lowpass=f=2600,aecho=0.7:0.5:65:0.22")

    # 4. Crisp horizontal camera PAN silk glide (0.62s)
    d = 0.62
    t = np.arange(int(d * SR)) / SR
    env = np.sin(math.pi * t / d) ** 1.6
    air_n = _moving_avg(rng.normal(0, 1.0, len(t)), 16)
    chime_whisp = np.sin(2 * math.pi * (240.0 + 140.0 * (t / d)) * t) * 0.16
    save_sfx("sfx_whoosh_pan", (air_n * 0.85 + chime_whisp) * env, af="highpass=f=140,lowpass=f=2800")

    # 5. Tactile wooden-glass MAP PIN DROP (0.32s)
    d = 0.32
    t = np.arange(int(d * SR)) / SR
    click = rng.normal(0, 0.65, len(t)) * np.exp(-t * 220.0)
    wood_body = np.sin(2 * math.pi * (420.0 * np.exp(-t * 24.0) + 195.0) * t) * np.exp(-t * 22.0) * 0.72
    glass_ping = (np.sin(2 * math.pi * 1046.5 * t) * 0.28 + np.sin(2 * math.pi * 1568.0 * t) * 0.14) * np.exp(-t * 16.0)
    save_sfx("sfx_pin_drop", click + wood_body + glass_ping, af="highpass=f=90,lowpass=f=6000")

    # 6. Crisp minimalist UI DATA POP/TICK (0.22s)
    d = 0.22
    t = np.arange(int(d * SR)) / SR
    pop = (
        np.sin(2 * math.pi * (920.0 * np.exp(-t * 20.0) + 460.0) * t) * 0.75
        + 0.32 * np.sin(2 * math.pi * 1380.0 * t) * np.exp(-t * 24.0)
        + 0.20 * rng.normal(0, 0.4, len(t)) * np.exp(-t * 180.0)
    ) * np.exp(-t * 24.0)
    save_sfx("sfx_pop_tick", pop, af="highpass=f=120")

    # 7. Crisp telemetry COUNTER DOUBLE-TICK (0.30s)
    d = 0.30
    t = np.arange(int(d * SR)) / SR
    sig = np.zeros(len(t), dtype=np.float64)
    for onset, f0, amp in [(0.0, 1180.0, 0.65), (0.095, 1480.0, 0.80)]:
        dt = np.maximum(0.0, t - onset)
        m = (t >= onset).astype(np.float64)
        sig += (np.sin(2 * math.pi * f0 * dt) + 0.35 * np.sin(2 * math.pi * f0 * 1.5 * dt)) * np.exp(-dt * 42.0) * m * amp
    save_sfx("sfx_counter_tick", sig, af="highpass=f=220")

    # 8. Glowing RADAR / RADIUS RING PING (1.35s)
    d = 1.35
    t = np.arange(int(d * SR)) / SR
    atk = 1.0 - np.exp(-t * 85.0)
    ring1 = np.sin(2 * math.pi * 587.33 * t) * np.exp(-t * 2.8) * 0.55
    ring2 = np.sin(2 * math.pi * 880.00 * t) * np.exp(-t * 3.6) * 0.38
    ring3 = np.sin(2 * math.pi * 1174.66 * t) * np.exp(-t * 5.0) * 0.22
    sub_pulse = np.sin(2 * math.pi * 146.83 * t) * np.exp(-t * 4.5) * 0.40
    save_sfx("sfx_radar_ping", (ring1 + ring2 + ring3 + sub_pulse) * atk, af="aecho=0.75:0.55:140:0.28")

    # 9. Silky GLOWING ROUTE DRAW shimmer (1.45s)
    d = 1.45
    t = np.arange(int(d * SR)) / SR
    p = t / d
    env = np.sin(math.pi * p) ** 1.15
    chalk = _moving_avg(rng.normal(0, 0.45, len(t)), 10) * 0.42
    spark = np.zeros(len(t), dtype=np.float64)
    notes = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]
    for i, nf in enumerate(notes):
        on = 0.08 + i * 0.19
        dt = np.maximum(0.0, t - on)
        m = (t >= on).astype(np.float64)
        spark += np.sin(2 * math.pi * nf * dt) * np.exp(-dt * 14.0) * m * 0.26
    save_sfx("sfx_route_draw", (chalk + spark) * env, af="highpass=f=240,lowpass=f=5200,aecho=0.6:0.5:90:0.22")

    # 10. Subtle Historical BRONZE / GAMELAN BLOOM (1.85s)
    d = 1.85
    t = np.arange(int(d * SR)) / SR
    atk = 1.0 - np.exp(-t * 35.0)
    shimmer = 1.0 + 0.18 * np.sin(2 * math.pi * 3.2 * t)
    gong = (
        0.65 * np.sin(2 * math.pi * 110.0 * t) * np.exp(-t * 1.45) * shimmer
        + 0.45 * np.sin(2 * math.pi * 220.0 * t) * np.exp(-t * 1.85)
        + 0.28 * np.sin(2 * math.pi * 329.63 * t) * np.exp(-t * 2.4)
        + 0.18 * np.sin(2 * math.pi * 493.88 * t) * np.exp(-t * 3.1)
        + 0.12 * np.sin(2 * math.pi * 659.25 * t) * np.exp(-t * 4.0)
    ) * atk
    save_sfx("sfx_split_gong", gong, af="lowpass=f=3600,aecho=0.7:0.6:150:0.25")

    # 11. Organic Walking FOOTSTEPS rhythm (2.4s)
    d = 2.40
    t = np.arange(int(d * SR)) / SR
    steps = np.zeros(len(t), dtype=np.float64)
    for i in range(6):
        on = 0.08 + i * 0.37
        dt = np.maximum(0.0, t - on)
        m = (t >= on).astype(np.float64)
        heel = np.sin(2 * math.pi * (125.0 * np.exp(-dt * 28.0) + 55.0) * dt) * np.exp(-dt * 32.0) * 0.65
        scuff = _moving_avg(rng.normal(0, 0.55, len(t)), 8) * np.exp(-dt * 48.0) * 0.48
        amp = 0.92 if i % 2 == 0 else 0.78
        steps += (heel + scuff) * m * amp
    env_all = np.clip(t / 0.12, 0, 1) * np.clip((d - t) / 0.35, 0, 1)
    save_sfx("sfx_footsteps_walk", steps * env_all, af="highpass=f=65,lowpass=f=3400")

    # 12. Gentle Breeze & valley atmosphere (2.2s)
    d = 2.20
    t = np.arange(int(d * SR)) / SR
    p = t / d
    wave_env = (np.sin(math.pi * p) ** 1.3) * (0.72 + 0.28 * np.sin(2 * math.pi * 0.85 * t))
    ocean = _moving_avg(rng.normal(0, 0.85, len(t)), 24)
    breeze_tone = np.sin(2 * math.pi * 174.61 * t) * 0.09 * np.sin(math.pi * p)
    save_sfx("sfx_harbor_breeze", ocean * wave_env + breeze_tone, af="highpass=f=120,lowpass=f=1850")

    # 13. Warm OUTRO CHIME (2.1s)
    d = 2.10
    t = np.arange(int(d * SR)) / SR
    env = (1.0 - np.exp(-t * 16.0)) * np.exp(-t * 1.65)
    chime = (
        np.sin(2 * math.pi * 349.23 * t)
        + 0.72 * np.sin(2 * math.pi * 440.00 * t)
        + 0.54 * np.sin(2 * math.pi * 523.25 * t)
        + 0.42 * np.sin(2 * math.pi * 659.25 * t)
        + 0.22 * np.sin(2 * math.pi * 783.99 * t) * np.exp(-t * 2.5)
    ) * env * 0.36
    save_sfx("sfx_outro_chime", chime, af="aecho=0.65:0.65:130:0.28")

    # 14. Mountain / Kota Angin wind breeze (2.6s)
    d = 2.60
    t = np.arange(int(d * SR)) / SR
    p = t / d
    gust_env = (np.sin(math.pi * p) ** 1.15) * (0.55 + 0.45 * np.sin(2 * math.pi * (0.65 * t + 0.25 * p * p)))
    wind_body = _moving_avg(rng.normal(0, 1.0, len(t)), 14)
    wind_whistle_f = 240.0 + 190.0 * np.sin(math.pi * p) ** 1.6 + 35.0 * np.sin(2 * math.pi * 2.1 * t)
    wind_phase = np.cumsum(2 * math.pi * wind_whistle_f / SR)
    whistle = np.sin(wind_phase) * 0.16 * (np.sin(math.pi * p) ** 1.8)
    low_rumble = np.sin(2 * math.pi * (58.0 + 24.0 * np.sin(math.pi * p)) * t) * 0.28
    save_sfx("sfx_wind_kumbang", (wind_body * 0.85 + whistle + low_rumble) * gust_env, af="highpass=f=45,lowpass=f=2400,aecho=0.7:0.5:85:0.22")

    # 15. Ascending ELEVATION RISE telemetry chime (1.6s)
    d = 1.60
    t = np.arange(int(d * SR)) / SR
    sig = np.zeros(len(t), dtype=np.float64)
    for onset, freq, amp in [(0.04, 392.0, 0.45), (0.36, 523.25, 0.55), (0.68, 659.25, 0.65), (1.02, 880.0, 0.80)]:
        dt = np.maximum(0.0, t - onset)
        m = (t >= onset).astype(np.float64)
        tone = (np.sin(2 * math.pi * freq * dt) + 0.30 * np.sin(2 * math.pi * freq * 2.0 * dt) * np.exp(-dt * 9.0)) * np.exp(-dt * 7.5)
        sig += tone * m * amp
    save_sfx("sfx_elevation_rise", sig, af="highpass=f=150,aecho=0.65:0.55:95:0.24")

    # 16. Crisp COOL MOUNTAIN SHIMMER (1.5s)
    d = 1.50
    t = np.arange(int(d * SR)) / SR
    env = (1.0 - np.exp(-t * 24.0)) * np.exp(-t * 2.4)
    chill = (
        0.38 * np.sin(2 * math.pi * 1046.5 * t)
        + 0.32 * np.sin(2 * math.pi * 1318.5 * t) * np.exp(-t * 1.4)
        + 0.26 * np.sin(2 * math.pi * 1568.0 * t) * np.exp(-t * 2.1)
        + 0.18 * np.sin(2 * math.pi * 2093.0 * t) * np.exp(-t * 3.0)
        + 0.22 * _moving_avg(rng.normal(0, 0.5, len(t)), 8) * np.sin(math.pi * t / d)
    ) * env
    save_sfx("sfx_temp_chill", chill, af="highpass=f=320,aecho=0.7:0.6:120:0.26")
