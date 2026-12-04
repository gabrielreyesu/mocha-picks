"""Evaluación prospectiva de la sombra de tiros del grupo `ligas` (TIROS_RESEARCH.md, issue #135).

  python -m kalshi_intl.sombra_tiros      # -> reports/sombra_tiros.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

P = Path("predictions")
CONMEBOL = {"conmebol.libertadores", "conmebol.sudamericana"}


def last_pre(snap: pd.DataFrame) -> pd.DataFrame:
    """Última foto anterior al inicio con sombra y modelo, por partido."""
    s = snap.copy()
    s["_s"], s["_k"] = pd.to_datetime(s["snapshot_utc"], utc=True, format="ISO8601"), pd.to_datetime(s["kickoff_utc"], utc=True, format="ISO8601")
    s = s[(s["_s"] < s["_k"]) & s[["s_H", "s_D", "s_A", "p_H", "p_D", "p_A"]].notna().all(axis=1)]
    return s.sort_values("_s").drop_duplicates("event_id", keep="last")


def _ll(P3, y):
    P3 = np.asarray(P3, float); P3 = P3 / P3.sum(1, keepdims=True)
    return -np.log(np.clip(P3[np.arange(len(y)), y], 1e-12, 1))


def evaluate(s: pd.DataFrame, outcomes: pd.DataFrame) -> dict:
    from kalshi_nba.backtest import paired_bootstrap
    from .ligas import ece_top
    d = s.merge(outcomes.assign(event_id=outcomes["event_id"].astype(str)), on="event_id", how="inner")
    d["y"] = d["result"].map({"H": 0, "D": 1, "A": 2})
    d = d.dropna(subset=["y"])
    y = d["y"].astype(int).to_numpy()

    def block(x):
        yy = x["y"].astype(int).to_numpy()
        M, S = x[["p_H", "p_D", "p_A"]].to_numpy(float), x[["s_H", "s_D", "s_A"]].to_numpy(float)
        lm, ls = _ll(M, yy), _ll(S, yy)
        out = {"n": int(len(x)), "ll_modelo": round(float(lm.mean()), 5), "ll_sombra": round(float(ls.mean()), 5),
               "mejora": paired_bootstrap(lm, ls, x["_k"].dt.date.to_numpy()),
               "ece_modelo": round(ece_top(M, yy), 4), "ece_sombra": round(ece_top(S, yy), 4),
               "acierto_modelo": round(float((M.argmax(1) == yy).mean()), 4), "acierto_sombra": round(float((S.argmax(1) == yy).mean()), 4)}
        mk = x[["mkt_H", "mkt_D", "mkt_A"]].notna().all(axis=1) if "mkt_H" in x else pd.Series(False, index=x.index)
        if mk.sum() >= 30:
            z = x[mk]; yz = z["y"].astype(int).to_numpy()
            lk = _ll(z[["mkt_H", "mkt_D", "mkt_A"]].to_numpy(float), yz)
            out["brecha"] = {"n": int(mk.sum()), "casas": round(float(lk.mean()), 5),
                             "modelo": round(float(_ll(z[["p_H", "p_D", "p_A"]].to_numpy(float), yz).mean() - lk.mean()), 5),
                             "sombra": round(float(_ll(z[["s_H", "s_D", "s_A"]].to_numpy(float), yz).mean() - lk.mean()), 5)}
        return out
    res = {"todos": block(d), "sin_conmebol": block(d[~d["code"].isin(CONMEBOL)]) if "code" in d else None,
           "por_competicion": {c: {"n": int(len(x)), "mejora_media": round(float((_ll(x[["p_H", "p_D", "p_A"]].to_numpy(float), x["y"].astype(int).to_numpy())
                                                                                   - _ll(x[["s_H", "s_D", "s_A"]].to_numpy(float), x["y"].astype(int).to_numpy())).mean()), 4)}
                               for c, x in d.groupby("competicion") if len(x) >= 15}}
    t = res["todos"]
    res["pasa_regla"] = bool(t["n"] >= 300 and t["mejora"]["ic95_inf"] > 0)
    return res


def main():
    from kalshi_external.outcomes import outcomes_from_games
    from .data import load_group
    snap = pd.read_csv(P / "intl_kalshi_snapshots.csv", dtype={"event_id": str}, low_memory=False)
    snap = snap[snap["grupo"] == "ligas"] if "grupo" in snap else snap
    s = last_pre(snap)
    y = pd.Timestamp.now().year - 1
    out = outcomes_from_games(load_group("ligas", first_year=y, verbose=False), "club")
    res = evaluate(s, out)
    Path("reports").mkdir(exist_ok=True)
    Path("reports/sombra_tiros.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
