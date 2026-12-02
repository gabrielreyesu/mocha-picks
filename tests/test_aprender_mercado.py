import numpy as np
import pandas as pd

from kalshi_soccer.aprender_mercado import SoftSoccer1X2


def _df(n=600, seed=0):
    rng = np.random.default_rng(seed)
    elo = rng.normal(0, 100, n)
    pH = 1 / (1 + np.exp(-elo / 150)) * 0.75; pA = 0.75 - pH; pD = 1 - pH - pA
    tgt = [rng.choice(["H", "D", "A"], p=[h, d, a]) for h, d, a in zip(pH, pD, pA)]
    d = pd.DataFrame({"elo_diff": elo, "p_H": pH, "p_D": pD, "p_A": pA, "lambda_h": 1.4, "lambda_a": 1.1,
                      "competition": "X", "target": tgt, "mkt_A": pA, "mkt_D": pD, "mkt_H": pH})
    return d


def test_prediction_does_not_use_market():
    d = _df()
    m = SoftSoccer1X2().fit(d)
    t = d.head(20).copy()
    P1 = m.predict_proba(t)
    t[["mkt_A", "mkt_D", "mkt_H"]] = np.nan                   # sin cuotas al predecir: el resultado es idéntico
    assert np.allclose(P1, m.predict_proba(t))


def test_soft_target_learns_market_better_than_results():
    d = _df(3000)
    te = _df(3000, seed=1)
    from kalshi_soccer.models import Soccer1X2
    M = te[["mkt_A", "mkt_D", "mkt_H"]].to_numpy()
    err = lambda m: np.abs(m.fit(d).predict_proba(te) - M).mean()
    assert err(SoftSoccer1X2()) < err(Soccer1X2())


def test_rows_without_market_use_the_result():
    d = _df()
    d[["mkt_A", "mkt_D", "mkt_H"]] = np.nan
    from kalshi_soccer.models import Soccer1X2
    assert np.allclose(SoftSoccer1X2().fit(d).predict_proba(d), Soccer1X2().fit(d).predict_proba(d), atol=1e-3)
