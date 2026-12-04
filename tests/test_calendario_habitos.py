import json

import pandas as pd

from kalshi_nba.clave import rotacion
from kalshi_nba.previa import carga, datos_habitos, habitos, siguiente


def _ev(i, t, h, a, code="esp.1", status="STATUS_FULL_TIME", gh=1, ga=0):
    return {"id": str(i), "code": code, "t": t, "status": status, "h": {"id": h, "n": h, "g": gh}, "a": {"id": a, "n": a, "g": ga}}


def test_siguiente_skips_past_and_cancelled():
    k = pd.Timestamp("2026-12-05T18:00Z")
    ev = [_ev(1, "2026-12-01T18:00Z", "A", "B"), _ev(2, "2026-12-07T18:00Z", "C", "A", status="STATUS_POSTPONED"),
          _ev(3, "2026-12-09T20:00Z", "A", "D", code="uefa.champions", status="STATUS_SCHEDULED")]
    s = siguiente(ev, "A", k)
    assert s["rival"] == "D" and s["c"] == "uefa.champions" and s["dias"] == 4 and s["ha"] == "L"


def test_carga_last_7_days():
    k = pd.Timestamp("2026-12-05T18:00Z")
    past = pd.DataFrame({"t": pd.to_datetime(["2026-11-20T18:00Z", "2026-11-30T18:00Z", "2026-12-02T18:00Z"])})
    assert carga(past, k) == 2


def test_habitos_counts_and_venue():
    rows = []
    for i in range(30):
        rows.append({"team": "A" if i < 10 else f"X{i}", "ha": "L" if i % 2 == 0 else "V", "gf": 3 if i < 10 else 1, "ga": 1,
                     "sh_f": 20 if i < 10 else 10, "sh_a": 8, "cor_f": 6, "cor_a": 5, "car_f": 2})
    s = pd.DataFrame(rows)
    h = habitos(s, "A", "B", True)
    o25 = next(x for x in h["items"] if x["k"] == "o25")
    assert o25["h"] == [10, 10, 5, 5] and o25["a"] is None
    shf = next(x for x in h["items"] if x["k"] == "shf")
    assert "9,5" in shf["lab"] and shf["h"][0] == 10
    d = datos_habitos({"items": [{"k": "o25", "lab": "Más de 2,5 goles", "h": [10, 10, 6, 6], "a": [1, 8, 0, 7]}]}, "A", "B")
    assert any("A en casa" in x and "6 de 6 partidos (siempre)" in x for x in d) and any("0 de 7 partidos (nunca)" in x for x in d)


def test_rotacion(tmp_path):
    ev, base = [], [str(i) for i in range(11)]
    days = ["2026-09-01", "2026-09-04", "2026-09-12", "2026-09-15", "2026-09-22"]
    xis = [base, base[:8] + ["a", "b", "c"], base, base[:10] + ["z"], base]
    for i, (d, xi) in enumerate(zip(days, xis)):
        ev.append(_ev(i, f"{d}T18:00Z", "A", "B"))
        (tmp_path / "esp.1").mkdir(exist_ok=True)
        pl = [{"pid": p, "team_id": "A", "name": p, "starter": True, "sh": 0, "sot": 0, "g": 0, "a": 0} for p in xi]
        pl += [{"pid": "o" + p, "team_id": "B", "name": p, "starter": True, "sh": 0, "sot": 0, "g": 0, "a": 0} for p in base]
        (tmp_path / "esp.1" / f"{i}.json").write_text(json.dumps({"ok": True, "event_id": str(i), "players": pl}))
    ev.append(_ev(9, "2026-12-30T18:00Z", "A", "B"))                    # futuro: no cuenta
    r = rotacion(ev, "A", pd.Timestamp("2026-12-01T18:00Z"), getter=lambda *a: None, cache=tmp_path)
    assert r["media"] == [2.0, 4] and r["corto"] == [2.0, 2] and r["ultimo"] == 1


def test_siguiente_skips_same_match_with_wrong_time():
    k = pd.Timestamp("2026-12-04T05:00Z")                      # hora vieja en la página; ESPN lo movió a las 00:00 del 5
    ev = [_ev(1, "2026-12-05T00:00Z", "A", "B", status="STATUS_SCHEDULED"), _ev(2, "2026-12-07T00:00Z", "A", "C", status="STATUS_SCHEDULED")]
    assert siguiente(ev, "A", k, "B")["rival"] == "C"
