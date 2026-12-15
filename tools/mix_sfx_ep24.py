"""Pre-mix precision-timed Cinematic Stereo SFX cues for Majalengkalogi Episode 24."""
from __future__ import annotations

import json
import math
import subprocess
import tempfile
from pathlib import Path
import numpy as np

from audio_utils import SR, _moving_avg, wav_to_mp3, write_wav

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "public" / "audio" / "ep24"
TIMELINE_JSON = ROOT / "src" / "ep24_timeline.json"


def load_sfx_mono(path: Path) -> np.ndarray:
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"])
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def ensure_custom_sfx(tmp: Path) -> None:
    rng = np.random.default_rng(2026121424)
    # 1. Documentary Harmonic Chime (1.45s)
    d = 1.45
    t = np.arange(int(d * SR)) / SR
    sig = (
        np.sin(2 * math.pi * 196.0 * t) * np.exp(-t * 2.5) * 0.42
        + np.sin(2 * math.pi * 293.66 * t) * np.exp(-t * 3.2) * 0.28
        + np.sin(2 * math.pi * 587.33 * t) * np.exp(-t * 5.0) * 0.14
    )
    air = _moving_avg(rng.normal(0, 0.28, len(t)), 16) * np.sin(math.pi * np.minimum(1.0, t / d)) * 0.16
    env_in = np.minimum(1.0, t / 0.016)
    w_sig = tmp / "sfx_doc_chime.wav"
    write_wav(w_sig, (sig + air) * env_in)
    wav_to_mp3(w_sig, AUDIO_DIR / "sfx_doc_chime.mp3", af="highpass=f=85,lowpass=f=3800,aecho=0.72:0.50:80:0.22", channels=1)

    # 2. Silky Zoom Dive (1.10s)
    d = 1.10
    t = np.arange(int(d * SR)) / SR
    p = t / d
    env = np.sin(math.pi * (p ** 0.82)) ** 1.35
    air_low = _moving_avg(rng.normal(0, 0.82, len(t)), 24)
    air_hi = _moving_avg(rng.normal(0, 0.52, len(t)), 7) * (p ** 1.2)
    sweep_f = 135.0 + 340.0 * (p ** 1.55)
    sweep_tone = np.sin(np.cumsum(2 * math.pi * sweep_f / SR)) * 0.14 * (np.sin(math.pi * p) ** 1.4)
    w_dive = tmp / "sfx_zoom_dive.wav"
    write_wav(w_dive, (air_low * 0.72 + air_hi * 0.50 + sweep_tone) * env)
    wav_to_mp3(w_dive, AUDIO_DIR / "sfx_zoom_dive.mp3", af="highpass=f=90,lowpass=f=4200,aecho=0.6:0.4:45:0.15", channels=1)

    # 3. Focus Lock (0.68s)
    d = 0.68
    t = np.arange(int(d * SR)) / SR
    click = rng.normal(0, 0.62, len(t)) * np.exp(-t * 165.0) * 0.34
    dt = np.maximum(0.0, t - 0.035)
    tone = (np.sin(2 * math.pi * 659.25 * dt) * np.exp(-dt * 11.0) * 0.44 + np.sin(2 * math.pi * 987.77 * dt) * np.exp(-dt * 13.5) * 0.28) * (t >= 0.035)
    w_lock = tmp / "sfx_lens_lock.wav"
    write_wav(w_lock, click + tone)
    wav_to_mp3(w_lock, AUDIO_DIR / "sfx_lens_lock.mp3", af="highpass=f=180,aecho=0.65:0.45:70:0.20", channels=1)


def main() -> None:
    tl = json.loads(TIMELINE_JSON.read_text(encoding="utf-8"))
    dur = float(tl["durationSec"]) + 0.5
    scenes = {s["id"]: s for s in tl["scenes"]}

    def t_at(beat_id: str, pct: float = 0.0, offset_s: float = 0.0) -> float:
        s = scenes[beat_id]
        return float(s["startSec"]) + (float(s["endSec"]) - float(s["startSec"])) * pct + offset_s

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        ensure_custom_sfx(tmp)
        cues = [
            (t_at("beat01_hook", 0.0, 0.05), "sfx_doc_chime.mp3", 0.42, 0.0),
            (t_at("beat01_hook", 0.50), "sfx_lens_lock.mp3", 0.38, 0.0),
            (t_at("beat02_lokasi", 0.0), "sfx_zoom_dive.mp3", 0.40, 0.0),
            (t_at("beat02_lokasi", 0.18), "sfx_route_draw.mp3", 0.40, -0.10),
            (t_at("beat02_lokasi", 0.56), "sfx_pin_drop.mp3", 0.40, 0.10),
            (t_at("beat03_fakta", 0.0), "sfx_zoom_dive.mp3", 0.40, 0.0),
            (t_at("beat03_fakta", 0.26), "sfx_doc_chime.mp3", 0.40, 0.0),
            (t_at("beat04_detail", 0.0), "sfx_whoosh_pan.mp3", 0.38, 0.0),
            (t_at("beat04_detail", 0.24), "sfx_radar_ping.mp3", 0.36, -0.10),
            (t_at("beat04_detail", 0.62), "sfx_pop_tick.mp3", 0.36, 0.10),
            (t_at("beat05_konteks", 0.0), "sfx_whoosh_zoom_out.mp3", 0.38, 0.0),
            (t_at("beat05_konteks", 0.22), "sfx_pop_tick.mp3", 0.38, -0.12),
            (t_at("beat05_konteks", 0.58), "sfx_pop_tick.mp3", 0.38, 0.12),
            (t_at("beat06_penutup", 0.0), "sfx_whoosh_zoom_out.mp3", 0.38, 0.0),
            (t_at("beat06_penutup", 0.34), "sfx_doc_chime.mp3", 0.36, 0.0),
            (t_at("beat06_penutup", 0.72), "sfx_pop_tick.mp3", 0.36, 0.0),
            (t_at("beat12_outro", 0.0, 0.06), "sfx_outro_chime.mp3", 0.48, 0.0),
        ]
        n = int(math.ceil(dur * SR))
        stereo = np.zeros((n, 2), dtype=np.float64)
        cache: dict[str, np.ndarray] = {}
        for t0, fname, gain, pan in cues:
            fpath = AUDIO_DIR / fname
            if not fpath.is_file():
                continue
            if fname not in cache:
                cache[fname] = load_sfx_mono(fpath)
            sig = cache[fname]
            idx0 = max(0, int(round(t0 * SR)))
            ln = min(len(sig), n - idx0)
            if ln <= 0:
                continue
            ang = (pan + 1.0) * 0.25 * math.pi
            stereo[idx0 : idx0 + ln, 0] += sig[:ln] * gain * math.cos(ang) * math.sqrt(2.0)
            stereo[idx0 : idx0 + ln, 1] += sig[:ln] * gain * math.sin(ang) * math.sqrt(2.0)
        stereo = np.tanh(stereo * 1.05) / 1.05
        wav = tmp / "sfx_master.wav"
        write_wav(wav, stereo)
        wav_to_mp3(wav, AUDIO_DIR / "sfx_master.mp3", channels=2)
        print(f"Pre-mixed {len(cues)} stereo SFX cues -> {AUDIO_DIR / 'sfx_master.mp3'}", flush=True)


if __name__ == "__main__":
    main()
