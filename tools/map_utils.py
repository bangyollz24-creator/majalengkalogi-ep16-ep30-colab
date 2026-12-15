"""Shared Esri World Imagery satellite plate builder, Nominatim OSM polygon fetcher,
and OSRM route utility for all Majalengkalogi (@majalengkalogi) documentary episodes."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import math
from pathlib import Path
import time
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import requests

ROOT = Path(__file__).resolve().parent.parent
MAPS_DIR = ROOT / "public" / "maps"

TILE_SIZE = 256
ESRI_SAT = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
HEADERS = {"User-Agent": "MajalengkalogiMapDoc/1.0"}


def latlon_to_world_px(lat: float, lng: float, zoom: int) -> tuple[float, float]:
    siny = math.sin(lat * math.pi / 180.0)
    siny = min(max(siny, -0.9999), 0.9999)
    scale = TILE_SIZE * (2 ** zoom)
    x = scale * (0.5 + lng / 360.0)
    y = scale * (0.5 - math.log((1 + siny) / (1 - siny)) / (4 * math.pi))
    return x, y


def meters_to_plate_px(meters: float, lat: float, zoom: int) -> float:
    earth_circ = 40075016.686
    m_per_px = (earth_circ * math.cos(math.radians(lat))) / (256.0 * (2 ** zoom))
    return round(meters / m_per_px, 2)


def fetch_tile(z: int, x: int, y: int, session: requests.Session) -> Image.Image:
    n = 2 ** z
    tx = x % n
    ty = max(0, min(n - 1, y))
    url = ESRI_SAT.format(z=z, x=tx, y=ty)
    for attempt in range(4):
        try:
            r = session.get(url, headers=HEADERS, timeout=20)
            if r.status_code == 200 and r.content:
                im = Image.open(BytesIO(r.content)).convert("RGB")
                if im.size != (TILE_SIZE, TILE_SIZE):
                    im = im.resize((TILE_SIZE, TILE_SIZE), Image.Resampling.LANCZOS)
                return im
        except Exception:
            if attempt == 3:
                raise
            time.sleep(0.45 * (attempt + 1))
    raise RuntimeError(f"Failed tile {z}/{x}/{y}")


def grade_majalengkalogi_satellite(img: Image.Image) -> Image.Image:
    """Editorial documentary satellite grade for Majalengkalogi:
    crisp mountain valley relief + deep wind-slate atmosphere."""
    arr = np.asarray(img, dtype=np.float32) / 255.0
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    water_mask = np.clip(((b - r) * 3.6 + (0.26 - lum) * 1.2), 0.0, 1.0)
    water_img = Image.fromarray((water_mask * 255.0).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(radius=4.0))
    water_mask = np.asarray(water_img, dtype=np.float32) / 255.0

    desat = 0.62
    nr = lum * (1.0 - desat) + r * desat
    ng = lum * (1.0 - desat) + g * desat
    nb = lum * (1.0 - desat) + b * desat

    land_r = np.power(np.clip(nr * 1.03, 0.0, 1.0), 1.18) * 0.68
    land_g = np.power(np.clip(ng * 1.04, 0.0, 1.0), 1.17) * 0.70
    land_b = np.power(np.clip(nb * 0.94, 0.0, 1.0), 1.24) * 0.60

    sea_r = 0.032 + land_r * 0.14
    sea_g = 0.082 + land_g * 0.18
    sea_b = 0.145 + land_b * 0.25

    out_r = land_r * (1.0 - water_mask) + sea_r * water_mask
    out_g = land_g * (1.0 - water_mask) + sea_g * water_mask
    out_b = land_b * (1.0 - water_mask) + sea_b * water_mask

    out = np.stack([out_r, out_g, out_b], axis=-1)
    out = np.clip((out - 0.015) * 1.14 + 0.01, 0.0, 1.0)

    graded = Image.fromarray((out * 255.0).astype(np.uint8), mode="RGB")
    graded = graded.filter(ImageFilter.UnsharpMask(radius=1.1, percent=62, threshold=2))
    graded = ImageEnhance.Contrast(graded).enhance(1.08)
    return graded


def render_plate(
    name: str,
    center_lat: float,
    center_lng: float,
    zoom: int,
    width: int,
    height: int,
    session: requests.Session,
    force: bool = False,
) -> dict:
    cx, cy = latlon_to_world_px(center_lat, center_lng, zoom)
    tlx = cx - width / 2.0
    tly = cy - height / 2.0
    min_tx = int(math.floor(tlx / TILE_SIZE))
    max_tx = int(math.floor((tlx + width) / TILE_SIZE))
    min_ty = int(math.floor(tly / TILE_SIZE))
    max_ty = int(math.floor((tly + height) / TILE_SIZE))

    MAPS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = MAPS_DIR / f"{name}.jpg"
    if not force and out_path.is_file() and out_path.stat().st_size > 120_000:
        print(f"[SAT] Cached: {out_path.name}", flush=True)
    else:
        coords = [(tx, ty) for tx in range(min_tx, max_tx + 1) for ty in range(min_ty, max_ty + 1)]
        print(f"[SAT] Rendering {name} (z={zoom}, {width}x{height}, {len(coords)} tiles)...", flush=True)
        canvas = Image.new("RGB", (width, height), (11, 21, 30))

        def _grab(xy: tuple[int, int]) -> tuple[int, int, Image.Image]:
            tx, ty = xy
            s = requests.Session()
            return tx, ty, fetch_tile(zoom, tx, ty, s)

        with ThreadPoolExecutor(max_workers=8) as ex:
            for tx, ty, tile in ex.map(_grab, coords):
                canvas.paste(tile, (int(round(tx * TILE_SIZE - tlx)), int(round(ty * TILE_SIZE - tly))))

        graded = grade_majalengkalogi_satellite(canvas)
        graded.save(out_path, quality=92, optimize=True)
        print(f"  -> {out_path.name} ({out_path.stat().st_size // 1024} KB)", flush=True)

    return {
        "image": f"maps/{name}.jpg",
        "width": width,
        "height": height,
        "zoom": zoom,
        "centerLat": center_lat,
        "centerLng": center_lng,
        "topLeftX": tlx,
        "topLeftY": tly,
    }


def project_pt(plate: dict, lat: float, lng: float) -> list[float]:
    wx, wy = latlon_to_world_px(lat, lng, plate["zoom"])
    return [round(wx - plate["topLeftX"], 2), round(wy - plate["topLeftY"], 2)]


def rdp_simplify(points: list[list[float]], eps: float) -> list[list[float]]:
    if len(points) < 4:
        return points
    x1, y1 = points[0]
    x2, y2 = points[-1]
    dx, dy = x2 - x1, y2 - y1
    denom = math.hypot(dx, dy) or 1e-9
    max_d, idx = -1.0, 0
    for i in range(1, len(points) - 1):
        px, py = points[i]
        d = abs(dy * px - dx * py + x2 * y1 - y2 * x1) / denom
        if d > max_d:
            max_d, idx = d, i
    if max_d > eps:
        left = rdp_simplify(points[: idx + 1], eps)
        right = rdp_simplify(points[idx:], eps)
        return left[:-1] + right
    return [points[0], points[-1]]


def rdp_closed(points: list[list[float]], eps: float) -> list[list[float]]:
    if len(points) < 5:
        return points
    pts = points[:-1] if (abs(points[0][0] - points[-1][0]) < 1e-4 and abs(points[0][1] - points[-1][1]) < 1e-4) else points
    if len(pts) < 4:
        return pts
    x0, y0 = pts[0]
    far_idx = max(range(1, len(pts)), key=lambda i: (pts[i][0] - x0) ** 2 + (pts[i][1] - y0) ** 2)
    h1 = rdp_simplify(pts[: far_idx + 1], eps)
    h2 = rdp_simplify(pts[far_idx:] + [pts[0]], eps)
    return h1[:-1] + h2[:-1]


def fetch_nominatim_rings(query: str, session: requests.Session) -> list[list[list[float]]]:
    url = "https://nominatim.openstreetmap.org/search"
    time.sleep(1.1)
    r = session.get(url, params={"q": query, "format": "json", "polygon_geojson": 1, "limit": 1}, headers=HEADERS, timeout=25)
    r.raise_for_status()
    data = r.json()
    if not data:
        print(f"[WARN] Nominatim empty: {query}", flush=True)
        return []
    geo = data[0].get("geojson", {})
    gtype = geo.get("type")
    coords = geo.get("coordinates", [])
    rings: list[list[list[float]]] = []
    if gtype == "Polygon" and coords:
        rings.append(coords[0])
    elif gtype == "MultiPolygon" and coords:
        outer = [p[0] for p in coords if p and len(p[0]) >= 4]
        outer.sort(key=len, reverse=True)
        rings.extend(outer[:3])
    print(f"[GEO] {query} -> {gtype} ({len(rings)} rings)", flush=True)
    return rings


def fetch_nominatim_rings_safe(queries: list[str], session: requests.Session) -> list[list[list[float]]]:
    for q in queries:
        try:
            rings = fetch_nominatim_rings(q, session)
            if rings:
                return rings
        except Exception as exc:
            print(f"[GEO WARN] '{q}' gagal: {exc}", flush=True)
    return []


def fetch_nominatim_point(query: str, session: requests.Session) -> tuple[float, float] | None:
    url = "https://nominatim.openstreetmap.org/search"
    time.sleep(1.0)
    try:
        r = session.get(url, params={"q": query, "format": "json", "limit": 1}, headers=HEADERS, timeout=20)
        r.raise_for_status()
        data = r.json()
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception as exc:
        print(f"[GEO WARN] Point '{query}' gagal: {exc}", flush=True)
    return None


def rings_to_paths(rings: list[list[list[float]]], plate: dict, eps: float = 1.6) -> list[str]:
    out = []
    for ring in rings:
        pts = [project_pt(plate, lat, lng) for lng, lat in ring]
        simp = rdp_closed(pts, eps)
        if len(simp) >= 3:
            out.append("M " + " L ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in simp) + " Z")
    return out


def fetch_osrm_latlng(
    a: tuple[float, float],
    b: tuple[float, float],
    session: requests.Session,
) -> tuple[list[tuple[float, float]], float, float]:
    url = (
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{a[1]},{a[0]};{b[1]},{b[0]}?overview=full&geometries=geojson"
    )
    r = session.get(url, headers=HEADERS, timeout=25)
    r.raise_for_status()
    data = r.json()
    route = data["routes"][0]
    coords = route["geometry"]["coordinates"]
    pts = [(float(lat), float(lng)) for lng, lat in coords]
    return pts, route["distance"] / 1000.0, route["duration"] / 60.0


def smooth_arc(latlngs: list[tuple[float, float]], subdivs: int = 8) -> list[tuple[float, float]]:
    if len(latlngs) < 3:
        return latlngs
    pts = [list(p) for p in latlngs]
    ext = [pts[0]] + pts + [pts[-1]]
    out: list[tuple[float, float]] = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(subdivs):
            t = s / subdivs
            t2, t3 = t * t, t * t * t
            lat = 0.5 * (
                (2 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3
            )
            lng = 0.5 * (
                (2 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3
            )
            out.append((lat, lng))
    out.append(latlngs[-1])
    return out


def curved_link(a: tuple[float, float], b: tuple[float, float], bend_lat: float = 0.35, n_pts: int = 36) -> list[tuple[float, float]]:
    pts = []
    for i in range(n_pts + 1):
        t = i / n_pts
        lat = a[0] + (b[0] - a[0]) * t + math.sin(math.pi * t) * bend_lat
        lng = a[1] + (b[1] - a[1]) * t
        pts.append((lat, lng))
    return pts


def project_latlng_list(plate: dict, latlngs: list[tuple[float, float]], eps: float = 0.35) -> list[list[float]]:
    pts = [project_pt(plate, lat, lng) for lat, lng in latlngs]
    return rdp_simplify(pts, eps) if eps > 0 else pts
