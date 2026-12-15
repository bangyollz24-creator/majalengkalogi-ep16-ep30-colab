"""Generate Majalengkalogi (@majalengkalogi) Educational Documentary Audio using Gemini TTS (`google-genai`),
with smooth, relaxed, silky female Indonesian storytelling intonation (+ light Sundanese Majalengka touches),
phonetic spelling support, single-take voice consistency, number-aware DP Whisper alignment,
chill documentary BGM, minimalist documentary SFX, and <= 90s duration enforcement.

Default permanent flow (`FLOW TETAP`):
  python tools/buat_audio_gemini_tts.py --episode ep01

Supports:
1. Auto-loading `GEMINI_API_KEY`, `GEMINI_API_KEYS`, `GEMINI_TTS_MODEL`, `GEMINI_TTS_VOICE` from `.env.local`,
   with automatic fallback ONLY for `GEMINI_API_KEY` / `GEMINI_API_KEYS` from `../01_Cirebologi/.env.local`
   (never inheriting Cirebologi's male voice `Charon` or Kuninganologi's `Sulafat`).
2. `--mode single` (default): 1 continuous expressive take for 100% consistent smooth female narrator tone (`Despina`),
   aligned millisecond-accurately to every beat via faster-whisper + Indonesian number-aware DP matching.
3. `--mode per-scene`: separate Gemini TTS call per beat (with automatic retry/backoff).
4. `--import-audio path/to/file.wav|mp3`: import external audio and align automatically.
"""
from __future__ import annotations

import argparse
import difflib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
import wave
from pathlib import Path
import numpy as np

from audio_utils import gen_chill_doc_bgm, gen_clean_sfx, read_wav_float, wav_to_mp3, write_wav
from episode_paths import EpisodeConfig, resolve_episode

ROOT = Path(__file__).resolve().parent.parent
EPISODE_JSON = ROOT / "data" / "ep01.json"
AUDIO_DIR = ROOT / "public" / "audio"
SRC_DIR = ROOT / "src"
WHISPER_CACHE_JSON = AUDIO_DIR / "whisper_words.json"
SR = 48000
MAX_DURATION_SEC = 90.0


def _read_env_dict(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and v:
            out[k] = v
    return out


def load_dotenv_files() -> None:
    """Load Majalengkalogi .env.local/.env first; fallback API keys only from Cirebologi."""
    for fname in (".env.local", ".env"):
        for k, v in _read_env_dict(ROOT / fname).items():
            if k not in os.environ:
                os.environ[k] = v

    # Fallback API keys only from sibling 01_Cirebologi (never inherit voice/model)
    cire_env = ROOT.parent / "01_Cirebologi" / ".env.local"
    if cire_env.is_file():
        cire_vals = _read_env_dict(cire_env)
        for key_name in ("GEMINI_API_KEY", "GEMINI_API_KEYS"):
            if not os.environ.get(key_name, "").strip() and cire_vals.get(key_name):
                os.environ[key_name] = cire_vals[key_name]


# ---------------------------------------------------------------------------
# Indonesian number-to-words & phonetic token normalization for exact alignment
# ---------------------------------------------------------------------------
_SATUAN = [
    "", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan",
    "sepuluh", "sebelas",
]


def angka_ke_kata_id(n: int) -> list[str]:
    if n < 0:
        return ["minus"] + angka_ke_kata_id(-n)
    if n == 0:
        return ["nol"]
    if n < 12:
        return [_SATUAN[n]]
    if n < 20:
        return [_SATUAN[n - 10], "belas"]
    if n < 100:
        out = [_SATUAN[n // 10], "puluh"]
        if n % 10:
            out += angka_ke_kata_id(n % 10)
        return out
    if n < 200:
        out = ["seratus"]
        if n % 100:
            out += angka_ke_kata_id(n % 100)
        return out
    if n < 1000:
        out = [_SATUAN[n // 100], "ratus"]
        if n % 100:
            out += angka_ke_kata_id(n % 100)
        return out
    if n < 2000:
        out = ["seribu"]
        if n % 1000:
            out += angka_ke_kata_id(n % 1000)
        return out
    if n < 1_000_000:
        out = angka_ke_kata_id(n // 1000) + ["ribu"]
        if n % 1000:
            out += angka_ke_kata_id(n % 1000)
        return out
    return [str(n)]


_PHONETIC_EXPAND = {
    "ktp": ["ka", "te", "pe"],
    "bat": ["be", "a", "te"],
    "cbn": ["ce", "be", "en"],
    "tni": ["te", "en", "i"],
    "pg": ["pe", "ge"],
    "h": ["ha"],
    "kh": ["kiai", "haji"],
    "voc": ["ve", "o", "ce"],
    "nu": ["en", "u"],
    "bmkg": ["be", "em", "ka", "ge"],
    "kai": ["ka", "a", "i"],
    "ciayumajakuning": ["ciayu", "majakuning"],
    "antarprovinsi": ["antar", "provinsi"],
    "enggak": ["nggak"],
    "gak": ["nggak"],
    "ga": ["nggak"],
    "tidak": ["nggak"],
    "sudah": ["udah"],
    "km": ["kilo"],
    "kilometer": ["kilo"],
    "ha": ["hektar"],
    "mdpl": ["em", "de", "pe", "el"],
    "sdn": ["es", "de", "en"],
    "ri": ["er", "i"],
    "pm": ["pe", "em"],
    "perda": ["perda"],
    "dprd": ["de", "pe", "er", "de"],
    "bappeda": ["bapeda"],
    "muri": ["muri"],
    "fifa": ["fifa"],
    "panyaweuyan": ["panyaweuyan"],
    "argapura": ["argapura"],
    "sukasari": ["sukasari"],
    "jatiwangi": ["jatiwangi"],
    "sindangkasih": ["sindang", "kasih"],
    "ciremai": ["ciremai"],
    "kadipaten": ["kadipaten"],
    "kertajati": ["kertajati"],
    "jalakotek": ["jalakotek"],
    "geuning": ["geuning"],
    "raos": ["raos"],
    "facto": ["fakto"],
    "whatsapp": ["watsap"],
    "youtube": ["yutub"],
}


def normalize_word_to_tokens(raw_word: str) -> list[str]:
    w = raw_word.lower().strip()
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", w):
        w = re.sub(r"[.,]", "", w)
    w = re.sub(r"[^a-z0-9]", "", w)
    if not w:
        return []
    if w.isdigit():
        return angka_ke_kata_id(int(w))
    if w in _PHONETIC_EXPAND:
        return list(_PHONETIC_EXPAND[w])
    return [w]


def expand_whisper_words(words: list[dict]) -> list[dict]:
    """Expand multi-token Whisper entries (e.g. '1.800' -> seribu/delapan/ratus) with proportional times."""
    expanded: list[dict] = []
    for w in words:
        toks = normalize_word_to_tokens(w["w"])
        if not toks:
            continue
        t0, t1 = float(w["t0"]), float(w["t1"])
        dt = max(0.02, t1 - t0)
        for i, tok in enumerate(toks):
            expanded.append({
                "tok": tok,
                "raw": w["w"],
                "t0": t0 + dt * (i / len(toks)),
                "t1": t0 + dt * ((i + 1) / len(toks)),
            })
    return expanded


def align_tokens_dp(script_toks: list[str], whisp_toks: list[str]) -> list[int | None]:
    """Monotonic global alignment (Needleman-Wunsch with fuzzy word similarity).
    Returns a list of length len(script_toks) giving matched index in whisp_toks (or None)."""
    n, m = len(script_toks), len(whisp_toks)
    if n == 0 or m == 0:
        return [None] * n

    gap_s = -0.35
    gap_w = -0.25

    dp = np.zeros((n + 1, m + 1), dtype=np.float32)
    bt = np.zeros((n + 1, m + 1), dtype=np.int8)

    for i in range(1, n + 1):
        dp[i, 0] = dp[i - 1, 0] + gap_s
        bt[i, 0] = 2
    for j in range(1, m + 1):
        dp[0, j] = dp[0, j - 1] + gap_w
        bt[0, j] = 3

    for i in range(1, n + 1):
        st = script_toks[i - 1]
        for j in range(1, m + 1):
            wt = whisp_toks[j - 1]
            if st == wt:
                sim = 1.0
            elif st[:3] == wt[:3] and len(st) >= 3 and len(wt) >= 3:
                sim = 0.65 + 0.35 * difflib.SequenceMatcher(None, st, wt).ratio()
            else:
                r = difflib.SequenceMatcher(None, st, wt).ratio()
                sim = (r * 1.4 - 0.55) if r >= 0.55 else -0.60

            v_diag = dp[i - 1, j - 1] + sim
            v_up = dp[i - 1, j] + gap_s
            v_left = dp[i, j - 1] + gap_w

            if v_diag >= v_up and v_diag >= v_left:
                dp[i, j] = v_diag
                bt[i, j] = 1
            elif v_up >= v_left:
                dp[i, j] = v_up
                bt[i, j] = 2
            else:
                dp[i, j] = v_left
                bt[i, j] = 3

    mapping: list[int | None] = [None] * n
    i, j = n, m
    while i > 0 or j > 0:
        move = bt[i, j]
        if move == 1 and i > 0 and j > 0:
            st, wt = script_toks[i - 1], whisp_toks[j - 1]
            if st == wt or difflib.SequenceMatcher(None, st, wt).ratio() >= 0.50:
                mapping[i - 1] = j - 1
            i -= 1
            j -= 1
        elif move == 2 and i > 0:
            i -= 1
        else:
            j -= 1
    return mapping


_SILKY_VOCAL_FILTERS = [
    "highpass=f=80",
    "equalizer=f=220:t=q:w=1.3:g=1.6",
    "equalizer=f=3400:t=q:w=1.6:g=0.7",
    "equalizer=f=6800:t=q:w=1.8:g=-0.8",
    "acompressor=threshold=-20dB:ratio=1.8:attack=12:release=110",
]


def decode_gemini_audio_to_48k_wav(audio_bytes: bytes, mime_type: str, out_wav: Path, tmp: Path, trim_silence: bool = True) -> None:
    """Handle both raw PCM (`audio/L16;rate=24000`) and WAV (`audio/wav`) with Silky Smooth Vocal Chain."""
    raw_in = tmp / f"{out_wav.stem}_raw.wav"
    if "wav" in (mime_type or "").lower() or audio_bytes[:4] == b"RIFF":
        raw_in.write_bytes(audio_bytes)
    else:
        m = re.search(r"rate=(\d+)", mime_type or "")
        sr_in = int(m.group(1)) if m else 24000
        with wave.open(str(raw_in), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr_in)
            wf.writeframes(audio_bytes)

    filters = []
    if trim_silence:
        filters += [
            "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-52dB:start_silence=0.04",
            "areverse,silenceremove=start_periods=1:start_duration=0.02:start_threshold=-50dB:start_silence=0.06,areverse",
        ]
    # Silky smooth vocal chain for Despina (warm low-mids, tame harshness, gentle compression)
    filters += _SILKY_VOCAL_FILTERS
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(raw_in), "-af", ",".join(filters), "-ar", str(SR), "-ac", "1", str(out_wav)],
        check=True,
    )


_SHARED_CIREBOLOGI_DIR = ROOT.parent / "01_Cirebologi"
ROUTER_STATE_JSON = (
    _SHARED_CIREBOLOGI_DIR / ".tts_router_state.json"
    if _SHARED_CIREBOLOGI_DIR.is_dir()
    else (ROOT / ".tts_router_state.json")
)


def _pacific_day_str() -> str:
    """Google AI Studio Free Tier daily quota resets at 00:00 Pacific Time (~15:00 WIB)."""
    from datetime import datetime, timedelta, timezone

    pt = timezone(timedelta(hours=-8))
    return datetime.now(pt).strftime("%Y-%m-%d")


def parse_api_key_pool(explicit_key_file: str = "") -> list[tuple[str, str]]:
    """Return ordered list of (label, api_key) from GEMINI_API_KEYS / GEMINI_API_KEY / --api-key-file."""
    entries: list[tuple[str, str]] = []
    seen_keys: set[str] = set()

    def add_entry(raw_item: str, idx_hint: int) -> None:
        item = raw_item.strip()
        if not item:
            return
        if ":" in item and not item.startswith(("AIza", "AQ.")):
            label, key = item.split(":", 1)
            label = label.strip() or f"key_{idx_hint}"
            key = key.strip()
        else:
            label, key = f"key_{idx_hint}", item
        if key and key not in seen_keys:
            seen_keys.add(key)
            entries.append((label, key))

    pool_raw = os.environ.get("GEMINI_API_KEYS", "").strip()
    if pool_raw:
        for i, chunk in enumerate(re.split(r"[,;\n]+", pool_raw), start=1):
            add_entry(chunk, i)

    single_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if single_key:
        add_entry(f"primary:{single_key}", len(entries) + 1)

    if explicit_key_file:
        f_txt = Path(explicit_key_file).read_text(encoding="utf-8").strip()
        for i, chunk in enumerate(re.split(r"[,;\n]+", f_txt), start=len(entries) + 1):
            add_entry(chunk, i)

    return entries


def _load_router_state() -> dict:
    today = _pacific_day_str()
    if ROUTER_STATE_JSON.is_file():
        try:
            st = json.loads(ROUTER_STATE_JSON.read_text(encoding="utf-8"))
            if st.get("ptDate") == today:
                return st
        except Exception:
            pass
    return {"ptDate": today, "activeLabel": "", "exhausted": []}


def _save_router_state(state: dict) -> None:
    safe = {
        "ptDate": state.get("ptDate", _pacific_day_str()),
        "activeLabel": state.get("activeLabel", ""),
        "exhausted": sorted(set(state.get("exhausted", []))),
    }
    ROUTER_STATE_JSON.write_text(json.dumps(safe, indent=2), encoding="utf-8")


def call_gemini_tts_with_retry(
    key_pool: list[tuple[str, str]],
    model_name: str,
    voice_name: str,
    prompt: str,
    allow_model_fallback: bool = False,
) -> tuple[bytes, str, str, str]:
    """Call Gemini TTS with automatic multi-key quota routing and strict model lock (no silent 2.5 downgrade)."""
    from google import genai
    from google.genai import types

    models_to_try = [model_name]
    if allow_model_fallback and "gemini-2.5-flash-preview-tts" not in models_to_try:
        models_to_try.append("gemini-2.5-flash-preview-tts")

    state = _load_router_state()
    exhausted: set[str] = set(state.get("exhausted", []))
    active_label: str = state.get("activeLabel", "")

    non_ex = [kv for kv in key_pool if kv[0] not in exhausted]
    if active_label:
        non_ex.sort(key=lambda kv: (0 if kv[0] == active_label else 1))
    ex_list = [kv for kv in key_pool if kv[0] in exhausted]
    ordered_pool = non_ex + ex_list

    last_err: Exception | None = None
    for mdl in models_to_try:
        for label, api_key in ordered_pool:
            client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
            for attempt in range(1, 4):
                try:
                    resp = client.models.generate_content(
                        model=mdl,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            response_modalities=["AUDIO"],
                            speech_config=types.SpeechConfig(
                                voice_config=types.VoiceConfig(
                                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
                                )
                            ),
                            safety_settings=[
                                types.SafetySetting(
                                    category=types.HarmCategory.HARM_CATEGORY_HARASSMENT,
                                    threshold=types.HarmBlockThreshold.BLOCK_NONE,
                                ),
                                types.SafetySetting(
                                    category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                                    threshold=types.HarmBlockThreshold.BLOCK_NONE,
                                ),
                                types.SafetySetting(
                                    category=types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
                                    threshold=types.HarmBlockThreshold.BLOCK_NONE,
                                ),
                                types.SafetySetting(
                                    category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                                    threshold=types.HarmBlockThreshold.BLOCK_NONE,
                                ),
                            ],
                        ),
                    )
                    if not resp.candidates or not resp.candidates[0].content or not resp.candidates[0].content.parts:
                        fr = getattr(resp.candidates[0], "finish_reason", "unknown") if resp.candidates else "no_candidates"
                        sr = getattr(resp.candidates[0], "safety_ratings", None) if resp.candidates else None
                        pf = getattr(resp, "prompt_feedback", None)
                        detail = f"Empty audio candidate (finish_reason={fr}, safety_ratings={sr}, prompt_feedback={pf})"
                        fr_str = str(fr).upper()
                        if any(tag in fr_str for tag in ("SAFETY", "PROHIBITED", "BLOCKLIST", "RECITATION")):
                            if attempt < 2 and sr is None and pf is None:
                                raise ValueError(f"Transient audio SAFETY (retry 1x): {detail}")
                            raise RuntimeError(f"CONTENT_FILTER_BLOCKED: {detail}")
                        raise ValueError(detail)
                    part = resp.candidates[0].content.parts[0]
                    exhausted.discard(label)
                    state["activeLabel"] = label
                    state["exhausted"] = list(exhausted)
                    _save_router_state(state)
                    return part.inline_data.data, (part.inline_data.mime_type or ""), mdl, label
                except Exception as exc:
                    last_err = exc
                    msg = str(exc)
                    if "CONTENT_FILTER_BLOCKED:" in msg:
                        raise
                    is_daily_quota = (
                        ("429" in msg or "RESOURCE_EXHAUSTED" in msg)
                        and ("PerDay" in msg or "daily" in msg.lower() or "limit: 10" in msg)
                    )
                    is_auth_err = "403" in msg or "401" in msg or "PERMISSION_DENIED" in msg or "API_KEY_INVALID" in msg
                    if is_daily_quota:
                        print(f"  ! [Router | {label} | {mdl}] Kuota harian 429 habis -> pindah otomatis ke key berikutnya...", flush=True)
                        exhausted.add(label)
                        state["exhausted"] = list(exhausted)
                        _save_router_state(state)
                        break
                    if is_auth_err:
                        print(f"  ! [Router | {label} | {mdl}] Akses ditolak ({type(exc).__name__}) -> pindah ke key berikutnya...", flush=True)
                        break
                    wait_s = 12 * attempt if ("429" in msg or "RESOURCE_EXHAUSTED" in msg) else min(18, 3 * attempt)
                    print(f"  ! [Retry {attempt}/3 | {label} | {mdl}] {type(exc).__name__}: {msg[:135]} (tunggu {wait_s}s)", flush=True)
                    if attempt < 3:
                        time.sleep(wait_s)
        if allow_model_fallback and mdl != models_to_try[-1]:
            print(f"  ! Semua key gagal pada {mdl}, mencoba model cadangan...", flush=True)

    tried = ", ".join(lb for lb, _ in ordered_pool)
    raise RuntimeError(
        f"Semua key Gemini TTS ({tried}) gagal/habis kuota untuk model '{model_name}'. "
        f"Tidak dilakukan downgrade diam-diam ke 2.5 agar suara tetap 100% seragam. Detail terakhir: {last_err}"
    )


def build_single_take_prompt(ep: dict, scenes_subset: list[dict] | None = None) -> str:
    base_style = ep.get(
        "geminiTtsStyle",
        (
            "Gaya narator perempuan yang halus, lembut, santai, hangat, dan mengalir tenang "
            "seperti sahabat yang sedang bercerita akrab dalam Bahasa Indonesia percakapan natural "
            "(berbeda dari presenter berita yang tegas atau terburu-buru)."
        ),
    )
    scenes_list = scenes_subset if scenes_subset is not None else ep["scenes"]
    beat_notes = []
    transcript_paras = []
    for idx, sc in enumerate(scenes_list, start=1):
        style = sc.get("ttsStyle", "").strip()
        if style:
            beat_notes.append(f"- Paragraf {idx}: {style}")
        transcript_paras.append(sc.get("ttsText", sc["text"]).strip())

    notes_block = "\n".join(beat_notes)
    transcript_block = "\n\n".join(transcript_paras)

    return (
        "# AUDIO PROFILE: Narator Perempuan Halus & Santai Majalengkalogi\n"
        f"{base_style}\n\n"
        "## DIRECTOR'S NOTES\n"
        "- Gunakan Bahasa Indonesia natural yang halus, lembut, dan bersih, TANPA aksen bahasa Inggris/bule.\n"
        "- Karakter suara WAJIB halus, santai, tenang, dan hangat — bukan nada keras, kaku, atau tergesa-gesa.\n"
        "- Bila ada selingan kosakata Sunda Majalengka ringan (seperti 'teh', 'mah', 'atuh', 'geuning', 'urang Majalengka', 'akang-teteh', 'raos pisan'), lafalkan dengan halus, lembut, dan menyatu alami dengan kalimat Indonesia.\n"
        "- Tempo bicara santai-mengalir tetapi ringkas sehingga total durasi video aman di bawah 1 menit 30 detik; beri jeda antar paragraf lembut sekitar 0,28 detik.\n"
        "- Mainkan dinamika intonasi secara ekspresif namun tetap lembut mengikuti tanda baca: senyum tipis terdengar dalam suara, koma (,) jeda halus, titik (.) turun lembut, titik tiga (...) jeda napas dramatis lembut 0,35–0,45 detik sebelum plot twist, tanda tanya (?) naik penasaran hangat, tanda seru (!) penekanan manis dan jernih pada angka maupun nama tempat.\n"
        "- Arahan dinamika intonasi per paragraf:\n"
        f"{notes_block}\n"
        "- PENTING: Bacakan HANYA teks di bawah bagian TRANSCRIPT secara persis kata demi kata. Jangan pernah membacakan judul, catatan arahan, nomor paragraf, atau kalimat tambahan apa pun.\n\n"
        "### TRANSCRIPT\n"
        f"{transcript_block}\n"
    )


def transcribe_master_audio(audio_path: Path) -> list[dict]:
    from faster_whisper import WhisperModel

    raw16 = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(audio_path),
        "-ac", "1", "-ar", "16000", "-f", "f32le", "-",
    ])
    audio16 = np.frombuffer(raw16, dtype=np.float32)

    forced_dev = os.environ.get("WHISPER_DEVICE", "").strip().lower()
    forced_model = os.environ.get("WHISPER_MODEL", "").strip()
    attempts: list[tuple[str, str, str]] = []
    if forced_dev == "cpu":
        attempts.append((forced_model or "small", "cpu", "int8"))
    else:
        try:
            import ctranslate2
            if ctranslate2.get_cuda_device_count() > 0:
                attempts.append((forced_model or "medium", "cuda", "float16"))
        except Exception:
            pass
        attempts.append((forced_model or "small", "cpu", "int8"))

    last_exc: Exception | None = None
    for m_name, dev, ctype in attempts:
        try:
            try:
                model = WhisperModel(m_name, device=dev, compute_type=ctype, local_files_only=True)
            except Exception:
                model = WhisperModel(m_name, device=dev, compute_type=ctype, local_files_only=False)
            segs, _ = model.transcribe(audio16, language="id", word_timestamps=True, beam_size=5)
            words = [
                {"w": w.word.strip(), "t0": round(float(w.start), 3), "t1": round(float(w.end), 3)}
                for s in segs
                for w in s.words
                if w.word.strip()
            ]
            return words
        except Exception as exc:
            last_exc = exc
            print(f"  [Whisper] fallback dari {m_name}/{dev} ({exc})", flush=True)
    raise RuntimeError(f"Whisper alignment gagal: {last_exc}")


def split_display_clauses(text: str) -> list[str]:
    """Split display text along natural punctuation clauses (<=6 words per chunk handled later)."""
    clauses = [c.strip() for c in re.split(r"(?<=[.!?,])\s+", text.strip()) if c.strip()]
    return clauses or [text.strip()]


def align_continuous_audio_to_timeline(
    ep: dict,
    vo_mp3: Path,
    spoken_dur_sec: float,
    outro_dur: float = 3.8,
) -> tuple[list[dict], list[dict], float]:
    """Align continuous mastered VO to every beat & display clause using DP token alignment."""
    raw_words = transcribe_master_audio(vo_mp3)
    WHISPER_CACHE_JSON.write_text(json.dumps(raw_words, ensure_ascii=False, indent=2), encoding="utf-8")
    exp_words = expand_whisper_words(raw_words)
    whisp_toks = [w["tok"] for w in exp_words]

    script_toks: list[str] = []
    token_meta: list[tuple[int, int]] = []
    scene_clauses: list[list[str]] = []

    for s_idx, sc in enumerate(ep["scenes"]):
        clauses = split_display_clauses(sc["text"])
        scene_clauses.append(clauses)
        tts_clauses = split_display_clauses(sc.get("ttsText", sc["text"]))
        src_clauses = tts_clauses if len(tts_clauses) == len(clauses) else clauses
        for c_idx, cl in enumerate(src_clauses):
            for raw_w in cl.split():
                for tok in normalize_word_to_tokens(raw_w):
                    script_toks.append(tok)
                    token_meta.append((s_idx, c_idx))

    mapping = align_tokens_dp(script_toks, whisp_toks)
    matched_count = sum(1 for m in mapping if m is not None)
    coverage = matched_count / max(1, len(script_toks))
    print(f"  [Aligner] Whisper={len(raw_words)} words ({len(exp_words)} tokens) | Script={len(script_toks)} tokens | Match={matched_count}/{len(script_toks)} ({coverage*100:.1f}%)", flush=True)

    tok_times: list[tuple[float, float]] = [(0.0, 0.0)] * len(script_toks)
    known = [(idx, exp_words[wj]["t0"], exp_words[wj]["t1"]) for idx, wj in enumerate(mapping) if wj is not None]
    if not known:
        for idx in range(len(script_toks)):
            t0 = spoken_dur_sec * (idx / max(1, len(script_toks)))
            t1 = spoken_dur_sec * ((idx + 1) / max(1, len(script_toks)))
            tok_times[idx] = (t0, t1)
    else:
        for idx, t0, t1 in known:
            tok_times[idx] = (t0, t1)
        first_i, first_t0, _ = known[0]
        for idx in range(first_i):
            frac0 = idx / max(1, first_i)
            frac1 = (idx + 1) / max(1, first_i)
            tok_times[idx] = (max(0.0, first_t0 * frac0), max(0.05, first_t0 * frac1))
        for k in range(len(known) - 1):
            i0, _, e0 = known[k]
            i1, s1, _ = known[k + 1]
            gap = i1 - i0 - 1
            if gap > 0:
                span = max(0.04, s1 - e0)
                for g in range(1, gap + 1):
                    a = e0 + span * ((g - 1) / gap)
                    b = e0 + span * (g / gap)
                    tok_times[i0 + g] = (a, b)
        last_i, _, last_t1 = known[-1]
        rem = len(script_toks) - 1 - last_i
        if rem > 0:
            tail_end = max(last_t1 + 0.15, spoken_dur_sec - 0.1)
            span = max(0.05, tail_end - last_t1)
            for g in range(1, rem + 1):
                a = last_t1 + span * ((g - 1) / rem)
                b = last_t1 + span * (g / rem)
                tok_times[last_i + g] = (a, b)

    n_scenes = len(ep["scenes"])
    scene_vo_bounds: list[tuple[float, float]] = []
    scene_clause_timings: list[list[dict]] = []

    for s_idx, sc in enumerate(ep["scenes"]):
        s_indices = [i for i, (si, _) in enumerate(token_meta) if si == s_idx]
        vo_s = max(0.0, tok_times[s_indices[0]][0] - 0.04) if s_indices else 0.0
        vo_e = min(spoken_dur_sec, tok_times[s_indices[-1]][1] + 0.05) if s_indices else vo_s + 1.0
        scene_vo_bounds.append((vo_s, vo_e))

        cl_list = []
        for c_idx, cl_text in enumerate(scene_clauses[s_idx]):
            c_indices = [i for i, (si, ci) in enumerate(token_meta) if si == s_idx and ci == c_idx]
            if c_indices:
                cs = max(vo_s, tok_times[c_indices[0]][0] - 0.03)
                ce = min(vo_e + 0.06, tok_times[c_indices[-1]][1] + 0.05)
            else:
                cs, ce = vo_s, vo_e
            cl_list.append({
                "text": cl_text,
                "startSec": round(cs, 3),
                "endSec": round(max(cs + 0.25, ce), 3),
            })
        scene_clause_timings.append(cl_list)

    timeline: list[dict] = []
    for s_idx, sc in enumerate(ep["scenes"]):
        vo_s, vo_e = scene_vo_bounds[s_idx]
        if s_idx == 0:
            seg_start = 0.0
        else:
            prev_vo_e = scene_vo_bounds[s_idx - 1][1]
            seg_start = round((prev_vo_e + vo_s) * 0.5, 3)

        if s_idx < n_scenes - 1:
            next_vo_s = scene_vo_bounds[s_idx + 1][0]
            seg_end = round((vo_e + next_vo_s) * 0.5, 3)
        else:
            seg_end = round(spoken_dur_sec + 0.55, 3)

        seg_end = max(seg_start + 0.8, seg_end)
        timeline.append({
            "id": sc["id"],
            "text": sc["text"],
            "startSec": round(seg_start, 3),
            "voStartSec": round(max(seg_start, vo_s), 3),
            "voEndSec": round(min(seg_end, vo_e), 3),
            "endSec": round(seg_end, 3),
            "phrases": scene_clause_timings[s_idx],
        })

    for i in range(len(timeline) - 1):
        timeline[i]["endSec"] = timeline[i + 1]["startSec"]

    outro_start = timeline[-1]["endSec"]
    timeline.append({
        "id": "beat12_outro",
        "text": "",
        "startSec": round(outro_start, 3),
        "voStartSec": round(outro_start, 3),
        "voEndSec": round(outro_start, 3),
        "endSec": round(outro_start + outro_dur, 3),
        "phrases": [],
    })
    total_sec = round(outro_start + outro_dur, 3)
    return timeline, raw_words, total_sec


def synth_two_part(
    ep: dict,
    key_pool: list[tuple[str, str]],
    model_name: str,
    voice_name: str,
    tmp: Path,
    allow_model_fallback: bool = False,
) -> tuple[list[dict], float, str]:
    """Synthesize in 2 seamless halves (same model/voice/style) with disk caching per part."""
    scenes = ep["scenes"]
    mid = len(scenes) // 2
    halves = [("part1", scenes[:mid]), ("part2", scenes[mid:])]
    part_cache_dir = AUDIO_DIR / "_tts_parts"
    part_cache_dir.mkdir(parents=True, exist_ok=True)

    pool_names = ", ".join(lb for lb, _ in key_pool)
    part_samples: list[np.ndarray] = []
    used_model = model_name
    used_labels: list[str] = []

    for part_name, sub_scenes in halves:
        cached_wav = part_cache_dir / f"{part_name}_48k.wav"
        if cached_wav.is_file() and cached_wav.stat().st_size > 10000:
            print(f"  + Reusing cached {part_name} ({len(sub_scenes)} scenes): {cached_wav.name}", flush=True)
            samples = read_wav_float(cached_wav)
        else:
            prompt = build_single_take_prompt(ep, scenes_subset=sub_scenes)
            print(f"  -> Generating Gemini TTS {part_name} ({len(sub_scenes)} scenes, {model_name}, voice={voice_name}, pool=[{pool_names}])...", flush=True)
            audio_bytes, mime_type, used_model, used_label = call_gemini_tts_with_retry(
                key_pool, model_name, voice_name, prompt, allow_model_fallback=allow_model_fallback
            )
            used_labels.append(used_label)
            decode_gemini_audio_to_48k_wav(audio_bytes, mime_type, cached_wav, tmp, trim_silence=True)
            samples = read_wav_float(cached_wav)
            print(f"  + {part_name} OK: {len(samples)/SR:.2f}s (model: {used_model}, key: {used_label})", flush=True)

        rms = math.sqrt(float(np.mean(samples ** 2)) + 1e-12)
        samples = np.clip(samples * (0.155 / rms), -0.95, 0.95)
        part_samples.append(samples)

    gap_pad = np.zeros(int(round(0.28 * SR)), dtype=np.float64)
    stitched = np.concatenate([part_samples[0], gap_pad, part_samples[1]])

    intro_pad = 0.22
    outro_dur = 3.80
    post_tail = 0.55
    spoken_dur_sec = intro_pad + len(stitched) / SR

    full_samples = np.concatenate([
        np.zeros(int(round(intro_pad * SR)), dtype=np.float64),
        stitched,
        np.zeros(int(round((post_tail + outro_dur) * SR)), dtype=np.float64),
    ])
    master_wav = tmp / "vo_master.wav"
    write_wav(master_wav, full_samples)
    vo_mp3 = AUDIO_DIR / "vo_master.mp3"
    wav_to_mp3(master_wav, vo_mp3, af="loudnorm=I=-15:TP=-1.5:LRA=7")

    shutil.rmtree(part_cache_dir, ignore_errors=True)

    labels_str = "+".join(dict.fromkeys(used_labels)) or "cached"
    print(f"  + Stitched two-part voice duration: {len(stitched)/SR:.2f}s (model: {used_model}, keys: {labels_str})", flush=True)
    timeline, _, total_sec = align_continuous_audio_to_timeline(ep, vo_mp3, spoken_dur_sec, outro_dur=outro_dur)
    return timeline, total_sec, f"Gemini TTS Two-Part ({used_model}, voice={voice_name}, keys={labels_str})"


def synth_single_take(
    ep: dict,
    key_pool: list[tuple[str, str]],
    model_name: str,
    voice_name: str,
    tmp: Path,
    allow_model_fallback: bool = False,
) -> tuple[list[dict], float, str]:
    prompt = build_single_take_prompt(ep)
    pool_names = ", ".join(lb for lb, _ in key_pool)
    print(f"  -> Generating single-take Gemini TTS ({model_name}, voice={voice_name}, pool=[{pool_names}])...", flush=True)
    try:
        audio_bytes, mime_type, used_model, used_label = call_gemini_tts_with_retry(
            key_pool, model_name, voice_name, prompt, allow_model_fallback=allow_model_fallback
        )
    except RuntimeError as exc:
        if "CONTENT_FILTER_BLOCKED:" in str(exc) and len(ep["scenes"]) >= 6:
            print("  ! Single-take tertahan filter panjang/konten -> otomatis pecah ke 2 bagian mulus (two-part)...", flush=True)
            return synth_two_part(ep, key_pool, model_name, voice_name, tmp, allow_model_fallback=allow_model_fallback)
        raise

    clean_wav = tmp / "gemini_single_48k.wav"
    decode_gemini_audio_to_48k_wav(audio_bytes, mime_type, clean_wav, tmp, trim_silence=True)
    samples = read_wav_float(clean_wav)
    rms = math.sqrt(float(np.mean(samples ** 2)) + 1e-12)
    samples = np.clip(samples * (0.155 / rms), -0.95, 0.95)

    intro_pad = 0.22
    outro_dur = 3.80
    post_tail = 0.55
    ep_max_dur = float(ep.get("maxDurationSec", MAX_DURATION_SEC))
    max_spoken_raw = max(20.0, ep_max_dur - outro_dur - intro_pad - post_tail - 0.65)
    raw_dur = len(samples) / SR
    if raw_dur > max_spoken_raw:
        tempo = min(1.28, max(1.01, (raw_dur / max_spoken_raw) * 1.01))
        print(f"  ! Auto-fit durasi <= {ep_max_dur:.1f}s: raw {raw_dur:.2f}s -> atempo={tempo:.3f}x", flush=True)
        pre_wav = tmp / "pre_tempo.wav"
        post_wav = tmp / "post_tempo.wav"
        write_wav(pre_wav, samples)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(pre_wav), "-af", f"atempo={tempo:.4f}", "-ar", str(SR), "-ac", "1", str(post_wav)],
            check=True,
        )
        samples = read_wav_float(post_wav)
    spoken_dur_sec = intro_pad + len(samples) / SR

    full_samples = np.concatenate([
        np.zeros(int(round(intro_pad * SR)), dtype=np.float64),
        samples,
        np.zeros(int(round((post_tail + outro_dur) * SR)), dtype=np.float64),
    ])
    master_wav = tmp / "vo_master.wav"
    write_wav(master_wav, full_samples)
    vo_mp3 = AUDIO_DIR / "vo_master.mp3"
    wav_to_mp3(master_wav, vo_mp3, af="loudnorm=I=-15:TP=-1.5:LRA=7")

    print(f"  + Raw voice duration: {len(samples)/SR:.2f}s (model: {used_model}, key: {used_label})", flush=True)
    timeline, _, total_sec = align_continuous_audio_to_timeline(ep, vo_mp3, spoken_dur_sec, outro_dur=outro_dur)
    return timeline, total_sec, f"Gemini TTS Single-Take ({used_model}, voice={voice_name}, key={used_label})"


def synth_per_scene(
    ep: dict,
    key_pool: list[tuple[str, str]],
    model_name: str,
    voice_name: str,
    tmp: Path,
    allow_model_fallback: bool = False,
) -> tuple[list[dict], float, str]:
    base_style = ep.get(
        "geminiTtsStyle",
        "Narator perempuan halus, lembut, santai, dan mengalir tenang dengan intonasi hidup dimainkan.",
    )
    clips = []
    used_model = model_name

    for idx, sc in enumerate(ep["scenes"]):
        scene_style = sc.get("ttsStyle", "")
        prompt = (
            f"# AUDIO PROFILE: Narator Perempuan Halus & Santai Majalengkalogi\n{base_style}\n"
            f"Arahan intonasi segmen ini: {scene_style}\n"
            "Bacakan HANYA teks di bawah bagian TRANSCRIPT secara persis dalam Bahasa Indonesia natural yang halus dan santai "
            "dengan selingan Sunda Majalengka ringan secara lembut bila muncul.\n\n"
            f"### TRANSCRIPT\n{sc.get('ttsText', sc['text'])}\n"
        )
        audio_bytes, mime_type, used_model, used_label = call_gemini_tts_with_retry(
            key_pool, model_name, voice_name, prompt, allow_model_fallback=allow_model_fallback
        )
        out_wav = tmp / f"gem_{idx:02d}.wav"
        decode_gemini_audio_to_48k_wav(audio_bytes, mime_type, out_wav, tmp, trim_silence=True)
        samples = read_wav_float(out_wav)
        rms = math.sqrt(float(np.mean(samples ** 2)) + 1e-12)
        samples = np.clip(samples * (0.155 / rms), -0.95, 0.95)
        write_wav(out_wav, samples)
        dur = len(samples) / SR
        print(f"  + [Gemini TTS:{voice_name}@{used_label}] {sc['id']:22s} -> {dur:.2f}s", flush=True)
        clips.append({**sc, "wav": out_wav, "vo_dur": dur})
        if idx < len(ep["scenes"]) - 1:
            time.sleep(1.5)

    segments = []
    timeline = []
    cursor = 0.0
    for c in clips:
        pre = float(c.get("pre_pause", 0.14))
        post = float(c.get("post_pause", 0.30))
        frames = read_wav_float(c["wav"])
        seg_start = cursor
        vo_start = cursor + pre
        vo_end = vo_start + len(frames) / SR
        seg_end = vo_end + post

        segments.append(np.zeros(int(round(pre * SR)), dtype=np.float64))
        segments.append(frames)
        segments.append(np.zeros(int(round(post * SR)), dtype=np.float64))

        timeline.append({
            "id": c["id"],
            "text": c["text"],
            "startSec": round(seg_start, 3),
            "voStartSec": round(vo_start, 3),
            "voEndSec": round(vo_end, 3),
            "endSec": round(seg_end, 3),
            "phrases": [{"text": c["text"], "startSec": round(vo_start, 3), "endSec": round(vo_end, 3)}],
        })
        cursor = seg_end

    outro_dur = 3.8
    segments.append(np.zeros(int(round(outro_dur * SR)), dtype=np.float64))
    timeline.append({
        "id": "beat12_outro",
        "text": "",
        "startSec": round(cursor, 3),
        "voStartSec": round(cursor, 3),
        "voEndSec": round(cursor, 3),
        "endSec": round(cursor + outro_dur, 3),
        "phrases": [],
    })
    cursor += outro_dur

    full = np.concatenate(segments)
    master_wav = tmp / "vo_master.wav"
    write_wav(master_wav, full)
    vo_mp3 = AUDIO_DIR / "vo_master.mp3"
    wav_to_mp3(master_wav, vo_mp3, af="loudnorm=I=-15:TP=-1.5:LRA=7")
    raw_words = transcribe_master_audio(vo_mp3)
    WHISPER_CACHE_JSON.write_text(json.dumps(raw_words, ensure_ascii=False, indent=2), encoding="utf-8")
    return timeline, round(cursor, 3), f"Gemini TTS Per-Scene ({used_model}, voice={voice_name})"


def import_external_audio(ep: dict, import_path: Path, tmp: Path) -> tuple[list[dict], float, str]:
    clean_wav = tmp / "imported_48k.wav"
    _ = import_path.read_bytes()
    af = ",".join([
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-52dB:start_silence=0.04",
        "areverse,silenceremove=start_periods=1:start_duration=0.02:start_threshold=-50dB:start_silence=0.06,areverse",
        *_SILKY_VOCAL_FILTERS,
    ])
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(import_path), "-af", af, "-ar", str(SR), "-ac", "1", str(clean_wav)],
        check=True,
    )
    samples = read_wav_float(clean_wav)
    rms = math.sqrt(float(np.mean(samples ** 2)) + 1e-12)
    samples = np.clip(samples * (0.155 / rms), -0.95, 0.95)
    intro_pad, post_tail, outro_dur = 0.22, 0.55, 3.80
    spoken_dur_sec = intro_pad + len(samples) / SR
    full = np.concatenate([
        np.zeros(int(round(intro_pad * SR)), dtype=np.float64),
        samples,
        np.zeros(int(round((post_tail + outro_dur) * SR)), dtype=np.float64),
    ])
    master_wav = tmp / "vo_master.wav"
    write_wav(master_wav, full)
    vo_mp3 = AUDIO_DIR / "vo_master.mp3"
    wav_to_mp3(master_wav, vo_mp3, af="loudnorm=I=-15:TP=-1.5:LRA=7")
    timeline, _, total_sec = align_continuous_audio_to_timeline(ep, vo_mp3, spoken_dur_sec, outro_dur=outro_dur)
    return timeline, total_sec, f"Gemini TTS Import ({import_path.name})"


def main() -> None:
    global EPISODE_JSON, AUDIO_DIR, WHISPER_CACHE_JSON
    load_dotenv_files()

    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=str, default="ep01", help="Episode ID (ep01, ep02, ...)")
    ap.add_argument("--mode", choices=("single", "two-part", "per-scene"), default="single")
    ap.add_argument("--api-key-file", type=str, default="")
    ap.add_argument("--model", type=str, default="")
    ap.add_argument("--voice", type=str, default="")
    ap.add_argument("--import-audio", type=str, default="")
    ap.add_argument("--allow-model-fallback", action="store_true", help="Izinkan fallback ke 2.5 (default OFF agar warna suara 3.1 100% seragam)")
    ap.add_argument("--strict-duration", action="store_true", help="Gagal dengan error jika total durasi > 90.0 detik")
    args = ap.parse_args()

    cfg: EpisodeConfig = resolve_episode(args.episode)
    EPISODE_JSON = cfg.episode_json
    AUDIO_DIR = cfg.audio_dir
    WHISPER_CACHE_JSON = cfg.whisper_cache_json

    ep = json.loads(EPISODE_JSON.read_text(encoding="utf-8"))
    model_name = args.model or os.environ.get("GEMINI_TTS_MODEL") or ep.get("geminiTtsModel", "gemini-3.1-flash-tts-preview")
    voice_name = args.voice or os.environ.get("GEMINI_TTS_VOICE") or ep.get("geminiVoiceName", "Despina")

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        if args.import_audio:
            timeline, total_sec, voice_prof = import_external_audio(ep, Path(args.import_audio), tmp)
        else:
            key_pool = parse_api_key_pool(args.api_key_file)
            if not key_pool:
                raise RuntimeError("GEMINI_API_KEYS / GEMINI_API_KEY tidak tersedia. Isi di .env.local, env var, --api-key-file, atau gunakan --import-audio.")
            if args.mode == "single":
                timeline, total_sec, voice_prof = synth_single_take(
                    ep, key_pool, model_name, voice_name, tmp, allow_model_fallback=args.allow_model_fallback
                )
            elif args.mode == "two-part":
                timeline, total_sec, voice_prof = synth_two_part(
                    ep, key_pool, model_name, voice_name, tmp, allow_model_fallback=args.allow_model_fallback
                )
            else:
                timeline, total_sec, voice_prof = synth_per_scene(
                    ep, key_pool, model_name, voice_name, tmp, allow_model_fallback=args.allow_model_fallback
                )

        print("  -> Generating chill documentary Rhodes BGM (auto-ducked)...", flush=True)
        gen_chill_doc_bgm(total_sec + 0.5, timeline, tmp, out_dir=AUDIO_DIR)
        print("  -> Generating cinematic documentary SFX suite...", flush=True)
        gen_clean_sfx(tmp, out_dir=AUDIO_DIR)

    meta = {
        "episodeId": cfg.episode_id,
        "fps": 30,
        "durationSec": total_sec,
        "durationInFrames": int(math.ceil(total_sec * 30)),
        "voiceProfile": voice_prof,
        "scenes": timeline,
    }
    cfg.timeline_json.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDone Smooth Female Gemini TTS Majalengkalogi [{cfg.episode_id}]! Duration: {total_sec:.2f}s ({meta['durationInFrames']} frames @ 30fps)", flush=True)
    for s in timeline:
        print(f"  [{s['startSec']:5.2f}s - {s['endSec']:5.2f}s] (VO {s['voStartSec']:5.2f}s-{s['voEndSec']:5.2f}s) {s['id']:24s} | {s['text'][:52]}", flush=True)
    ep_max_dur = float(ep.get("maxDurationSec", MAX_DURATION_SEC))
    if total_sec > ep_max_dur:
        msg = (
            f"[PERINGATAN DURASI] Total durasi {total_sec:.2f}s melebihi batas maksimal "
            f"Majalengkalogi ({ep_max_dur:.1f}s)! Padatkan naskah."
        )
        print(f"\n{msg}", flush=True)
        if args.strict_duration:
            raise RuntimeError(msg)


if __name__ == "__main__":
    main()
