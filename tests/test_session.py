"""Tests for pgca.session that need no GRASS installation."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pgca.session import aoi_cells, is_foreign_conda, is_grid_aligned, load_config  # noqa: E402

CFG = load_config()


@pytest.mark.parametrize("name", list(CFG["aoi"]))
def test_aoi_edges_on_agera5_grid(name):
    assert is_grid_aligned(CFG["aoi"][name], CFG["res"])


def test_whole_degree_box_is_not_aligned():
    # The draft notebook's region: half a cell off the AgERA5 grid.
    assert not is_grid_aligned({"n": 10, "s": -10, "w": 95, "e": 120})


@pytest.mark.parametrize("name,rows,cols", [
    # Ledger E2 (cell counts from centres) and C25 (NTT 32 x 64)
    ("sumba", 13, 21),
    ("ntt", 32, 64),
    ("indonesia", 181, 466),
])
def test_aoi_cell_counts_match_ledger(name, rows, cols):
    assert aoi_cells(CFG["aoi"][name], CFG["res"]) == (rows, cols)


def test_foreign_conda_detection(tmp_path):
    base = tmp_path / "miniforge3"
    env = base / "envs" / "climate"
    for p in (base / "conda-meta", base / "Library" / "bin",
              env / "conda-meta", env / "Library" / "bin"):
        p.mkdir(parents=True)
    other = tmp_path / "Windows" / "System32"
    other.mkdir(parents=True)

    assert is_foreign_conda(str(base), prefix=env)
    assert is_foreign_conda(str(base / "Library" / "bin"), prefix=env)
    assert not is_foreign_conda(str(env / "Library" / "bin"), prefix=env)
    assert not is_foreign_conda(str(other), prefix=env)


def test_check_data_path_rejects_relative_and_onedrive(tmp_path):
    from pgca.session import check_data_path

    assert check_data_path(tmp_path) == tmp_path
    with pytest.raises(ValueError):
        check_data_path("relative/grassdata")
    with pytest.raises(ValueError):
        check_data_path(tmp_path / "OneDrive" / "grassdata")


def test_config_variables_have_nc_names():
    for short, spec in CFG["agera5"]["variables"].items():
        assert spec["nc"], short
