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
    return pd.DataFrame({"event_id": g["event_id"].astype(str),
                         "venue_country": g["event_id"].astype(str).map(lambda e: (v.get(e) or {}).get("country", "")),
                         "venue_city": g["event_id"].astype(str).map(lambda e: (v.get(e) or {}).get("city", ""))})


def home_countries(g: pd.DataFrame, min_home: int = MIN_HOME) -> dict:
    """País habitual de cada equipo: el país de sede más frecuente en sus partidos como local (≥ min_home con sede).
    Es un dato fijo del equipo (dónde está su estadio), no un resultado; se calcula con todos los partidos."""
    x = g[g["venue_country"] != ""]
    out = {}
    for tid, s in x.groupby("home_id")["venue_country"]:
        if len(s) >= min_home:
            out[tid] = s.value_counts().index[0]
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


def coverage(grp: str) -> dict:
    from .data import load_group
    G = GROUPS[grp]
    g = load_group(grp, verbose=False)
    codes = list(G["target"]) + G["feed"]
    g = g.merge(load_venues(g, codes, G.get("first_year", 2016)), on="event_id", how="left").fillna({"venue_country": "", "venue_city": ""})
    hc = home_countries(g)
    g["sede"] = sede(g, hc)
    t = g[g["target"]]
    return {"partidos": int(len(g)), "con_sede": round(float((g["venue_country"] != "").mean()), 3),
            "objetivo": int(len(t)), "objetivo_con_sede": round(float((t["venue_country"] != "").mean()), 3),
            "equipos_con_pais": len(hc), "equipos": int(len(set(g["home_id"]) | set(g["away_id"]))),
            "sede_objetivo": {str(k): int(v) for k, v in t["sede"].value_counts().items()},
            "sede_por_competicion": {c: {str(k): int(v) for k, v in x["sede"].value_counts().items()} for c, x in t.groupby("competicion")}}


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "cobertura":
        print(json.dumps({grp: coverage(grp) for grp in ("clubes", "selecciones")}, ensure_ascii=False, indent=1))
