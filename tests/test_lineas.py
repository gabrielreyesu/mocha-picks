import json

import numpy as np

from kalshi_nba.lineas import fit, lineas_partido, prob_over


def test_fit_recovers_negative_binomial():
    rng = np.random.default_rng(0)
    mu = rng.uniform(18, 30, 4000)
    r = 40.0
    y = rng.negative_binomial(r, r / (r + (2 + 0.9 * mu)))
    a, b, rr = fit(mu, y)
    assert abs((a + b * 24) - (2 + 0.9 * 24)) < 0.5 and 20 < rr < 80


def test_prob_over_monotonic():
    ps = [prob_over(24, L, 0.7, 0.98, 46) for L in (20.5, 22.5, 24.5, 26.5, 28.5)]
    assert all(x > y for x, y in zip(ps, ps[1:])) and 0.4 < ps[2] < 0.6


def test_only_markets_that_passed(tmp_path):
    p = tmp_path / "p.json"
    p.write_text(json.dumps({"shots": {"a": 0.7, "b": 0.98, "r": 46, "lineas": [24.5], "pasa": True},
                             "corners": {"a": 0.5, "b": 0.9, "r": 27, "lineas": [9.5], "pasa": False}}))
    out = lineas_partido({"shots": 25.0, "corners": 10.0}, p)
    assert set(out) == {"shots"} and out["shots"][0][0] == 24.5
    assert lineas_partido({"corners": 10.0}, p) is None


def test_nivel_de_la_liga_solo_donde_se_aprobo(tmp_path):
    p = tmp_path / "p.json"
    p.write_text(json.dumps({"shots": {"a": 0.7, "b": 0.98, "r": 46, "lineas": [24.5], "pasa": True, "nivel_liga": True},
                             "sot": {"a": 1.2, "b": 0.85, "r": 50, "lineas": [8.5], "pasa": True}}))
    d = {"shots": {"eng.1": 1.0}, "sot": {"eng.1": 5.0}}
    base = lineas_partido({"shots": 24.0, "sot": 8.0}, p)
    up = lineas_partido({"shots": 24.0, "sot": 8.0}, p, code="eng.1", deltas=d)
    assert up["shots"][0][1] > base["shots"][0][1]          # δ > 0 sube la probabilidad de «más de»
    assert up["sot"] == base["sot"]                          # a puerta no lleva nivel de liga (no pasó la segunda prueba)
    assert lineas_partido({"shots": 24.0}, p, code="ita.1", deltas=d) == lineas_partido({"shots": 24.0}, p)


def test_deltas_usan_solo_el_ultimo_anio_y_minimo_50(tmp_path):
    import pandas as pd
    from kalshi_nba.lineas import deltas_actuales
    p = tmp_path / "p.json"
    p.write_text(json.dumps({"shots": {"a": 0.0, "b": 1.0, "r": 46, "lineas": [24.5], "pasa": True, "nivel_liga": True}}))
    rows = []
    teams = ["A", "B", "C", "D"]
    t0 = pd.Timestamp("2025-06-01", tz="UTC")
    for i in range(400):                                     # 4 equipos, cada uno con 12 remates propios y 12 concedidos
        h, a = teams[i % 4], teams[(i + 1 + i // 4) % 4]
        if h == a:
            continue
        t = t0 + pd.Timedelta(days=i)
        sh = 15 if t >= pd.Timestamp("2026-06-01", tz="UTC") else 12   # en el último año se remata más
        for team, opp, ha in ((h, a, "L"), (a, h, "V")):
            rows.append({"eid": str(i), "t": t, "code": "x.1", "team": team, "name": team, "opp": opp, "ha": ha, "gf": 1, "ga": 1,
                         "sh_f": sh, "sh_a": sh, "sot_f": 4, "sot_a": 4, "cor_f": 5, "cor_a": 5})
    out = deltas_actuales(pd.DataFrame(rows), pd.Timestamp("2026-07-05", tz="UTC"), p)
    assert out["shots"]["x.1"] > 0                           # el nivel reciente supera al esperado
    assert deltas_actuales(pd.DataFrame(rows[:60]), pd.Timestamp("2026-07-05", tz="UTC"), p) == {"shots": {}}
