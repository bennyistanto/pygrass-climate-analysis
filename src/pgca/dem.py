"""Copernicus DEM tiles from the public AWS bucket (no account needed, ledger A31, A35).

Tiles are 1 x 1 degree Cloud Optimized GeoTIFFs named by their south-west corner, for
example `Copernicus_DSM_COG_30_S09_00_E120_00_DEM` covers 9-8 S, 120-121 E. Ocean has no
tiles; the provider says to treat it as 0 m.
"""

from __future__ import annotations

import math
import urllib.request
from pathlib import Path

BUCKETS = {"90": ("https://copernicus-dem-90m.s3.amazonaws.com", "30"),
           "30": ("https://copernicus-dem-30m.s3.amazonaws.com", "10")}


def tile_name(lat_sw: int, lon_sw: int, product: str = "90") -> str:
    """Tile name for the 1-degree tile whose south-west corner is (lat_sw, lon_sw)."""
    arcsec = BUCKETS[product][1]
    ns = f"{'N' if lat_sw >= 0 else 'S'}{abs(lat_sw):02d}_00"
    ew = f"{'E' if lon_sw >= 0 else 'W'}{abs(lon_sw):03d}_00"
    return f"Copernicus_DSM_COG_{arcsec}_{ns}_{ew}_DEM"


def tiles_for(aoi: dict, product: str = "90") -> list[str]:
    """Names of every 1-degree tile that touches the AOI (edges n, s, w, e)."""
    lats = range(math.floor(aoi["s"]), math.ceil(aoi["n"]))
    lons = range(math.floor(aoi["w"]), math.ceil(aoi["e"]))
    return [tile_name(la, lo, product) for la in lats for lo in lons]


def tile_url(name: str, product: str = "90") -> str:
    return f"{BUCKETS[product][0]}/{name}/{name}.tif"


def released_tiles(cache: Path, product: str = "90") -> set[str]:
    """Names in the bucket's tileList.txt (downloaded once into `cache`)."""
    cache = Path(cache)
    path = cache / f"copernicus_tilelist_{product}.txt"
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        urllib.request.urlretrieve(f"{BUCKETS[product][0]}/tileList.txt", part)
        part.replace(path)
    return set(path.read_text().split())


def download_tiles(names: list[str], dest: Path, product: str = "90") -> list[Path]:
    """Download tiles not yet on disk into `dest`; returns the local files."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    out = []
    for name in names:
        path = dest / f"{name}.tif"
        if not path.exists():
            part = path.with_suffix(".part")
            urllib.request.urlretrieve(tile_url(name, product), part)
            part.replace(path)
        out.append(path)
    return out
