"""Central multi-episode path resolver for Majalengkalogi (@majalengkalogi) permanent flow."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SRC_DIR = ROOT / "src"
OUT_DIR = ROOT / "out"
PUBLIC_AUDIO_DIR = ROOT / "public" / "audio"


@dataclass(frozen=True)
class EpisodeConfig:
    episode_id: str
    slug: str
    episode_json: Path
    audio_dir: Path
    whisper_cache_json: Path
    timeline_json: Path
    captions_json: Path
    geo_json: Path
    map_script: Path
    composition_id: str
    out_dir: Path
    raw_mp4: Path
    final_mp4: Path
    cover_png: Path
    caption_txt: Path


def resolve_episode(episode_arg: str = "ep01") -> EpisodeConfig:
    ep_id = (episode_arg or "ep01").strip().lower()
    if ep_id in ("1", "01", "default"):
        ep_id = "ep01"

    candidates = sorted(DATA_DIR.glob(f"{ep_id}_*.json")) + sorted(DATA_DIR.glob(f"{ep_id}.json"))
    if not candidates:
        raise FileNotFoundError(f"File naskah episode '{ep_id}' tidak ditemukan di {DATA_DIR}")
    ep_json = candidates[0]
    meta = json.loads(ep_json.read_text(encoding="utf-8"))

    comp_id = meta.get("compositionId") or f"Majalengkalogi{ep_id.capitalize()}"
    slug = meta.get("slug") or ep_id
    ep_out_dir = OUT_DIR / slug
    out_name = meta.get("outputName") or f"majalengkalogi_{ep_id}_final.mp4"
    audio_dir = PUBLIC_AUDIO_DIR / ep_id

    return EpisodeConfig(
        episode_id=ep_id,
        slug=slug,
        episode_json=ep_json,
        audio_dir=audio_dir,
        whisper_cache_json=audio_dir / "whisper_words.json",
        timeline_json=SRC_DIR / f"{ep_id}_timeline.json",
        captions_json=SRC_DIR / f"{ep_id}_captions.json",
        geo_json=SRC_DIR / f"{ep_id}_geo_data.json",
        map_script=ROOT / "tools" / f"buat_peta_{ep_id}.py",
        composition_id=comp_id,
        out_dir=ep_out_dir,
        raw_mp4=ep_out_dir / f"majalengkalogi_{ep_id}_raw.mp4",
        final_mp4=ep_out_dir / out_name,
        cover_png=ep_out_dir / f"sampul_{ep_id}_tiktok.png",
        caption_txt=ep_out_dir / f"caption_{ep_id}_tiktok.txt",
    )
