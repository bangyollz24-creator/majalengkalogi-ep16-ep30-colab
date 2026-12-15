"""Build high-resolution Esri World Imagery satellite plates, OSM polygons, and OSRM routes
for Majalengkalogi Episode 30: Peta Lengkap 26 Kecamatan Majalengka — 3 Wajah Topografi 1.204,24 Km² (Season Finale)."""
from __future__ import annotations

import json
import math
from pathlib import Path
import requests

from map_utils import (
    MAPS_DIR,
    fetch_nominatim_rings_safe,
    fetch_osrm_latlng,
    meters_to_plate_px,
    project_latlng_list,
    project_pt,
    render_plate,
    rings_to_paths,
)

ROOT = Path(__file__).resolve().parent.parent
GEO_OUT = ROOT / "src" / "ep30_geo_data.json"


def _arc_points(p0: tuple[float, float], p1: tuple[float, float], steps: int = 24, bend: float = 0.008) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        t = i / steps
        lat = p0[0] + (p1[0] - p0[0]) * t + math.sin(math.pi * t) * bend
        lng = p0[1] + (p1[1] - p0[1]) * t - math.sin(math.pi * t) * (bend * 0.5)
        pts.append((lat, lng))
    return pts


def main() -> None:
    MAPS_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()

    pt_kota = (-6.8364, 108.2275)
    pt_target = (-6.8364, 108.2275)
    pt_aux = (-6.6528, 108.1653)
    pt_ciremai = (-6.8920, 108.4067)

    coords = {
        "kota_majalengka": pt_kota,
        "target": pt_target,
        "aux": pt_aux,
        "ciremai": pt_ciremai,
    }
    print("[PINS] EP30 ep30_peta_26_kecamatan_majalengka:", json.dumps(coords), flush=True)

    same_spot = abs(pt_kota[0] - pt_target[0]) + abs(pt_kota[1] - pt_target[1]) < 0.004
    corr_lat = (pt_kota[0] + pt_target[0]) * 0.5 if not same_spot else pt_target[0]
    corr_lng = (pt_kota[1] + pt_target[1]) * 0.5 if not same_spot else pt_target[1]
    corr_zoom = 14 if same_spot else 12

    p_wide = render_plate("ep30_wide", -6.845, 108.245, 11, 2400, 2400, session)
    p_corr = render_plate("ep30_corridor", corr_lat, corr_lng, corr_zoom, 2400, 2400, session)
    p_micro = render_plate("ep30_micro", pt_target[0], pt_target[1], 11, 2400, 2400, session)
    p_region = render_plate("ep30_region", pt_target[0], pt_target[1], 10, 2400, 2400, session)

    r_majalengka = fetch_nominatim_rings_safe(
        ["Kabupaten Majalengka, Jawa Barat, Indonesia", "Majalengka Regency, West Java, Indonesia"],
        session,
    )
    if same_spot:
        rt_main = _arc_points(pt_aux, pt_target, bend=0.002)
        km_main, min_main = 0.5, 2.0
    else:
        rt_main, km_main, min_main = fetch_osrm_latlng(pt_kota, pt_target, session)
        if not rt_main or len(rt_main) < 2:
            rt_main = _arc_points(pt_kota, pt_target)

    def proj_dict(plate, keys):
        return {k: project_pt(plate, coords[k][0], coords[k][1]) for k in keys}

    geo = {
        "stats": {
            "kotaToTargetKm": round(km_main, 1),
            "kotaToTargetMin": round(min_main, 1),
        },
        "plates": {
            "wide": {
                **p_wide,
                "points": proj_dict(p_wide, ["kota_majalengka", "target", "aux", "ciremai"]),
                "polygons": {"kab_majalengka": rings_to_paths(r_majalengka, p_wide, eps=1.4)},
                "routes": {"main": project_latlng_list(p_wide, rt_main, eps=0.8)},
                "radiusKotaPx": round(meters_to_plate_px(2200.0, pt_kota[0], p_wide["zoom"]), 2),
                "radiusTargetPx": round(meters_to_plate_px(2200.0, pt_target[0], p_wide["zoom"]), 2),
            },
            "corridor": {
                **p_corr,
                "points": proj_dict(p_corr, ["kota_majalengka", "target", "aux"]),
                "routes": {"main": project_latlng_list(p_corr, rt_main, eps=0.6)},
                "radiusKotaPx": round(meters_to_plate_px(1200.0, pt_kota[0], p_corr["zoom"]), 2),
                "radiusTargetPx": round(meters_to_plate_px(1300.0, pt_target[0], p_corr["zoom"]), 2),
            },
            "micro": {
                **p_micro,
                "points": proj_dict(p_micro, ["target", "aux"]),
                "radiusMicroPx": round(meters_to_plate_px(4200.0, pt_target[0], p_micro["zoom"]), 2),
            },
            "region": {
                **p_region,
                "points": proj_dict(p_region, ["target", "aux"]),
                "routes": {"main": project_latlng_list(p_region, rt_main, eps=0.5)},
                "radiusRegionPx": round(meters_to_plate_px(6000.0, pt_target[0], p_region["zoom"]), 2),
            },
        },
    }

    GEO_OUT.write_text(json.dumps(geo, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved Majalengkalogi EP30 geo data -> {GEO_OUT} ({km_main:.1f} km)", flush=True)


if __name__ == "__main__":
    main()
