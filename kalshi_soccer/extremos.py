"""Escala logit de Poisson/DC en el modelo de las 5 grandes (EXTREMOS_RESEARCH.md, issue #101).   python -m kalshi_soccer.extremos"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .tiros5 import DEV, EXTRA as TIROS, _ll, load_shots, shot_features

LOGITS = ["lo_H", "lo_A"]


def add_logits(f: pd.DataFrame) -> pd.DataFrame:
    """lo_H = log(p_H/p_D), lo_A = log(p_A/p_D); solo usa probabilidades pre-partido de la misma fila."""
    eps = 1e-6
    pD = f["p_D"].clip(lower=eps)
    return pd.DataFrame({"lo_H": np.log(f["p_H"].clip(lower=eps) / pD), "lo_A": np.log(f["p_A"].clip(lower=eps) / pD)}, index=f.index)


def fav_table(d: pd.DataFrame, pre: str) -> list:
    side = np.where(d["mkt_H"] >= d["mkt_A"], "H", "A")
    pk = np.where(side == "H", d["mkt_H"], d["mkt_A"]); pm = np.where(side == "H", d[f"{pre}_H"], d[f"{pre}_A"])
    win = (d["target"].to_numpy() == side).astype(float)
    b = pd.cut(pk, [0, .45, .6, .75, 1], labels=["<45%", "45-60", "60-75", ">75"])
    t = pd.DataFrame({"tramo": b, "modelo": pm, "casas": pk, "real": win}).groupby("tramo", observed=True).agg(
        n=("real", "size"), modelo=("modelo", "mean"), casas=("casas", "mean"), real=("real", "mean")).round(3)
    return t.reset_index().to_dict("records")


def main():
    from kalshi_nba.backtest import paired_bootstrap
    from kalshi_intl.ligas import ece_top
    from .data import load_history
    from .engine import SoccerEngine
    from .estadisticas import _brier
    from .models import CLASSES, NUM_1X2, Soccer1X2
    f = SoccerEngine().process(load_history(start_year=2015)).reset_index(drop=True)
    f[TIROS] = shot_features(f, load_shots())
    f[LOGITS] = add_logits(f)
    sc = f[f["target"].notna()].copy()
    sc["y"] = sc["target"].map({c: i for i, c in enumerate(CLASSES)})
    variants = {"b": NUM_1X2, "t": NUM_1X2 + TIROS, "v": NUM_1X2 + TIROS + LOGITS, "s": NUM_1X2 + LOGITS}
    rows = []
    for s in [x for x in sorted(sc["season"].unique()) if x >= DEV[0]]:
        tr, te = sc[sc["season"] < s], sc[sc["season"] == s]
        rec = te[["date", "season", "y", "target"] + [f"mkt_{c}" for c in CLASSES]].copy()
        for k, cols in variants.items():
            rec[[f"{k}_A", f"{k}_D", f"{k}_H"]] = Soccer1X2(num_cols=cols).fit(tr).predict_proba(te)
        rows.append(rec)
    r = pd.concat(rows)
    P = lambda d, p: d[[f"{p}_A", f"{p}_D", f"{p}_H"]].to_numpy(float)
    res = {}
    for name, x in (("desarrollo", r[r["season"] <= DEV[1]]), ("confirmacion", r[r["season"] > DEV[1]])):
        y = x["y"].to_numpy(); L = {k: _ll(P(x, k), y) for k in variants}
        res[name] = {"n": int(len(x)),
                     "mejora_tiros_mas_logits_vs_tiros": paired_bootstrap(L["t"], L["v"], x["date"]),
                     "mejora_logits_vs_modelo": paired_bootstrap(L["b"], L["s"], x["date"]),
                     **{f"ll_{k}": round(float(L[k].mean()), 5) for k in variants},
                     **{f"ece_{k}": round(ece_top(P(x, k), y), 4) for k in variants},
                     **{f"brier_{k}": round(_brier(P(x, k), y), 4) for k in variants},
                     **{f"acierto_{k}": round(float((P(x, k).argmax(1) == y).mean()), 4) for k in variants}}
    c = res["confirmacion"]
    pasa = c["mejora_tiros_mas_logits_vs_tiros"]["ic95_inf"] > 0 and c["ece_v"] <= c["ece_t"] + 0.005
    cc = r[r["season"] > DEV[1]].dropna(subset=["mkt_A", "mkt_D", "mkt_H"]); yc = cc["y"].to_numpy()
    res["brecha_confirmacion"] = {"n": int(len(cc)), "casas": round(float(_ll(P(cc, "mkt"), yc).mean()), 5),
                                  **{f"modelo_{k}": round(float(_ll(P(cc, k), yc).mean()), 5) for k in variants}}
    res["favoritos_confirmacion"] = {"tiros": fav_table(cc, "t"), "tiros_mas_logits": fav_table(cc, "v")}
    res["veredicto"] = "PASA_SOLO_SOMBRA" if pasa else "NO_PASA"
    Path("reports").mkdir(exist_ok=True)
    Path("reports/extremos.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
