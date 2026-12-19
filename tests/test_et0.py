"""ASCE / FAO-56 reference ET helpers (no GRASS needed)."""
import math

import numpy as np
import pytest

from pgca import dem, et0

# FAO-56 Example 18 (ledger D8): Uccle, 50 deg 48' N, 100 m, 6 July (J 187)
EX18 = dict(tmax_c=21.5, tmin_c=12.3, ea=1.409, u2=2.078, rs=22.07, z=100.0, lat_deg=50 + 48 / 60, doy=187)
PRINTED = dict(P=100.1, gamma=0.0666, delta=0.122, es=1.997, Ra=41.09, Rso=30.90, Rns=17.00, Rnl=3.71, Rn=13.28)


def test_fao56_example_18_intermediates():
    out, parts = et0.etsz(**EX18, parts=True)
    for key, printed in PRINTED.items():
        decimals = len(str(printed).split(".")[1])
        assert round(float(parts[key]), decimals) == pytest.approx(printed, abs=10 ** -decimals), key
    assert float(out) == pytest.approx(3.88, abs=0.005)  # printed 2.81 + 1.07 = 3.88, shown as 3.9


def test_wind_factor_matches_example_18():
    assert et0.wind_factor(10) == pytest.approx(0.748, abs=5e-4)
    assert 10 / 3.6 * et0.wind_factor(10) == pytest.approx(2.078, abs=1e-3)


def test_ratio_limits_apply():
    base = dict(EX18)
    dark = et0.etsz(**{**base, "rs": 0.0}, parts=True)[1]
    bright = et0.etsz(**{**base, "rs": 40.0}, parts=True)[1]
    assert float(dark["ratio"]) == 0.3 and float(bright["ratio"]) == 1.0


def test_tall_reference_is_larger():
    assert et0.etsz(**EX18, ref="tall") > et0.etsz(**EX18, ref="short")


def _eval_mapcalc_steps(steps, inputs, lat):
    """Evaluate r.mapcalc step text in Python with r.mapcalc's degree-based trigonometry."""
    ns = dict(inputs)
    ns.update(exp=np.exp, log=np.log, sqrt=np.sqrt, max=np.maximum, min=np.minimum,
              sin=lambda d: np.sin(np.deg2rad(d)), cos=lambda d: np.cos(np.deg2rad(d)),
              tan=lambda d: np.tan(np.deg2rad(d)), acos=lambda x: np.rad2deg(np.arccos(x)),
              y=lambda: lat)
    ns["float"] = lambda x: x
    for name, expr, *_ in steps:
        ns[name] = eval(expr, {"__builtins__": {}}, ns)
    return ns[steps[-1][0]]


@pytest.mark.parametrize("ref", ["short", "tall"])
def test_mapcalc_text_equals_numpy(ref):
    rng = np.random.default_rng(1)
    n = 50
    inputs = dict(tmax=rng.uniform(295, 310, n), tdew=rng.uniform(280, 295, n), ws10=rng.uniform(0, 8, n),
                  srad=rng.uniform(0, 3e7, n), elev=rng.uniform(0, 2000, n))
    inputs["tmin"] = inputs["tmax"] - rng.uniform(-1, 12, n)  # includes Tmin > Tmax (ledger A25)
    lat = rng.uniform(-40, 40, n)
    for doy in (1, 80, 196, 366):
        steps = et0.mapcalc_steps("tmax", "tmin", "tdew", "ws10", "srad", "elev", doy, ref)
        got = _eval_mapcalc_steps(steps, inputs, lat)
        want = et0.etsz_agera5(inputs["tmax"], inputs["tmin"], inputs["tdew"], inputs["ws10"], inputs["srad"],
                               inputs["elev"], lat, doy, ref)
        np.testing.assert_allclose(got, want, rtol=1e-10, atol=1e-10)


def test_expression_and_maps_rewrite():
    steps = et0.mapcalc_steps("tmax_20150715@agera5", "tmin_20150715@agera5", "tdew_20150715@agera5",
                              "ws10_20150715@agera5", "srad_20150715@agera5", "elev", 196)
    expr = et0.mapcalc_expression("tmax_20150715@agera5", "tmin_20150715@agera5", "tdew_20150715@agera5",
                                  "ws10_20150715@agera5", "srad_20150715@agera5", "elev", 196)
    assert expr.startswith("float(eval(tx = tmax_20150715@agera5 - 273.15,")
    maps = dict(et0.as_maps(steps, "s_"))
    assert maps["s_es"].count("s_tx") == 2 and "exp(" in maps["s_es"]
    assert maps["s_u2"].startswith("ws10_20150715@agera5 *")      # input names untouched
    assert "s_omega_s" in maps["s_Ra"] and "sin(y())" in maps["s_Ra"]


def test_copernicus_tile_names():
    assert dem.tile_name(-9, 120) == "Copernicus_DSM_COG_30_S09_00_E120_00_DEM"
    assert dem.tile_name(5, -3, "30") == "Copernicus_DSM_COG_10_N05_00_W003_00_DEM"
    ntt = {"n": -7.95, "s": -11.15, "w": 118.85, "e": 125.25}
    names = dem.tiles_for(ntt)
    assert len(names) == 8 * 5
    assert dem.tile_name(-12, 118) in names and dem.tile_name(-8, 125) in names
    assert dem.tile_url(names[0]).endswith(f"/{names[0]}/{names[0]}.tif")
    assert math.floor(-7.95) == -8


def test_pcse_replica_close_to_example_18():
    """PCSE's own Ra and 70/208 differ slightly from ASCE; the result stays near 3.9 mm/day."""
    e = et0.pcse_et0(21.5, 12.3, 1.409, 2.078, 22.07e6, 100.0, 50 + 48 / 60, 187)
    assert float(e) == pytest.approx(3.88, abs=0.05)
