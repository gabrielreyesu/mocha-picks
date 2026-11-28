import numpy as np
import pandas as pd

from kalshi_nba.jugadores2 import p_over, pregame


def _pg(pts_last):
    rows = []
    for i, pts in enumerate([10, 12, 14, 16, pts_last]):
        t = pd.Timestamp("2026-01-01", tz="UTC") + pd.Timedelta(days=i)
        for pid, team, opp in (("p1", "A", "B"), ("p2", "B", "A")):
            rows.append({"event_id": str(i), "t": t, "team_id": team, "opp_id": opp, "pid": pid, "name": pid, "played": True,
                         "out": False, "min": 30.0, "pts": float(pts), "reb": 5.0, "ast": 3.0})
    return pd.DataFrame(rows)


def test_pregame_does_not_use_the_game_itself():
    a, b = pregame(_pg(16)), pregame(_pg(60))
    last = lambda d: d[(d["event_id"] == "4") & (d["pid"] == "p1")].iloc[0]
    assert np.isclose(last(a)["mu_pts"], last(b)["mu_pts"])          # cambiar el resultado del partido no cambia su previsión
    assert last(a)["n"] == 4 and np.isclose(last(a)["min_pre"], 30.0)
    assert np.isnan(a.iloc[0]["min_pre"])                              # sin historia, sin previsión


def test_p_over_is_monotonic_and_sensible():
    assert p_over(20, 10, 0.05) > p_over(20, 20, 0.05) > p_over(20, 30, 0.05)
    assert 0.4 < p_over(20, 20, 0.05) < 0.6


def test_box_without_minutes_is_dropped():
    from kalshi_nba.jugadores2 import box_rows
    t = pd.Timestamp("2026-01-01", tz="UTC")
    pl = lambda pid, team, mins: {"pid": pid, "team_id": team, "name": pid, "dnp": mins == 0, "avail": True, "min": mins, "pts": 0, "reb": 0, "ast": 0}
    boxes = {"1": {"players": [pl("a", "A", 0), pl("b", "B", 0)]},          # dos equipos, nadie jugó
             "2": {"players": [pl("a", "A", 30), pl("b", "B", 28)]}}
    d = box_rows(boxes, {"1": t, "2": t})
    assert set(d["event_id"]) == {"2"}
    assert box_rows({"1": boxes["1"]}, {"1": t}).empty
