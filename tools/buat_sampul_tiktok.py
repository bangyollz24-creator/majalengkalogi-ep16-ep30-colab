"""Generate clean editorial 1080x1920 (9:16) TikTok Cover PNGs for Majalengkalogi (@majalengkalogi).

Standar Resmi Sampul Logi Ciayumajakuning (v2 — Minimal Editorial Dark Map Card):
- Tata letak identik dengan referensi Cirebologi (rata kiri x=64..1016, mulai y=691 / 36%,
  aman penuh di dalam TikTok 3:4 Profile Grid y=240..1680 & IG 4:5).
- Warna tema khas Majalengkalogi: Deep Wind-Slate (#0B151E) + Pill Terakota Apricot (#F08A4B).
- Urutan 5 elemen bersih: Pill lokasi -> Nama kanal (1 baris) -> Tagline -> Pertanyaan/tema episode -> Sumber data.
- Otomatis membaca data dari data/epXX_*.json dan peta satelit dari geo_data.json / public/maps/.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from episode_paths import DATA_DIR, resolve_episode

ROOT = Path(__file__).resolve().parent.parent
FONTS_DIR = ROOT / "public" / "fonts"
MAPS_DIR = ROOT / "public" / "maps"

# Tema resmi Majalengkalogi (Deep Wind-Slate + Terakota Jatiwangi / Apricot)
THEME = {
    "brand_default": "MAJALENGKALOGI",
    "pill_default": "DI MAJALENGKA, ...",
    "tagline_default": "Ilmu & cerita tentang Majalengka.",
    "scrim_rgb": (11, 21, 30),            # Deep Wind-Slate #0B151E
    "pill_bg": (240, 138, 75, 255),       # #F08A4B Terakota Apricot
    "pill_text": (11, 19, 26, 255),       # #0B131A
    "brand_color": (250, 247, 242, 255),  # #FAF7F2
    "tagline_color": (250, 247, 242, 255),
    "question_color": (250, 247, 242, 222),
    "sources_color": (203, 213, 225, 165),
    "font_display_bold": FONTS_DIR / "Outfit-ExtraBold.ttf",
    "font_tagline_bold": FONTS_DIR / "Outfit-Bold.ttf",
    "font_body_med": FONTS_DIR / "DMSans-Medium.ttf",
}

PLATE_PRIORITY = ("wide", "corridor", "city", "hills", "micro")


def _measure_tracked(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, tracking: int
) -> tuple[float, float, int]:
    if not text:
        return 0.0, 0.0, 0
    w = 0.0
    min_top = 10**9
    max_bot = -10**9
    for idx, ch in enumerate(text):
        bb = draw.textbbox((0, 0), ch, font=font)
        w += draw.textlength(ch, font=font)
        if idx < len(text) - 1:
            w += tracking
        min_top = min(min_top, bb[1])
        max_bot = max(max_bot, bb[3])
    return w, max(1.0, float(max_bot - min_top)), min_top


def _draw_tracked_left(
    draw: ImageDraw.ImageDraw,
    x_left: float,
    y_top: float,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    tracking: int = 0,
    shadow_layer: ImageDraw.ImageDraw | None = None,
    shadow_offset: tuple[int, int] = (0, 5),
    shadow_alpha: int = 215,
) -> float:
    _, h, min_top = _measure_tracked(draw, text, font, tracking)
    y = y_top - min_top
    if shadow_layer is not None:
        sx = x_left + shadow_offset[0]
        sy = y + shadow_offset[1]
        for ch in text:
            shadow_layer.text((sx, sy), ch, font=font, fill=(0, 0, 0, shadow_alpha))
            sx += draw.textlength(ch, font=font) + tracking
    x = x_left
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking
    return h


def _wrap_text(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: float
) -> list[str]:
    words = text.strip().split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if draw.textlength(cand, font=font) <= max_width:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _draw_wrapped_left(
    draw: ImageDraw.ImageDraw,
    x_left: float,
    y_top: float,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    max_width: float,
    line_height_mult: float = 1.32,
    shadow_layer: ImageDraw.ImageDraw | None = None,
    shadow_offset: tuple[int, int] = (0, 3),
    shadow_alpha: int = 200,
) -> float:
    lines = _wrap_text(draw, text, font, max_width)
    if not lines:
        return 0.0
    ascent, descent = font.getmetrics()
    base_h = ascent + descent
    step = int(round(base_h * line_height_mult))
    cur_y = y_top
    for i, line in enumerate(lines):
        if shadow_layer is not None:
            shadow_layer.text(
                (x_left + shadow_offset[0], cur_y + shadow_offset[1]),
                line,
                font=font,
                fill=(0, 0, 0, shadow_alpha),
            )
        draw.text((x_left, cur_y), line, font=font, fill=fill)
        cur_y += step if i < len(lines) - 1 else base_h
    return cur_y - y_top


def _fit_brand_font(
    draw: ImageDraw.ImageDraw, text: str, font_path: Path, max_size: int, min_size: int, max_width: float
) -> tuple[ImageFont.FreeTypeFont, int]:
    sz = max_size
    while sz >= min_size:
        ft = ImageFont.truetype(str(font_path), sz)
        tracking = max(2, int(round(sz * 0.06)))
        lw, _, _ = _measure_tracked(draw, text, ft, tracking)
        if lw <= max_width:
            return ft, tracking
        sz -= 2
    ft = ImageFont.truetype(str(font_path), min_size)
    return ft, max(1, int(round(min_size * 0.05)))


def _resolve_map_plate(episode_id: str, geo_json: Path) -> Path | None:
    if geo_json.is_file():
        try:
            gd = json.loads(geo_json.read_text(encoding="utf-8"))
            plates = gd.get("plates", {})
            if isinstance(plates, dict):
                ordered_keys = list(PLATE_PRIORITY) + [k for k in plates.keys() if k not in PLATE_PRIORITY]
                for key in ordered_keys:
                    info = plates.get(key)
                    if isinstance(info, dict) and info.get("image"):
                        cand = ROOT / "public" / str(info["image"])
                        if cand.is_file():
                            return cand
        except Exception:
            pass

    matches = sorted(MAPS_DIR.glob(f"{episode_id}_*.jpg"))
    for kw in ("wide", "corridor", "city", "hills"):
        for m in matches:
            if kw in m.name.lower():
                return m
    if matches:
        return matches[0]
    any_maps = sorted(MAPS_DIR.glob("*.jpg"))
    return any_maps[0] if any_maps else None


def _build_radial_vignette(w: int, h: int, rgb: tuple[int, int, int], max_alpha: int = 128) -> Image.Image:
    sw, sh = max(1, w // 12), max(1, h // 12)
    vig = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    px = vig.load()
    cx, cy = sw * 0.54, sh * 0.48
    for y in range(sh):
        dy = (y - cy) / (sh * 0.56)
        for x in range(sw):
            dx = (x - cx) / (sw * 0.62)
            d = (dx * dx + dy * dy) ** 0.5
            t = max(0.0, min(1.0, (d - 0.42) / 0.85))
            a = int(round(max_alpha * (t ** 1.4)))
            px[x, y] = (rgb[0], rgb[1], rgb[2], a)
    return vig.resize((w, h), Image.Resampling.BILINEAR)


def _lerp_alpha(t: float, stops: list[tuple[float, float]]) -> int:
    for i in range(len(stops) - 1):
        t0, a0 = stops[i]
        t1, a1 = stops[i + 1]
        if t <= t1:
            u = 0.0 if t1 == t0 else max(0.0, min(1.0, (t - t0) / (t1 - t0)))
            return int(round((a0 + (a1 - a0) * u) * 255))
    return int(round(stops[-1][1] * 255))


def build_cover(episode_id: str) -> Path:
    cfg = resolve_episode(episode_id)
    meta = json.loads(cfg.episode_json.read_text(encoding="utf-8"))

    pill_text = (meta.get("pillOutro") or THEME["pill_default"]).strip()
    brand_text = (meta.get("brand") or THEME["brand_default"]).strip().upper()
    tagline_text = (meta.get("tagline") or THEME["tagline_default"]).strip()
    question_text = (meta.get("ctaQuestion") or "").strip()
    sources_text = (meta.get("sourcesText") or "").strip()

    W, H = 1080, 1920
    map_path = _resolve_map_plate(cfg.episode_id, cfg.geo_json)
    r, g, b = THEME["scrim_rgb"]

    if map_path and map_path.is_file():
        src = Image.open(map_path).convert("RGB")
        sw, sh = src.size
        target_ratio = W / H
        crop_h = sh
        crop_w = int(round(crop_h * target_ratio))
        if crop_w > sw:
            crop_w = sw
            crop_h = int(round(crop_w / target_ratio))
        x0 = max(0, (sw - crop_w) // 2)
        y0 = max(0, (sh - crop_h) // 2)
        bg = src.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((W, H), Image.Resampling.LANCZOS)
        bg = ImageEnhance.Contrast(bg).enhance(1.12)
        bg = ImageEnhance.Color(bg).enhance(1.05)
        bg = ImageEnhance.Brightness(bg).enhance(0.74)
    else:
        bg = Image.new("RGB", (W, H), (r, g, b))

    canvas = bg.convert("RGBA")

    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    stops = [
        (0.00, 0.86),
        (0.26, 0.56),
        (0.45, 0.58),
        (0.68, 0.44),
        (0.84, 0.64),
        (1.00, 0.88),
    ]
    for y in range(H):
        t = y / float(H - 1)
        sd.line([(0, y), (W, y)], fill=(r, g, b, _lerp_alpha(t, stops)))

    canvas = Image.alpha_composite(canvas, scrim)
    canvas = Image.alpha_composite(canvas, _build_radial_vignette(W, H, (r, g, b), max_alpha=125))

    shadow_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow_img)
    fg_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(fg_img)

    LEFT_X = 64.0
    MAX_W = W - 128.0
    cur_y = 691.0

    f_pill = ImageFont.truetype(str(THEME["font_display_bold"]), 28)
    f_brand, brand_tracking = _fit_brand_font(draw, brand_text, THEME["font_display_bold"], 74, 42, MAX_W)
    f_tagline = ImageFont.truetype(str(THEME["font_tagline_bold"]), 34)
    f_question = ImageFont.truetype(str(THEME["font_body_med"]), 27)
    f_sources = ImageFont.truetype(str(THEME["font_body_med"]), 16)

    # 1. Theme Pill Badge
    pw, ph, _ = _measure_tracked(draw, pill_text, f_pill, 1)
    pad_x, pad_y = 24.0, 11.0
    pill_box = [LEFT_X, cur_y, LEFT_X + pw + pad_x * 2, cur_y + ph + pad_y * 2]
    shadow_draw.rounded_rectangle(
        [pill_box[0], pill_box[1] + 8, pill_box[2], pill_box[3] + 8],
        radius=999,
        fill=(0, 0, 0, 125),
    )
    draw.rounded_rectangle(pill_box, radius=999, fill=THEME["pill_bg"])
    _draw_tracked_left(draw, LEFT_X + pad_x, cur_y + pad_y, pill_text, f_pill, THEME["pill_text"], tracking=1)
    cur_y = pill_box[3] + 24.0

    # 2. Channel Name Wordmark
    bh = _draw_tracked_left(
        draw,
        LEFT_X,
        cur_y,
        brand_text,
        f_brand,
        THEME["brand_color"],
        tracking=brand_tracking,
        shadow_layer=shadow_draw,
        shadow_offset=(0, 6),
        shadow_alpha=225,
    )
    cur_y += bh + 22.0

    # 3. Channel Tagline
    th = _draw_wrapped_left(
        draw,
        LEFT_X,
        cur_y,
        tagline_text,
        f_tagline,
        THEME["tagline_color"],
        MAX_W,
        line_height_mult=1.22,
        shadow_layer=shadow_draw,
        shadow_offset=(0, 3),
        shadow_alpha=210,
    )
    cur_y += th + 10.0

    # 4. Episode Theme / CTA Question
    if question_text:
        qh = _draw_wrapped_left(
            draw,
            LEFT_X,
            cur_y,
            question_text,
            f_question,
            THEME["question_color"],
            MAX_W,
            line_height_mult=1.34,
            shadow_layer=shadow_draw,
            shadow_offset=(0, 2),
            shadow_alpha=195,
        )
        cur_y += qh + 26.0

    # 5. Muted Data Sources
    if sources_text:
        _draw_wrapped_left(
            draw,
            LEFT_X,
            cur_y,
            sources_text,
            f_sources,
            THEME["sources_color"],
            MAX_W,
            line_height_mult=1.45,
            shadow_layer=shadow_draw,
            shadow_offset=(0, 1),
            shadow_alpha=150,
        )

    shadow_img = shadow_img.filter(ImageFilter.GaussianBlur(radius=7))
    canvas = Image.alpha_composite(canvas, shadow_img)
    canvas = Image.alpha_composite(canvas, fg_img)

    out_path = cfg.cover_png
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, "PNG")
    print(f"COVER_SAVED: {out_path} ({out_path.stat().st_size // 1024} KB) [map={map_path.name if map_path else 'none'}]", flush=True)
    return out_path


def list_all_episode_ids() -> list[str]:
    eps: set[str] = set()
    for p in DATA_DIR.glob("ep*.json"):
        m = re.match(r"^(ep\d+)", p.stem.lower())
        if m:
            eps.add(m.group(1))
    return sorted(eps, key=lambda s: int(s[2:]))


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate TikTok 9:16 Covers (Minimal Editorial Dark Map Card) untuk Majalengkalogi")
    ap.add_argument("--episode", type=str, default="all", help="Generate 1 episode (mis. ep01) atau 'all' untuk seluruh episode.")
    args = ap.parse_args()

    target = (args.episode or "all").strip().lower()
    if target in ("", "all"):
        targets = list_all_episode_ids()
    else:
        if target.isdigit():
            target = f"ep{int(target):02d}"
        targets = [target]

    for ep_id in targets:
        build_cover(ep_id)


if __name__ == "__main__":
    main()
