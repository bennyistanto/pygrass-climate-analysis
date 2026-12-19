"""Temporal-framework helpers used from Chapter 4 on (Chapter 3 shows the same steps inline).

Call only after the GRASS session has started (`pgca.session.start`).
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path


def registered(strds: str) -> set[str]:
    """Names of the maps registered in a dataset (format=json, ledger C29)."""
    import grass.script as gs

    out = json.loads(gs.read_command("t.rast.list", input=strds, columns="name", format="json"))
    return {row["name"] for row in out["data"]}


def register_intervals(strds: str, mapset: str, rows: list[tuple[str, object, object]], reg_file: Path,
                       title: str, description: str, semantictype: str = "sum") -> int:
    """Create `strds` if missing and register the maps it does not hold yet.

    rows: (map name, start, end) with dates or datetimes; each map covers [start, end).
    Restartable (ledger C74): if an interrupted t.register left the summary stale, or
    never wrote it (`number_of_maps` is None), the summary is rebuilt. Returns the number
    of maps registered by this call.
    """
    import grass.script as gs
    from grass.pygrass.modules import Module

    have = {s.split("@")[0] for s in gs.read_command("t.list", type="strds", where=f"mapset = '{mapset}'").split()}
    if strds not in have:
        Module("t.create", output=strds, type="strds", temporaltype="absolute", semantictype=semantictype,
               title=title, description=description)
    known = registered(strds) if strds in have else set()
    new = [(n, a, b) for n, a, b in rows if n not in known]
    if new:
        Path(reg_file).write_text("".join(f"{n}@{mapset}|{a}|{b}\n" for n, a, b in new))
        Module("t.register", input=strds, type="raster", file=str(reg_file), quiet=True)
    n = gs.parse_command("t.info", input=strds, flags="g")["number_of_maps"]
    if n in ("None", "") or int(n) != len(known) + len(new):
        Module("t.support", input=strds, flags="u", quiet=True)
    return len(new)


def register_daily(strds: str, mapset: str, names_days: list[tuple[str, dt.date]], reg_file: Path,
                   title: str, description: str, semantictype: str = "sum") -> int:
    """register_intervals() for daily maps: each (name, day) covers that day."""
    rows = [(n, d, d + dt.timedelta(days=1)) for n, d in names_days]
    return register_intervals(strds, mapset, rows, reg_file, title, description, semantictype)


def info(strds: str) -> dict:
    """`t.info -g` as a dict, with the single quotes around times removed (ledger C29)."""
    import grass.script as gs

    return {k: v.strip("'") for k, v in gs.parse_command("t.info", input=strds, flags="g").items()}


_TGIS_READY = False


def _open(strds: str):
    """Open a dataset with grass.temporal, initialising the temporal framework once per process.

    The framework caches the mapset search path at init, so add mapsets (g.mapsets) before the first
    call. raise_fatal_error=True makes a missing dataset raise instead of exiting the process.
    In a plain script (not a notebook) on Windows, call this under `if __name__ == "__main__":`:
    the framework starts helper processes that re-run the script's top level (ledger C105).
    """
    global _TGIS_READY
    import grass.temporal as tgis_api

    if not _TGIS_READY:
        tgis_api.init(raise_fatal_error=True)
        _TGIS_READY = True
    return tgis_api.open_old_stds(strds, "strds")


def description(strds: str) -> str:
    """A dataset's description. `t.info -g` does not print it, so read it with grass.temporal."""
    return _open(strds).metadata.get_description() or ""


def summary(strds: str) -> dict:
    """Period, number of maps and description of a dataset, from one read of the temporal database."""
    ds = _open(strds)
    start, end = ds.get_temporal_extent_as_tuple()
    return {"start_time": str(start), "end_time": str(end), "number_of_maps": ds.metadata.get_number_of_maps(),
            "description": ds.metadata.get_description() or ""}


def n_maps(strds: str) -> int:
    """Number of maps in a dataset's summary; 0 when the summary was never written (`None`, C74)."""
    v = info(strds).get("number_of_maps", "")
    return int(v) if v.isdigit() else 0


def folder_stats(path) -> tuple[int, float]:
    """(number of files, MB) under a folder; (0, 0.0) if it does not exist."""
    path = Path(path)
    files = [f for f in path.rglob("*") if f.is_file()] if path.exists() else []
    return len(files), sum(f.stat().st_size for f in files) / 1e6
