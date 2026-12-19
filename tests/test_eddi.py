"""EDDI helpers (no GRASS needed)."""
import numpy as np
import pytest

from pgca import eddi


def test_window_means_match_brute_force():
    rng = np.random.default_rng(0)
    totals = rng.uniform(50, 200, (14, 2, 3))
    days = np.array([31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31, 31, 28])
    for k in (1, 3, 6, 12):
        got = eddi.window_means(totals, days, k)
        assert np.isnan(got[: k - 1]).all()
        for e in range(k - 1, 14):
            want = totals[e - k + 1: e + 1].sum(0) / days[e - k + 1: e + 1].sum()
            np.testing.assert_allclose(got[e], want)


def test_leap_february_mean_not_total():
    """Same daily rate, 28 vs 29 days: totals differ, means per day do not."""
    totals = np.array([28 * 4.0, 29 * 4.0])[:, None, None]
    means = eddi.window_means(totals, np.array([28, 29]), 1)
    assert means[0, 0, 0] == means[1, 0, 0] == 4.0


def test_rank_in_and_outside_baseline():
    base = np.array([1.0, 2.0, 3.0, 4.0])[:, None, None]
    r, n = eddi.rank_in_baseline(np.array([[3.0]]), base, value_in_baseline=True)
    assert (r[0, 0], n) == (3.0, 4)
    r, n = eddi.rank_in_baseline(np.array([[2.5]]), base, value_in_baseline=False)
    assert (r[0, 0], n) == (3.0, 5)
    r, n = eddi.rank_in_baseline(np.array([[9.0]]), base, value_in_baseline=False)
    assert (r[0, 0], n) == (5.0, 5)
    r, _ = eddi.rank_in_baseline(np.array([[np.nan]]), base, value_in_baseline=False)
    assert np.isnan(r[0, 0])


def test_rank_ties_count_half():
    base = np.array([1.0, 2.0, 2.0, 4.0])[:, None, None]
    r, _ = eddi.rank_in_baseline(np.array([[2.0]]), base, value_in_baseline=True)
    assert r[0, 0] == 2.5  # the two 2.0 values share ranks 2 and 3


def test_tukey_probability_inside_unit_interval():
    n = 30
    p = eddi.tukey_probability(np.arange(1, n + 1), n)
    assert 0 < p.min() < p.max() < 1
    # paper: P = (i - 0.33)/(n + 0.33), i from the largest; here 1 - P
    assert p.min() == pytest.approx(1 - 29.67 / 30.33) and p.max() == pytest.approx(1 - 0.67 / 30.33)


def test_inverse_normal_close_to_exact():
    from scipy.stats import norm

    p = np.linspace(0.001, 0.999, 999)
    err = np.abs(eddi.inverse_normal(p) - norm.ppf(p))
    assert err.max() < 4.5e-4
    assert eddi.inverse_normal(0.5) == pytest.approx(0, abs=1e-6)
    assert eddi.inverse_normal(0.9) > 0 > eddi.inverse_normal(0.1)


def test_categories_cover_0_to_100():
    p = np.array([0, 1.9, 2, 29.9, 30, 50, 69.9, 70, 80, 95, 98, 100])
    codes = eddi.category(p)
    assert list(codes) == [-5, -5, -4, -1, 0, 0, 0, 1, 2, 4, 5, 5]


def test_same_as_hobbins_descending_rank():
    """Hobbins et al. (2016): i = 1 for the maximum, W from P (or 1 - P above 0.5, sign reversed)."""
    def hobbins(i_desc, n):
        p = (i_desc - 0.33) / (n + 0.33)
        q = p if p <= 0.5 else 1 - p
        w = np.sqrt(-2 * np.log(q))
        e = w - (eddi.C0 + eddi.C1 * w + eddi.C2 * w ** 2) / (1 + eddi.D1 * w + eddi.D2 * w ** 2 + eddi.D3 * w ** 3)
        return e if p <= 0.5 else -e

    for n in (30, 31, 36, 47):
        for r_asc in range(1, n + 1):
            ours = float(eddi.inverse_normal(eddi.tukey_probability(r_asc, n)))
            assert ours == pytest.approx(hobbins(n + 1 - r_asc, n), abs=1e-12)
    # the paper: within its 1980-2015 climatology n = 36 and EDDI ranges over about +-2.09
    top = float(eddi.inverse_normal(eddi.tukey_probability(36, 36)))
    assert round(top, 2) == 2.09
