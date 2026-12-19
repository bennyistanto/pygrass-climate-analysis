"""Administrative boundaries from geoBoundaries (no account needed, ledger A42)."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

API = "https://www.geoboundaries.org/api/current/gbOpen/{iso}/{adm}/"


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def geoboundaries(iso: str, adm: str, dest: Path, simplified: bool = True) -> tuple[Path, dict]:
    """Download one boundary layer once into `dest`; returns (GeoJSON path, API metadata).

    The API record (licence, source, year, unit count) is saved next to the file, so the
    chapter can cite exactly what it used.
    """
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    meta_path = dest / f"geoBoundaries-{iso}-{adm}.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text())
    else:
        meta = json.loads(_get(API.format(iso=iso, adm=adm)))
        meta_path.write_text(json.dumps(meta, indent=1))
    url = meta["simplifiedGeometryGeoJSON"] if simplified else meta["gjDownloadURL"]
    path = dest / Path(url).name
    if not path.exists():
        part = path.with_suffix(".part")
        part.write_bytes(_get(url))
        part.replace(path)
    return path, meta
