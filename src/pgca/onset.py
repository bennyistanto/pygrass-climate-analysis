"""Rainy-season onset helpers for Chapter 7: dasarian, two onset rules, dry spells, a permutation test.

Seasons run from 1 August to 31 July (season 2015 = 1 Aug 2015 to 31 Jul 2016). A season has 36
dasarian (10-day periods): days 1-10, 11-20 and 21 to the end of each month (BMKG, ledger A45).
Arrays are (time, rows, cols) with NaN for no data; onset results use -1 for "no onset".
"""

from __future__ import annotations

import calendar
import datetime as dt

import numpy as np

SEASON_START_MONTH = 8
DASARIAN_PER_SEASON = 36


def dasarian_intervals(first_year: int, last_year: int) -> list[tuple[dt.date, dt.date]]:
    """(start, end) of every dasarian from 1 January `first_year` to 31 December `last_year`; end exclusive."""
    out = []
    for y in range(first_year, last_year + 1):
        for m in range(1, 13):
            last = calendar.monthrange(y, m)[1]
            nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
            out += [(dt.date(y, m, 1), dt.date(y, m, 11)), (dt.date(y, m, 11), dt.date(y, m, 21)),
                    (dt.date(y, m, 21), nxt)]
            assert (nxt - dt.date(y, m, 21)).days == last - 20
    return out


def dasarian_sums(daily, dates) -> tuple[list[tuple[dt.date, dt.date]], np.ndarray]:
    """Sum a daily stack over the dasarian it covers completely. Returns (intervals, sums)."""
    daily = np.asarray(daily, dtype=float)
    dates = list(dates)
    if len(dates) != daily.shape[0]:
        raise ValueError("one date per daily map")
    index = {d: i for i, d in enumerate(dates)}
    out_iv, out = [], []
    for s, e in dasarian_intervals(dates[0].year, dates[-1].year):
        idx = [index.get(s + dt.timedelta(days=k)) for k in range((e - s).days)]
        if any(i is None for i in idx):
            continue
        out_iv.append((s, e))
        out.append(daily[idx].sum(axis=0))
    return out_iv, np.stack(out)


def season_dasarian(intervals, sums, season: int, lookahead: int = 2) -> np.ndarray:
    """The 36 dasarian of `season` (from August), plus `lookahead` of the next season where available."""
    starts = [s for s, _ in intervals]
    first = starts.index(dt.date(season, SEASON_START_MONTH, 1))
    stop = min(first + DASARIAN_PER_SEASON + lookahead, len(starts))
    return sums[first:stop]


def bmkg_onset(das, first_min: float = 50.0, total_min: float = 150.0, strict: bool = False,
               n: int = DASARIAN_PER_SEASON) -> np.ndarray:
    """Index (0 = first dasarian of the season) of the first dasarian that starts the rainy season.

    BMKG bulletin rule (ledger A45): the dasarian has >= `first_min` mm and, with the two that follow,
    >= `total_min` mm. `strict=True` gives the older rule: all three >= `first_min` (ledger A46).
    Only the first `n` dasarian can start a season; the two after it may come from `das` beyond `n`.
    Returns -1 where no dasarian qualifies or the cell has no data.
    """
    d = np.asarray(das, dtype=float)
    if d.shape[0] < 3:
        raise ValueError("need at least three dasarian")
    a, b, c = d[:-2], d[1:-1], d[2:]
    if strict:
        ok = (a >= first_min) & (b >= first_min) & (c >= first_min)
    else:
        ok = (a >= first_min) & (a + b + c >= total_min)
    ok = ok[:n]
    hit = ok.any(axis=0)
    return np.where(hit, ok.argmax(axis=0), -1)


def cumulative_onset(daily_season, threshold: float = 200.0) -> np.ndarray:
    """Days after the season start (0 = 1 August) at which accumulated rain first exceeds `threshold`.

    Strictly greater, as t.rast.accdetect tests its range (ledger C110). A NaN day adds nothing, as
    in t.rast.accumulate, where a null day carries the total forward. -1 where never exceeded.
    """
    cum = np.cumsum(np.nan_to_num(np.asarray(daily_season, dtype=float), nan=0.0), axis=0)
    over = cum > threshold
    hit = over.any(axis=0)
    out = np.where(hit, over.argmax(axis=0), -1)
    valid = np.isfinite(np.asarray(daily_season, dtype=float)).any(axis=0)
    return np.where(valid, out, -1)


def longest_dry_spell(daily_season, onset_day, window: int = 30, wet_min: float = 1.0) -> np.ndarray:
    """Longest run of days with < `wet_min` mm within `window` days after each cell's onset day.

    `onset_day` is a day index into `daily_season` (-1 = no onset, result -1).
    """
    d = np.asarray(daily_season, dtype=float)
    onset_day = np.asarray(onset_day)
    out = np.full(onset_day.shape, -1, dtype=int)
    for r, c in zip(*np.where(onset_day >= 0)):
        seg = d[onset_day[r, c] + 1: onset_day[r, c] + 1 + window, r, c]
        run = best = 0
        for v in seg:
            run = run + 1 if v < wet_min else 0
            best = max(best, run)
        out[r, c] = best
    return out


def median_difference_permutation(values, in_group, n: int = 10_000, seed: int = 0) -> tuple[float, float]:
    """Median of the group minus median of the rest, and its two-sided permutation p-value.

    The p-value is the share of random relabellings (same group size) whose difference is at least as
    far from 0 as the observed one, counting the observed labelling (so it is never 0).
    """
    v = np.asarray(values, dtype=float)
    g = np.asarray(in_group, dtype=bool)
    if v.shape != g.shape or g.sum() in (0, g.size):
        raise ValueError("need values and a non-trivial group of the same length")
    obs = float(np.median(v[g]) - np.median(v[~g]))
    rng = np.random.default_rng(seed)
    k = int(g.sum())
    count = 1
    for _ in range(n):
        perm = rng.permutation(v.size)
        d = np.median(v[perm[:k]]) - np.median(v[perm[k:]])
        count += abs(d) >= abs(obs) - 1e-12
    return obs, count / (n + 1)
