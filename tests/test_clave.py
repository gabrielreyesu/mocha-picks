import json

import pandas as pd

from kalshi_nba.clave import clave


def _ev(i, day, h, a, gh, ga, code="esp.1"):
    return {"id": str(i), "code": code, "t": f"2026-{day}T18:00Z", "status": "STATUS_FULL_TIME",
            "h": {"id": h, "g": gh}, "a": {"id": a, "g": ga}}


def _box(tmp, code, eid, players):
    d = tmp / code
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{eid}.json").write_text(json.dumps({"ok": True, "event_id": eid, "players": players}))


def _p(pid, team, starter, sh, g=0):
    return {"pid": pid, "team_id": team, "name": f"J{pid}", "starter": starter, "sh": sh, "sot": 0, "g": g, "a": 0}


def test_soccer_share_without_him_and_no_future(tmp_path):
    ev = [_ev(1, "09-01", "A", "B", 2, 0), _ev(2, "09-08", "C", "A", 1, 1), _ev(3, "09-15", "A", "D", 0, 1),
          _ev(4, "12-20", "A", "B", 5, 0)]                                     # el 4 es posterior al partido: no cuenta
    starts = {"1": True, "2": True, "3": False, "4": True}
    for e in ev:
        _box(tmp_path, "esp.1", e["id"], [_p("9", "A", starts[e["id"]], 4, 1), _p("8", "A", True, 1)] +
             [_p("7", e["h"]["id"] if e["a"]["id"] == "A" else e["a"]["id"], True, 2)])
    c = clave(ev, "A", "B", pd.Timestamp("2026-12-05T18:00Z"), "esp.1", "soccer", getter=lambda *a: None, cache=tmp_path)
    j = c["h"]["jug"][0]
    assert c["h"]["n"] == 3 and c["ambito"] == "liga"
    assert j["n"] == "J9" and j["sh_pct"] == 80 and j["tit"] == 2
    assert j["con"]["n"] == 2 and j["con"]["g"] == 1 and j["con"]["e"] == 1
    assert j["sin"]["n"] == 1 and j["sin"]["p"] == 1


def test_nba_without_him_only_after_debut(tmp_path):
    ev = [_ev(i, f"11-{i:02d}", "A", "B", 110 + i, 100, code="nba") for i in range(1, 7)]
    for e in ev:
        i = int(e["id"])
        star = {"pid": "1", "team_id": "A", "name": "Star", "starter": True, "min": 30.0 if i not in (1, 5) else float("nan"), "pts": 30.0, "reb": 5.0, "ast": 5.0}
        other = {"pid": "2", "team_id": "A", "name": "Otro", "starter": True, "min": 30.0, "pts": 10.0, "reb": 1.0, "ast": 1.0}
        _box(tmp_path, "nba", e["id"], [star, other, {**other, "pid": "3", "team_id": "B"}])
    c = clave(ev, "A", "B", pd.Timestamp("2026-12-05T00:00Z"), "nba", "nba", getter=lambda *a: None, cache=tmp_path)
    s = c["h"]["jug"][0]
    assert s["n"] == "Star" and s["pj"] == 4
    assert s["sin"]["n"] == 1                                                  # el partido 1 fue antes de su debut


def test_national_and_nfl_skip():
    assert clave([], "A", "B", pd.Timestamp("2026-12-05T00:00Z"), None, "national") is None


def test_soccer_sin_remates_y_sin_goleadores_no_se_muestra(tmp_path):
    ev = [_ev(i, f"09-{i:02d}", "A", "B", 3, 0) for i in range(1, 5)]       # 12 goles del equipo
    for e in ev:
        _box(tmp_path, "esp.1", e["id"], [_p("9", "A", True, 0, 1 if e["id"] == "1" else 0), _p("8", "A", True, 0),
                                          _p("7", "B", True, 0)])
    c = clave(ev, "A", "B", pd.Timestamp("2026-12-05T18:00Z"), "esp.1", "soccer", getter=lambda *a: None, cache=tmp_path)
    assert not (c or {}).get("h")                       # 1 de 12 goles con autor: datos incompletos
