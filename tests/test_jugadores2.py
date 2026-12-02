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


def _two_games_same_time(pts_other, other_t="2026-01-05 19:00"):
    """4 días de historia de p1 (equipo A) y después dos partidos el mismo día: A-B y C-D."""
    rows = []
    for i in range(4):
        t = pd.Timestamp("2026-01-01 19:00", tz="America/New_York") + pd.Timedelta(days=i)
        for pid, team, opp in (("p1", "A", "B"), ("p2", "B", "A")):
            rows.append({"event_id": f"h{i}", "t": t, "team_id": team, "opp_id": opp, "pid": pid, "name": pid, "played": True,
                         "out": False, "min": 30.0, "pts": 12.0, "reb": 5.0, "ast": 3.0})
    for eid, t, players in (("X", pd.Timestamp(other_t, tz="America/New_York"), (("p3", "C", "D", pts_other), ("p4", "D", "C", pts_other))),
                            ("Y", pd.Timestamp("2026-01-05 19:00", tz="America/New_York"), (("p1", "A", "B", 12.0), ("p2", "B", "A", 12.0)))):
        for pid, team, opp, pts in players:
            rows.append({"event_id": eid, "t": t, "team_id": team, "opp_id": opp, "pid": pid, "name": pid, "played": True,
                         "out": False, "min": 30.0, "pts": pts, "reb": 5.0, "ast": 3.0})
    return pd.DataFrame(rows).sort_values(["t", "event_id"]).reset_index(drop=True)


def test_simultaneous_game_does_not_leak():
    mu = lambda d: d[(d["event_id"] == "Y") & (d["pid"] == "p1")].iloc[0]["mu_pts"]
    assert np.isclose(mu(pregame(_two_games_same_time(10.0))), mu(pregame(_two_games_same_time(100.0))))
    # también si el otro partido empezó antes ese mismo día (aún no había terminado)
    early = lambda p: _two_games_same_time(p, other_t="2026-01-05 13:00")
    assert np.isclose(mu(pregame(early(10.0))), mu(pregame(early(100.0))))


def test_next_day_sees_previous_results():
    d = _two_games_same_time(10.0)
    nxt = d[d["event_id"] == "Y"].assign(event_id="Z", t=pd.Timestamp("2026-01-06 19:00", tz="America/New_York"))
    a = pregame(pd.concat([d, nxt], ignore_index=True))
    d2 = _two_games_same_time(100.0)
    b = pregame(pd.concat([d2, nxt], ignore_index=True))
    mu = lambda x: x[(x["event_id"] == "Z") & (x["pid"] == "p1")].iloc[0]["mu_pts"]
    assert not np.isclose(mu(a), mu(b))           # al día siguiente, los resultados del día anterior sí cuentan


def test_project_for_upcoming_pick_uses_history_only():
    from kalshi_nba.jugadores2 import p_model_A, project
    hist = _pg(16)
    q = [{"gid": "9", "player": "p1", "field": "pts", "t": pd.Timestamp("2026-01-10", tz="UTC"), "team_id": "A", "opp_id": "B"},
         {"gid": "9", "player": "nuevo", "field": "pts", "t": pd.Timestamp("2026-01-10", tz="UTC"), "team_id": "A", "opp_id": "B"}]
    pr = project(hist, q)
    assert set(pr) == {("9", "p1", "pts")}                       # un jugador sin historial no recibe proyección
    x = pr[("9", "p1", "pts")]
    assert x["partidos"] == 5 and x["min"] == 30.0 and 10 < x["media"] < 25
    assert 0 < p_model_A(x, 15, "pts") < 1 and p_model_A(None, 15, "pts") is None
