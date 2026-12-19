"""ASCE standardized reference evapotranspiration (daily), in numpy and as r.mapcalc text.

Equation numbers are those of the ASCE-EWRI 2005 final report (ledger D7, D9-D11); FAO-56
differences are in ledger D12. Both forms share the constants below, so the numpy version
(used by the tests and by FAO-56 Example 18) checks the GRASS version.

Inputs are AgERA5 daily fields in their own units: temperatures in K, wind at 10 m in
m s-1, solar radiation in J m-2 d-1. Elevation in m, latitude in degrees.
"""

from __future__ import annotations

import math
import re

import numpy as np

# Table 1 (daily): numerator and denominator constants
CN_CD = {"short": (900.0, 0.34), "tall": (1600.0, 0.38)}
SIGMA = 4.901e-9          # MJ K-4 m-2 d-1 (eq 17); FAO-56 uses 4.903e-9
GSC = 4.92                # MJ m-2 h-1 (eq 21)
ALBEDO = 0.23             # reference surface
RATIO_LIMITS = (0.3, 1.0)  # Rs/Rso (eq 18); FAO-56 has only the upper limit
WIND_HEIGHT = 10.0        # AgERA5 wind is at 10 m


def wind_factor(z: float = WIND_HEIGHT) -> float:
    """u2 / uz for wind measured at z m above short grass (eq 33)."""
    return 4.87 / math.log(67.8 * z - 5.42)


def e0(t):
    """Saturation vapour pressure in kPa at temperature t in C (eq 7)."""
    return 0.6108 * np.exp(17.27 * t / (t + 237.3))


def ra(lat_deg, doy):
    """Extraterrestrial radiation in MJ m-2 d-1 (eq 21-24, 27). 365 is kept in leap years."""
    phi = np.deg2rad(lat_deg)
    dr = 1 + 0.033 * np.cos(2 * np.pi * doy / 365)
    dec = 0.409 * np.sin(2 * np.pi * doy / 365 - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(dec), -1, 1))
    return 24 / np.pi * GSC * dr * (ws * np.sin(phi) * np.sin(dec) + np.cos(phi) * np.cos(dec) * np.sin(ws))


def etsz(tmax_c, tmin_c, ea, u2, rs, z, lat_deg, doy, ref: str = "short", parts: bool = False,
         ratio_limits=RATIO_LIMITS, sigma=SIGMA, u2_min=0.0, cap_ea=False):
    """Daily ASCE standardized reference ET in mm d-1 (eq 1) from FAO-56 style inputs.

    tmax_c, tmin_c in C; ea in kPa; u2 at 2 m in m s-1; rs in MJ m-2 d-1; z in m.
    With parts=True also returns a dict of the intermediate values. The keyword options
    exist to measure alternatives (FAO-56 limits, a wind floor, ea capped at es); the
    defaults are ASCE 2005 as written.
    """
    cn, cd = CN_CD[ref]
    u2 = np.maximum(u2, u2_min)
    tm = (tmax_c + tmin_c) / 2
    p = 101.3 * ((293 - 0.0065 * z) / 293) ** 5.26                 # eq 3
    gamma = 0.000665 * p                                            # eq 4
    delta = 2503 * np.exp(17.27 * tm / (tm + 237.3)) / (tm + 237.3) ** 2  # eq 5
    es = (e0(tmax_c) + e0(tmin_c)) / 2                              # eq 6
    if cap_ea:
        ea = np.minimum(ea, es)
    rad = ra(lat_deg, doy)
    rso = (0.75 + 2e-5 * z) * rad                                   # eq 19
    ratio = np.clip(rs / rso, *ratio_limits)                        # eq 18 limits
    fcd = 1.35 * ratio - 0.35                                       # eq 18
    rnl = sigma * fcd * (0.34 - 0.14 * np.sqrt(ea)) * ((tmax_c + 273.16) ** 4 + (tmin_c + 273.16) ** 4) / 2  # eq 17
    rn = (1 - ALBEDO) * rs - rnl
    g = 0.0                                                         # eq 30
    out = (0.408 * delta * (rn - g) + gamma * cn / (tm + 273) * u2 * (es - ea)) / (delta + gamma * (1 + cd * u2))
    if parts:
        return out, dict(tmean=tm, P=p, gamma=gamma, delta=delta, es=es, ea=ea, u2=u2, Ra=rad, Rso=rso,
                         ratio=ratio, Rns=(1 - ALBEDO) * rs, Rnl=rnl, Rn=rn, G=g)
    return out


def etsz_agera5(tmax_k, tmin_k, tdew_k, ws10, srad_j, z, lat_deg, doy, ref: str = "short",
                wind=None, **options):
    """etsz() from AgERA5 fields in their own units (K, m s-1 at 10 m, J m-2 d-1).

    `wind` overrides the 10 m to 2 m factor (eq 33 by default); `options` go to etsz().
    """
    factor = wind_factor() if wind is None else wind
    return etsz(tmax_k - 273.15, tmin_k - 273.15, e0(tdew_k - 273.15), ws10 * factor,
                srad_j / 1e6, z, lat_deg, doy, ref, **options)


# ---------------------------------------------------------------------------------------
# r.mapcalc form. r.mapcalc trigonometric functions work in degrees (ledger C84), so angles
# computed in radians are converted with R2D before sin/cos/tan, and acos() is converted
# back to radians where the formula multiplies by the angle itself.

R2D = 180 / math.pi


def mapcalc_steps(tmax: str, tmin: str, tdew: str, ws10: str, srad: str, elev: str, doy,
                  ref: str = "short") -> list[tuple[str, str, str, str, str]]:
    """The ASCE daily steps as (name, r.mapcalc expression, units, equation, meaning), in order.

    Inputs are map names; `doy` is a number or the text `start_doy()`. Each expression may
    use the names of earlier steps.
    """
    cn, cd = CN_CD[ref]
    lo, hi = RATIO_LIMITS
    return [
        ("tx", f"{tmax} - 273.15", "C", "K to C", "daily maximum air temperature"),
        ("tn", f"{tmin} - 273.15", "C", "K to C", "daily minimum air temperature"),
        ("td", f"{tdew} - 273.15", "C", "K to C", "daily mean dew point"),
        ("rs", f"{srad} / 1000000.0", "MJ m-2 d-1", "J to MJ", "solar radiation reaching the ground (Rs)"),
        ("tm", "(tx + tn) / 2", "C", "eq 2", "mean temperature, from Tmax and Tmin"),
        ("P", f"101.3 * exp(5.26 * log((293 - 0.0065 * {elev}) / 293))", "kPa", "eq 3",
         "atmospheric pressure at the cell's elevation"),
        ("gamma", "0.000665 * P", "kPa C-1", "eq 4", "psychrometric constant"),
        ("delta", "2503 * exp(17.27 * tm / (tm + 237.3)) / ((tm + 237.3) * (tm + 237.3))", "kPa C-1", "eq 5",
         "slope of the saturation vapour pressure curve at tm"),
        ("es", "(0.6108 * exp(17.27 * tx / (tx + 237.3)) + 0.6108 * exp(17.27 * tn / (tn + 237.3))) / 2",
         "kPa", "eq 6, 7", "saturation vapour pressure (mean of the values at Tmax and Tmin)"),
        ("ea", "0.6108 * exp(17.27 * td / (td + 237.3))", "kPa", "eq 8", "actual vapour pressure, from the dew point"),
        ("u2", f"{ws10} * {wind_factor():.10f}", "m s-1", "eq 33", "wind speed at 2 m, from 10 m"),
        ("dr", f"1 + 0.033 * cos({R2D!r} * 2 * {math.pi!r} * {doy} / 365)", "-", "eq 23",
         "inverse relative Earth-Sun distance"),
        ("dec", f"0.409 * sin({R2D!r} * (2 * {math.pi!r} * {doy} / 365 - 1.39))", "rad", "eq 24", "solar declination"),
        ("omega_s", f"acos(max(-1, min(1, -tan(y()) * tan({R2D!r} * dec)))) / {R2D!r}", "rad", "eq 27",
         "sunset hour angle"),
        ("Ra", f"24 / {math.pi!r} * {GSC} * dr * (omega_s * sin(y()) * sin({R2D!r} * dec) + "
               f"cos(y()) * cos({R2D!r} * dec) * sin({R2D!r} * omega_s))", "MJ m-2 d-1", "eq 21",
         "extraterrestrial radiation (top of the atmosphere)"),
        ("Rso", f"(0.75 + 0.00002 * {elev}) * Ra", "MJ m-2 d-1", "eq 19", "clear-sky solar radiation"),
        ("ratio", f"max({lo}, min({hi}, rs / Rso))", "-", "eq 18 limits", "relative solar radiation Rs/Rso, limited"),
        ("Rnl", f"{SIGMA} * (1.35 * ratio - 0.35) * (0.34 - 0.14 * sqrt(ea)) * "
                "(exp(4 * log(tx + 273.16)) + exp(4 * log(tn + 273.16))) / 2", "MJ m-2 d-1", "eq 17, 18",
         "net longwave radiation lost by the surface"),
        ("Rn", f"{1 - ALBEDO:.2f} * rs - Rnl", "MJ m-2 d-1", "Rns - Rnl",
         "net radiation: shortwave kept (albedo 0.23) minus longwave lost"),
        ("et", f"(0.408 * delta * (Rn - 0) + gamma * {cn:g} / (tm + 273) * u2 * (es - ea)) / "
               f"(delta + gamma * (1 + {cd} * u2))", "mm d-1", "eq 1, G = 0 (eq 30)",
         "reference evapotranspiration; soil heat flux G is 0 for days"),
    ]


def mapcalc_expression(*args, **kwargs) -> str:
    """All steps of mapcalc_steps() as one r.mapcalc right-hand side, using eval().

    Wrapped in float() so the output map is single precision (FCELL), like the inputs;
    without it r.mapcalc writes double precision, about twice the disk (ledger C56).
    """
    steps = mapcalc_steps(*args, **kwargs)
    inner = ", ".join(f"{s[0]} = {s[1]}" for s in steps[:-1])
    return f"float(eval({inner}, {steps[-1][1]}))"


def as_maps(steps, prefix: str) -> list[tuple[str, str]]:
    """Rewrite steps so each is its own map named prefix + name: (map, expression) pairs."""
    names = [s[0] for s in steps]
    pattern = re.compile(r"\b(" + "|".join(map(re.escape, names)) + r")\b(?!\()")
    return [(prefix + s[0], pattern.sub(lambda m: prefix + m.group(1), s[1])) for s in steps]


def pcse_et0(tmax_c, tmin_c, vap_kpa, wind2, avrad_j, elev, lat_deg, doy):
    """numpy replica of PCSE `penman_monteith` with its `astro()` Angot radiation, for comparison only.

    Follows pcse/util.py (master, read 2026-11-28; ledger A29): declination
    -asin(sin(23.45 deg) cos(2 pi (J + 10)/365)), solar constant 1370 (1 + 0.033 cos(2 pi J/365))
    W m-2, Angot = SC * integral of sin(solar height); sigma 4.903e-3 J; 70/208 in place of Cd;
    vapour pressure capped at es; no Rs/Rso limits; ET0 floored at 0, and 0 where Angot <= 0.
    Radiation in J m-2 d-1, vapour pressure in kPa, wind at 2 m.
    """
    rad = np.pi / 180
    dec = -np.arcsin(np.sin(23.45 * rad) * np.cos(2 * np.pi * (doy + 10) / 365))
    sc = 1370 * (1 + 0.033 * np.cos(2 * np.pi * doy / 365))
    sinld = np.sin(rad * lat_deg) * np.sin(dec)
    cosld = np.cos(rad * lat_deg) * np.cos(dec)
    aob = np.clip(sinld / cosld, -1, 1)
    dayl = 12 * (1 + 2 * np.arcsin(aob) / np.pi)
    dsinb = 3600 * (dayl * sinld + 24 * cosld * np.sqrt(1 - aob ** 2) / np.pi)
    angot = sc * dsinb
    tmpa = (tmin_c + tmax_c) / 2
    patm = 101.3 * ((293.0 - 0.0065 * elev) / 293.0) ** 5.26
    gamma = 0.665 * patm * 1e-3
    delta = 4098 * e0(tmpa) / (tmpa + 237.3) ** 2
    svap = (e0(tmax_c) + e0(tmin_c)) / 2
    vap = np.minimum(vap_kpa, svap)
    rnl_tmp = (4.903e-3 * (tmax_c + 273.16) ** 4 + 4.903e-3 * (tmin_c + 273.16) ** 4) / 2 * (0.34 - 0.14 * np.sqrt(vap))
    csky = (0.75 + 2e-5 * elev) * angot
    rnl = rnl_tmp * (1.35 * avrad_j / csky - 0.35)
    rn = ((1 - 0.23) * avrad_j - rnl) / 2.45e6
    ea_term = 900 / (tmpa + 273) * wind2 * (svap - vap)
    mgamma = gamma * (1 + 70 / 208 * wind2)
    out = (delta * rn) / (delta + mgamma) + (gamma * ea_term) / (delta + mgamma)
    return np.where(csky > 0, np.maximum(out, 0), 0.0)
