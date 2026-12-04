import itertools

import numpy as np

from kalshi_nba.combinadas import _sueno_odds, build, build_suenos, legs


def _leg(i, prob, price=None, mkt=True, mercado="Ganador"):
    return {"sport": "x", "id": str(i), "mercado": mercado, "pick": f"p{i}", "prob": prob, "t": f"2026-12-05T{10 + i % 10:02d}:00Z",
            "odds": 1 / price if price else 1 / prob, "real": price is not None, "mkt": mkt}


def test_suenos_reach_target_and_are_the_most_probable():
    rng = np.random.default_rng(0)
    cands = [_leg(i, float(p)) for i, p in enumerate(rng.uniform(0.55, 0.9, 9))]
    out = {t["perfil"]: t for t in build_suenos(cands, targets=(3, 10))}
    for x in (3, 10):
        t = out[f"Soñadora {x}x"]
        assert x <= t["O"] <= x * 1.35 and len({l["id"] for l in t["legs"]}) == len(t["legs"])
        best = 0.0                                   # fuerza bruta: ninguna combinación válida es más probable
        for k in range(2, 10):
            for c in itertools.combinations(cands, k):
                O = np.prod([_sueno_odds(l) for l in c])
                if x <= O <= x * 1.35:
                    best = max(best, np.prod([l["prob"] for l in c]))
        assert t["P"] >= best * 0.97


def test_no_price_uses_book_margin():
    assert abs(_sueno_odds(_leg(1, 0.8)) - 0.95 / 0.8) < 1e-9
    assert abs(_sueno_odds(_leg(1, 0.8, price=0.75)) - 1 / 0.75) < 1e-9


def test_unreliable_kalshi_price_is_ignored():
    g = {"state": "pre", "sport": "soccer", "id": "1", "home": "A", "away": "B", "t": "2026-12-05T10:00Z", "comp": "c",
         "picks": [{"mercado": "Ganador", "pick": "A", "prob": 0.77, "precio": 0.535, "fuente": "casas + modelo"},
                   {"mercado": "Goles", "pick": "Más de 1.5", "prob": 0.8, "precio": 0.78, "fuente": "casas"}]}
    ls = {l["mercado"]: l for l in legs([g])}
    assert ls["Ganador"]["real"] is False and abs(ls["Ganador"]["odds"] - 1 / 0.77) < 1e-4
    assert ls["Goles"]["real"] is True


def test_build_finds_tickets_beyond_top_probabilities():
    cands = [_leg(i, 0.93) for i in range(25)] + [_leg(100 + i, 0.6) for i in range(8)]
    names = [t["perfil"] for t in build(cands)]
    assert {"Más segura", "Equilibrada", "Ambiciosa", "Máxima"} <= set(names)
