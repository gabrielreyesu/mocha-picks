import pandas as pd

from kalshi_intl.sombra_sede import score, upcoming


def _g():
    k = pd.to_datetime(["2026-12-01 20:00", "2026-12-02 20:00", "2026-12-03 20:00", "2026-12-10 20:00", "2026-12-20 20:00"], utc=True)
    return pd.DataFrame({"event_id": ["1", "2", "3", "4", "5"], "kick": k, "code": "conmebol.libertadores",
                         "target": True, "final": [True, True, True, False, False],
                         "status": ["STATUS_FULL_TIME", "STATUS_FINAL_PEN", "STATUS_FULL_TIME", "STATUS_SCHEDULED", "STATUS_SCHEDULED"],
                         "hs": [2, 1, 0, None, None], "as_": [0, 2, 1, None, None]})


def test_upcoming_ventana_y_ya_registrados():
    g = _g()
    now = pd.Timestamp("2026-12-10 08:00", tz="UTC")
    assert list(upcoming(g, now)["event_id"]) == ["4"]
    assert upcoming(g, now, done=frozenset({"4"})).empty
    assert upcoming(g, now, codes={"fifa.world"}).empty


def test_score_penales_empate_y_registro_tardio():
    g = _g()
    s = pd.DataFrame({"prueba": "altitud", "event_id": ["1", "2", "3"],
                      "snapshot_utc": ["2026-12-01T08:00:00+00:00", "2026-12-02T08:00:00+00:00", "2026-12-03T21:00:00+00:00"],
                      "kickoff_utc": ["2026-12-01T20:00:00Z", "2026-12-02T20:00:00Z", "2026-12-03T20:00:00Z"],
                      "base_H": [0.5, 0.4, 0.4], "base_D": [0.3, 0.3, 0.3], "base_A": [0.2, 0.3, 0.3],
                      "var_H": [0.6, 0.3, 0.4], "var_D": [0.25, 0.4, 0.3], "var_A": [0.15, 0.3, 0.3]})
    r = score(s, g, bootstrap=50)
    assert r["n"] == 2                       # el 3 se registró después del inicio: no cuenta
    assert r["acierto_variante"] == 1.0      # 1: local; 2: penales = empate
    assert r["logloss_variante"] < r["logloss_base"]
