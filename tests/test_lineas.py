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
