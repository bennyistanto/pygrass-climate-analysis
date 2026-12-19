"""El Nino episodes from NOAA CPC's Relative Oceanic Nino Index (RONI).

CPC publishes RONI as an HTML table: one row per year, 12 overlapping 3-month seasons
(DJF, JFM, ..., NDJ). CPC uses RONI for official ENSO monitoring; an El Nino episode is
RONI >= +0.5 C for at least 5 consecutive overlapping seasons (ledger C100).
"""

from __future__ import annotations

import re
import urllib.request
from pathlib import Path

import pandas as pd

RONI_URL = "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/"
SEASONS = ["DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ"]


def fetch_roni(cache: Path) -> Path:
    """Download the RONI page once into `cache` (written under a temporary name first)."""
    cache = Path(cache)
    path = cache / "roni.html"
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        req = urllib.request.Request(RONI_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            part.write_bytes(r.read())
        part.replace(path)
    return path


def parse_roni(html: str) -> pd.DataFrame:
    """Rows of (year, season, centre month, value) from the RONI page.

    Season k (0 = DJF) of a year is centred on month k + 1 of that year: DJF 2016 is
    December 2015 to February 2016, centred on January 2016.
    """
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
    rows = {}
    for m in re.finditer(r"\b(19[5-9]\d|20\d\d)((?: -?\d\.\d){1,12})(?= |$)", text):
        year, vals = int(m.group(1)), [float(v) for v in m.group(2).split()]
        if len(vals) > len(rows.get(year, [])):
            rows[year] = vals
    if not rows:
        raise ValueError("no RONI table found in the page")
    out = [{"year": y, "season": SEASONS[k], "month": k + 1, "roni": v}
           for y in sorted(rows) for k, v in enumerate(rows[y])]
    df = pd.DataFrame(out)
    df["date"] = pd.to_datetime(dict(year=df["year"], month=df["month"], day=1))
    return df


def episodes(roni: pd.DataFrame, threshold: float = 0.5, min_seasons: int = 5) -> pd.DataFrame:
    """El Nino episodes: runs of at least `min_seasons` consecutive seasons with RONI >= threshold."""
    roni = roni.sort_values("date").reset_index(drop=True)
    hot = roni["roni"] >= threshold
    run_id = (hot != hot.shift()).cumsum()
    out = []
    for _, g in roni[hot].groupby(run_id[hot]):
        if len(g) >= min_seasons:
            pk = g.loc[g["roni"].idxmax()]
            y0, y1 = g["date"].iloc[0].year, g["date"].iloc[-1].year
            out.append({"start": g["date"].iloc[0], "end": g["date"].iloc[-1], "seasons": len(g),
                        "peak_roni": pk["roni"], "peak": pk["date"],
                        "label": str(y0) if y0 == y1 else f"{y0}-{str(y1)[2:]}"})
    return pd.DataFrame(out)
