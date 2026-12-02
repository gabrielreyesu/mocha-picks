import pandas as pd

from kalshi_soccer.estadisticas import NEW, stat_features


def _games():
    f = pd.DataFrame({"date": pd.to_datetime(["2024-08-10", "2024-08-10", "2024-08-17", "2024-08-24"]),
                      "competition": "L", "season": "2425",
                      "home": ["A", "C", "B", "A"], "away": ["B", "D", "A", "C"]})
    s = f[["date", "competition", "home", "away"]].copy()
    for k, (h, a) in {"cor": (9, 2), "foul": (10, 14), "card": (1, 3), "ht": (2, 0)}.items():
        s[f"h_{k}"], s[f"a_{k}"] = float(h), float(a)
    return f, s


def test_first_day_is_zero_and_same_day_does_not_leak():
    f, s = _games()
    out = stat_features(f, s)
    assert (out.iloc[:2][NEW] == 0).all().all()
    s2 = s.copy(); s2.loc[1, "h_cor"] = 50.0          # otro partido del mismo día
    assert stat_features(f, s2).iloc[0]["cor_diff"] == out.iloc[0]["cor_diff"]


def test_future_result_does_not_change_past():
    f, s = _games()
    out = stat_features(f, s)
    s2 = s.copy(); s2.loc[2, ["h_cor", "h_ht"]] = [40.0, 7.0]   # partido del 17/08
    out2 = stat_features(f, s2)
    pd.testing.assert_frame_equal(out.iloc[:3], out2.iloc[:3])
    assert out2.iloc[3]["cor_diff"] != out.iloc[3]["cor_diff"]  # el 24/08 sí lo ve


def test_sign_dominant_home_team():
    f, s = _games()
    out = stat_features(f, s)
    # B perdió en córners como visitante el 10/08 → el 17/08 B (local) tiene peor balance que A
    assert out.iloc[2]["cor_diff"] < 0 and out.iloc[2]["ht_diff"] < 0
    assert out.iloc[2]["foul_diff"] > 0                       # B cometió más faltas


def test_missing_stats_do_not_update():
    f, s = _games()
    s2 = s.copy(); s2.loc[0, "h_card"] = float("nan")
    out = stat_features(f, s2)
    assert (out.iloc[2][NEW] == 0).all()                      # A y B sin datos válidos
