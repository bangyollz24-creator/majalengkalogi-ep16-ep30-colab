"""One-command permanent multi-episode production flow (`FLOW TETAP`) for Majalengkalogi (@majalengkalogi):
  1. (Optional / if missing) Fetch satellite tiles, OSM polygons & OSRM routes
  2. Synthesize smooth-relaxed female Indonesian (+ light Sundanese Majalengka) narration via Gemini TTS (Despina) + BGM + SFX + DP Whisper alignment
  3. Build editorial bottom-left vertical-bar subtitle chunks
  4. Typecheck TypeScript (`tsc --noEmit`)
  5. Render vertical 1080x1920 30fps Remotion video
  6. Loudness normalize final mix to -14 LUFS + faststart + enforce <= 90.0s duration cap

Usage:
  python tools/jalankan_pipeline.py --episode ep01
  python tools/jalankan_pipeline.py --episode ep01 --rebuild-maps
  python tools/jalankan_pipeline.py --episode ep01 --skip-tts
  python tools/jalankan_pipeline.py --episode ep01 --voice Vindemiatrix
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from episode_paths import resolve_episode

ROOT = Path(__file__).resolve().parent.parent
MAX_DURATION_SEC = 90.0


def run_step(title: str, cmd: list[str]) -> None:
    print(f"\n=== {title} ===", flush=True)
    print(f"$ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Flow Tetap Majalengkalogi (Multi-Episode Smooth Female Gemini TTS + Remotion 3D Map)")
    ap.add_argument("--episode", type=str, default="ep01", help="Episode ID: ep01, ep02, ...")
    ap.add_argument("--rebuild-maps", action="store_true", help="Force re-download satellite tiles & OSM/OSRM routes")
    ap.add_argument("--skip-tts", action="store_true", help="Skip Gemini TTS generation and reuse existing audio")
    ap.add_argument("--tts-mode", choices=("single", "two-part", "per-scene"), default="single")
    ap.add_argument("--model", type=str, default="", help="Override GEMINI_TTS_MODEL")
    ap.add_argument("--voice", type=str, default="", help="Override GEMINI_TTS_VOICE (default: Despina)")
    ap.add_argument("--output", type=str, default="", help="Override final normalized MP4 path")
    ap.add_argument("--concurrency", type=int, default=4, help="Remotion render concurrency")
    ap.add_argument("--allow-over-90s", action="store_true", help="Izinkan durasi > 90.0 detik tanpa fail-safe error")
    args = ap.parse_args()

    cfg = resolve_episode(args.episode)
    py = sys.executable
    out_final = Path(args.output) if args.output else cfg.final_mp4
    out_final.parent.mkdir(parents=True, exist_ok=True)

    # 1. Satellite plates & geographic routes
    if args.rebuild_maps or not cfg.geo_json.is_file():
        if not cfg.map_script.is_file():
            raise FileNotFoundError(f"Map builder script tidak ditemukan: {cfg.map_script}")
        run_step(f"1/6 Build Satellite Map Plates & OSRM Routes [{cfg.episode_id}]", [py, str(cfg.map_script)])
    else:
        print(f"\n=== 1/6 Map Plates Ready [{cfg.episode_id}] (use --rebuild-maps to refresh) ===", flush=True)

    # 2. Smooth Female Gemini TTS + BGM + SFX + DP timeline alignment
    if not args.skip_tts:
        tts_cmd = [py, "tools/buat_audio_gemini_tts.py", "--episode", cfg.episode_id, "--mode", args.tts_mode]
        if args.model:
            tts_cmd += ["--model", args.model]
        if args.voice:
            tts_cmd += ["--voice", args.voice]
        run_step(f"2/6 Synthesize Smooth Female Gemini TTS (Despina) + BGM & SFX [{cfg.episode_id}]", tts_cmd)
    else:
        print(f"\n=== 2/6 Skip Gemini TTS [{cfg.episode_id}] (--skip-tts) ===", flush=True)

    # 2b. Optional stereo SFX master pre-mix
    sfx_mixer = ROOT / "tools" / f"mix_sfx_{cfg.episode_id}.py"
    if sfx_mixer.is_file():
        run_step(f"2b/6 Pre-Mix Stereo Cinematic SFX Track [{cfg.episode_id}]", [py, str(sfx_mixer)])

    # 3. Subtitles
    run_step(f"3/6 Build Editorial Whisper-Aligned Subtitles [{cfg.episode_id}]", [py, "tools/transkrip_captions.py", "--episode", cfg.episode_id])

    # 4. TypeScript check
    tsc_bin = str(ROOT / "node_modules" / ".bin" / ("tsc.cmd" if os.name == "nt" else "tsc"))
    run_step("4/6 TypeScript Check", [tsc_bin, "--noEmit", "-p", "."])

    # 5. Remotion Render
    remotion_bin = str(ROOT / "node_modules" / ".bin" / ("remotion.cmd" if os.name == "nt" else "remotion"))
    gl_backend = os.environ.get("REMOTION_GL") or ("angle" if os.name == "nt" else "swangle")
    run_step(
        f"5/6 Render Remotion 1080x1920 30fps ({cfg.composition_id})",
        [
            remotion_bin, "render", "src/index.ts", cfg.composition_id, str(cfg.raw_mp4),
            f"--gl={gl_backend}", "--crf=16", "--audio-bitrate=256k", f"--concurrency={args.concurrency}",
        ],
    )

    # 6. Loudnorm -14 LUFS + faststart + remove raw intermediate
    run_step(
        "6/6 Normalize Final Audio (-14 LUFS) + TikTok-safe H.264 + Faststart",
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(cfg.raw_mp4),
            # TikTok-safe video (12 Des 2026): limited range bt709, keyframe tiap 2 detik, bitrate maks 12 Mbps
            # (ep04 Majalengka 20-34 Mbps beruntun di detik 40-49 bikin editor TikTok berhenti di 0:49).
            # File full range hasil -c:v copy sempat macet di editor TikTok (Majalengka ep04).
            "-vf", "scale=1080:1920:out_range=tv,format=yuv420p",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.1", "-crf", "17", "-maxrate", "12M", "-bufsize", "24M", "-g", "60", "-preset", "medium",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
            "-movflags", "+faststart",
            str(out_final),
        ],
    )
    if cfg.raw_mp4.is_file() and cfg.raw_mp4.resolve() != out_final.resolve():
        cfg.raw_mp4.unlink(missing_ok=True)

    # 6b. Auto-generate minimal editorial TikTok Cover (Standar Sampul Logi v2)
    cover_script = ROOT / "tools" / "buat_sampul_tiktok.py"
    if cover_script.is_file():
        run_step(f"6b/6 Generate TikTok Cover Minimal Editorial [{cfg.episode_id}]", [py, str(cover_script), "--episode", cfg.episode_id])

    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration,size",
        "-of", "default=noprint_wrappers=1", str(out_final),
    ]).decode().strip()
    print(f"\nFLOW TETAP MAJALENGKALOGI [{cfg.episode_id}] -> {out_final}\n{probe}", flush=True)

    dur_val = 0.0
    for line in probe.splitlines():
        if line.startswith("duration="):
            try:
                dur_val = float(line.split("=", 1)[1].strip())
            except ValueError:
                pass
    ep_meta = json.loads(cfg.episode_json.read_text(encoding="utf-8"))
    max_dur = float(ep_meta.get("maxDurationSec", MAX_DURATION_SEC))
    if dur_val > max_dur:
        print(
            f"\n[PERINGATAN] PERINGATAN: Durasi melampaui batas maksimal {max_dur:.1f} detik Majalengkalogi! "
            f"(Terukur: {dur_val:.2f}s)",
            flush=True,
        )
        if not args.allow_over_90s:
            raise SystemExit(2)


if __name__ == "__main__":
    main()
