"""Preview helpers: summaries and figures from numpy arrays (no GRASS needed)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pgca import session  # noqa: E402

# Without conda activation, Agg cannot load its DLLs when drawing (Windows fatal exception
# 0xc06d007f); the chapters avoid this the same way, in their setup cell.
session.prepare_env()

import matplotlib  # noqa: E402

matplotlib.use("Agg")

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from pgca import preview  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore:FigureCanvasAgg is non-interactive")


def test_summary_counts_nulls_and_stats():
    a = np.array([[1.0, np.nan], [3.0, 5.0]])
    s = preview.summary(a)
    assert s == {"cells": 4, "null": 1, "min": 1.0, "mean": 3.0, "max": 5.0}


def test_summary_all_null():
    s = preview.summary(np.full((2, 2), np.nan))
    assert s["null"] == 4 and s["min"] is None


def test_format_summary():
    s = {"cells": 2048, "null": 1324, "min": 20.123, "mean": 28.3, "max": 33.0}
    assert preview.format_summary("tmax", s, "degC", 1) == "tmax: 2,048 cells, 1,324 null; min 20.1, mean 28.3, max 33.0 degC"
    assert preview.format_summary("x", {"cells": 1, "null": 1, "min": None, "mean": None, "max": None}).endswith("no values")


def test_array_maps_returns_one_summary_per_panel(capsys):
    a = np.arange(12, dtype=float).reshape(3, 4)
    b = a.copy()
    b[0, 0] = np.nan
    sums = preview.array_maps([a, b], ["a", "b"], "mm", extent=(0, 4, 0, 3), center=5.0)
    assert [s["null"] for s in sums] == [0, 1]
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("a: 12 cells, 0 null") and out[1].startswith("b: 12 cells, 1 null")


def test_array_maps_categories_and_title_check():
    c = np.array([[0, 1], [2, np.nan]])
    preview.array_maps([c], ["classes"], categories={0: "none", 1: "one", 2: "two"})
    with pytest.raises(ValueError):
        preview.array_maps([c], ["a", "b"])


def test_series_and_hist(capsys):
    x = np.arange(5)
    out = preview.series(x, {"one": [1, 2, 3, 4, 5], "two": [5, 4, 3, 2, np.nan]}, "degC")
    assert out["two"]["null"] == 1
    h = preview.array_hist({"a": [1, 2, 3], "b": [2, 3, np.nan]}, "mm")
    assert h["b"]["cells"] == 2
    text = capsys.readouterr().out
    assert "one: 5 values, 0 null; min 1.00, mean 3.00, max 5.00 degC" in text
