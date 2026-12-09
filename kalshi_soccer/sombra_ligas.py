"""Sombras prospectivas en las 5 grandes (SOMBRA_LIGAS_RESEARCH.md, IDEAS 27 y 28).

  elo_liga: Elo con K y ventaja de local propios de cada liga, puntuado solo en LaLiga, Ligue 1 y Serie A.
  posesion: posesión y pases que acaban en tiro encima de los tiros, solo en la Bundesliga.

Una vez al día registra los partidos del registro de producción que empiezan en las próximas 36 h (una fila por
partido y prueba, antes del inicio) y puntúa los jugados. Solo escribe predictions/ligas_shadow*.

  python -m kalshi_soccer.sombra_ligas
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

P = Path("predictions")
SHADOW, BOARD = "ligas_shadow.csv", "ligas_shadow_scoreboard.json"
HORIZON_H = 36
# Configuración elegida en desarrollo (ELO_LIGA_RESEARCH.md, reports/elo_liga.json -> eleccion). Fija.
ELO_CFG = {"Premier League": (15, 100), "La Liga": (10, 100), "Ligue 1": (10, 100), "Serie A": (15, 100),
           "Bundesliga": (20, 100)}
LIGAS = {"elo_liga": {"La Liga", "Ligue 1", "Serie A"}, "posesion": {"Bundesliga"}}
REGLA = {"elo_liga": "Proponer con n >= 300, IC95% inferior > 0 y ECE sin empeorar más de 0,005; ❌ con n >= 300 e IC95% superior < +0,002.",
         "posesion": "Proponer con n >= 200, IC95% inferior > 0 y ECE sin empeorar más de 0,005; ❌ con n >= 200 e IC95% superior < +0,002."}
KEY = ["competition", "date", "home", "away"]


def local_date(kick) -> pd.Series:
    """Fecha local europea del partido (football-data usa la fecha local)."""
    return pd.to_datetime(kick, utc=True).dt.tz_convert("Europe/Paris").dt.tz_localize(None).dt.normalize()


def upcoming(reg: pd.DataFrame, now, ligas, done=frozenset(), hours=HORIZON_H) -> pd.DataFrame:
    k = pd.to_datetime(reg["kickoff_utc"], utc=True)
    m = reg["competition"].isin(ligas) & (k > now) & (k <= now + pd.Timedelta(hours=hours)) \
        & ~reg["match_id"].astype(str).isin(done)
    return reg[m].drop_duplicates("match_id")


def _rows(eng, up: pd.DataFrame) -> pd.DataFrame:
    from .engine import season_code_for_date
    out = []
    for r in up.itertuples():
        season = season_code_for_date(pd.Timestamp(r.kickoff_utc))
        pre = eng.predict(r.competition, season, r.home, r.away)
        out.append({**pre, "match_id": str(r.match_id), "kickoff_utc": str(r.kickoff_utc), "competition": r.competition,
                    "season": season, "home": r.home, "away": r.away})
    o = pd.DataFrame(out)
    o["date"] = local_date(o["kickoff_utc"])
    return o


def elo_liga(hist: pd.DataFrame, up: pd.DataFrame) -> pd.DataFrame:
    """-> match_id, base_{A,D,H}, var_{A,D,H}."""
    from .engine import EngineConfig, SoccerEngine
    from .models import CLASSES, Soccer1X2
    eng0 = SoccerEngine()
    f0 = eng0.process(hist)
    pb = Soccer1X2().fit(f0[f0["target"].notna()]).predict_proba(_rows(eng0, up))
    engines, feats = {}, []
    for cfg in sorted(set(ELO_CFG.values())):
        e = SoccerEngine(replace(EngineConfig(), k=float(cfg[0]), home_elo=float(cfg[1])))
        f = e.process(hist)
        engines[cfg] = e
        feats.append(f[f["competition"].isin([lg for lg, c in ELO_CFG.items() if c == cfg])])
    combo = pd.concat(feats, ignore_index=True)
    model = Soccer1X2().fit(combo[combo["target"].notna()])
    rows = pd.concat([_rows(engines[ELO_CFG[lg]], up[up["competition"] == lg]) for lg in up["competition"].unique()],
                     ignore_index=True).set_index("match_id").loc[up["match_id"].astype(str)].reset_index()
    pv = model.predict_proba(rows)
    out = pd.DataFrame({"match_id": up["match_id"].astype(str).to_numpy()})
    for j, c in enumerate(CLASSES):
        out[f"base_{c}"], out[f"var_{c}"] = pb[:, j], pv[:, j]
    return out


def posesion(hist: pd.DataFrame, up: pd.DataFrame, fetch=True) -> pd.DataFrame:
    """Base = modelo + tiros; variante = + posesión. -> match_id, base_*, var_*."""
    from .engine import SoccerEngine
    from .models import CLASSES, NUM_1X2, Soccer1X2
    from .posesion import NEW, attach, fetch as fetch_espn, load_espn, name_map, poss_features
    from .tiros5 import EXTRA as TIROS, load_shots, shot_features
    if fetch:
        fetch_espn()
    eng = SoccerEngine()
    feats = eng.process(hist).reset_index(drop=True)
    rows = _rows(eng, up)
    es = load_espn()
    fd = feats[KEY].copy()
    fd["hg"], fd["ag"] = feats["hs"].astype(float), feats["as_"].astype(float)
    mp = name_map(fd.dropna(subset=["hg"]), es)
    allr = pd.concat([feats[["date", "competition", "season", "home", "away"]],
                      rows[["date", "competition", "season", "home", "away"]]], ignore_index=True)
    st = pd.concat([attach(feats, es, mp), pd.DataFrame(np.nan, index=range(len(rows)),
                                                        columns=["h_poss", "a_poss", "h_sa", "a_sa"])], ignore_index=True)
    sf = shot_features(allr, load_shots())
    pf = poss_features(allr, st)
    n = len(feats)
    feats[TIROS], feats[NEW] = sf.iloc[:n].to_numpy(), pf.iloc[:n].to_numpy()
    rows[TIROS], rows[NEW] = sf.iloc[n:].to_numpy(), pf.iloc[n:].to_numpy()
    tr = feats[feats["target"].notna()]
    pb = Soccer1X2(num_cols=NUM_1X2 + TIROS).fit(tr).predict_proba(rows)
    pv = Soccer1X2(num_cols=NUM_1X2 + TIROS + NEW).fit(tr).predict_proba(rows)
    out = pd.DataFrame({"match_id": rows["match_id"].to_numpy()})
    for j, c in enumerate(CLASSES):
        out[f"base_{c}"], out[f"var_{c}"] = pb[:, j], pv[:, j]
    return out


PRUEBAS = {"elo_liga": elo_liga, "posesion": posesion}


def score(sh: pd.DataFrame, hist: pd.DataFrame, bootstrap=2000) -> dict:
    """sh: filas de una prueba. hist: load_history (hs/as_ = marcador a 90 min en ligas)."""
    from kalshi_intl.ligas import ece_top
    from kalshi_nba.backtest import paired_bootstrap
    s = sh.copy()
    s["kick"] = pd.to_datetime(s["kickoff_utc"], utc=True, format="ISO8601")
    s = s[pd.to_datetime(s["created_utc"], utc=True, format="ISO8601") < s["kick"]].drop_duplicates("match_id", keep="first")
    s["date"] = local_date(s["kickoff_utc"])
    h = hist.dropna(subset=["hs", "as_"])[KEY + ["hs", "as_"]].copy()
    h["FTR"] = np.where(h["hs"] > h["as_"], "H", np.where(h["hs"] == h["as_"], "D", "A"))
    h["date"] = pd.to_datetime(h["date"]).dt.normalize()
    d = s.merge(h, on=KEY)
    if d.empty:
        return {"n": 0}
    y = d["FTR"].map({"A": 0, "D": 1, "H": 2}).to_numpy()
    M = lambda pre: d[[f"{pre}_{c}" for c in "ADH"]].to_numpy(float)
    ll = lambda pre: -np.log(np.clip(M(pre)[np.arange(len(d)), y], 1e-12, 1))
    lb, lv = ll("base"), ll("var")
    out = {"n": int(len(d)), "logloss_base": round(float(lb.mean()), 5), "logloss_variante": round(float(lv.mean()), 5),
           "acierto_base": round(float((M("base").argmax(1) == y).mean()), 4),
           "acierto_variante": round(float((M("var").argmax(1) == y).mean()), 4),
           "ece_base": round(ece_top(M("base"), y), 4), "ece_variante": round(ece_top(M("var"), y), 4),
           "por_liga": {lg: int(n) for lg, n in d["competition"].value_counts().items()}}
    if d["date"].nunique() > 1:
        out["mejora_logloss"] = paired_bootstrap(lb, lv, d["date"], B=bootstrap)
    return out


def main():
    from .data import load_history
    from .registry import REGISTRY
    now = pd.Timestamp.now(tz="UTC")
    reg = pd.read_csv(REGISTRY, dtype={"match_id": str})
    path = P / SHADOW
    old = pd.read_csv(path, dtype={"match_id": str}) if path.exists() else pd.DataFrame(columns=["prueba", "match_id"])
    hist = load_history(start_year=2015, verbose=False)
    new, board = [], {"status": "SHADOW_ONLY_PRODUCTION_UNCHANGED", "updated_utc": now.isoformat(), "pruebas": {}}
    for name, fn in PRUEBAS.items():
        done = frozenset(old.loc[old["prueba"] == name, "match_id"].astype(str))
        up = upcoming(reg, now, LIGAS[name], done)
        snap = pd.DataFrame()
        if len(up):
            try:
                snap = fn(hist, up)
            except Exception as ex:  # noqa: BLE001 - una prueba caída no detiene la otra
                print(f"AVISO sombra {name}:", type(ex).__name__, ex)
        if len(snap):
            info = up.assign(match_id=up["match_id"].astype(str))[["match_id", "kickoff_utc", "competition", "home", "away"]]
            snap = info.merge(snap, on="match_id").assign(prueba=name, created_utc=now.isoformat())
            snap[[c for c in snap if c.startswith(("base_", "var_"))]] = snap[[c for c in snap if c.startswith(("base_", "var_"))]].round(5)
            new.append(snap)
        mine = pd.concat([old[old["prueba"] == name], snap], ignore_index=True) if len(snap) else old[old["prueba"] == name]
        board["pruebas"][name] = {"ligas": sorted(LIGAS[name]), "regla": REGLA[name], "nuevas_filas": int(len(snap)),
                                  "resultado": score(mine, hist) if len(mine) else {"n": 0}}
    if new:
        P.mkdir(exist_ok=True)
        cols = ["prueba", "match_id", "kickoff_utc", "created_utc", "competition", "home", "away"] + \
            [f"{p}_{c}" for p in ("base", "var") for c in "ADH"]
        pd.concat([old] + new, ignore_index=True).reindex(columns=cols).to_csv(path, index=False)
    (P / BOARD).write_text(json.dumps(board, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(json.dumps(board, ensure_ascii=False))


if __name__ == "__main__":
    main()
