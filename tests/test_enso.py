"""RONI parsing and El Nino episode detection (no network)."""
import pandas as pd

from pgca import enso

HTML = """<table>
<tr><td>Year</td><td>DJF</td><td>JFM</td></tr>
<tr><td>2014</td><td>-0.4</td><td>-0.4</td><td>-0.2</td><td>0.0</td><td>0.2</td><td>0.2</td><td>0.0</td>
<td>0.0</td><td>0.2</td><td>0.4</td><td>0.5</td><td>0.6</td></tr>
<tr><td>2015</td><td>0.5</td><td>0.5</td><td>0.6</td><td>0.7</td><td>0.9</td><td>1.0</td><td>1.3</td>
<td>1.5</td><td>1.8</td><td>2.0</td><td>2.2</td><td>2.3</td></tr>
<tr><td>2016</td><td>2.1</td><td>1.8</td><td>1.3</td><td>0.7</td><td>0.1</td><td>-0.4</td><td>-0.7</td>
<td>-0.8</td><td>-0.9</td><td>-1.0</td><td>-1.0</td><td>-0.9</td></tr>
<tr><td>2017</td><td>0.6</td><td>0.6</td><td>0.6</td><td>0.6</td><td>0.4</td></tr>
</table>"""


def test_parse_roni_rows_and_centre_months():
    df = enso.parse_roni(HTML)
    assert set(df["year"]) == {2014, 2015, 2016, 2017}
    assert len(df) == 12 * 3 + 5
    row = df[(df["year"] == 2015) & (df["season"] == "NDJ")].iloc[0]
    assert row["roni"] == 2.3 and row["month"] == 12 and row["date"] == pd.Timestamp("2015-12-01")


def test_episodes_need_five_consecutive_seasons():
    ev = enso.episodes(enso.parse_roni(HTML))
    assert len(ev) == 1  # 2017 has only 4 seasons >= 0.5
    e = ev.iloc[0]
    assert e["start"] == pd.Timestamp("2014-11-01") and e["end"] == pd.Timestamp("2016-04-01")
    assert e["seasons"] == 18 and e["peak_roni"] == 2.3 and e["peak"] == pd.Timestamp("2015-12-01")
    assert e["label"] == "2014-16"
