"""Elo con K y ventaja de local propios de cada liga (ELO_LIGA_RESEARCH.md, issue #91).   python -m kalshi_soccer.elo_liga"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

from .tiros5 import _ll

KS = (10, 15, 20, 25, 30, 40)
HOMES = (30, 50, 65, 80, 100)
BASE = (20, 65)
DEV = ("2122", "2324")
KEY = ["date", "competition", "home", "away"]


def walk(feats: pd.DataFrame) -> pd.DataFrame:
    """Walk-forward por temporada del modelo de producción (Soccer1X2). -> filas >= DEV[0] con p_A, p_D, p_H."""
    from .models import CLASSES, Soccer1X2
    sc = feats[feats["target"].notna()].copy()
    sc["y"] = sc["target"].map({c: i for i, c in enumerate(CLASSES)})
    out = []
    for s in [x for x in sorted(sc["season"].unique()) if x >= DEV[0]]:
        tr, te = sc[sc["season"] < s], sc[sc["season"] == s]
        rec = te[KEY + ["season", "y"] + [f"mkt_{c}" for c in CLASSES]].copy()
        rec[["p_A", "p_D", "p_H"]] = Soccer1X2().fit(tr).predict_proba(te)
        out.append(rec)
    return pd.concat(out, ignore_index=True)


def choose(results: dict) -> dict:
    """Para cada liga, la configuración con menor log loss en desarrollo."""
    best = {}
    for cfg, r in results.items():
        dev = r[r["season"] <= DEV[1]]
        for lg, x in dev.groupby("competition"):
            ll = float(_ll(x[["p_A", "p_D", "p_H"]].to_numpy(float), x["y"].to_numpy()).mean())
            if lg not in best or ll < best[lg][1] - 1e-12:
                best[lg] = (cfg, ll)
    return {lg: v[0] for lg, v in best.items()}


def main():
    from sklearn.linear_model import LogisticRegression
    from kalshi_nba.backtest import paired_bootstrap
    from kalshi_intl.ligas import ece_top
    from .data import load_history
    from .engine import EngineConfig, SoccerEngine
    hist = load_history(start_year=2015, verbose=False)
    feats, results = {}, {}
    for k, h in product(KS, HOMES):
        f = SoccerEngine(replace(EngineConfig(), k=float(k), home_elo=float(h))).process(hist)
        feats[(k, h)] = f
        results[(k, h)] = walk(f)
        print("config", k, h, "hecha", flush=True)
    pick = choose(results)
    combo = pd.concat([feats[pick[lg]][feats[pick[lg]]["competition"] == lg] for lg in pick], ignore_index=True)
    combo = combo.sort_values(KEY).reset_index(drop=True)
    new = walk(combo)
    base = results[BASE]
    m = base.merge(new[KEY + ["p_A", "p_D", "p_H"]], on=KEY, suffixes=("_b", "_v"))
    P = lambda d, p: d[[f"p_A_{p}", f"p_D_{p}", f"p_H_{p}"]].to_numpy(float)
    res = {"eleccion": {lg: {"k": c[0], "ventaja_local": c[1]} for lg, c in pick.items()}}
    for name, x in (("desarrollo", m[m["season"] <= DEV[1]]), ("confirmacion", m[m["season"] > DEV[1]])):
        y = x["y"].to_numpy()
        res[name] = {"n": int(len(x)), "mejora": paired_bootstrap(_ll(P(x, "b"), y), _ll(P(x, "v"), y), x["date"]),
                     "ll_base": round(float(_ll(P(x, "b"), y).mean()), 5), "ll_elo_liga": round(float(_ll(P(x, "v"), y).mean()), 5),
                     "ece_base": round(ece_top(P(x, "b"), y), 4), "ece_elo_liga": round(ece_top(P(x, "v"), y), 4),
                     "brier_base": round(float(((P(x, "b") - np.eye(3)[y]) ** 2).sum(1).mean()), 5),
                     "brier_elo_liga": round(float(((P(x, "v") - np.eye(3)[y]) ** 2).sum(1).mean()), 5),
                     "acierto_base": round(float((P(x, "b").argmax(1) == y).mean()), 4),
                     "acierto_elo_liga": round(float((P(x, "v").argmax(1) == y).mean()), 4)}
    if "--por-liga" in sys.argv:              # DESGLOSE_LIGAS.md: mismas predicciones, agrupadas por liga
        from kalshi_lineup.desglose import por_liga
        yy = m["y"].to_numpy(); cf = (m["season"] > DEV[1]).to_numpy()
        res["por_liga"] = por_liga(_ll(P(m, "b"), yy), _ll(P(m, "v"), yy), m["date"], m["competition"], ~cf, cf)
    c = res["confirmacion"]
    conf = m[m["season"] > DEV[1]].dropna(subset=["mkt_A", "mkt_D", "mkt_H"]).reset_index(drop=True)
    yc = conf["y"].to_numpy()
    M = conf[["mkt_A", "mkt_D", "mkt_H"]].to_numpy(float)
    res["brecha_confirmacion"] = {"n": int(len(conf)), "casas": round(float(_ll(M, yc).mean()), 5),
                                  "modelo": round(float(_ll(P(conf, "b"), yc).mean()), 5),
                                  "modelo_elo_liga": round(float(_ll(P(conf, "v"), yc).mean()), 5)}
    # descriptivo: casas recalibradas + elo_diff nuevo frente a casas recalibradas
    ed = combo[KEY + ["elo_diff"]]
    mm = m.merge(ed, on=KEY).dropna(subset=["mkt_A", "mkt_D", "mkt_H"]).reset_index(drop=True)
    lgt = lambda d: np.column_stack([np.log(d["mkt_H"] / d["mkt_D"]), np.log(d["mkt_A"] / d["mkt_D"])])
    pa, pb, idx = [], [], []
    for s in sorted(mm["season"].unique()):
        if s <= DEV[1]:
            continue
        tr, te = mm[mm["season"] < s], mm[mm["season"] == s]
        X1 = lambda d: np.column_stack([lgt(d), d["elo_diff"].to_numpy(float) / 100])
        pa.append(LogisticRegression(C=10, max_iter=2000).fit(lgt(tr), tr["y"]).predict_proba(lgt(te)))
        pb.append(LogisticRegression(C=10, max_iter=2000).fit(X1(tr), tr["y"]).predict_proba(X1(te))); idx += list(te.index)
    e = mm.loc[idx]; ye = e["y"].to_numpy()
    res["frente_a_casas_descriptivo"] = {"n": int(len(e)), "mejora": paired_bootstrap(_ll(np.vstack(pa), ye), _ll(np.vstack(pb), ye), e["date"])}
    res["veredicto"] = "PASA_SOLO_SOMBRA" if c["mejora"]["ic95_inf"] > 0 and c["ece_elo_liga"] <= c["ece_base"] + 0.005 else "NO_PASA"
    Path("reports").mkdir(exist_ok=True)
    Path("reports/elo_liga.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
