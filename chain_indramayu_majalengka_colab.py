"""Zero-secret Colab auto-chain runner:
  1. Finishes remaining 7 episodes of Indramayulogi (ep20, ep22, ep26..ep30, voice=Achird, <=80s)
     saving straight to /content/drive/MyDrive/Ciayumajakuninglogi/Indramayulogi/
  2. Immediately continues into Majalengkalogi (all 15 episodes ep16..ep30, voice=Despina, <=80s)
     saving straight to /content/drive/MyDrive/Ciayumajakuninglogi/Majalengkalogi/ (+ covers to 00_Sampul-IG/)

Assumes Google Drive is already mounted at /content/drive inside an active Colab runtime.
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys

MYDRIVE = pathlib.Path("/content/drive/MyDrive")


def run_stream(cmd: list[str], cwd: pathlib.Path, env: dict[str, str] | None = None) -> int:
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        print(line, end="", flush=True)
    return proc.wait()


def run_indramayulogi() -> int:
    print("\n================ [1/2] INDRAMAYULOGI EP 16..30 (SISA 7 EP) ================", flush=True)
    drive_work = MYDRIVE / "Colab_Render_Indramayulogi"
    drive_out = MYDRIVE / "Ciayumajakuninglogi" / "Indramayulogi"
    work = pathlib.Path("/content/indramayulogi_work")

    assert (drive_work / "indramayulogi_ep16_ep30_bundle.zip").is_file(), "Bundle Indramayulogi tidak ditemukan!"
    assert (drive_work / ".env.local").is_file(), ".env.local Indramayulogi tidak ditemukan!"
    drive_out.mkdir(parents=True, exist_ok=True)

    # Print old progress errors for ep20/ep22 if present
    pf = drive_work / "progress_ep16_ep30.json"
    if pf.is_file():
        try:
            old_p = json.loads(pf.read_text(encoding="utf-8"))
            for ep in ("ep20", "ep22"):
                if ep in old_p:
                    print(f"[DIAGNOSA LAMA {ep}] {old_p[ep]}", flush=True)
        except Exception:
            pass

    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "--upgrade", "google-genai", "faster-whisper", "pillow", "numpy", "requests"],
        check=True,
    )

    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)
    subprocess.run(["unzip", "-q", str(drive_work / "indramayulogi_ep16_ep30_bundle.zip"), "-d", str(work)], check=True)

    # Apply mandatory 4 patches: ep16 spec collision, Achird lock, Whisper CPU int8, --gl=swangle
    old_spec = work / "data" / "ep16_ep30_map_specs.json"
    new_spec = work / "data" / "_map_specs_ep16_ep30.json"
    if old_spec.is_file():
        old_spec.rename(new_spec)
    p_map = work / "tools" / "buat_peta_from_spec.py"
    p_map.write_text(
        p_map.read_text(encoding="utf-8").replace("ep16_ep30_map_specs.json", "_map_specs_ep16_ep30.json"),
        encoding="utf-8",
    )

    p_run = work / "tools" / "colab_run_ep16_ep30.py"
    txt = p_run.read_text(encoding="utf-8")
    txt = txt.replace("if k and v and k not in os.environ:", 'if k in ("GEMINI_API_KEY", "GEMINI_API_KEYS") and v:')
    txt = txt.replace(
        'os.environ.setdefault("GEMINI_TTS_VOICE", "Achird")',
        'os.environ["GEMINI_TTS_VOICE"] = "Achird"; os.environ["WHISPER_DEVICE"] = "cpu"; os.environ["WHISPER_MODEL"] = "small"',
    )
    txt = txt.replace('"--mode", "single"])', '"--mode", "single", "--voice", "Achird"])')
    txt = txt.replace('gl_flag = "--gl=angle" if os.name == "nt" else "--gl=swiftshader"', 'gl_flag = "--gl=swangle"')
    p_run.write_text(txt, encoding="utf-8")

    for n in range(16, 31):
        shutil.rmtree(work / "public" / "audio" / f"ep{n:02d}", ignore_errors=True)

    subprocess.run(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=str(work), check=True)
    subprocess.run(["npx", "remotion", "browser", "ensure"], cwd=str(work), check=True)

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["GEMINI_TTS_VOICE"] = "Achird"
    env["WHISPER_DEVICE"] = "cpu"
    env["WHISPER_MODEL"] = "small"

    rc = run_stream(
        [
            sys.executable,
            "tools/colab_run_ep16_ep30.py",
            "--start", "16",
            "--end", "30",
            "--drive-out", str(drive_out),
            "--drive-work", str(drive_work),
            "--concurrency", "2",
        ],
        cwd=work,
        env=env,
    )
    print(f"\n=== [1/2] INDRAMAYULOGI SELESAI (rc={rc}) ===", flush=True)
    shutil.rmtree(work, ignore_errors=True)
    return rc


def run_majalengkalogi() -> int:
    print("\n================ [2/2] MAJALENGKALOGI EP 16..30 (15 EP) ================", flush=True)
    work = pathlib.Path("/content/majalengkalogi")
    drive_out = MYDRIVE / "Ciayumajakuninglogi" / "Majalengkalogi"
    drive_out.mkdir(parents=True, exist_ok=True)

    if work.exists():
        shutil.rmtree(work)
    subprocess.run(
        ["git", "clone", "--depth", "1", "https://github.com/bangyollz24-creator/majalengkalogi-ep16-ep30-colab.git", str(work)],
        check=True,
    )
    subprocess.run(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=str(work), check=True)
    subprocess.run(["npx", "remotion", "browser", "ensure"], cwd=str(work), check=True)

    env = os.environ.copy()
    env["REMOTION_GL"] = "swangle"
    env["WHISPER_DEVICE"] = "cpu"
    env["WHISPER_MODEL"] = "small"
    env["PYTHONUNBUFFERED"] = "1"

    rc = run_stream(
        [sys.executable, "tools/colab_render_ep16_ep30.py", "--start", "16", "--end", "30", "--concurrency", "2"],
        cwd=work,
        env=env,
    )

    # Also mirror generated covers into 00_Sampul-IG/ per SOP Repliz
    sampul_dir = drive_out / "00_Sampul-IG"
    sampul_dir.mkdir(parents=True, exist_ok=True)
    for cov in drive_out.glob("ep*/sampul_ep*_tiktok.png"):
        dst = sampul_dir / cov.name
        if not dst.is_file():
            shutil.copy2(cov, dst)

    print(f"\n=== [2/2] MAJALENGKALOGI SELESAI (rc={rc}) ===", flush=True)
    return rc


def ensure_system_deps() -> None:
    print("\n=== [0/2] Pastikan Node 20+, FFmpeg & Chromium libs siap di VM Colab ===", flush=True)
    cmd = (
        "set -e; "
        "if ! command -v node >/dev/null 2>&1 || [ \"$(node -v | cut -d. -f1 | tr -d v)\" -lt 20 ]; then "
        "  curl -fsSL https://deb.nodesource.com/setup_20.x | bash - >/dev/null; "
        "  apt-get install -y -qq nodejs >/dev/null; "
        "fi; "
        "apt-get update -qq; "
        "apt-get install -y -qq ffmpeg unzip libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 "
        "  libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libpango-1.0-0 "
        "  libcairo2 fonts-liberation >/dev/null 2>&1 || true; "
        "apt-get install -y -qq libasound2t64 >/dev/null 2>&1 || apt-get install -y -qq libasound2 >/dev/null 2>&1 || true; "
        "echo \"System OK: Node $(node -v) | npm $(npm -v) | ffmpeg $(ffmpeg -version | head -n 1)\""
    )
    subprocess.run(["bash", "-lc", cmd], check=True)


def main() -> None:
    assert (MYDRIVE / "Ciayumajakuninglogi").is_dir(), "Drive belum ter-mount di /content/drive/MyDrive!"
    shutil.rmtree("/content/kuninganologi", ignore_errors=True)
    ensure_system_deps()
    rc1 = run_indramayulogi()
    rc2 = run_majalengkalogi()
    print(f"\n=== AUTO-CHAIN COMPLETE | Indramayulogi rc={rc1} | Majalengkalogi rc={rc2} ===", flush=True)


if __name__ == "__main__":
    main()
