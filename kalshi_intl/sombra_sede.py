"""Sombra prospectiva de la sede: viaje en copas europeas y altitud en copas CONMEBOL.

Protocolos: VIAJES_FUTBOL_RESEARCH.md y ALTITUD_RESEARCH.md («Sombra prospectiva…»). Una vez al día:
  1. para cada prueba, registra los partidos objetivo que empiezan en las próximas 36 h y aún no están en el registro:
     p_base (modelo del grupo) y p_variante (+ las variables de la prueba), entrenados con todo lo terminado;
  2. puntúa los partidos jugados (1X2 a 90 min; prórroga y penales = empate).
Solo escribe predictions/sede_shadow.csv y predictions/sede_shadow_scoreboard.json. NO cambia el registro ni la página.

  python -m kalshi_intl.sombra_sede
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

P = Path("predictions")
SHADOW, BOARD = "sede_shadow.csv", "sede_shadow_scoreboard.json"
REGULAR = {"STATUS_FULL_TIME", "STATUS_FINAL"}
ET = {"STATUS_FINAL_AET", "STATUS_FINAL_PEN"}
HORIZON_H = 36
REGLA = ("Proponer al dueño solo con n >= 200, IC95% inferior de la mejora > 0 y ECE sin empeorar más de 0,005; "
         "descartar con n >= 200 e IC95% superior < +0,002; si no, seguir registrando.")


def _viaje(g):
    from .sede import home_countries
    from .viajes import features
    return features(g, home_countries(g))


def _altitud(g):
    from .altitud import features
    return features(g)[["event_id", "altitud"]]


PRUEBAS = {
    "viaje": {"grp": "clubes", "codes": None, "feats": ["viaje", "husos"], "fx": _viaje},
    "altitud": {"grp": "ligas", "codes": {"conmebol.libertadores", "conmebol.sudamericana"}, "feats": ["altitud"],
                "fx": _altitud},
}


def upcoming(g: pd.DataFrame, now, codes=None, done=frozenset(), hours=HORIZON_H) -> pd.DataFrame:
    """Partidos objetivo programados que empiezan en (now, now + hours] y no están ya registrados."""
    sel = g["target"] if codes is None else g["code"].isin(codes)
    return g[sel & ~g["final"] & (g["status"] == "STATUS_SCHEDULED") & (g["kick"] > now)
             & (g["kick"] <= now + pd.Timedelta(hours=hours)) & ~g["event_id"].astype(str).isin(done)]


def snapshot(now, prueba: str, g: pd.DataFrame, done=frozenset()) -> pd.DataFrame:
    from .model import CONFIGS, GROUP_FEATURES, IntlEngine, IntlModel
    cfg = PRUEBAS[prueba]
    g = g.copy()
    g["event_id"] = g["event_id"].astype(str)
    up = upcoming(g, now, cfg["codes"], done)
    if up.empty:
        return pd.DataFrame()
    fx = cfg["fx"](g)
    fx["event_id"] = fx["event_id"].astype(str)
    f = IntlEngine(CONFIGS[cfg["grp"]]).process(g)
    f["event_id"] = f["event_id"].astype(str)
    f = f.merge(fx, on="event_id", how="left")
    f[cfg["feats"]] = f[cfg["feats"]].fillna(0.0)
    target = f[f["event_id"].isin(set(up["event_id"]))]
    train = f[f["final"]]
    base = GROUP_FEATURES[cfg["grp"]]
    pb = IntlModel(base).fit(train).predict(target)
    pv = IntlModel(base + cfg["feats"]).fit(train).predict(target)
    out = pd.DataFrame({"prueba": prueba, "snapshot_utc": now.isoformat(), "event_id": target["event_id"].to_numpy(),
                        "kickoff_utc": target["kick"].dt.strftime("%Y-%m-%dT%H:%M:%SZ").to_numpy(),
                        "competicion": target["code"].to_numpy(), "home": target["home"].to_numpy(),
                        "away": target["away"].to_numpy(),
                        **{f"base_{c}": pb[f"p_{c}"].round(5).to_numpy() for c in "HDA"},
                        **{f"var_{c}": pv[f"p_{c}"].round(5).to_numpy() for c in "HDA"},
                        "variables": json_col(target[cfg["feats"]])})
    return out


def json_col(x: pd.DataFrame) -> list:
    return [json.dumps({k: round(float(v), 4) for k, v in r.items()}) for r in x.to_dict("records")]


def score(shadow: pd.DataFrame, g: pd.DataFrame, bootstrap=2000) -> dict:
    from kalshi_nba.backtest import paired_bootstrap
    from .ligas import ece_top
    s = shadow.copy()
    s["snapshot_utc"] = pd.to_datetime(s["snapshot_utc"], utc=True, format="ISO8601")
    s["kick"] = pd.to_datetime(s["kickoff_utc"], utc=True, format="ISO8601")
    s = s[s["snapshot_utc"] < s["kick"]].sort_values("snapshot_utc").drop_duplicates("event_id", keep="first")
    res = g[g["final"] & g["status"].isin(REGULAR | ET)][["event_id", "hs", "as_", "status"]].copy()
    res["event_id"] = res["event_id"].astype(str)
    d = s.assign(event_id=s["event_id"].astype(str)).merge(res, on="event_id")
    if d.empty:
        return {"n": 0}
    y = np.where(d["status"].isin(ET), 1, np.where(d["hs"] > d["as_"], 0, np.where(d["hs"] == d["as_"], 1, 2)))
    M = lambda pre: d[[f"{pre}_{c}" for c in "HDA"]].to_numpy(float)
    ll = lambda pre: -np.log(np.clip(M(pre)[np.arange(len(d)), y], 1e-12, 1))
    lb, lv = ll("base"), ll("var")
    out = {"n": int(len(d)), "logloss_base": round(float(lb.mean()), 5), "logloss_variante": round(float(lv.mean()), 5),
           "acierto_base": round(float((M("base").argmax(1) == y).mean()), 4),
           "acierto_variante": round(float((M("var").argmax(1) == y).mean()), 4),
           "ece_base": round(ece_top(M("base"), y), 4), "ece_variante": round(ece_top(M("var"), y), 4)}
    if d["kick"].dt.normalize().nunique() > 1:
        out["mejora_logloss"] = paired_bootstrap(lb, lv, d["kick"].dt.normalize(), B=bootstrap)
    return out


def main():
    from .sede import with_sede
    now = pd.Timestamp.now(tz="UTC")
    path = P / SHADOW
    old = pd.read_csv(path, dtype={"event_id": str}) if path.exists() else pd.DataFrame(columns=["prueba", "event_id"])
    new, board = [], {"status": "SHADOW_ONLY_PRODUCTION_UNCHANGED", "updated_utc": now.isoformat(), "regla": REGLA,
                      "pruebas": {}}
    groups = {}
    for name, cfg in PRUEBAS.items():
        if cfg["grp"] not in groups:
            groups[cfg["grp"]] = with_sede(cfg["grp"])
        g = groups[cfg["grp"]]
        done = frozenset(old.loc[old["prueba"] == name, "event_id"].astype(str))
        snap = snapshot(now, name, g, done)
        if len(snap):
            new.append(snap)
        mine = pd.concat([old[old["prueba"] == name], snap], ignore_index=True) if len(snap) else old[old["prueba"] == name]
        board["pruebas"][name] = {"nuevas_filas": int(len(snap)),
                                  "resultado": score(mine, g) if len(mine) else {"n": 0}}
    if new:
        P.mkdir(exist_ok=True)
        pd.concat([old] + new, ignore_index=True).to_csv(path, index=False)
    (P / BOARD).write_text(json.dumps(board, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(json.dumps(board, ensure_ascii=False))


if __name__ == "__main__":
    main()
