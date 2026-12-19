"""EDDI building blocks in numpy: windows, ranks against a baseline, probability, categories.

Chapter 5 computes monthly EDDI from monthly ETos totals. The steps follow the EDDI User
Guide (aggregate E0 over a window, rank it against the same window in other years,
ledger D3, C93) and Hobbins et al. (2016), J. Hydrometeor. 17, p. 1748, eq 3 and 4
(ledger D6): Tukey plotting position, then the inverse normal approximation of
Abramowitz and Stegun as given by Vicente-Serrano et al. (2010).

Hobbins et al. rank from the largest value (i = 1 for maximum E0), so their P is a
probability of exceedance, and they reverse the sign of EDDI for P > 0.5. This module
counts ranks from the smallest value, converts them to the paper's i = n + 1 - rank, and
reports the non-exceedance probability 1 - P (the percentile the categories use).
Because 0.33 is not exactly 1/3, ranking from the smallest value directly in eq 3 would
shift every probability by 0.01/(n + 0.33); this way EDDI equals the paper's formula to
rounding (tests/test_eddi.py), since the inverse-normal approximation is antisymmetric.
"""

from __future__ import annotations

import numpy as np

# Percentile limits of the EDDI categories, in percent of the probability (ledger D4).
# Dry side: ED0 70-80, ED1 80-90, ED2 90-95, ED3 95-98, ED4 98-100.
# Wet side: EW0 20-30, EW1 10-20, EW2 5-10, EW3 2-5, EW4 0-2.
CATEGORIES = [  # (code, label, lower %, upper %)
    (-5, "EW4", 0, 2), (-4, "EW3", 2, 5), (-3, "EW2", 5, 10), (-2, "EW1", 10, 20), (-1, "EW0", 20, 30),
    (0, "none", 30, 70),
    (1, "ED0", 70, 80), (2, "ED1", 80, 90), (3, "ED2", 90, 95), (4, "ED3", 95, 98), (5, "ED4", 98, 100),
]


def window_means(totals: np.ndarray, days: np.ndarray, k: int) -> np.ndarray:
    """Mean per day over k-month windows ending in each month.

    totals: (months, rows, cols) monthly totals; days: (months,) days in each month.
    Returns (months, rows, cols) with NaN for the first k - 1 months (no full window).
    Ranking the mean per day instead of the total keeps a 29-day February from ranking
    higher only because it has an extra day; for windows of equal length the two orders
    are the same.
    """
    totals = np.asarray(totals, dtype=float)
    days = np.asarray(days, dtype=float)
    ct = np.concatenate([np.zeros((1,) + totals.shape[1:]), np.cumsum(totals, axis=0)])
    cd = np.concatenate([[0.0], np.cumsum(days)])
    out = np.full(totals.shape, np.nan)
    out[k - 1:] = (ct[k:] - ct[:-k]) / (cd[k:] - cd[:-k])[:, None, None]
    return out


def rank_in_baseline(value: np.ndarray, baseline: np.ndarray, value_in_baseline: bool) -> tuple:
    """Rank of `value` among the baseline values of the same window, smallest = 1.

    value: (rows, cols); baseline: (n_base, rows, cols). If the value's own year is in the
    baseline, it is one of the n values; otherwise it is ranked among the baseline plus
    itself, n_base + 1 values, as Hobbins et al. (2016) do ("n is augmented by 1").
    Ties count half (average rank; the paper does not say). Returns (rank, n), rank as float.
    """
    below = np.sum(baseline < value, axis=0)
    ties = np.sum(baseline == value, axis=0)
    if value_in_baseline:
        rank = below + 1 + (ties - 1) / 2.0
        n = baseline.shape[0]
    else:
        rank = below + 1 + ties / 2.0
        n = baseline.shape[0] + 1
    rank = np.where(np.isfinite(value), rank, np.nan)
    return rank, n


def tukey_probability(rank, n):
    """Non-exceedance probability 1 - P, with P from Hobbins et al. (2016) eq 3 (ledger D6).

    rank counts from the smallest value (as `rank_in_baseline` returns it); the paper's
    rank i counts from the largest, i = n + 1 - rank, and P = (i - 0.33)/(n + 0.33) is the
    probability of exceedance.
    """
    i = n + 1 - np.asarray(rank, dtype=float)
    return 1 - (i - 0.33) / (n + 0.33)


# Rational approximation of the inverse standard normal, Hobbins et al. (2016) eq 4 (ledger D6),
# after Vicente-Serrano et al. (2010) and Abramowitz and Stegun (1965).
C0, C1, C2 = 2.515517, 0.802853, 0.010328
D1, D2, D3 = 1.432788, 0.189269, 0.001308


def inverse_normal(p):
    """Standard normal quantile of probability p by the rational approximation above.

    Positive above p = 0.5, so high evaporative demand (high p) gives positive EDDI.
    """
    p = np.asarray(p, dtype=float)
    q = np.where(p <= 0.5, p, 1 - p)
    w = np.sqrt(-2 * np.log(q))
    z = w - (C0 + C1 * w + C2 * w ** 2) / (1 + D1 * w + D2 * w ** 2 + D3 * w ** 3)
    return np.where(p <= 0.5, -z, z)


def category(p_percent) -> np.ndarray:
    """Category code (-5 EW4 ... 0 none ... 5 ED4) from the probability in percent."""
    p = np.asarray(p_percent, dtype=float)
    out = np.full(p.shape, np.nan)
    for code, _, lo, hi in CATEGORIES:
        inside = (p >= lo) & (p < hi) if hi < 100 else (p >= lo) & (p <= hi)
        out[inside] = code
    return out


# Colours for the 11 categories, EW4 ... none ... ED4 (blues wet, oranges dry)
CATEGORY_COLORS = ["#08306b", "#2171b5", "#6baed6", "#9ecae1", "#c6dbef", "#f0f0f0",
                   "#fee391", "#fec44f", "#fe9929", "#d95f0e", "#993404"]


def category_breaks():
    """(code, label, EDDI from, EDDI to) per category; None marks an open end."""
    out = []
    for code, label, lo, hi in CATEGORIES:
        z_lo = None if lo == 0 else float(inverse_normal(lo / 100))
        z_hi = None if hi == 100 else float(inverse_normal(hi / 100))
        out.append((code, label, z_lo, z_hi))
    return out


def recode_rules() -> str:
    """r.recode rules turning an EDDI map into category codes (* = open end)."""
    fmt = lambda z: "*" if z is None else f"{z:.6f}"  # noqa: E731
    return "\n".join(f"{fmt(lo)}:{fmt(hi)}:{code}" for code, _, lo, hi in category_breaks())


def category_label_rules() -> str:
    """r.category rules (code:label)."""
    return "\n".join(f"{code}:{label}" for code, label, _, _ in CATEGORIES)


def category_color_rules() -> str:
    """r.colors rules (code R:G:B)."""
    return "\n".join(f"{code} {int(h[1:3], 16)}:{int(h[3:5], 16)}:{int(h[5:7], 16)}"
                     for (code, *_), h in zip(CATEGORIES, CATEGORY_COLORS))
