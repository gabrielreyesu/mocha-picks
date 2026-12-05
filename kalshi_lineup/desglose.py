"""Desglose por liga con la regla fija de DESGLOSE_LIGAS.md.

Una liga «aporta» si en confirmación tiene ≥ MIN_N partidos e IC95 % inferior > 0, y su mejora media en desarrollo ya
era > 0. `ll_a` = log loss por partido del control, `ll_b` = de la variante (mejora = a − b).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from kalshi_nba.backtest import paired_bootstrap

MIN_N = 100


def por_liga(ll_a, ll_b, dates, ligas, dev, conf, min_n: int = MIN_N) -> dict:
    ll_a, ll_b = np.asarray(ll_a, float), np.asarray(ll_b, float)
    dates, ligas = pd.Series(np.asarray(dates)), np.asarray(ligas)
    dev, conf = np.asarray(dev, bool), np.asarray(conf, bool)
    out, aportan = {}, []
    for lg in sorted(set(ligas[dev | conf])):
        m = ligas == lg
        row = {}
        for name, w in (("desarrollo", dev & m), ("confirmacion", conf & m)):
            n = int(w.sum())
            row[name] = {"n": n, **paired_bootstrap(ll_a[w], ll_b[w], dates[w].reset_index(drop=True))} if n >= 30 else {"n": n}
        c, d = row["confirmacion"], row["desarrollo"]
        row["aporta"] = bool(c["n"] >= min_n and c.get("ic95_inf", -1) > 0 and d.get("mejora", -1) > 0)
        if row["aporta"]:
            aportan.append(lg)
        out[lg] = row
    return {"ligas": out, "aportan": aportan}
