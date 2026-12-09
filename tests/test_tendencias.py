import pandas as pd

from kalshi_nba import tendencias as T


def _rows(team, res, start="2026-01-01", ha="L"):
    """res: lista de (gf, ga) en orden cronológico."""
    t0 = pd.Timestamp(start, tz="UTC")
    return pd.DataFrame([{"t": t0 + pd.Timedelta(days=7 * i), "team": team, "gf": gf, "ga": ga,
                          "ha": ha if i % 2 == 0 else ("V" if ha == "L" else "L")} for i, (gf, ga) in enumerate(res)])


def _ev(t, hid, aid, hg, ag, goals, status="STATUS_FULL_TIME"):
    return {"t": t, "status": status, "h": {"id": hid, "g": hg}, "a": {"id": aid, "g": ag},
            "ev": [{"k": "g", "t": s, "m": m} for s, m in goals]}


def test_rachas_en_curso_y_sin_duplicados():
    d = _rows("A", [(0, 2), (1, 0), (2, 1), (3, 0)])
    r = dict(T._streaks(d, soccer=True))
    assert r["victorias seguidas"] == 3
    assert "partidos sin perder" not in r          # misma racha que «victorias»: se queda la más fuerte
    assert r["partidos marcando"] == 3
    assert "derrotas seguidas" not in r


def test_rachas_cortas_no_se_muestran_y_us_solo_resultado():
    d = _rows("A", [(1, 0), (0, 0), (0, 1)])
    assert T._streaks(d, soccer=True) == [["partidos con menos de 2,5 goles", 3]]   # el resto son rachas de 1-2
    us = dict(T._streaks(_rows("A", [(100, 90)] * 5), soccer=False))
    assert us == {"victorias seguidas": 5}


def test_sin_perder_distinto_de_victorias_se_muestra():
    d = _rows("A", [(1, 0), (1, 1), (2, 0), (1, 0)])
    r = dict(T._streaks(d, soccer=True))
    assert r["partidos sin perder"] == 4 and "victorias seguidas" not in r


def test_tendencias_sin_fugas_y_ppg():
    rows = _rows("A", [(1, 0)] * 6 + [(0, 3)] * 4)
    kick = rows["t"].iloc[6]                       # solo cuentan los 6 primeros (victorias)
    out = T.tendencias(rows, [], "A", "B", kick, soccer=True)
    assert out["h"]["ppg"] == 3.0 and out["h"]["n"] == 6
    assert dict(out["h"]["rachas"])["victorias seguidas"] == 6
    assert "a" not in out                          # B no tiene partidos


def test_tendencias_us_solo_rachas():
    rows = _rows("A", [(100, 90)] * 4)
    out = T.tendencias(rows, [], "A", "B", rows["t"].iloc[-1] + pd.Timedelta(days=1), soccer=False)
    assert set(out["h"]) == {"rachas"}


def test_mitades_solo_partidos_fiables_y_anteriores():
    ev = []
    for i in range(6):                             # A marca en la 1.ª y encaja en la 2.ª
        ev.append(_ev(f"2026-02-{i + 1:02d}T18:00Z", "A", "X", 1, 1, [("h", "10'"), ("a", "80'")]))
    ev.append(_ev("2026-02-10T18:00Z", "A", "X", 2, 0, [("h", "5'")]))                  # goles ≠ marcador
    ev.append(_ev("2026-02-11T18:00Z", "A", "X", 1, 0, [("h", "95'")]))                 # prórroga: fuera
    ev.append(_ev("2026-02-12T18:00Z", "X", "A", 0, 1, [("a", "70'")], "STATUS_SCHEDULED"))
    ev.append(_ev("2026-03-01T18:00Z", "X", "A", 0, 3, [("a", "1'"), ("a", "2'"), ("a", "3'")]))  # después del inicio
    T._IDX.clear()
    h = T.halves(ev, "A", "2026-02-20T00:00Z")
    assert h == {"n": 6, "marca_1": 1.0, "marca_2": 0.0, "encaja_1": 0.0, "encaja_2": 1.0}


def test_mitades_pocas_muestras_none():
    T._IDX.clear()
    ev = [_ev("2026-02-01T18:00Z", "A", "X", 1, 0, [("h", "10'")])]
    assert T.halves(ev, "A", "2026-03-01T00:00Z") is None
