"""Resumable Google Colab batch renderer for Majalengkalogi Ep 16–30 (hard cap <= 80.0s).

Saves every finished episode (MP4 + caption_epXX_tiktok.txt + sampul_epXX_tiktok.png)
immediately to Google Drive (/content/drive/MyDrive/Ciayumajakuninglogi/Majalengkalogi/<slug>/),
and caches TTS audio + QA grids in /content/drive/MyDrive/_COLAB_MAJALENGKALOGI_EP16_EP30/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from episode_paths import resolve_episode

ROOT = Path(__file__).resolve().parent.parent


def probe_mp4(path: Path) -> tuple[float, int]:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration,size",
        "-of", "default=noprint_wrappers=1", str(path),
    ]).decode().strip()
    dur, size = 0.0, 0
    for line in out.splitlines():
        if line.startswith("duration="):
            dur = float(line.split("=", 1)[1].strip())
        elif line.startswith("size="):
            size = int(line.split("=", 1)[1].strip())
    return dur, size


def make_qa_grid(mp4: Path, out_grid: Path, dur: float) -> None:
    from PIL import Image

    out_grid.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = ROOT / "out" / "_qa_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    pcts = [0.09, 0.25, 0.41, 0.57, 0.73, 0.87, 0.97]
    imgs = []
    for idx, p in enumerate(pcts, start=1):
        t = max(0.5, min(dur - 0.4, dur * p))
        jpg = tmp_dir / f"b{idx}.jpg"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(mp4), "-frames:v", "1", str(jpg)],
            check=True,
        )
        imgs.append(Image.open(jpg).resize((360, 640)))
    grid = Image.new("RGB", (360 * 4, 640 * 2), (11, 21, 30))
    for i, im in enumerate(imgs):
        grid.paste(im, ((i % 4) * 360, (i // 4) * 640))
    grid.save(out_grid, quality=88)
    shutil.rmtree(tmp_dir, ignore_errors=True)


def append_log(log_file: Path, msg: str) -> None:
    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=16)
    ap.add_argument("--end", type=int, default=30)
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--drive-out", type=str, default="/content/drive/MyDrive/Ciayumajakuninglogi/Majalengkalogi")
    ap.add_argument("--colab-work", type=str, default="/content/drive/MyDrive/_COLAB_MAJALENGKALOGI_EP16_EP30")
    ap.add_argument("--force", action="store_true", help="Render ulang meski sudah ada di Drive")
    args = ap.parse_args()

    drive_out = Path(args.drive_out)
    colab_work = Path(args.colab_work)
    drive_out.mkdir(parents=True, exist_ok=True)
    colab_work.mkdir(parents=True, exist_ok=True)
    log_file = colab_work / "render_log.txt"
    cache_root = colab_work / "audio_cache"
    qa_root = colab_work / "qa_grids"

    env = os.environ.copy()
    env.setdefault("REMOTION_GL", "swangle")

    append_log(log_file, f"=== START COLAB BATCH EP {args.start:02d}..{args.end:02d} (cap <= 80.0s, concurrency={args.concurrency}, GL={env['REMOTION_GL']}) ===")

    ok_count = 0
    fail_list: list[str] = []

    for num in range(args.start, args.end + 1):
        ep_id = f"ep{num:02d}"
        cfg = resolve_episode(ep_id)
        ep_drive_dir = drive_out / cfg.slug
        target_mp4 = ep_drive_dir / cfg.final_mp4.name
        target_cap = ep_drive_dir / cfg.caption_txt.name
        target_cov = ep_drive_dir / cfg.cover_png.name

        if (
            not args.force
            and target_mp4.is_file() and target_mp4.stat().st_size > 10_000_000
            and target_cap.is_file()
            and target_cov.is_file()
        ):
            append_log(log_file, f"[{ep_id}] SKIP — sudah lengkap 3 file di Drive ({cfg.slug})")
            ok_count += 1
            continue

        t0 = time.time()
        append_log(log_file, f"[{ep_id}] MULAI render {cfg.slug} ...")

        # Restore cached audio/timeline if previously generated before a Colab disconnect
        ep_cache = cache_root / ep_id
        skip_tts = False
        if (ep_cache / "vo_master.mp3").is_file() and (ep_cache / f"{ep_id}_timeline.json").is_file():
            cfg.audio_dir.mkdir(parents=True, exist_ok=True)
            for item in ep_cache.glob("*"):
                if item.name.endswith("_timeline.json"):
                    shutil.copy2(item, cfg.timeline_json)
                elif item.name.endswith("_captions.json"):
                    shutil.copy2(item, cfg.captions_json)
                else:
                    shutil.copy2(item, cfg.audio_dir / item.name)
            skip_tts = True
            append_log(log_file, f"[{ep_id}] Memakai cache TTS/Whisper dari Drive (--skip-tts)")

        try:
            # If pre-synthesized raw_vo.mp3 is bundled (zero-secret mode), import & align with GPU Whisper first!
            raw_vo = cfg.audio_dir / "raw_vo.mp3"
            if not skip_tts and raw_vo.is_file():
                append_log(log_file, f"[{ep_id}] Importing pre-synthesized Despina VO + GPU Whisper alignment...")
                subprocess.run(
                    [sys.executable, "tools/buat_audio_gemini_tts.py", "--episode", ep_id, "--import-audio", str(raw_vo)],
                    cwd=str(ROOT), env=env, check=True,
                )
                skip_tts = True
            elif not skip_tts and not (ROOT / ".env.local").is_file() and not os.environ.get("GEMINI_API_KEYS") and not os.environ.get("GEMINI_API_KEY"):
                append_log(log_file, f"[{ep_id}] PENDING_VO — raw_vo.mp3 belum tersedia (menunggu kuota Gemini TTS reset 15:00 WIB), melewati dulu.")
                continue

            cmd = [
                sys.executable, "tools/jalankan_pipeline.py",
                "--episode", ep_id,
                "--concurrency", str(args.concurrency),
            ]
            if not (ROOT / "public" / "maps" / f"{ep_id}_wide.jpg").is_file():
                cmd.append("--rebuild-maps")
            if skip_tts:
                cmd.append("--skip-tts")

            subprocess.run(cmd, cwd=str(ROOT), env=env, check=True)

            # Save audio cache to Drive so restarts never waste TTS quota
            ep_cache.mkdir(parents=True, exist_ok=True)
            for item in cfg.audio_dir.glob("*"):
                if item.is_file():
                    shutil.copy2(item, ep_cache / item.name)
            if cfg.timeline_json.is_file():
                shutil.copy2(cfg.timeline_json, ep_cache / cfg.timeline_json.name)
            if cfg.captions_json.is_file():
                shutil.copy2(cfg.captions_json, ep_cache / cfg.captions_json.name)

            # Copy TikTok caption
            src_cap = ROOT / "data" / f"caption-{ep_id}-tiktok.txt"
            if src_cap.is_file():
                shutil.copy2(src_cap, cfg.caption_txt)

            # Verify <= 80.0s duration
            dur, sz = probe_mp4(cfg.final_mp4)
            if dur > 80.05:
                raise RuntimeError(f"Durasi {dur:.2f}s melebihi batas 80.0s!")

            # Copy all 3 deliverables to Google Drive immediately
            ep_drive_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(cfg.final_mp4, target_mp4)
            shutil.copy2(cfg.caption_txt, target_cap)
            shutil.copy2(cfg.cover_png, target_cov)

            # Extract QA grid to _COLAB folder (never inside Majalengkalogi Drive folder)
            try:
                make_qa_grid(cfg.final_mp4, qa_root / f"grid_{ep_id}.jpg", dur)
            except Exception as qa_exc:
                append_log(log_file, f"[{ep_id}] Warning QA grid: {qa_exc}")

            # Clean local out folder to keep Colab disk spacious
            shutil.rmtree(cfg.out_dir, ignore_errors=True)

            elapsed = time.time() - t0
            append_log(
                log_file,
                f"[{ep_id}] SELESAI & TERSIMPAN KE DRIVE! dur={dur:.2f}s | size={sz/1e6:.1f} MB | waktu={elapsed/60:.1f} mnt -> {ep_drive_dir}",
            )
            ok_count += 1
        except Exception as exc:
            append_log(log_file, f"[{ep_id}] GAGAL: {exc}")
            fail_list.append(ep_id)

    append_log(log_file, f"=== SELESAI BATCH: {ok_count}/{args.end - args.start + 1} sukses | gagal={fail_list} ===")
    if fail_list:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
