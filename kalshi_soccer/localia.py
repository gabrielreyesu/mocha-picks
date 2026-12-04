"""Ventaja de local reciente por liga (LOCALIA_RESEARCH.md, issue #84).   python -m kalshi_soccer.localia"""
from __future__ import annotations

import json
import sys
from collections import defaultdict, deque
from pathlib import Path

import numpy as np
import pandas as pd

from .tiros5 import _ll

WINDOW, MIN_N = 300, 50
EXTRA = ["hadv_lg", "hadv_x_elo"]
DEV = ("2122", "2324")


def home_adv(feats: pd.DataFrame) -> pd.DataFrame:
    """hadv_lg (% victorias locales − % visitantes en los últimos 300 partidos de la liga, días anteriores) y su producto
    con elo_diff."""
    hist = defaultdict(lambda: deque(maxlen=WINDOW))
    out = pd.DataFrame(index=feats.index, columns=EXTRA, dtype=float)
    for date, day in feats.groupby("date", sort=True):
        for i, r in day.iterrows():
            h = hist[r["competition"]]
            out.at[i, "hadv_lg"] = float(np.mean(h)) if len(h) >= MIN_N else 0.0
        for i, r in day.iterrows():
            if r.get("target") in ("H", "D", "A"):
                hist[r["competition"]].append({"H": 1.0, "D": 0.0, "A": -1.0}[r["target"]])
    out["hadv_x_elo"] = out["hadv_lg"] * feats["elo_diff"].astype(float) / 100
    return out


def main():
    from sklearn.linear_model import LogisticRegression
    from kalshi_nba.backtest import paired_bootstrap
    from kalshi_intl.ligas import ece_top
    from .data import load_history
    from .engine import SoccerEngine
    from .models import CLASSES, NUM_1X2, Soccer1X2
    feats = SoccerEngine().process(load_history(start_year=2015, verbose=False)).reset_index(drop=True)
    feats[EXTRA] = home_adv(feats)
    sc = feats[feats["target"].notna()].copy()
    sc["y"] = sc["target"].map({c: i for i, c in enumerate(CLASSES)})        # orden A, D, H
    res = {"hadv_por_temporada": {s: round(float(x["hadv_lg"].mean()), 3) for s, x in sc.groupby("season")}}
    rows = []
    for s in [x for x in sorted(sc["season"].unique()) if x >= DEV[0]]:
        tr, te = sc[sc["season"] < s], sc[sc["season"] == s]
        b, v = Soccer1X2().fit(tr), Soccer1X2(num_cols=NUM_1X2 + EXTRA).fit(tr)
        rec = te[["date", "season", "competition", "y"] + [f"mkt_{c}" for c in CLASSES] + EXTRA].copy()
        rec[["b_A", "b_D", "b_H"]] = b.predict_proba(te); rec[["v_A", "v_D", "v_H"]] = v.predict_proba(te)
        rows.append(rec)
    r = pd.concat(rows)
    P = lambda d, p: d[[f"{p}_A", f"{p}_D", f"{p}_H"]].to_numpy(float)
    for name, x in (("desarrollo", r[r["season"] <= DEV[1]]), ("confirmacion", r[r["season"] > DEV[1]])):
        y = x["y"].to_numpy()
        res[name] = {"n": int(len(x)), "mejora": paired_bootstrap(_ll(P(x, "b"), y), _ll(P(x, "v"), y), x["date"]),
                     "ll_base": round(float(_ll(P(x, "b"), y).mean()), 5), "ll_localia": round(float(_ll(P(x, "v"), y).mean()), 5),
                     "ece_base": round(ece_top(P(x, "b"), y), 4), "ece_localia": round(ece_top(P(x, "v"), y), 4),
                     "brier_base": round(float(((P(x, "b") - np.eye(3)[y]) ** 2).sum(1).mean()), 5),
                     "brier_localia": round(float(((P(x, "v") - np.eye(3)[y]) ** 2).sum(1).mean()), 5),
                     "acierto_base": round(float((P(x, "b").argmax(1) == y).mean()), 4),
                     "acierto_localia": round(float((P(x, "v").argmax(1) == y).mean()), 4)}
    if "--por-liga" in sys.argv:              # DESGLOSE_LIGAS.md: mismas predicciones, agrupadas por liga
        from kalshi_lineup.desglose import por_liga
        yy = r["y"].to_numpy(); cf = (r["season"] > DEV[1]).to_numpy()
        res["por_liga"] = por_liga(_ll(P(r, "b"), yy), _ll(P(r, "v"), yy), r["date"], r["competition"], ~cf, cf)
    c = res["confirmacion"]
    pasa = c["mejora"]["ic95_inf"] > 0 and c["ece_localia"] <= c["ece_base"] + 0.005
    m = sc.dropna(subset=[f"mkt_{c}" for c in CLASSES]).copy()
    lgt = lambda d: np.column_stack([np.log(d["mkt_H"] / d["mkt_D"]), np.log(d["mkt_A"] / d["mkt_D"])])
    X1 = lambda d: np.column_stack([lgt(d), d[EXTRA].to_numpy(float)])
    pa, pb, idx = [], [], []
    for s in sorted(m["season"].unique()):
        if s <= DEV[1]:
            continue
        tr, te = m[m["season"] < s], m[m["season"] == s]
        pa.append(LogisticRegression(C=10, max_iter=2000).fit(lgt(tr), tr["y"]).predict_proba(lgt(te)))
        pb.append(LogisticRegression(C=10, max_iter=2000).fit(X1(tr), tr["y"]).predict_proba(X1(te))); idx += list(te.index)
    e = m.loc[idx]; ye = e["y"].to_numpy(); A, B = np.vstack(pa), np.vstack(pb)
    res["frente_a_casas"] = {"n": int(len(e)), "casas_recal": round(float(_ll(A, ye).mean()), 5), "casas_mas_localia": round(float(_ll(B, ye).mean()), 5),
                             "mejora": paired_bootstrap(_ll(A, ye), _ll(B, ye), e["date"])}
    cc = r[r["season"] > DEV[1]].dropna(subset=["mkt_A", "mkt_D", "mkt_H"]); yc = cc["y"].to_numpy()
    res["brecha_confirmacion"] = {"casas": round(float(_ll(P(cc, "mkt"), yc).mean()), 5), "modelo": round(float(_ll(P(cc, "b"), yc).mean()), 5),
                                  "modelo_con_localia": round(float(_ll(P(cc, "v"), yc).mean()), 5)}
    res["veredicto"] = {"frente_al_modelo": "PASA_SOLO_SOMBRA" if pasa else "NO_PASA",
                        "frente_a_casas": "APORTA" if res["frente_a_casas"]["mejora"]["ic95_inf"] > 0 else "NO_APORTA"}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/localia.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
