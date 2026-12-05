"""Calidad del once en las 5 grandes (CALIDAD_ONCE_RESEARCH.md, issue #99).

python -m kalshi_lineup.calidad_once  -> reports/calidad_once.json
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .xi_ligas import BIG5, DEV, SINCE, _ll

DECAY, PRIOR, WINDOW, MIN_XI = 0.97, 8.0, 10, 3
TIROS = ["sot_diff", "sh_diff"]


class QualityRater:
    """Valoración de cada jugador = residuo decaído del Elo de su equipo cuando es titular, encogido hacia 0."""

    def __init__(self, decay=DECAY, prior=PRIOR, window=WINDOW):
        self.decay, self.prior = decay, prior
        self.p = defaultdict(lambda: [0.0, 0.0])                  # pid -> [suma decaída de residuos, peso decaído]
        self.recent = defaultdict(lambda: deque(maxlen=window))   # equipo -> onces anteriores

    def rating(self, pid):
        s, w = self.p.get(pid, (0.0, 0.0))
        return s / (w + self.prior)

    def mean_q(self, xi):
        return float(np.mean([self.rating(p) for p in xi])) if xi else 0.0

    def team(self, team, xi):
        """-> (desviación respecto a los onces habituales, calidad absoluta, ok)."""
        q = self.mean_q(xi)
        old = self.recent[team]
        if len(old) < MIN_XI:
            return 0.0, q, False
        return q - float(np.mean([self.mean_q(o) for o in old])), q, True

    def update(self, xi_by_team: dict, resid: dict):
        for team, xi in xi_by_team.items():
            r = resid.get(team)
            if r is not None and np.isfinite(r):
                for pid in xi:
                    s = self.p[pid]
                    s[0] = self.decay * s[0] + r
                    s[1] = self.decay * s[1] + 1.0
            self.recent[team].append(tuple(xi))

    def process(self, games: pd.DataFrame, boxes: dict) -> pd.DataFrame:
        """games: event_id, date, home_id, away_id, elo_diff (antes del partido, con localía), res (H/D/A o NaN)."""
        d = games[["event_id", "date", "home_id", "away_id", "elo_diff", "res"]].copy()
        d["event_id"] = d["event_id"].astype(str)
        rows = []
        for _, day in d.sort_values("date").groupby("date", sort=True):
            pend = []
            for r in day.itertuples():
                b = boxes.get(r.event_id)
                row = {"event_id": r.event_id, "xi_q": 0.0, "xi_q_abs": 0.0, "xi_q_ok": 0}
                if b is not None:
                    xh = [p["pid"] for p in b["players"] if p["team_id"] == str(r.home_id) and p["starter"]]
                    xa = [p["pid"] for p in b["players"] if p["team_id"] == str(r.away_id) and p["starter"]]
                    h, a = self.team(str(r.home_id), xh), self.team(str(r.away_id), xa)
                    row["xi_q_abs"] = h[1] - a[1]
                    if h[2] and a[2]:
                        row.update(xi_q=h[0] - a[0], xi_q_ok=1)
                    resid = {}
                    if r.res in ("H", "D", "A"):
                        e = 1 / (1 + 10 ** (-float(r.elo_diff) / 400))
                        s = {"H": 1.0, "D": 0.5, "A": 0.0}[r.res]
                        resid = {str(r.home_id): s - e, str(r.away_id): e - s}
                    pend.append(({str(r.home_id): xh, str(r.away_id): xa}, resid))
                rows.append(row)
            for xi, resid in pend:                     # solo después de todos los partidos del día
                self.update(xi, resid)
        return pd.DataFrame(rows)


def main():
    from sklearn.linear_model import LogisticRegression
    from kalshi_nba.backtest import paired_bootstrap
    from kalshi_intl.data import load_group
    from kalshi_intl.ligas import ece_top
    from kalshi_intl.model import CONFIGS, GROUP_FEATURES, IntlEngine, walk_forward
    from kalshi_intl.odds import fetch as odds
    from kalshi_intl.tiros import load_stats, shot_features
    from kalshi_soccer.estadisticas import _brier
    from .box import load_boxes
    from .soccer_xi import SUMMARY_SOCCER, parse_soccer_summary

    g = load_group("ligas", verbose=False)
    g["event_id"] = g["event_id"].astype(str)
    fin = g[g["final"] & g["code"].isin(BIG5) & (g["date"] >= pd.Timestamp(SINCE))]
    boxes = {}
    for code, part in fin.groupby("code"):
        boxes.update(load_boxes(part["event_id"], cache_dir=f"data/intl_box/{code}", workers=8,
                                url=SUMMARY_SOCCER.format(code=code), parser=parse_soccer_summary))
    f = IntlEngine(CONFIGS["ligas"]).process(g)
    f["event_id"] = f["event_id"].astype(str)
    f = f.merge(shot_features(f, load_stats(sorted(set(f["code"])))).assign(event_id=lambda x: x["event_id"].astype(str)),
                on="event_id", how="left")
    big = f[f["code"].isin(BIG5)]
    res90 = np.where(big["hs"] > big["as_"], "H", np.where(big["hs"] == big["as_"], "D", "A"))
    q = QualityRater().process(big.assign(res=pd.Series(res90, index=big.index).where(big["final"] & big["hs"].notna())), boxes)
    f = f.merge(q, on="event_id", how="left")
    for c in ("xi_q", "xi_q_abs", "xi_q_ok") + tuple(TIROS):
        f[c] = f[c].fillna(0.0)
    f["eval"] = f["code"].isin(BIG5)
    base = GROUP_FEATURES["ligas"]
    variants = {"t": base + TIROS, "v": base + TIROS + ["xi_q"], "s": base + ["xi_q"], "a": base + TIROS + ["xi_q_abs"]}
    r0 = walk_forward(f, first_year=2021, features=base, eval_col="eval", et_as_draw=True)
    oos = r0[["event_id", "date", "code", "temporada", "res", "p_H", "p_D", "p_A"]].rename(columns={c: f"b_{c}" for c in ("p_H", "p_D", "p_A")})
    for k, cols in variants.items():
        r = walk_forward(f, first_year=2021, features=cols, eval_col="eval", et_as_draw=True)
        oos = oos.merge(r[["event_id", "p_H", "p_D", "p_A"]].rename(columns={c: f"{k}_{c}" for c in ("p_H", "p_D", "p_A")}), on="event_id")
    oos = oos[oos["temporada"] >= DEV[0]].merge(f[["event_id", "xi_q", "xi_q_abs", "xi_q_ok"]], on="event_id").reset_index(drop=True)
    oos["y"] = oos["res"].map({"H": 0, "D": 1, "A": 2})
    P = lambda d, k: d[[f"{k}_p_H", f"{k}_p_D", f"{k}_p_A"]].to_numpy(float)
    keys = ["b"] + list(variants)
    res = {"once_valido_oos": round(float(oos["xi_q_ok"].mean()), 3)}
    for name, x in (("desarrollo", oos[oos["temporada"] <= DEV[1]]), ("confirmacion", oos[oos["temporada"] > DEV[1]])):
        y = x["y"].to_numpy(); L = {k: _ll(P(x, k), y) for k in keys}
        res[name] = {"n": int(len(x)),
                     "mejora_tiros_mas_q_vs_tiros": paired_bootstrap(L["t"], L["v"], x["date"]),
                     "mejora_q_vs_base": paired_bootstrap(L["b"], L["s"], x["date"]),
                     "mejora_abs_vs_tiros": paired_bootstrap(L["t"], L["a"], x["date"]),
                     **{f"ll_{k}": round(float(L[k].mean()), 5) for k in keys},
                     **{f"ece_{k}": round(ece_top(P(x, k), y), 4) for k in keys},
                     **{f"brier_{k}": round(_brier(P(x, k), y), 4) for k in keys},
                     **{f"acierto_{k}": round(float((P(x, k).argmax(1) == y).mean()), 4) for k in keys}}
    if "--por-liga" in sys.argv:              # DESGLOSE_LIGAS.md: mismas predicciones, agrupadas por liga
        from kalshi_lineup.desglose import por_liga
        yy = oos["y"].to_numpy(); cf = (oos["temporada"] > DEV[1]).to_numpy(); dv = (oos["temporada"] >= DEV[0]).to_numpy() & ~cf
        res["por_liga"] = por_liga(_ll(P(oos, "t"), yy), _ll(P(oos, "v"), yy), oos["date"], oos["code"], dv, cf)
    c = res["confirmacion"]
    pasa = c["mejora_tiros_mas_q_vs_tiros"]["ic95_inf"] > 0 and c["ece_v"] <= c["ece_t"] + 0.005
    conf = oos[oos["temporada"] > DEV[1]].reset_index(drop=True)
    with ThreadPoolExecutor(8) as ex:
        mk = list(ex.map(lambda t: odds(t[0], t[1], Path("data/intl/odds")), zip(oos["code"], oos["event_id"])))
    b = pd.concat([oos, pd.DataFrame(mk)], axis=1).dropna(subset=["mkt_H", "mkt_D", "mkt_A"]).reset_index(drop=True)
    lgt = lambda d: np.column_stack([np.log(d["mkt_H"] / d["mkt_D"]), np.log(d["mkt_A"] / d["mkt_D"])])
    X1 = lambda d: np.column_stack([lgt(d), d["xi_q"].to_numpy(float)])
    pa, pb, idx = [], [], []
    for s in sorted(b["temporada"].unique()):
        if s <= DEV[1]:
            continue
        tr, te = b[b["temporada"] < s], b[b["temporada"] == s]
        pa.append(LogisticRegression(C=10, max_iter=1000).fit(lgt(tr), tr["y"]).predict_proba(lgt(te)))
        pb.append(LogisticRegression(C=10, max_iter=1000).fit(X1(tr), tr["y"]).predict_proba(X1(te)))
        idx += list(te.index)
    e = b.loc[idx]; ye = e["y"].to_numpy(); A, B = np.vstack(pa), np.vstack(pb)
    res["frente_a_casas"] = {"n": int(len(e)), "casas_recal": round(float(_ll(A, ye).mean()), 5),
                             "casas_mas_q": round(float(_ll(B, ye).mean()), 5), "mejora": paired_bootstrap(_ll(A, ye), _ll(B, ye), e["date"])}
    M = e[["mkt_H", "mkt_D", "mkt_A"]].to_numpy(float)
    res["brecha_confirmacion"] = {"n": int(len(e)), "casas": round(float(_ll(M, ye).mean()), 5),
                                  **{f"modelo_{k}": round(float(_ll(P(e, k), ye).mean()), 5) for k in keys}}
    res["n_confirmacion_total"] = int(len(conf))
    res["veredicto"] = {"frente_al_modelo_con_tiros": "PASA_SOLO_SOMBRA" if pasa else "NO_PASA",
                        "frente_a_casas": "APORTA" if res["frente_a_casas"]["mejora"]["ic95_inf"] > 0 else "NO_APORTA"}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/calidad_once.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
