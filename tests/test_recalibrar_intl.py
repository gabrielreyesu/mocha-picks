import numpy as np
import pandas as pd

from kalshi_intl.recalibrar import nested_recal


def _r(n=900, seed=0):
    rng = np.random.default_rng(seed)
    p = rng.dirichlet([4, 2, 3], n)
    y = np.array([rng.choice(3, p=q) for q in p])
    seasons = np.repeat(["2019/20", "2020/21", "2021/22"], n // 3)
    return pd.DataFrame({"p_H": p[:, 0], "p_D": p[:, 1], "p_A": p[:, 2], "y": y, "temporada": seasons})


def test_first_season_untouched_and_future_does_not_leak():
    r = _r(); out = nested_recal(r)
    first = out["temporada"] == "2019/20"
    assert np.allclose(out.loc[first, ["q_H", "q_D", "q_A"]].to_numpy(), r.loc[first, ["p_H", "p_D", "p_A"]].to_numpy())
    r2 = r.copy(); r2.loc[r2["temporada"] == "2021/22", "y"] = 0          # cambiar el futuro
    out2 = nested_recal(r2)
    sec = out["temporada"] == "2020/21"
    assert np.allclose(out.loc[sec, ["q_H", "q_D", "q_A"]].to_numpy(), out2.loc[sec, ["q_H", "q_D", "q_A"]].to_numpy())


def test_overconfident_model_gets_softened():
    rng = np.random.default_rng(1)
    true = rng.dirichlet([4, 2, 3], 1800)
    y = np.array([rng.choice(3, p=q) for q in true])
    sharp = true ** 2.0; sharp /= sharp.sum(1, keepdims=True)              # modelo demasiado seguro
    r = pd.DataFrame({"p_H": sharp[:, 0], "p_D": sharp[:, 1], "p_A": sharp[:, 2], "y": y,
                      "temporada": np.repeat(["2019/20", "2020/21"], 900)})
    out = nested_recal(r)
    te = out["temporada"] == "2020/21"
    assert out.loc[te, ["q_H", "q_A"]].max(1).mean() < out.loc[te, ["p_H", "p_A"]].max(1).mean()
