"""Build crisp <=6-word bottom-left vertical-bar subtitle chunks (`src/epXX_captions.json`)
aligned millisecond-accurately to `public/audio/epXX/vo_master.mp3` via faster-whisper
with Indonesian number-to-word & Majalengka phonetic normalization."""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
from pathlib import Path
import numpy as np

from buat_audio_gemini_tts import (
    align_tokens_dp,
    expand_whisper_words,
    normalize_word_to_tokens,
)
from episode_paths import resolve_episode

ROOT = Path(__file__).resolve().parent.parent
VO_MP3 = ROOT / "public" / "audio" / "vo_master.mp3"
WHISPER_CACHE_JSON = ROOT / "public" / "audio" / "whisper_words.json"
TIMELINE_JSON = ROOT / "src" / "timeline.json"
CAPTIONS_JSON = ROOT / "src" / "captions.json"


_HANGING_END = {
    "di", "ke", "dari", "yang", "dan", "atau", "tapi", "cuma", "sekitar",
    "hampir", "masih", "jadi", "untuk", "dengan", "pada", "dalam", "sejam",
    "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan",
    "sepuluh", "seribu", "seratus", "puluh", "belas", "ratus", "ribu", "koma",
    "kota", "tahun", "nyaris", "lebih", "pulau", "punya", "daop",
    "pelabuhan", "secara", "akang", "gunung", "de",
    "si", "patung", "kelurahan", "bundaran", "taman", "kabupaten", "kadipaten", "kuda",
    "adipati", "super", "pepatah", "bukan",
    "objek", "ikan", "prabu", "sumur", "mata", "wisata", "nggak", "berisi",
    "nasi", "ibu", "daun", "udang", "kecamatan", "tahu", "bumbu",
    # Istilah khas Majalengka agar tidak terpotong menggantung di akhir baris:
    "terasering", "bawang", "lereng", "desa", "genteng", "pabrik",
    "kecap", "mangga", "kerajaan", "ratu", "nyi", "hari", "rekor", "bola",
    "kalau", "ikon", "paling", "sejak", "bisa", "sentra", "art", "kirim", "pakai",
}
_NO_START = {
    "puluh", "belas", "ratus", "ribu", "juta", "menit", "kilo", "kilometer",
    "meter", "persegi", "hektar", "desa", "sih", "koma", "terkecil", "kali",
    "jawa", "perjalanan", "merah", "mdpl", "derajat", "pisan",
    "teh", "mah", "lho", "factory",
}


def _split_long_clause(words: list[str], max_words: int = 6) -> list[str]:
    """Split a long clause balanced near the middle without hanging prepositions or broken numbers."""
    if len(words) <= max_words:
        return [" ".join(words)]
    n = len(words)
    n_parts = math.ceil(n / max_words)
    target = n / n_parts

    best_idx = max(2, min(max_words, round(target)))
    best_score = 1e9
    lo = max(2, n - max_words * (n_parts - 1))
    hi = min(max_words, n - 2)
    for k in range(lo, hi + 1):
        left_last = re.sub(r"[^a-z]", "", words[k - 1].lower())
        right_first = re.sub(r"[^a-z]", "", words[k].lower())
        penalty = abs(k - target)
        if left_last in _HANGING_END:
            penalty += 4.0
        if right_first in _NO_START:
            penalty += 5.0
        if penalty < best_score:
            best_score = penalty
            best_idx = k

    return [" ".join(words[:best_idx])] + _split_long_clause(words[best_idx:], max_words=max_words)


def split_sentence_into_chunks(text: str, max_words: int = 6) -> list[str]:
    """Editorial Indonesian subtitle chunker:
    - Respects sentence & ellipsis boundaries (. ! ? ...) strictly (never merges across sentences).
    - Keeps natural comma pauses, merging tiny leading discourse markers forward.
    - Balances long clauses without breaking Indonesian compound numbers or leaving hanging prepositions."""
    units = [u.strip() for u in re.split(r"(?<=[.!?])\s+", text.strip()) if u.strip()]
    chunks: list[str] = []

    for unit in units:
        if len(unit.split()) <= max_words:
            comma_parts = [c.strip() for c in re.split(r"(?<=,)\s+", unit) if c.strip()]
            if len(comma_parts) >= 2 and len(unit.split()) >= 5:
                merged: list[str] = []
                i = 0
                while i < len(comma_parts):
                    cur = comma_parts[i]
                    if len(cur.split()) == 1 and i + 1 < len(comma_parts) and len(comma_parts[i + 1].split()) + 1 <= max_words:
                        merged.append(f"{cur} {comma_parts[i + 1]}")
                        i += 2
                    elif merged and len(cur.split()) == 1 and len(merged[-1].split()) + 1 <= max_words:
                        merged[-1] = f"{merged[-1]} {cur}"
                        i += 1
                    else:
                        merged.append(cur)
                        i += 1
                chunks.extend(merged)
            else:
                chunks.append(unit)
        else:
            comma_parts = [c.strip() for c in re.split(r"(?<=,)\s+", unit) if c.strip()]
            merged_parts: list[str] = []
            i = 0
            while i < len(comma_parts):
                cur = comma_parts[i]
                if len(cur.split()) == 1 and i + 1 < len(comma_parts) and len(comma_parts[i + 1].split()) + 1 <= max_words:
                    merged_parts.append(f"{cur} {comma_parts[i + 1]}")
                    i += 2
                elif merged_parts and len(cur.split()) == 1 and len(merged_parts[-1].split()) + 1 <= max_words:
                    merged_parts[-1] = f"{merged_parts[-1]} {cur}"
                    i += 1
                else:
                    merged_parts.append(cur)
                    i += 1
            for mp in merged_parts:
                chunks.extend(_split_long_clause(mp.split(), max_words=max_words))

    final_chunks: list[str] = []
    i = 0
    while i < len(chunks):
        cur = chunks[i]
        if cur.endswith("...") and len(cur.split()) == 1 and i + 1 < len(chunks) and len(chunks[i + 1].split()) <= 2:
            final_chunks.append(f"{cur} {chunks[i + 1]}")
            i += 2
        else:
            final_chunks.append(cur)
            i += 1
    return final_chunks


def load_or_transcribe_words() -> list[dict]:
    if WHISPER_CACHE_JSON.is_file() and WHISPER_CACHE_JSON.stat().st_mtime >= VO_MP3.stat().st_mtime - 2:
        words = json.loads(WHISPER_CACHE_JSON.read_text(encoding="utf-8"))
        if words:
            print(f"Using cached Whisper alignment ({len(words)} words)", flush=True)
            return words

    from faster_whisper import WhisperModel

    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(VO_MP3),
        "-ac", "1", "-ar", "16000", "-f", "f32le", "-",
    ])
    audio = np.frombuffer(raw, dtype=np.float32)
    model = WhisperModel("medium", device="cpu", compute_type="int8", local_files_only=True)
    segs, _ = model.transcribe(audio, language="id", word_timestamps=True, beam_size=5)
    words = [
        {"w": w.word.strip(), "t0": round(float(w.start), 3), "t1": round(float(w.end), 3)}
        for seg in segs
        for w in seg.words
        if w.word.strip()
    ]
    WHISPER_CACHE_JSON.write_text(json.dumps(words, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Transcribed {len(words)} words via faster-whisper", flush=True)
    return words


def build_aligned_subtitles(raw_words: list[dict], scenes: list[dict]) -> list[dict]:
    exp_words = expand_whisper_words(raw_words)
    whisp_toks = [w["tok"] for w in exp_words]

    chunk_defs: list[dict] = []
    script_toks: list[str] = []
    tok_to_chunk: list[int] = []

    for sc in scenes:
        text = sc.get("text", "").strip()
        if not text:
            continue
        chunks = split_sentence_into_chunks(text, max_words=6)
        for ch in chunks:
            c_idx = len(chunk_defs)
            chunk_defs.append({
                "sceneId": sc["id"],
                "text": ch,
                "sceneStart": float(sc["voStartSec"]),
                "sceneEnd": float(sc["voEndSec"]),
            })
            for raw_w in ch.split():
                for tok in normalize_word_to_tokens(raw_w):
                    script_toks.append(tok)
                    tok_to_chunk.append(c_idx)

    mapping = align_tokens_dp(script_toks, whisp_toks)
    total_spoken_end = max((float(s["voEndSec"]) for s in scenes if s.get("text")), default=60.0)

    tok_times: list[tuple[float, float]] = [(0.0, 0.0)] * len(script_toks)
    known = [(i, exp_words[wj]["t0"], exp_words[wj]["t1"]) for i, wj in enumerate(mapping) if wj is not None]
    if known:
        for i, t0, t1 in known:
            tok_times[i] = (t0, t1)
        first_i, first_t0, _ = known[0]
        for i in range(first_i):
            tok_times[i] = (first_t0 * (i / max(1, first_i)), first_t0 * ((i + 1) / max(1, first_i)))
        for k in range(len(known) - 1):
            i0, _, e0 = known[k]
            i1, s1, _ = known[k + 1]
            gap = i1 - i0 - 1
            if gap > 0:
                span = max(0.04, s1 - e0)
                for g in range(1, gap + 1):
                    tok_times[i0 + g] = (e0 + span * ((g - 1) / gap), e0 + span * (g / gap))
        last_i, _, last_t1 = known[-1]
        rem = len(script_toks) - 1 - last_i
        if rem > 0:
            span = max(0.05, total_spoken_end - last_t1)
            for g in range(1, rem + 1):
                tok_times[last_i + g] = (last_t1 + span * ((g - 1) / rem), last_t1 + span * (g / rem))

    subtitles: list[dict] = []
    for c_idx, cd in enumerate(chunk_defs):
        idxs = [i for i, ci in enumerate(tok_to_chunk) if ci == c_idx]
        if idxs:
            s0 = max(cd["sceneStart"] - 0.05, tok_times[idxs[0]][0] - 0.03)
            s1 = min(cd["sceneEnd"] + 0.16, tok_times[idxs[-1]][1] + 0.10)
        else:
            s0, s1 = cd["sceneStart"], cd["sceneEnd"]
        subtitles.append({
            "sceneId": cd["sceneId"],
            "text": cd["text"],
            "startSec": round(max(0.0, s0), 3),
            "endSec": round(max(s0 + 0.25, s1), 3),
        })

    for i in range(len(subtitles) - 1):
        if subtitles[i]["endSec"] > subtitles[i + 1]["startSec"]:
            subtitles[i]["endSec"] = round(subtitles[i + 1]["startSec"], 3)
    return subtitles


def main() -> None:
    global VO_MP3, WHISPER_CACHE_JSON, TIMELINE_JSON, CAPTIONS_JSON
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=str, default="ep01", help="Episode ID (ep01, ep02, ...)")
    args = ap.parse_args()

    cfg = resolve_episode(args.episode)
    VO_MP3 = cfg.audio_dir / "vo_master.mp3"
    WHISPER_CACHE_JSON = cfg.whisper_cache_json
    TIMELINE_JSON = cfg.timeline_json
    CAPTIONS_JSON = cfg.captions_json

    timeline = json.loads(TIMELINE_JSON.read_text(encoding="utf-8"))
    words = load_or_transcribe_words()
    subs = build_aligned_subtitles(words, timeline["scenes"])
    CAPTIONS_JSON.write_text(json.dumps(subs, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(subs)} subtitle chunks [{cfg.episode_id}] -> {CAPTIONS_JSON}", flush=True)
    for s in subs[:6]:
        print(f"  [{s['startSec']:5.2f}s - {s['endSec']:5.2f}s] {s['text']}", flush=True)


if __name__ == "__main__":
    main()
