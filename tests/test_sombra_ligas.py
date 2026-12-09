import pandas as pd

from kalshi_soccer.sombra_ligas import local_date, score, upcoming


def test_upcoming_ligas_ventana_y_registrados():
    reg = pd.DataFrame({"match_id": ["1", "2", "3", "4"], "competition": ["La Liga", "Bundesliga", "La Liga", "La Liga"],
                        "kickoff_utc": ["2026-12-10 20:00:00+00:00", "2026-12-10 19:30:00+00:00",
                                        "2026-12-15 20:00:00+00:00", "2026-12-09 20:00:00+00:00"],
                        "home": "a", "away": "b"})
    now = pd.Timestamp("2026-12-10 08:00", tz="UTC")
    assert list(upcoming(reg, now, {"La Liga"})["match_id"]) == ["1"]
    assert upcoming(reg, now, {"La Liga"}, done=frozenset({"1"})).empty


def test_fecha_local_y_puntuacion():
    assert local_date(pd.Series(["2026-12-10 23:30:00+00:00"]))[0] == pd.Timestamp("2026-12-11")
    sh = pd.DataFrame({"prueba": "elo_liga", "match_id": ["1", "2", "3"], "competition": "La Liga",
                       "home": ["a", "c", "e"], "away": ["b", "d", "f"],
                       "kickoff_utc": ["2026-12-01 20:00:00+00:00", "2026-12-02 20:00:00+00:00", "2026-12-03 20:00:00+00:00"],
                       "created_utc": ["2026-12-01T08:00:00+00:00", "2026-12-02T08:00:00+00:00", "2026-12-03T21:00:00+00:00"],
                       "base_A": [0.3, 0.3, 0.3], "base_D": [0.3, 0.3, 0.3], "base_H": [0.4, 0.4, 0.4],
                       "var_A": [0.2, 0.3, 0.3], "var_D": [0.3, 0.4, 0.3], "var_H": [0.5, 0.3, 0.4]})
    hist = pd.DataFrame({"competition": "La Liga", "date": pd.to_datetime(["2026-12-01", "2026-12-02", "2026-12-03"]),
                         "home": ["a", "c", "e"], "away": ["b", "d", "f"], "hs": [2, 1, 0], "as_": [0, 1, 1]})
    r = score(sh, hist, bootstrap=50)
    assert r["n"] == 2                     # el 3 se registró tras el inicio
    assert r["logloss_variante"] < r["logloss_base"]
    assert r["por_liga"] == {"La Liga": 2}
