import pandas as pd

from kalshi_lineup.calidad_once import QualityRater


def _box(eid, home_xi, away_xi):
    pl = [{"pid": p, "team_id": "h", "starter": True, "ga": 0.0} for p in home_xi]
    pl += [{"pid": p, "team_id": "a", "starter": True, "ga": 0.0} for p in away_xi]
    return {"event_id": eid, "players": pl}


H = [f"h{i}" for i in range(11)]
A = [f"a{i}" for i in range(11)]


def _games(n, res="H"):
    return pd.DataFrame({"event_id": [str(i) for i in range(n)], "date": pd.date_range("2024-08-01", periods=n, freq="7D"),
                         "home_id": "h", "away_id": "a", "elo_diff": 0.0, "res": res})


def test_no_value_before_history_and_no_self_leak():
    g = _games(5); boxes = {str(i): _box(str(i), H, A) for i in range(5)}
    out = QualityRater().process(g, boxes)
    assert (out["xi_q_ok"].iloc[:3] == 0).all() and out["xi_q_abs"].iloc[0] == 0
    g2 = g.copy(); g2.loc[4, "res"] = "A"                     # el resultado de un partido no cambia su propia variable
    pd.testing.assert_frame_equal(out, QualityRater().process(g2, boxes))
    assert out["xi_q_abs"].iloc[1] > 0                        # el local ganó: sus jugadores valen más


def test_missing_good_players_lowers_quality():
    g = _games(6); boxes = {str(i): _box(str(i), H, A) for i in range(5)}
    weak = ["x0", "x1", "x2", "x3", "x4"] + H[5:]
    boxes["5"] = _box("5", weak, A)
    out = QualityRater().process(g, boxes)
    assert out["xi_q_ok"].iloc[5] == 1 and out["xi_q"].iloc[5] < 0


def test_same_day_results_do_not_leak():
    g = pd.DataFrame({"event_id": ["0", "1"], "date": pd.to_datetime(["2024-08-01", "2024-08-01"]),
                      "home_id": ["h", "c"], "away_id": ["a", "d"], "elo_diff": 0.0, "res": ["H", "H"]})
    C = [f"c{i}" for i in range(11)]; D = [f"d{i}" for i in range(11)]
    shared = H[:5] + C[5:]                                    # jugadores compartidos (caso extremo)
    boxes = {"0": _box("0", H, A), "1": {"event_id": "1", "players": [{"pid": p, "team_id": "c", "starter": True, "ga": 0.0} for p in shared]
                                         + [{"pid": p, "team_id": "d", "starter": True, "ga": 0.0} for p in D]}}
    out = QualityRater().process(g, boxes)
    assert (out["xi_q_abs"] == 0).all()
