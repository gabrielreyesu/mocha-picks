"""Hándicap y total NBA/NFL: ¿convierte bien la normal la línea de las casas en probabilidades? (ALTLINES_RESEARCH.md)

  python -m kalshi_nba.altlines      # -> reports/altlines.json

A = normal de σ fijo centrada en la línea (lo actual); B = distribución empírica del error «resultado − línea» de las
temporadas anteriores (walk-forward por temporada).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

D = (-6, -4, -2, 0, 2, 4, 6)
SIGMA = {"nba": {"spread": 13.4, "total": 17.9}, "nfl": {"spread": 12.7, "total": 13.0}}   # = cli.BOOK_SIGMA
DEV, CONF = (2018, 2021), 2022
EPS = 1e-4


def p_normal(center, s, sigma):
    return 1 - stats.norm.cdf((np.asarray(s, float) - np.asarray(center, float)) / sigma)


def p_empirica(err_sorted: np.ndarray, center, s):
    """P(resultado > s) = frecuencia de (error > s − centro) en los errores de entrenamiento (ordenados)."""
    x = np.asarray(s, float) - np.asarray(center, float)
    return 1 - np.searchsorted(err_sorted, x, side="right") / len(err_sorted)


def _ll(p, y):
    p = np.clip(p, EPS, 1 - EPS)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def _ece(p, y, bins=10):
    idx = np.minimum((p * bins).astype(int), bins - 1)
    return float(sum(abs(p[idx == b].mean() - y[idx == b].mean()) * (idx == b).sum() for b in range(bins) if (idx == b).any()) / len(p))


def _cal(p, y, lo, hi):
    m = (p >= lo) & (p < hi)
    return {"n": int(m.sum()), "prob": round(float(p[m].mean()), 4) if m.any() else None, "real": round(float(y[m].mean()), 4) if m.any() else None}


def games(lg: str) -> pd.DataFrame:
    from .data import load_league
    g = load_league(lg, first_season=2016, with_odds=True, verbose=False)
    f = g[(g["status"] == "STATUS_FINAL") & g["line_spread"].notna() & g["line_total"].notna()].copy()
    f["M"], f["T"] = f["hs"] - f["as_"], f["hs"] + f["as_"]
    return f.dropna(subset=["M", "T"]).sort_values("date").reset_index(drop=True)


def evaluate(f: pd.DataFrame, lg: str, market: str) -> dict:
    from .backtest import paired_bootstrap
    center = -f["line_spread"].to_numpy(float) if market == "spread" else f["line_total"].to_numpy(float)
    res = (f["M"] if market == "spread" else f["T"]).to_numpy(float)
    err = res - center
    season = f["season_year"].to_numpy()
    rows = []
    for s in sorted(set(season)):
        if s < DEV[0]:
            continue
        te = np.where(season == s)[0]
        tr = np.sort(err[season < s])
        if len(tr) < 500 or not len(te):
            continue
        for d in D:
            k = np.floor(center[te] + d) + 0.5
            y = (res[te] > k).astype(float)
            pa = p_normal(center[te], k, SIGMA[lg][market])
            pb = p_empirica(tr, center[te], k)
            rows.append(pd.DataFrame({"i": te, "season": s, "d": d, "y": y, "A": pa, "B": pb}))
    P = pd.concat(rows, ignore_index=True)
    P["date"] = f["date"].to_numpy()[P["i"]]
    out = {}
    for name, x in (("desarrollo", P[(P["season"] >= DEV[0]) & (P["season"] <= DEV[1])]), ("confirmacion", P[P["season"] >= CONF])):
        per = x.assign(lA=_ll(x["A"], x["y"]), lB=_ll(x["B"], x["y"])).groupby("i").agg(lA=("lA", "mean"), lB=("lB", "mean"), date=("date", "first"))
        y, pa, pb = x["y"].to_numpy(), x["A"].to_numpy(), x["B"].to_numpy()
        c0 = x[x["d"] == 0]
        out[name] = {"partidos": int(len(per)), "temporadas": sorted(int(v) for v in x["season"].unique()),
                     "ll": {"A": round(float(per["lA"].mean()), 5), "B": round(float(per["lB"].mean()), 5)},
                     "mejora_B_vs_A": paired_bootstrap(per["lA"].to_numpy(), per["lB"].to_numpy(), per["date"].to_numpy()),
                     "ece": {"A": round(_ece(pa, y), 4), "B": round(_ece(pb, y), 4)},
                     "por_d": {str(d): {"real": round(float(g["y"].mean()), 4), "A": round(float(g["A"].mean()), 4), "B": round(float(g["B"].mean()), 4)}
                               for d, g in x.groupby("d")},
                     "linea_central": {"A": _cal(c0["A"].to_numpy(), c0["y"].to_numpy(), 0.0, 1.01),
                                       "B": _cal(c0["B"].to_numpy(), c0["y"].to_numpy(), 0.0, 1.01)},
                     "seguras_075": {v: _cal(np.maximum(x[v], 1 - x[v]).to_numpy(), np.where(x[v] >= 0.5, y, 1 - y), 0.75, 1.01) for v in ("A", "B")}}
    c = out["confirmacion"]
    out["pasa"] = bool(c["mejora_B_vs_A"]["ic95_inf"] > 0 and c["ece"]["B"] <= c["ece"]["A"])
    return out


def main():
    res = {}
    for lg in ("nba", "nfl"):
        f = games(lg)
        res[lg] = {m: evaluate(f, lg, m) for m in ("spread", "total")}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/altlines.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
