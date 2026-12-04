"""Sede real de cada partido (SEDE_RESEARCH.md, issue #138).

ESPN no envía `neutralSite` en fútbol, pero sí el país de la sede. Aquí:
  1. se descarga el país (y la ciudad) de la sede de cada partido, con caché propia en data/intl_venue/;
  2. se deduce el país habitual de cada equipo (el más frecuente en sus partidos como local);
  3. se calcula la sede: +1 si el local juega en su país, −1 si el que juega en su país es el visitante, 0 si ninguno.

  python -m kalshi_intl.sede cobertura      # descarga y cuenta cobertura (no evalúa nada)
  python -m kalshi_intl.sede                # evaluación pre-registrada -> reports/sede.json
"""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from .data import GROUPS, SB, months

VENUE_CACHE = Path("data/intl_venue")
MIN_HOME = 3                    # partidos como local con sede conocida para fijar el país habitual de un equipo
ALIAS = {"USA": "United States", "China PR": "China", "Bosnia and Herzegovina": "Bosnia-Herzegovina",
         "Cape Verde Islands": "Cape Verde", "Comoros Islands": "Comoros", "Macao": "Macau", "St Kitts and Nevis": "St. Kitts and Nevis",
         "St Lucia": "St. Lucia", "Korea Republic": "South Korea"}     # país de sede -> como ESPN escribe la selección
_S = requests.Session()


def _venue(e: dict) -> dict:
    c = (e.get("competitions") or [{}])[0]
    a = (c.get("venue") or e.get("venue") or {}).get("address") or {}
    return {"country": (a.get("country") or "").strip(), "city": (a.get("city") or "").strip()}


def fetch_venues(code: str, ym: str, cache: Path = VENUE_CACHE, today: date | None = None) -> dict:
    """{event_id: {"country", "city"}} de un mes. Los meses cerrados se guardan para siempre."""
    t = today or date.today()
    p = cache / code / f"{ym}.json"
    closed = (int(ym[:4]), int(ym[4:])) < ((t.year, t.month - 1) if t.month > 1 else (t.year - 1, 12))
    if p.exists() and closed:
        return json.loads(p.read_text())
    for i in range(5):
        try:
            r = _S.get(SB.format(code=code), params={"dates": ym, "limit": 1000}, timeout=40)
        except requests.RequestException:
            time.sleep(1.5 * (i + 1)); continue
        if r.status_code == 200:
            out = {str(e["id"]): _venue(e) for e in r.json().get("events", [])}
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(out))
            return out
        if r.status_code in (400, 404):
            return {}
        time.sleep(1.5 * (i + 1))
    return json.loads(p.read_text()) if p.exists() else {}


def load_venues(g: pd.DataFrame, codes, first_year: int, workers: int = 6) -> pd.DataFrame:
    jobs = [(c, ym) for c in codes for ym in months(first_year)]
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(lambda j: fetch_venues(*j), jobs))
    v = {k: x for d in res for k, x in d.items()}
    country = lambda e: (lambda c: ALIAS.get(c, c))((v.get(e) or {}).get("country", ""))
    return pd.DataFrame({"event_id": g["event_id"].astype(str),
                         "venue_country": g["event_id"].astype(str).map(country),
                         "venue_city": g["event_id"].astype(str).map(lambda e: (v.get(e) or {}).get("city", ""))})


def home_countries(g: pd.DataFrame, min_home: int = MIN_HOME, national: bool = False) -> dict:
    """País habitual de cada equipo: el país de sede más frecuente en sus partidos como local (≥ min_home con sede).
    Selecciones (`national`): su propio nombre si aparece como país de sede. Es un dato fijo del equipo (dónde está
    su estadio), no un resultado; se calcula con todos los partidos."""
    x = g[g["venue_country"] != ""]
    out = {}
    for tid, s in x.groupby("home_id")["venue_country"]:
        if len(s) >= min_home:
            out[tid] = s.value_counts().index[0]
    if national:
        countries = set(x["venue_country"])
        names = pd.concat([g[["home_id", "home"]].set_axis(["id", "name"], axis=1), g[["away_id", "away"]].set_axis(["id", "name"], axis=1)])
        for tid, name in names.drop_duplicates("id").itertuples(index=False):
            if name in countries:
                out[tid] = name
    return out


def sede(g: pd.DataFrame, hc: dict) -> pd.Series:
    """+1 local en su país, −1 visitante en su país, 0 ninguno. Sin sede o sin país habitual del local: +1 (lo de hoy)."""
    vc = g["venue_country"].to_numpy(object)
    h = g["home_id"].map(hc).to_numpy(object)
    a = g["away_id"].map(hc).to_numpy(object)
    out = np.ones(len(g), int)
    known = (vc != "") & pd.notna(h)
    for i in np.where(known)[0]:
        if vc[i] == h[i]:
            out[i] = 1
        elif pd.notna(a[i]) and vc[i] == a[i]:
            out[i] = -1
        else:
            out[i] = 0
    return pd.Series(out, index=g.index)


def with_sede(grp: str) -> pd.DataFrame:
    from .data import load_group
    G = GROUPS[grp]
    g = load_group(grp, verbose=False)
    codes = list(G["target"]) + G["feed"]
    g = g.merge(load_venues(g, codes, G.get("first_year", 2016)), on="event_id", how="left").fillna({"venue_country": "", "venue_city": ""})
    g["sede"] = sede(g, home_countries(g, national=grp == "selecciones"))
    return g


def coverage(grp: str) -> dict:
    g = with_sede(grp)
    hc = home_countries(g, national=grp == "selecciones")
    t = g[g["target"]]
    return {"partidos": int(len(g)), "con_sede": round(float((g["venue_country"] != "").mean()), 3),
            "objetivo": int(len(t)), "objetivo_con_sede": round(float((t["venue_country"] != "").mean()), 3),
            "equipos_con_pais": len(hc), "equipos": int(len(set(g["home_id"]) | set(g["away_id"]))),
            "sede_objetivo": {str(k): int(v) for k, v in t["sede"].value_counts().items()},
            "sede_por_competicion": {c: {str(k): int(v) for k, v in x["sede"].value_counts().items()} for c, x in t.groupby("competicion")}}


def _engine(grp):
    from .model import CONFIGS, IntlEngine

    class SedeEngine(IntlEngine):
        """Igual que producción, pero la columna `neutral` trae la sede (+1, 0, −1): ventaja de local × sede."""
        def predict(self, date, home, away, neutral=1, friendly=False):
            s = int(neutral)
            pre = super().predict(date, home, away, s == 0, friendly)
            if s == -1:
                pre["elo_diff"] -= 2 * self.cfg.hfa
            return pre
    return SedeEngine(CONFIGS[grp])


def run_group(grp: str) -> dict:
    from kalshi_nba.backtest import paired_bootstrap
    from .ligas import ece_top
    from .model import CONFIGS, GROUP_FEATURES, IntlEngine, walk_forward
    from .odds import fetch as odds
    from .tiros import DEV, _ll
    g = with_sede(grp)
    base = GROUP_FEATURES[grp]
    keep = ["event_id", "date", "code", "competicion", "temporada", "res", "p_H", "p_D", "p_A"]
    f0 = IntlEngine(CONFIGS[grp]).process(g)                       # producción: neutral = False siempre (ESPN no lo marca)
    f1 = _engine(grp).process(g.assign(neutral=g["sede"]))
    f1["neutral"] = (f1["sede"] == 0).astype(int)
    r0 = walk_forward(f0, first_year=2020, features=base, et_as_draw=True)[keep]
    r1 = walk_forward(f1, first_year=2020, features=base, et_as_draw=True)[["event_id", "p_H", "p_D", "p_A"]]
    r = r0.rename(columns={c: f"b_{c}" for c in ("p_H", "p_D", "p_A")}).merge(
        r1.rename(columns={c: f"v_{c}" for c in ("p_H", "p_D", "p_A")}), on="event_id")
    r = r[r["temporada"] >= DEV[0]].merge(g[["event_id", "sede"]], on="event_id").reset_index(drop=True)
    r["y"] = r["res"].map({"H": 0, "D": 1, "A": 2})
    P = lambda d, p: d[[f"{p}_p_H", f"{p}_p_D", f"{p}_p_A"]].to_numpy(float)

    def block(x):
        y = x["y"].to_numpy()
        if not len(x):
            return {"n": 0}
        return {"n": int(len(x)), "mejora": paired_bootstrap(_ll(P(x, "b"), y), _ll(P(x, "v"), y), x["date"]),
                "ll_base": round(float(_ll(P(x, "b"), y).mean()), 5), "ll_sede": round(float(_ll(P(x, "v"), y).mean()), 5),
                "ece_base": round(ece_top(P(x, "b"), y), 4), "ece_sede": round(ece_top(P(x, "v"), y), 4),
                "acierto_base": round(float((P(x, "b").argmax(1) == y).mean()), 4),
                "acierto_sede": round(float((P(x, "v").argmax(1) == y).mean()), 4)}
    dev, conf = r[r["temporada"] <= DEV[1]], r[r["temporada"] > DEV[1]]
    res = {"desarrollo": block(dev), "confirmacion": block(conf),
           "sede_confirmacion": {str(k): int(v) for k, v in conf["sede"].value_counts().items()},
           "confirmacion_solo_neutral_o_visitante_en_casa": block(conf[conf["sede"] != 1]),
           "por_competicion_confirmacion": {c: block(x) for c, x in conf.groupby("competicion") if (x["sede"] != 1).sum() >= 10}}
    c = res["confirmacion"]
    res["veredicto"] = "PASA" if c["mejora"]["ic95_inf"] > 0 and c["ece_sede"] <= c["ece_base"] + 0.005 else "NO_PASA"
    with ThreadPoolExecutor(8) as ex:              # descriptivo: brecha con las casas (cuotas de ESPN en caché)
        mk = list(ex.map(lambda t: odds(t[0], str(t[1]), Path("data/intl/odds")), zip(conf["code"], conf["event_id"])))
    b = pd.concat([conf.reset_index(drop=True), pd.DataFrame(mk)], axis=1).dropna(subset=["mkt_H", "mkt_D", "mkt_A"])
    if len(b):
        yb = b["y"].to_numpy(); M = b[["mkt_H", "mkt_D", "mkt_A"]].to_numpy(float); M = M / M.sum(1, keepdims=True)
        lk = _ll(M, yb)
        res["brecha_confirmacion"] = {"n": int(len(b)), "casas": round(float(lk.mean()), 5),
                                      "modelo": round(float(_ll(P(b, "b"), yb).mean() - lk.mean()), 5),
                                      "modelo_con_sede": round(float(_ll(P(b, "v"), yb).mean() - lk.mean()), 5)}
    return res


def main():
    res = {grp: run_group(grp) for grp in ("selecciones", "clubes")}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/sede.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "cobertura":
        print(json.dumps({grp: coverage(grp) for grp in ("clubes", "selecciones")}, ensure_ascii=False, indent=1))
    else:
        main()
