"""NBA: motivación de final de temporada (NBA_MOTIVACION_RESEARCH.md, issue #105).
python -m kalshi_lineup.nba_motivacion  -> reports/nba_motivacion.json"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

EAST = {1, 2, 4, 5, 8, 11, 14, 15, 17, 18, 19, 20, 27, 28, 30}
COLS = ["elim_diff", "clinch_diff"]
D_COLS = ["lineup_gs", "abs_gs"]
DEV_LAST = 2024


def season_games(reg: pd.DataFrame) -> dict:
    """(temporada, equipo) -> partidos de temporada regular de ese año."""
    out = {}
    for s, g in reg.groupby("season_year"):
        teams = set(g["home_id"].astype(int)) | set(g["away_id"].astype(int))
        if s == 2020:
            fin = g[g["status"] == "STATUS_FINAL"]
            cnt = pd.concat([fin["home_id"], fin["away_id"]]).astype(int).value_counts()
            out.update({(s, t): int(cnt.get(t, 0)) for t in teams})
        else:
            out.update({(s, t): (72 if s == 2021 else 82) for t in teams})
    return out


def flags(w: dict, played: dict, total: dict, season: int, teams: list) -> dict:
    """equipo -> (eliminado, clasificado) con la clasificación actual (sin desempates)."""
    n_spots = 10 if season >= 2021 else 8
    res = {}
    for t in teams:
        conf = [u for u in teams if (u in EAST) == (t in EAST) and u != t]
        maxw = w[t] + total[(season, t)] - played[t]
        elim = sum(1 for u in conf if w[u] > maxw) >= n_spots
        clinch = sum(1 for u in conf if w[u] + total[(season, u)] - played[u] >= w[t]) <= 5
        res[t] = (int(elim), int(clinch))
    return res


def motivation(games: pd.DataFrame) -> pd.DataFrame:
    """event_id, elim_diff, clinch_diff (solo con partidos de días anteriores; 0 fuera de la temporada regular)."""
    g = games.copy()
    g["h"], g["a"] = g["home_id"].astype(int), g["away_id"].astype(int)
    reg = g[g["season_type"] == 2]
    total = season_games(reg)
    rows = []
    for s, gs in g.sort_values("date").groupby("season_year", sort=True):
        teams = sorted(set(reg.loc[reg["season_year"] == s, "h"]) | set(reg.loc[reg["season_year"] == s, "a"]))
        w, played = defaultdict(int), defaultdict(int)
        for _, day in gs.groupby("date", sort=True):
            fl = flags(w, played, total, s, teams) if teams else {}
            for r in day.itertuples():
                if r.season_type == 2 and r.h in fl and r.a in fl:
                    rows.append({"event_id": str(r.event_id), "elim_diff": fl[r.h][0] - fl[r.a][0], "clinch_diff": fl[r.h][1] - fl[r.a][1],
                                 "any_stake": int(max(fl[r.h] + fl[r.a]) > 0)})
                else:
                    rows.append({"event_id": str(r.event_id), "elim_diff": 0, "clinch_diff": 0, "any_stake": 0})
            for r in day.itertuples():
                if r.season_type == 2 and r.status == "STATUS_FINAL" and pd.notna(r.hs) and pd.notna(r.as_):
                    played[r.h] += 1; played[r.a] += 1
                    w[r.h if r.hs > r.as_ else r.a] += 1
    return pd.DataFrame(rows)


def main():
    from kalshi_nba.backtest import logloss, paired_bootstrap
    from kalshi_nba.data import load_league
    from kalshi_nba.engine import CONFIGS, LEAGUE_FEATURES, NBAEngine
    from .box import load_boxes
    from .evaluate import compare, market_plus_lineup, metrics, run_variants
    from .ratings import LineupRater
    games = load_league("nba", first_season=2016)
    final = games[games["status"] == "STATUS_FINAL"]
    boxes = load_boxes(final["event_id"], cache_dir="data/nba/box", workers=8)
    feats = NBAEngine(CONFIGS["nba"]).process(games)
    feats["event_id"] = feats["event_id"].astype(str)
    feats = feats.merge(LineupRater().process(games, boxes), on="event_id", how="left")
    mot = motivation(games)
    feats = feats.merge(mot, on="event_id", how="left")
    for c in COLS + ["any_stake"]:
        feats[c] = feats[c].fillna(0)
    base = LEAGUE_FEATURES["nba"] + D_COLS
    oos = run_variants(feats, base, first_test=2019, min_train=2000, variants={"M": COLS})
    oos = oos.merge(feats[["event_id", "any_stake"]], on="event_id", how="left")
    res = {"partidos_con_algo_decidido": int(feats["any_stake"].sum())}
    for name, x in (("desarrollo", oos[oos["season_year"] <= DEV_LAST]), ("confirmacion", oos[oos["season_year"] > DEV_LAST])):
        res[name] = compare(x, "p_M")
        s = x[x["any_stake"] == 1]
        y = s["home_win"].to_numpy()
        res[name]["solo_con_algo_decidido"] = {"n": int(len(s)), **({"mejora": paired_bootstrap(logloss(s["p_base"], y), logloss(s["p_M"], y), s["date"])} if len(s) > 30 else {})}
    c = res["confirmacion"]
    pasa = (c["mejora_logloss"]["ic95_inf"] > 0 and c["variante"]["brier"] <= c["base"]["brier"]
            and c["variante"]["ece"] <= c["base"]["ece"] + 0.005)
    conf = oos[(oos["season_year"] > DEV_LAST) & oos["p_mkt"].notna()]
    y = conf["home_win"].to_numpy()
    res["brecha_confirmacion"] = {"n": int(len(conf)), "mercado": round(float(logloss(conf["p_mkt"], y).mean()), 5),
                                  "base_con_alineacion": round(float(logloss(conf["p_base"], y).mean()), 5),
                                  "con_motivacion": round(float(logloss(conf["p_M"], y).mean()), 5)}
    mk = market_plus_lineup(oos, feats, COLS)
    if not mk.empty:
        mc = mk[mk["season_year"] > DEV_LAST]; ym = mc["home_win"].to_numpy()
        res["mercado_mas_motivacion"] = {"recal": metrics(mc["p_mkt_recal"], ym), "con_motivacion": metrics(mc["p_mkt_lineup"], ym),
                                         "mejora": paired_bootstrap(logloss(mc["p_mkt_recal"], ym), logloss(mc["p_mkt_lineup"], ym), mc["date"])}
    res["veredicto"] = "PASA_SOLO_SOMBRA" if pasa else "NO_PASA"
    Path("reports").mkdir(exist_ok=True)
    Path("reports/nba_motivacion.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
