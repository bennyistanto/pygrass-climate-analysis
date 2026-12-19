"""Start a GRASS session from a plain Python or Jupyter process.

Chapter 1 walks through each step by hand; later chapters call `start()`.

Windows + conda notes (verified 2026-11-27, see the facts ledger C15-C25):
- A non-activated interpreter must put its own `Library\\bin` first on PATH and must not
  see other conda prefixes, or GRASS child processes load the wrong GDAL/PROJ DLLs.
- GDAL plugins (netCDF) need GDAL_DRIVER_PATH, which `conda activate` normally sets.
- pygrass `gis` and `raster` modules can only be imported after the session starts.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def load_config(path: str | Path | None = None) -> dict:
    """Read config.yml (default: repo root)."""
    path = Path(path) if path else REPO_ROOT / "config.yml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def check_data_path(path: str | Path) -> Path:
    """Return `path` as a Path after checking it is absolute and not in a synced folder."""
    p = Path(path)
    if not p.is_absolute():
        raise ValueError(f"{path} is not an absolute path on this system; edit config.yml")
    if "onedrive" in str(p).lower():
        raise ValueError(f"{path} is inside OneDrive; GRASS data must live outside synced folders")
    return p


def is_foreign_conda(entry: str, prefix: str | Path = sys.prefix) -> bool:
    """True if a PATH entry belongs to a conda prefix other than `prefix`."""
    q = Path(entry)
    for root in (q, q.parent, q.parent.parent):
        if (root / "conda-meta").is_dir():
            return root.resolve() != Path(prefix).resolve()
    return False


def prepare_env(prefix: str | Path = sys.prefix) -> list[str]:
    """Emulate `conda activate` on Windows for this process. Returns dropped PATH entries.

    Safe to call more than once: PATH entries are de-duplicated, and GDAL/PROJ variables
    are always pointed at this environment (as conda's own activation scripts do).
    """
    if os.name != "nt":
        return []
    prefix = Path(prefix)
    lib = prefix / "Library"
    first = [str(lib / "bin"), str(prefix / "Scripts")]
    entries = [p for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    dropped = [p for p in entries if is_foreign_conda(p, prefix)]
    seen = {p.lower() for p in first}
    kept = []
    for p in entries:
        if p in dropped or p.lower() in seen:
            continue
        seen.add(p.lower())
        kept.append(p)
    os.environ["PATH"] = os.pathsep.join(first + kept)
    os.environ["GDAL_DATA"] = str(lib / "share" / "gdal")
    os.environ["PROJ_DATA"] = str(lib / "share" / "proj")
    os.environ["GDAL_DRIVER_PATH"] = str(lib / "lib" / "gdalplugins")
    return dropped


def find_grass(prefix: str | Path = sys.prefix) -> str:
    """Path to the GRASS launcher: PATH first, then the conda layout of this environment."""
    exe = shutil.which("grass")
    if exe:
        return exe
    for candidate in (Path(prefix) / "Library" / "bin" / "grass.bat",  # Windows conda
                      Path(prefix) / "bin" / "grass"):                  # Linux/macOS conda
        if candidate.exists():
            return str(candidate)
    raise FileNotFoundError("GRASS launcher not found; see Chapter 1, section 2.")


def add_grass_python(grass_exe: str) -> str:
    """Put GRASS's Python package folder on sys.path and return it."""
    py_path = subprocess.run([grass_exe, "--config", "python_path"], check=True,
                             text=True, capture_output=True).stdout.strip()
    if py_path not in sys.path:
        sys.path.append(py_path)
    return py_path


def aoi_cells(aoi: dict, res: float) -> tuple[int, int]:
    """(rows, cols) of an AOI given its edges."""
    rows = round((aoi["n"] - aoi["s"]) / res)
    cols = round((aoi["e"] - aoi["w"]) / res)
    return rows, cols


def is_grid_aligned(aoi: dict, res: float = 0.1, offset: float = 0.05) -> bool:
    """True if every edge sits on the AgERA5 cell-edge lattice (multiples of res + offset)."""
    for edge in (aoi["n"], aoi["s"], aoi["w"], aoi["e"]):
        k = (edge - offset) / res
        if abs(k - round(k)) > 1e-6:
            return False
    return True


def ensure_project(project: Path, epsg: int | str) -> bool:
    """Create the project if it has no valid PERMANENT mapset. Returns True if created."""
    import grass.script as gs
    from grass.grassdb.checks import is_mapset_valid

    if is_mapset_valid(project / "PERMANENT"):
        return False
    project.parent.mkdir(parents=True, exist_ok=True)
    gs.create_project(project, epsg=str(epsg))
    # create_project can return without error when GRASS modules fail to load (ledger C15)
    if not is_mapset_valid(project / "PERMANENT"):
        raise RuntimeError(f"Project creation failed: {project}. See Chapter 1, Troubleshooting.")
    return True


def ensure_mapset(project: Path, mapset: str) -> bool:
    """Create a mapset without starting a session (no lock file). Returns True if created."""
    from grass.grassdb.checks import is_mapset_valid
    from grass.grassdb.create import create_mapset

    if is_mapset_valid(project / mapset):
        return False
    create_mapset(str(project.parent), project.name, mapset)
    return True


def start(cfg: dict | None = None, *, mapset: str, aoi: str | None = None):
    """Prepare the environment, create project and mapset if needed, start the session in
    `mapset`, and set the region to the AOI from config.yml.

    Returns the grass.jupyter session object. Import pygrass gis/raster modules after this.
    """
    cfg = cfg or load_config()
    grassdata = check_data_path(cfg["paths"]["grassdata"])
    prepare_env()
    grass_exe = find_grass()
    add_grass_python(grass_exe)

    import grass.jupyter as gj
    import grass.script as gs

    project = grassdata / cfg["grass"]["project"]
    ensure_project(project, cfg["grass"]["epsg"])
    ensure_mapset(project, mapset)
    session = gj.init(project / mapset, grass_path=grass_exe)

    name = aoi or cfg["active_aoi"]
    box = cfg["aoi"][name]
    if not is_grid_aligned(box, cfg["res"]):
        raise ValueError(f"AOI {name} edges are not on the AgERA5 grid (.05 edges)")
    gs.run_command("g.region", n=box["n"], s=box["s"], w=box["w"], e=box["e"],
                   res=cfg["res"])
    return session
