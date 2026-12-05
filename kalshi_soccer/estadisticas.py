"""Córners, faltas, tarjetas y goles al descanso en el modelo de las 5 grandes (ESTADISTICAS_RESEARCH.md, issue #95).
python -m kalshi_soccer.estadisticas"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .engine import LEAGUES
from .tiros5 import ALPHA, DEV, EXTRA as TIROS, _ll, load_shots, shot_features

STATS = {"cor": ("HC", "AC"), "foul": ("HF", "AF"), "card": (None, None), "ht": ("HTHG", "HTAG")}
NEW = [f"{k}_diff" for k in STATS]
RAW = ["HC", "AC", "HF", "AF", "HY", "AY", "HR", "AR", "HTHG", "HTAG"]
PRIOR = {"cor": 5.0, "foul": 12.0, "card": 2.2, "ht": 0.6}


def load_stats(cache_dir: str = "data/raw") -> pd.DataFrame:
    """Una fila por partido: date, competition, home, away, h_<k>, a_<k> para k en STATS (tarjetas = amarillas + 2·rojas)."""
    parts = []
    for league, code in LEAGUES.items():
        for p in sorted(Path(cache_dir).glob(f"*_{code}.csv")):
            raw = pd.read_csv(io.BytesIO(p.read_bytes()), on_bad_lines="skip", encoding_errors="replace")
            if not set(RAW) <= set(raw.columns):
                continue
            d = pd.DataFrame({"date": pd.to_datetime(raw["Date"], dayfirst=True, format="mixed", errors="coerce"),
                              "home": raw["HomeTeam"], "away": raw["AwayTeam"], "competition": league})
            n = lambda c: pd.to_numeric(raw[c], errors="coerce")
            for k, (hc, ac) in STATS.items():
                if k == "card":
                    d["h_card"], d["a_card"] = n("HY") + 2 * n("HR"), n("AY") + 2 * n("AR")
                else:
                    d[f"h_{k}"], d[f"a_{k}"] = n(hc), n(ac)
            parts.append(d.dropna(subset=["date", "home", "away"]))
    return pd.concat(parts, ignore_index=True).drop_duplicates(["date", "competition", "home", "away"])


def stat_features(feats: pd.DataFrame, stats: pd.DataFrame) -> pd.DataFrame:
    """<k>_diff pre-partido (solo días anteriores): (a favor − en contra) local − (a favor − en contra) visitante."""
    d = feats[["date", "competition", "season", "home", "away"]].merge(stats, on=["date", "competition", "home", "away"], how="left")
    ks = list(STATS)
    st, lg, out = {}, {}, []

    def get(key, season, L):
        x = st.get(key)
        if x is None:
            x = st[key] = {"s": season, **{k: [L[k], L[k]] for k in ks}}
        if x["s"] != season:
            for k in ks:
                x[k] = [0.5 * x[k][0] + 0.5 * L[k], 0.5 * x[k][1] + 0.5 * L[k]]
            x["s"] = season
        return x
    cols = [f"{s}_{k}" for k in ks for s in "ha"]
    for _, day in d.groupby("date", sort=True):
        for r in day.itertuples():
            L = lg.setdefault(r.competition, dict(PRIOR))
            h, a = get((r.competition, r.home), r.season, L), get((r.competition, r.away), r.season, L)
            out.append({"idx": r.Index, **{f"{k}_diff": (h[k][0] - h[k][1]) - (a[k][0] - a[k][1]) for k in ks}})
        for r in day.itertuples():
            if any(pd.isna(getattr(r, c)) for c in cols):
                continue
            L = lg[r.competition]
            for team, me, op in ((r.home, "h", "a"), (r.away, "a", "h")):
                x = get((r.competition, team), r.season, L)
                for k in ks:
                    for i, v in enumerate((getattr(r, f"{me}_{k}"), getattr(r, f"{op}_{k}"))):
                        x[k][i] = (1 - ALPHA) * x[k][i] + ALPHA * float(v)
            for k in ks:
                L[k] = 0.998 * L[k] + 0.002 * (getattr(r, f"h_{k}") + getattr(r, f"a_{k}")) / 2
    o = pd.DataFrame(out).set_index("idx").sort_index()
    return o[NEW].set_axis(feats.index)


def _brier(P, y):
    P = np.asarray(P, float); P = P / P.sum(1, keepdims=True)
    return float(((P - np.eye(3)[y]) ** 2).sum(1).mean())


def main():
    from sklearn.linear_model import LogisticRegression
    from kalshi_nba.backtest import paired_bootstrap
    from kalshi_intl.ligas import ece_top
    from .data import load_history
    from .engine import SoccerEngine
    from .models import CLASSES, NUM_1X2, Soccer1X2
    hist = load_history(start_year=2015)
    feats = SoccerEngine().process(hist).reset_index(drop=True)
    stats = load_stats()
    cov = float(feats[["date", "competition", "home", "away"]].merge(stats, how="left")["h_cor"].notna().mean())
    feats[TIROS] = shot_features(feats, load_shots())
    feats[NEW] = stat_features(feats, stats)
    sc = feats[feats["target"].notna()].copy()
    sc["y"] = sc["target"].map({c: i for i, c in enumerate(CLASSES)})        # orden A, D, H
    variants = {"b": NUM_1X2, "t": NUM_1X2 + TIROS, "v": NUM_1X2 + TIROS + NEW, "s": NUM_1X2 + NEW}
    rows = []
    for s in [x for x in sorted(sc["season"].unique()) if x >= DEV[0]]:
        tr, te = sc[sc["season"] < s], sc[sc["season"] == s]
        rec = te[["date", "season", "competition", "y"] + [f"mkt_{c}" for c in CLASSES]].copy()
        for k, cols in variants.items():
            rec[[f"{k}_A", f"{k}_D", f"{k}_H"]] = Soccer1X2(num_cols=cols).fit(tr).predict_proba(te)
        rows.append(rec)
    r = pd.concat(rows)
    P = lambda d, p: d[[f"{p}_A", f"{p}_D", f"{p}_H"]].to_numpy(float)
    res = {"cobertura_estadisticas": round(cov, 3)}
    for name, x in (("desarrollo", r[r["season"] <= DEV[1]]), ("confirmacion", r[r["season"] > DEV[1]])):
        y = x["y"].to_numpy()
        L = {k: _ll(P(x, k), y) for k in variants}
        res[name] = {"n": int(len(x)),
                     "mejora_tiros_mas_4_vs_tiros": paired_bootstrap(L["t"], L["v"], x["date"]),
                     "mejora_4_vs_modelo": paired_bootstrap(L["b"], L["s"], x["date"]),
                     **{f"ll_{k}": round(float(L[k].mean()), 5) for k in variants},
                     **{f"ece_{k}": round(ece_top(P(x, k), y), 4) for k in variants},
                     **{f"brier_{k}": round(_brier(P(x, k), y), 4) for k in variants},
                     **{f"acierto_{k}": round(float((P(x, k).argmax(1) == y).mean()), 4) for k in variants}}
    if "--por-liga" in sys.argv:              # DESGLOSE_LIGAS.md: mismas predicciones, agrupadas por liga
        from kalshi_lineup.desglose import por_liga
        yy = r["y"].to_numpy(); cf = (r["season"] > DEV[1]).to_numpy(); dv = (r["season"] >= DEV[0]).to_numpy() & ~cf
        res["por_liga"] = por_liga(_ll(P(r, "t"), yy), _ll(P(r, "v"), yy), r["date"], r["competition"], dv, cf)
    c = res["confirmacion"]
    pasa = c["mejora_tiros_mas_4_vs_tiros"]["ic95_inf"] > 0 and c["ece_v"] <= c["ece_t"] + 0.005
    # frente a las casas (cuotas del CSV, sin margen, recalibradas con temporadas anteriores)
    m = sc.dropna(subset=[f"mkt_{c}" for c in CLASSES]).copy()
    lgt = lambda d: np.column_stack([np.log(d["mkt_H"] / d["mkt_D"]), np.log(d["mkt_A"] / d["mkt_D"])])
    X0 = lambda d: np.column_stack([lgt(d), d[TIROS].to_numpy(float)])
    X1 = lambda d: np.column_stack([lgt(d), d[TIROS + NEW].to_numpy(float)])
    pa, pb, idx = [], [], []
    for s in sorted(m["season"].unique()):
        if s <= DEV[1]:
            continue
        tr, te = m[m["season"] < s], m[m["season"] == s]
        pa.append(LogisticRegression(C=10, max_iter=2000).fit(X0(tr), tr["y"]).predict_proba(X0(te)))
        pb.append(LogisticRegression(C=10, max_iter=2000).fit(X1(tr), tr["y"]).predict_proba(X1(te)))
        idx += list(te.index)
    e = m.loc[idx]; ye = e["y"].to_numpy(); A, B = np.vstack(pa), np.vstack(pb)
    res["frente_a_casas"] = {"n": int(len(e)), "casas_tiros": round(float(_ll(A, ye).mean()), 5),
                             "casas_tiros_mas_4": round(float(_ll(B, ye).mean()), 5),
                             "mejora": paired_bootstrap(_ll(A, ye), _ll(B, ye), e["date"])}
    cc = r[r["season"] > DEV[1]].dropna(subset=["mkt_A", "mkt_D", "mkt_H"]); yc = cc["y"].to_numpy()
    res["brecha_confirmacion"] = {"n": int(len(cc)), "casas": round(float(_ll(P(cc, "mkt"), yc).mean()), 5),
                                  **{f"modelo_{k}": round(float(_ll(P(cc, k), yc).mean()), 5) for k in variants}}
    res["veredicto"] = {"frente_al_modelo_con_tiros": "PASA_SOLO_SOMBRA" if pasa else "NO_PASA",
                        "frente_a_casas": "APORTA" if res["frente_a_casas"]["mejora"]["ic95_inf"] > 0 else "NO_APORTA"}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/estadisticas.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
