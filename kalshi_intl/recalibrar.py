"""Recalibración sin fugas en selecciones y copas europeas (RECALIBRAR_INTL_RESEARCH.md, issue #103).
python -m kalshi_intl.recalibrar"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .ligas import apply_cal, ece_top, fit_cal

DEV = ("2021/22", "2023/24")
MIN_CAL = 300
PROBS = ["p_H", "p_D", "p_A"]


def nested_recal(r: pd.DataFrame, key=None) -> pd.DataFrame:
    """Para cada temporada, calibra con las temporadas ANTERIORES (por grupo, o por r[key] si se da). Añade q_H, q_D, q_A."""
    out = r.copy()
    out[["q_H", "q_D", "q_A"]] = out[PROBS].to_numpy(float)
    keys = [None] if key is None else sorted(out[key].unique())
    for s in sorted(out["temporada"].unique()):
        for k in keys:
            m_te = (out["temporada"] == s) if k is None else (out["temporada"] == s) & (out[key] == k)
            m_tr = (out["temporada"] < s) if k is None else (out["temporada"] < s) & (out[key] == k)
            if m_tr.sum() < MIN_CAL or not m_te.any():
                continue
            prm = fit_cal(out.loc[m_tr, PROBS].to_numpy(float), out.loc[m_tr, "y"].to_numpy(int))
            out.loc[m_te, ["q_H", "q_D", "q_A"]] = apply_cal(out.loc[m_te, PROBS].to_numpy(float), prm)
    return out


def _ll(P, y):
    P = np.asarray(P, float); P = P / P.sum(1, keepdims=True)
    return -np.log(np.clip(P[np.arange(len(y)), y], 1e-12, 1))


def _brier(P, y):
    P = np.asarray(P, float); P = P / P.sum(1, keepdims=True)
    return float(((P - np.eye(3)[y]) ** 2).sum(1).mean())


def evaluate(grp: str) -> dict:
    from kalshi_nba.backtest import paired_bootstrap
    from .data import load_group
    from .model import CONFIGS, GROUP_FEATURES, IntlEngine, walk_forward
    from .odds import fetch as odds
    f = IntlEngine(CONFIGS[grp]).process(load_group(grp, verbose=False))
    r = walk_forward(f, first_year=2018, features=GROUP_FEATURES[grp], et_as_draw=True).reset_index(drop=True)
    r["y"] = r["res"].map({"H": 0, "D": 1, "A": 2}).astype(int)
    r["amistoso"] = (r["code"] == "fifa.friendly").astype(int)
    a = nested_recal(r)
    if grp == "selecciones":
        b = nested_recal(r, key="amistoso")
        a[["b_H", "b_D", "b_A"]] = b[["q_H", "q_D", "q_A"]].to_numpy()
    P = lambda d, c: d[[f"{c}_H", f"{c}_D", f"{c}_A"]].to_numpy(float)
    res = {"n_oos_total": int(len(a))}
    for name, x in (("desarrollo", a[(a["temporada"] >= DEV[0]) & (a["temporada"] <= DEV[1])]), ("confirmacion", a[a["temporada"] > DEV[1]])):
        y = x["y"].to_numpy(); L0, L1 = _ll(P(x, "p"), y), _ll(P(x, "q"), y)
        res[name] = {"n": int(len(x)), "mejora": paired_bootstrap(L0, L1, x["date"]),
                     "ll_modelo": round(float(L0.mean()), 5), "ll_recal": round(float(L1.mean()), 5),
                     "ece_modelo": round(ece_top(P(x, "p"), y), 4), "ece_recal": round(ece_top(P(x, "q"), y), 4),
                     "brier_modelo": round(_brier(P(x, "p"), y), 4), "brier_recal": round(_brier(P(x, "q"), y), 4),
                     "acierto_modelo": round(float((P(x, "p").argmax(1) == y).mean()), 4),
                     "acierto_recal": round(float((P(x, "q").argmax(1) == y).mean()), 4)}
        if grp == "selecciones":
            res[name]["B_amistoso_oficial"] = paired_bootstrap(L0, _ll(P(x, "b"), y), x["date"])
    c = res["confirmacion"]
    pasa = c["mejora"]["ic95_inf"] > 0 and c["ece_recal"] <= c["ece_modelo"] + 0.005
    conf = a[a["temporada"] > DEV[1]].reset_index(drop=True)
    with ThreadPoolExecutor(8) as ex:
        mk = list(ex.map(lambda t: odds(t[0], t[1], Path("data/intl/odds")), zip(conf["code"], conf["event_id"].astype(str))))
    e = pd.concat([conf, pd.DataFrame(mk)], axis=1).dropna(subset=["mkt_H", "mkt_D", "mkt_A"])
    ye = e["y"].to_numpy(); M = e[["mkt_H", "mkt_D", "mkt_A"]].to_numpy(float)
    e = e.assign(lm=_ll(P(e, "p"), ye), lq=_ll(P(e, "q"), ye), lk=_ll(M, ye))
    res["brecha_confirmacion"] = {"n": int(len(e)), "casas": round(float(e["lk"].mean()), 5), "modelo": round(float(e["lm"].mean()), 5),
                                  "recalibrado": round(float(e["lq"].mean()), 5),
                                  "por_competicion": {k: {"n": int(len(d)), "brecha_modelo": round(float((d["lm"] - d["lk"]).mean()), 4),
                                                          "brecha_recal": round(float((d["lq"] - d["lk"]).mean()), 4)}
                                                      for k, d in e.groupby("competicion")}}
    res["param_produccion"] = fit_cal(a[PROBS].to_numpy(float), a["y"].to_numpy(int))
    res["veredicto"] = "PASA" if pasa else "NO_PASA"
    return res


def main():
    res = {g: evaluate(g) for g in ("clubes", "selecciones")}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/recalibrar_intl.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
