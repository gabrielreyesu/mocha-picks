"""Posesión y pases que acaban en tiro (ESPN) en el modelo de las 5 grandes (POSESION_RESEARCH.md, issue #97).
python -m kalshi_soccer.posesion fetch   |   python -m kalshi_soccer.posesion"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from kalshi_intl.data import SB, months
from .tiros5 import ALPHA, DEV, EXTRA as TIROS, _ll, load_shots, shot_features

ESPN = {"eng.1": "Premier League", "esp.1": "La Liga", "ita.1": "Serie A", "ger.1": "Bundesliga", "fra.1": "Ligue 1"}
CACHE = Path("data/espn_stats")
NEW = ["poss_diff", "sa_diff"]
PRIOR = {"poss": 50.0, "sa": 8.5}
_S = requests.Session()


def _stats(c: dict) -> dict:
    s = {x["name"]: x.get("displayValue") for x in c.get("statistics", [])}
    f = lambda k: float(s[k]) if s.get(k) not in (None, "") else np.nan
    return {"poss": f("possessionPct"), "sa": f("shotAssists"), "sh": f("totalShots")}


def parse(ev: dict, code: str) -> dict | None:
    c = (ev.get("competitions") or [None])[0]
    if not c or not ev.get("status", {}).get("type", {}).get("completed"):
        return None
    side = {t["homeAway"]: t for t in c.get("competitors", [])}
    if set(side) != {"home", "away"}:
        return None
    h, a = _stats(side["home"]), _stats(side["away"])
    return {"code": code, "kickoff_utc": ev["date"], "home_e": side["home"]["team"]["displayName"],
            "away_e": side["away"]["team"]["displayName"], "hg": float(side["home"].get("score", "nan")),
            "ag": float(side["away"].get("score", "nan")), **{f"h_{k}": v for k, v in h.items()}, **{f"a_{k}": v for k, v in a.items()}}


def fetch(first_year: int = 2016, today: date | None = None) -> int:
    """Un fichero por liga y mes (los meses cerrados no se vuelven a pedir). ~1 petición por segundo."""
    t = today or date.today(); n = 0
    for code in ESPN:
        for ym in months(first_year, t):
            p = CACHE / code / f"{ym}.json"
            closed = (int(ym[:4]), int(ym[4:])) < ((t.year, t.month - 1) if t.month > 1 else (t.year - 1, 12))
            if p.exists() and closed:
                continue
            for i in range(4):
                try:
                    r = _S.get(SB.format(code=code), params={"dates": ym, "limit": 1000}, timeout=40)
                except requests.RequestException:
                    time.sleep(2 * (i + 1)); continue
                if r.status_code == 200:
                    rows = [x for x in (parse(e, code) for e in r.json().get("events", [])) if x]
                    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(rows)); n += 1
                    break
                time.sleep(2 * (i + 1))
            time.sleep(1.0)
    return n


def load_espn() -> pd.DataFrame:
    rows = [r for p in sorted(CACHE.glob("*/*.json")) for r in json.loads(p.read_text())]
    d = pd.DataFrame(rows)
    d["competition"] = d["code"].map(ESPN)
    # fecha local europea del partido (football-data usa la fecha local)
    d["date"] = pd.to_datetime(d["kickoff_utc"], utc=True).dt.tz_convert("Europe/Paris").dt.tz_localize(None).dt.normalize()
    # 0 % de posesión en los dos equipos = sin dato
    bad = (d["h_poss"].fillna(0) + d["a_poss"].fillna(0)) < 90
    d.loc[bad, ["h_poss", "a_poss", "h_sa", "a_sa"]] = np.nan
    return d.drop_duplicates(["competition", "date", "home_e", "away_e"])


def name_map(fd: pd.DataFrame, es: pd.DataFrame) -> dict:
    """Nombre ESPN -> nombre football-data, por votación: mismos liga, fecha y marcador, partido único en ese día."""
    votes = Counter()
    k = ["competition", "date", "hg", "ag"]
    f = fd.rename(columns={"FTHG": "hg", "FTAG": "ag"}) if "FTHG" in fd else fd
    u_f = f.groupby(k).filter(lambda g: len(g) == 1)
    u_e = es.groupby(k).filter(lambda g: len(g) == 1)
    m = u_f.merge(u_e, on=k)
    for r in m.itertuples():
        votes[(r.competition, r.home_e, r.home)] += 1; votes[(r.competition, r.away_e, r.away)] += 1
    best = {}
    for (lg, e, fdn), v in votes.most_common():
        if (lg, e) not in best and v >= 3:
            best[(lg, e)] = fdn
    return best


def attach(feats: pd.DataFrame, es: pd.DataFrame, mp: dict) -> pd.DataFrame:
    e = es.copy()
    e["home"] = [mp.get((lg, n)) for lg, n in zip(e["competition"], e["home_e"])]
    e["away"] = [mp.get((lg, n)) for lg, n in zip(e["competition"], e["away_e"])]
    e = e.dropna(subset=["home", "away"])
    cols = ["h_poss", "a_poss", "h_sa", "a_sa"]
    return feats[["date", "competition", "home", "away"]].merge(e[["date", "competition", "home", "away"] + cols],
                                                               on=["date", "competition", "home", "away"], how="left")[cols].set_axis(feats.index)


def poss_features(feats: pd.DataFrame, st: pd.DataFrame) -> pd.DataFrame:
    """poss_diff y sa_diff pre-partido (solo días anteriores), misma receta que los tiros. st: h_poss, a_poss, h_sa, a_sa."""
    d = pd.concat([feats[["date", "competition", "season", "home", "away"]], st], axis=1).reset_index(drop=True)
    ks = list(PRIOR); state, lg, out = {}, {}, []

    def get(key, season, L):
        x = state.get(key)
        if x is None:
            x = state[key] = {"s": season, **{k: [L[k], L[k]] for k in ks}}
        if x["s"] != season:
            for k in ks:
                x[k] = [0.5 * x[k][0] + 0.5 * L[k], 0.5 * x[k][1] + 0.5 * L[k]]
            x["s"] = season
        return x
    for _, day in d.groupby("date", sort=True):
        for r in day.itertuples():
            L = lg.setdefault(r.competition, dict(PRIOR))
            h, a = get((r.competition, r.home), r.season, L), get((r.competition, r.away), r.season, L)
            out.append({"idx": r.Index, **{f"{k}_diff": (h[k][0] - h[k][1]) - (a[k][0] - a[k][1]) for k in ks}})
        for r in day.itertuples():
            if any(pd.isna(getattr(r, c)) for c in ("h_poss", "a_poss", "h_sa", "a_sa")):
                continue
            L = lg[r.competition]
            for team, me, op in ((r.home, "h", "a"), (r.away, "a", "h")):
                x = get((r.competition, team), r.season, L)
                for k in ks:
                    for i, v in enumerate((getattr(r, f"{me}_{k}"), getattr(r, f"{op}_{k}"))):
                        x[k][i] = (1 - ALPHA) * x[k][i] + ALPHA * float(v)
            L["sa"] = 0.998 * L["sa"] + 0.002 * (r.h_sa + r.a_sa) / 2
    o = pd.DataFrame(out).set_index("idx").sort_index()
    return o[NEW].set_axis(feats.index)


def main():
    from sklearn.linear_model import LogisticRegression
    from kalshi_nba.backtest import paired_bootstrap
    from kalshi_intl.ligas import ece_top
    from .data import load_history
    from .engine import SoccerEngine
    from .estadisticas import _brier
    from .models import CLASSES, NUM_1X2, Soccer1X2
    hist = load_history(start_year=2015)
    feats = SoccerEngine().process(hist).reset_index(drop=True)
    es = load_espn()
    fd = feats[["date", "competition", "home", "away"]].copy()
    fd["hg"], fd["ag"] = feats["hs"].astype(float), feats["as_"].astype(float)
    mp = name_map(fd.dropna(subset=["hg"]), es)
    st = attach(feats, es, mp)
    feats[TIROS] = shot_features(feats, load_shots())
    feats[NEW] = poss_features(feats, st)
    sc = feats[feats["target"].notna()].copy()
    sc["y"] = sc["target"].map({c: i for i, c in enumerate(CLASSES)})
    cov = {s: round(float(st.loc[sc.index][sc["season"] == s]["h_poss"].notna().mean()), 3) for s in sorted(sc["season"].unique())}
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
    res = {"equipos_emparejados": len(mp), "cobertura_por_temporada": cov}
    for name, x in (("desarrollo", r[r["season"] <= DEV[1]]), ("confirmacion", r[r["season"] > DEV[1]])):
        y = x["y"].to_numpy(); L = {k: _ll(P(x, k), y) for k in variants}
        res[name] = {"n": int(len(x)),
                     "mejora_tiros_mas_pos_vs_tiros": paired_bootstrap(L["t"], L["v"], x["date"]),
                     "mejora_pos_vs_modelo": paired_bootstrap(L["b"], L["s"], x["date"]),
                     **{f"ll_{k}": round(float(L[k].mean()), 5) for k in variants},
                     **{f"ece_{k}": round(ece_top(P(x, k), y), 4) for k in variants},
                     **{f"brier_{k}": round(_brier(P(x, k), y), 4) for k in variants},
                     **{f"acierto_{k}": round(float((P(x, k).argmax(1) == y).mean()), 4) for k in variants}}
    if "--por-liga" in sys.argv:              # DESGLOSE_LIGAS.md: mismas predicciones, agrupadas por liga
        from kalshi_lineup.desglose import por_liga
        yy = r["y"].to_numpy(); cf = (r["season"] > DEV[1]).to_numpy(); dv = (r["season"] >= DEV[0]).to_numpy() & ~cf
        res["por_liga"] = por_liga(_ll(P(r, "t"), yy), _ll(P(r, "v"), yy), r["date"], r["competition"], dv, cf)
    c = res["confirmacion"]
    pasa = c["mejora_tiros_mas_pos_vs_tiros"]["ic95_inf"] > 0 and c["ece_v"] <= c["ece_t"] + 0.005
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
                             "casas_tiros_mas_pos": round(float(_ll(B, ye).mean()), 5), "mejora": paired_bootstrap(_ll(A, ye), _ll(B, ye), e["date"])}
    cc = r[r["season"] > DEV[1]].dropna(subset=["mkt_A", "mkt_D", "mkt_H"]); yc = cc["y"].to_numpy()
    res["brecha_confirmacion"] = {"n": int(len(cc)), "casas": round(float(_ll(P(cc, "mkt"), yc).mean()), 5),
                                  **{f"modelo_{k}": round(float(_ll(P(cc, k), yc).mean()), 5) for k in variants}}
    res["veredicto"] = {"frente_al_modelo_con_tiros": "PASA_SOLO_SOMBRA" if pasa else "NO_PASA",
                        "frente_a_casas": "APORTA" if res["frente_a_casas"]["mejora"]["ic95_inf"] > 0 else "NO_APORTA"}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/posesion.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    print(fetch()) if sys.argv[1:] == ["fetch"] else main()
