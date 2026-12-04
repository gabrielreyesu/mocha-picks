import pandas as pd

from kalshi_lineup.nba_motivacion import flags, motivation


def test_flags_elim_and_clinch():
    east = [1, 2, 4, 5, 8, 11, 14, 15, 17, 18, 19]
    w = {t: 50 for t in east}; w[19] = 10                    # el 19 va muy mal
    played = {t: 75 for t in east}
    total = {(2025, t): 82 for t in east}
    fl = flags(w, played, total, 2025, east)
    assert fl[19] == (1, 0)                                   # 10 rivales con más victorias de las que puede alcanzar
    assert fl[1][0] == 0 and fl[1][1] == 0                    # 9 rivales igualados: no está clasificado


def test_clinch_top6():
    east = [1, 2, 4, 5, 8, 11, 14, 15]
    w = {1: 60, 2: 30, 4: 30, 5: 30, 8: 30, 11: 30, 14: 30, 15: 30}
    played = {t: 80 for t in east}; total = {(2025, t): 82 for t in east}
    assert flags(w, played, total, 2025, east)[1][1] == 1


def _games():
    rows = []
    for i, d in enumerate(pd.date_range("2025-01-01", periods=3)):
        rows.append({"event_id": str(i), "season_year": 2025, "season_type": 2, "status": "STATUS_FINAL", "date": d,
                     "home_id": 1, "away_id": 2, "hs": 100.0, "as_": 90.0})
    return pd.DataFrame(rows)


def test_no_leak_from_same_or_future_day():
    g = _games(); out = motivation(g)
    g2 = g.copy(); g2.loc[2, ["hs", "as_"]] = [80.0, 120.0]   # cambiar el último resultado
    pd.testing.assert_frame_equal(out, motivation(g2))
    g3 = g.copy(); g3.loc[2, "season_type"] = 3               # playoffs: siempre 0
    assert motivation(g3).iloc[2][["elim_diff", "clinch_diff"]].tolist() == [0, 0]
