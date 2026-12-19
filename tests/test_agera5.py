"""Tests for pgca.agera5 that need no GRASS installation and no network."""

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pgca import agera5  # noqa: E402
from pgca.session import load_config  # noqa: E402

CFG = load_config()
NAME = ("Temperature-Air-2m_Max-24h_C3S-glob-agric_AgERA5_20150101_final-v2.0.0"
        ".area-subset.-7.95.125.25.-11.15.118.85.nc")  # ledger A20


def test_request_area_order_and_full_year():
    r = agera5.cds_request(CFG, "tmax", 2015, CFG["aoi"]["ntt"])
    assert r["area"] == [-7.95, 118.85, -11.15, 125.25]  # N, W, S, E
    assert len(r["month"]) == 12 and len(r["day"]) == 31
    assert r["statistic"] == ["24_hour_maximum"]


def test_request_omits_statistic_when_none():
    r = agera5.cds_request(CFG, "srad", 2015, CFG["aoi"]["ntt"])
    assert "statistic" not in r


def test_date_from_cds_file_name():
    assert agera5.date_from_name(NAME) == dt.date(2015, 1, 1)


def test_daily_sources_from_download_folder(tmp_path):
    cfg = {**CFG, "paths": {**CFG["paths"], "agera5_archive": None}}
    for day in ("20150102", "20150101"):
        (tmp_path / NAME.replace("20150101", day)).touch()
    src = agera5.daily_sources(cfg, "tmax", 2015, tmp_path)
    assert [s[0] for s in src] == [dt.date(2015, 1, 1), dt.date(2015, 1, 2)]
    assert all(s[2] == 1 for s in src)
    assert src[0][1].startswith('NETCDF:"') and src[0][1].endswith(":Temperature_Air_2m_Max_24h")


def test_daily_sources_from_archive_bands(tmp_path):
    (tmp_path / "t2mmax").mkdir()
    (tmp_path / "t2mmax" / "agera5_t2mmax_2016.nc").touch()
    cfg = {**CFG, "paths": {**CFG["paths"], "agera5_archive": str(tmp_path)}}
    src = agera5.daily_sources(cfg, "tmax", 2016)
    assert len(src) == 366  # leap year
    assert src[0][2] == 1 and src[-1] == (dt.date(2016, 12, 31), src[-1][1], 366)


# --- stage_year: synthetic files shaped like the real ones, no network ---------------

import numpy as np  # noqa: E402
import pytest  # noqa: E402
import xarray as xr  # noqa: E402

NC = "Temperature_Air_2m_Max_24h"
NTT = CFG["aoi"]["ntt"]


def _grid():
    lat = np.round(np.arange(-7.0, -12.05, -0.1), 4)  # wider than NTT, descending like A8
    lon = np.round(np.arange(118.0, 126.05, 0.1), 4)
    return lat, lon


def _fake(times, lat, lon):
    data = np.arange(len(times) * lat.size * lon.size, dtype="float32")
    ds = xr.Dataset(
        {NC: (("time", "lat", "lon"), data.reshape(len(times), lat.size, lon.size))},
        coords={"time": times, "lat": lat, "lon": lon},
    )
    ds["crs"] = xr.DataArray(np.int32(0), attrs={"grid_mapping_name": "latitude_longitude"})
    ds[NC].attrs["grid_mapping"] = "crs"
    return ds


def test_aoi_centres_ntt():
    lat, lon = agera5.aoi_centres(NTT)
    assert (lat.size, lon.size) == (32, 64)  # ledger E2
    assert lat[0] == -8.0 and lat[-1] == -11.1 and lon[0] == 118.9 and lon[-1] == 125.2


def test_stage_from_archive(tmp_path):
    lat, lon = _grid()
    times = np.arange("2016-01-01", "2017-01-01", dtype="datetime64[D]").astype("datetime64[ns]")
    (tmp_path / "arc" / "t2mmax").mkdir(parents=True)
    _fake(times, lat, lon).to_netcdf(tmp_path / "arc" / "t2mmax" / "agera5_t2mmax_2016.nc")
    cfg = {**CFG, "paths": {**CFG["paths"], "agera5_archive": str(tmp_path / "arc")}}
    out = agera5.stage_year(cfg, "tmax", 2016, "ntt", tmp_path / "staged")
    with xr.open_dataset(out) as ds:
        assert ds[NC].shape == (366, 32, 64)
        assert float(ds.lat[0]) == pytest.approx(-8.0) and float(ds.lon[-1]) == pytest.approx(125.2)
        assert ds[NC].encoding["chunksizes"] == (1, 32, 64)
        assert "time" not in ds["crs"].dims
    assert not out.with_suffix(".part").exists()
    assert agera5.stage_year(cfg, "tmax", 2016, "ntt", tmp_path / "staged") == out  # skip


def test_stage_from_daily_files(tmp_path):
    lat, lon = agera5.aoi_centres(NTT)
    folder = tmp_path / "dl" / "tmax_2015_ntt"
    folder.mkdir(parents=True)
    for d in np.arange("2015-01-01", "2016-01-01", dtype="datetime64[D]")[::-1]:
        day = str(d).replace("-", "")
        t = np.array([d.astype("datetime64[ns]")])
        _fake(t, lat, lon).to_netcdf(folder / NAME.replace("20150101", day))
    cfg = {**CFG, "paths": {**CFG["paths"], "agera5_archive": None}}
    # download_year needs the zip; fake it so no request is made
    import zipfile
    with zipfile.ZipFile(tmp_path / "dl" / "agera5_tmax_2015_ntt.zip", "w") as z:
        for f in folder.glob("*.nc"):
            z.write(f, f.name)
    out = agera5.stage_year(cfg, "tmax", 2015, "ntt", tmp_path / "staged", tmp_path / "dl")
    with xr.open_dataset(out) as ds:
        assert ds[NC].shape == (365, 32, 64)
        assert str(ds.time.values[0])[:10] == "2015-01-01"
        assert "time" not in ds["crs"].dims


def test_check_staged_rejects_missing_day(tmp_path):
    lat, lon = agera5.aoi_centres(NTT)
    times = np.arange("2015-01-01", "2015-12-31", dtype="datetime64[D]").astype("datetime64[ns]")
    _fake(times, lat, lon).to_netcdf(tmp_path / "short.nc")
    with pytest.raises(RuntimeError, match="every day"):
        agera5.check_staged(tmp_path / "short.nc", NC, 2015, (32, 64))
