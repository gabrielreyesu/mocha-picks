"""NFL: eficiencia por jugada de nflverse (NFL_EPA_RESEARCH.md).

  python -m kalshi_lineup.nfl_epa descargar   # baja jugada a jugada 2015-hoy y el calendario a data/nflverse/
  python -m kalshi_lineup.nfl_epa             # evaluación pre-registrada -> reports/nfl_epa.json
  python -m kalshi_lineup.nfl_epa pagina      # métricas actuales de los próximos partidos -> predictions/nfl_epa.json

Datos abiertos de nflverse (github.com/nflverse). Sin fugas: cada partido usa solo partidos de días anteriores.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import requests

DIR = Path("data/nflverse")
PBP_URL = "https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{y}.csv.gz"
GAMES_URL = "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"
COLS = ["game_id", "season", "posteam", "defteam", "epa", "success", "cpoe", "pass", "rush", "qb_dropback", "sack", "qb_hit",
        "interception", "fumble_lost"]
HALF = 6.0
ALPHA = 1 - 0.5 ** (1 / HALF)
PRIOR_W = 0.5
KEYS = ("o_epa", "d_epa", "o_sr", "d_sr", "cpoe", "to_c", "to_f", "press")
VARIANTS = {"A_epa": ["epa_diff"], "B_epa_exito": ["epa_diff", "sr_diff"],
            "C_todo": ["epa_diff", "sr_diff", "cpoe_diff", "to_diff", "press_diff"]}


def download(first: int = 2015, last: int | None = None, force_recent: bool = True):
    last = last or pd.Timestamp.now().year
    DIR.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    for y in range(first, last + 1):
        p = DIR / f"pbp_{y}.csv.gz"
        if p.exists() and not (force_recent and y >= last - 1):
            continue
        r = s.get(PBP_URL.format(y=y), timeout=300)
        if r.status_code == 200:
            p.write_bytes(r.content)
    r = s.get(GAMES_URL, timeout=120)
    if r.status_code == 200:
        (DIR / "games.csv").write_bytes(r.content)


def team_games(first: int = 2015) -> pd.DataFrame:
    """Una fila por partido y equipo atacante con sus totales (solo jugadas de pase o carrera con EPA)."""
    parts = []
    for p in sorted(DIR.glob("pbp_*.csv.gz")):
        if int(p.stem.split("_")[1].split(".")[0]) < first:
            continue
        d = pd.read_csv(p, usecols=COLS, low_memory=False)
        d = d[((d["pass"] == 1) | (d["rush"] == 1)) & d["epa"].notna() & d["posteam"].notna()]
        d["cp_n"] = d["cpoe"].notna().astype(int)
        d["to"] = d["interception"].fillna(0) + d["fumble_lost"].fillna(0)
        d["pr"] = d["sack"].fillna(0) + d["qb_hit"].fillna(0)
        parts.append(d.groupby(["game_id", "posteam", "defteam"]).agg(
            plays=("epa", "size"), epa=("epa", "sum"), succ=("success", "sum"), cpoe=("cpoe", "sum"), cp_n=("cp_n", "sum"),
            to=("to", "sum"), db=("qb_dropback", "sum"), pr=("pr", "sum")).reset_index())
    return pd.concat(parts, ignore_index=True)


def espn_map() -> dict:
    g = pd.read_csv(DIR / "games.csv", usecols=["game_id", "espn", "home_team", "away_team"], low_memory=False).dropna(subset=["espn"])
    return {str(int(e)): (gid, h, a) for gid, e, h, a in zip(g["game_id"], g["espn"], g["home_team"], g["away_team"])}


class EPARater:
    """Promedio exponencial por equipo (nflverse usa abreviaturas: el equipo es la abreviatura de cada partido)."""

    def __init__(self):
        self.s, self.season = {}, {}
        self.lg = {"o_epa": 0.0, "d_epa": 0.0, "o_sr": 0.44, "d_sr": 0.44, "cpoe": 0.0, "to_c": 1.3, "to_f": 1.3, "press": 0.2}

    def _get(self, t, season):
        if self.season.get(t) != season:
            if t in self.s:
                self.s[t] = {k: PRIOR_W * v + (1 - PRIOR_W) * self.lg[k] for k, v in self.s[t].items()}
            self.season[t] = season
        return self.s.get(t, dict(self.lg))

    def process(self, games: pd.DataFrame, tg: pd.DataFrame, emap: dict) -> pd.DataFrame:
        by = {(r.game_id, r.posteam): r for r in tg.itertuples()}
        d = games[["event_id", "date", "season_year"]].assign(event_id=games["event_id"].astype(str))
        rows = []
        for date, day in d.sort_values("date").groupby("date", sort=True):
            todo = []
            for r in day.itertuples():
                m = emap.get(r.event_id)
                if not m:
                    continue
                gid, h, a = m
                H, A = self._get(h, r.season_year), self._get(a, r.season_year)
                rows.append({"event_id": r.event_id,
                             "epa_diff": (H["o_epa"] - H["d_epa"]) - (A["o_epa"] - A["d_epa"]),
                             "sr_diff": (H["o_sr"] - H["d_sr"]) - (A["o_sr"] - A["d_sr"]),
                             "cpoe_diff": H["cpoe"] - A["cpoe"],
                             "to_diff": (H["to_f"] - H["to_c"]) - (A["to_f"] - A["to_c"]),
                             "press_diff": H["press"] - A["press"]})
                todo.append((gid, h, a, r.season_year))
            for gid, h, a, season in todo:                      # se incorporan DESPUÉS de todo el día
                oh, oa = by.get((gid, h)), by.get((gid, a))
                if oh is None or oa is None or oh.plays < 20 or oa.plays < 20:
                    continue
                for t, me, op in ((h, oh, oa), (a, oa, oh)):
                    x = self._get(t, season)
                    obs = {"o_epa": me.epa / me.plays, "d_epa": op.epa / op.plays, "o_sr": me.succ / me.plays, "d_sr": op.succ / op.plays,
                           "to_c": me.to, "to_f": op.to, "press": op.pr / max(op.db, 1)}
                    if me.cp_n >= 5:
                        obs["cpoe"] = me.cpoe / me.cp_n
                    self.s[t] = {k: (1 - ALPHA) * x[k] + ALPHA * obs[k] if k in obs else x[k] for k in KEYS}
                    for k, v in obs.items():
                        self.lg[k] = 0.995 * self.lg[k] + 0.005 * v
        return pd.DataFrame(rows)


def main():
    from kalshi_nba.data import load_league
    from kalshi_nba.engine import CONFIGS, LEAGUE_FEATURES, NBAEngine
    from .evaluate import decide, render, run_variants
    games = load_league("nfl", first_season=2015, verbose=False)
    tg, emap = team_games(2015), espn_map()
    feats = NBAEngine(CONFIGS["nfl"]).process(games)
    feats["event_id"] = feats["event_id"].astype(str)
    feats = feats.merge(EPARater().process(games, tg, emap), on="event_id", how="left")
    extra = sorted({c for v in VARIANTS.values() for c in v})
    final = feats["event_id"].isin(games.loc[games["status"] == "STATUS_FINAL", "event_id"].astype(str))
    cov = {"partidos_finales": int(final.sum()), "con_variables": int(feats.loc[final, "epa_diff"].notna().sum())}
    feats[extra] = feats[extra].fillna(0.0)
    oos = run_variants(feats, LEAGUE_FEATURES["nfl"], first_test=2019, min_train=1000, variants=VARIANTS)
    res = decide(oos, feats, variants=VARIANTS, dev_last=2023)
    txt = render(res, cov, title="NFL — EFICIENCIA POR JUGADA (nflverse)")
    Path("reports").mkdir(exist_ok=True)
    Path("reports/nfl_epa.json").write_text(json.dumps({**res, "cobertura": cov}, indent=1, ensure_ascii=False, default=str))
    print(txt)


SHOW = ("o_epa", "d_epa", "o_sr", "d_sr", "cpoe", "press", "to_c", "to_f")
LOWER_BETTER = {"d_epa", "d_sr", "to_c"}


def for_page(now=None, days: int = 8, out: Path = Path("predictions/nfl_epa.json")) -> int:
    """Métricas por jugada de cada equipo (promedio exponencial hasta hoy) para los próximos partidos de NFL, con el
    puesto en la liga (1 = mejor). Descriptivo: NO entra en el pick (NFL_EPA_RESEARCH.md: no concluyente)."""
    from kalshi_nba.data import current_season, load_league
    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC"))
    season = current_season("nfl")
    download(first=season - 1, last=season, force_recent=True)
    games = load_league("nfl", first_season=season - 1, verbose=False, with_odds=False)
    r = EPARater()
    r.process(games[games["status"] == "STATUS_FINAL"], team_games(season - 1), espn_map())
    cur = {t: v for t, v in r.s.items() if r.season.get(t) == max(r.season.values())}
    rank = {k: {t: i + 1 for i, t in enumerate(sorted(cur, key=lambda t: cur[t][k], reverse=k not in LOWER_BETTER))} for k in SHOW}
    emap = espn_map()
    kick = pd.to_datetime(games["kickoff_utc"], utc=True)
    up = games[(games["status"] != "STATUS_FINAL") & (kick >= now - pd.Timedelta(hours=6)) & (kick <= now + pd.Timedelta(days=days))]
    res = {}
    for e in up["event_id"].astype(str):
        m = emap.get(e)
        if not m or m[1] not in cur or m[2] not in cur:
            continue
        res[e] = {side: {**{k: round(float(cur[t][k]), 3) for k in SHOW}, "rk": {k: rank[k][t] for k in SHOW}}
                  for side, t in (("h", m[1]), ("a", m[2]))}
    out.write_text(json.dumps({"updated_utc": now.isoformat(), "n_equipos": len(cur), "games": res}, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"nfl_epa.json: {len(res)} partidos")
    return len(res)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "descargar":
        download()
    elif len(sys.argv) > 1 and sys.argv[1] == "pagina":
        for_page()
    else:
        main()
