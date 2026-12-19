"""Onset rules, dasarian sums and the permutation test (Chapter 7)."""
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pgca import onset  # noqa: E402


def test_dasarian_intervals_cover_the_year():
    iv = onset.dasarian_intervals(2016, 2016)
    assert len(iv) == 36
    assert iv[0] == (dt.date(2016, 1, 1), dt.date(2016, 1, 11))
    assert iv[5] == (dt.date(2016, 2, 21), dt.date(2016, 3, 1))  # leap February: 9 days
    assert sum((e - s).days for s, e in iv) == 366
    assert all(iv[k][1] == iv[k + 1][0] for k in range(35))


def test_dasarian_sums_skip_incomplete_periods():
    dates = [dt.date(2015, 1, 5) + dt.timedelta(days=k) for k in range(30)]  # 5 Jan to 3 Feb
    daily = np.ones((30, 1, 2))
    iv, s = onset.dasarian_sums(daily, dates)
    assert iv == [(dt.date(2015, 1, 11), dt.date(2015, 1, 21)), (dt.date(2015, 1, 21), dt.date(2015, 2, 1))]
    assert s[:, 0, 0].tolist() == [10.0, 11.0]


def test_bmkg_rule_bulletin_and_strict():
    # one cell per column: (a) 60, 40, 60 -> bulletin onset at 0 (total 160), strict later or none
    das = np.array([[60, 10, 30, 0], [40, 10, 30, 0], [60, 10, 100, 0], [60, 60, 60, 0], [60, 60, 60, 0]],
                   dtype=float)[:, None, :]
    b = onset.bmkg_onset(das, n=3)
    s = onset.bmkg_onset(das, strict=True, n=3)
    assert b[0].tolist() == [0, -1, 2, -1]
    assert s[0].tolist() == [2, -1, 2, -1]


def test_bmkg_first_dasarian_must_reach_50():
    das = np.array([[45], [100], [100], [0]], dtype=float)[:, None, :]  # 45 + 100 + 100 >= 150 but 45 < 50
    assert onset.bmkg_onset(das, n=2)[0, 0] == 1


def test_bmkg_nan_cell_has_no_onset():
    das = np.full((5, 1, 1), np.nan)
    assert onset.bmkg_onset(das)[0, 0] == -1


def test_cumulative_onset_is_strictly_greater_and_nan_safe():
    daily = np.array([[100, np.nan], [100, np.nan], [0.5, np.nan], [10, np.nan]], dtype=float)[:, None, :]
    out = onset.cumulative_onset(daily, threshold=200)
    assert out[0].tolist() == [2, -1]  # 200 is not > 200; 200.5 on day 2


def test_longest_dry_spell_after_onset():
    d = np.array([5, 0, 0, 3, 0, 0, 0, 2], dtype=float)[:, None, None]
    assert onset.longest_dry_spell(d, np.array([[0]]), window=7)[0, 0] == 3
    assert onset.longest_dry_spell(d, np.array([[-1]]))[0, 0] == -1


def test_permutation_test():
    v = np.r_[np.full(10, 30.0), np.full(30, 0.0)] + np.linspace(0, 1, 40)
    g = np.r_[np.ones(10, bool), np.zeros(30, bool)]
    obs, p = onset.median_difference_permutation(v, g, n=2000, seed=1)
    assert obs > 25 and p < 0.01
    obs0, p0 = onset.median_difference_permutation(np.ones(40), g, n=200, seed=1)
    assert obs0 == 0 and p0 == 1.0
    with pytest.raises(ValueError):
        onset.median_difference_permutation(v, np.zeros(40, bool))
