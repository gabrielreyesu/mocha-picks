"""Jugadores clave de cada equipo (pestaña «Previa»), al estilo de las previas de redes sociales:

* qué parte del juego del equipo hace cada jugador (remates, goles y asistencias en fútbol; puntos y minutos en NBA);
* cómo le fue al equipo **sin él** (fútbol: partidos en los que no fue titular; NBA: partidos en los que no jugó), siempre
  con el número de partidos, porque suelen ser muestras pequeñas.

Si hoy está de baja o fuera del once lo marca la página (cruza los nombres con las bajas y la alineación del partido).

Datos: resúmenes públicos de ESPN de cada partido terminado ANTES del inicio (caché compacta en data/stats/box/).
Es descriptivo: no cambia ningún pick ni ninguna probabilidad.
"""
from __future__ import annotations

import threading
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from .previa import is_league, season_start

FINAL = {"STATUS_FINAL", "STATUS_FULL_TIME", "STATUS_FINAL_AET", "STATUS_FINAL_PEN"}
BOX = Path("data/stats/box")
SUMMARY = "https://site.api.espn.com/apis/site/v2/sports/{path}/summary"
MAX_NEW = 3000                     # descargas nuevas por ejecución (el resto, en la siguiente: la caché se va llenando)
TOP = 4
_lock = threading.Lock()
_budget = {"n": MAX_NEW}


def _stat(e: dict, name: str) -> float:
    for s in e.get("stats") or []:
        if s.get("name") == name:
            try:
                return float(s.get("value") or 0.0)
            except (TypeError, ValueError):
                return 0.0
    return 0.0


def parse_soccer(payload: dict, event_id: str) -> dict | None:
    """Resumen ESPN de fútbol -> jugadores que participaron, con remates, a puerta, goles y asistencias."""
    if not isinstance(payload, dict):
        return None
    comp = ((payload.get("header") or {}).get("competitions") or [{}])[0]
    st = (comp.get("status") or {}).get("type") or {}
    if not st.get("completed"):
        return None
    players = []
    for block in payload.get("rosters") or []:
        tid = str((block.get("team") or {}).get("id") or "")
        for e in block.get("roster") or []:
            a = e.get("athlete") or {}
            pid = str(a.get("id") or "")
            starter, sub = e.get("starter") is True, e.get("subbedIn") is True
            if not pid or not tid or not (starter or sub):
                continue
            players.append({"pid": pid, "team_id": tid, "name": a.get("displayName") or a.get("shortName") or "",
                            "starter": starter, "sh": _stat(e, "totalShots"), "sot": _stat(e, "shotsOnTarget"),
                            "g": _stat(e, "totalGoals"), "a": _stat(e, "goalAssists")})
    if len({p["team_id"] for p in players}) != 2:
        return None
    return {"event_id": str(event_id), "players": players}


def _boxes(ids: list, code: str, soccer: bool, getter=None, cache: Path = BOX) -> dict:
    """Resúmenes en caché; descarga los que faltan mientras quede presupuesto en esta ejecución."""
    from kalshi_lineup.box import fetch_box, load_boxes
    from kalshi_lineup.box import parse_summary as parse_nba
    d = cache / code
    have = [i for i in ids if (d / f"{i}.json").exists()]
    new = [i for i in ids if not (d / f"{i}.json").exists()]
    with _lock:
        take = new[:max(0, _budget["n"])]
        _budget["n"] -= len(take)
    url = SUMMARY.format(path=f"soccer/{code}" if soccer else "basketball/nba")
    parser = parse_soccer if soccer else parse_nba
    out = {i: b for i in have if (b := fetch_box(i, d, getter, url, parser))}
    out.update(load_boxes(take, cache_dir=str(d), workers=8, getter=getter, url=url, parser=parser) if take else {})
    return out


def _team_games(events: list, team: str, kick, code: str | None, soccer: bool) -> tuple[list, str]:
    """Partidos terminados del equipo esta temporada antes del inicio: de la liga si el partido es de liga; si es de copa,
    todos los de clubes del equipo (para tener muestra)."""
    start = season_start(kick, code or ("nba" if not soccer else "x"))
    out = []
    for e in events:
        if e.get("status") not in FINAL or team not in (e["h"]["id"], e["a"]["id"]):
            continue
        t = pd.Timestamp(e["t"])
        if not (start <= t < kick):
            continue
        if soccer and code and is_league(code) and e.get("code") != code:
            continue
        out.append(e)
    scope = "liga" if (not soccer or (code and is_league(code))) else "temporada"
    return out, scope


def _soccer_team(team: str, games: list, boxes: dict) -> dict | None:
    per = defaultdict(lambda: {"name": "", "pj": 0, "tit": 0, "sh": 0.0, "sot": 0.0, "g": 0.0, "a": 0.0, "xi": set()})
    rows = []                                                    # un registro por partido del equipo con box
    for e in games:
        b = boxes.get(str(e["id"]))
        if not b:
            continue
        side = "h" if e["h"]["id"] == team else "a"
        gf, ga = e[side].get("g"), e["a" if side == "h" else "h"].get("g")
        mine = [p for p in b["players"] if p["team_id"] == team]
        if not mine or gf is None or ga is None:
            continue
        sh = sum(p["sh"] for p in mine)
        rows.append({"id": str(e["id"]), "gf": float(gf), "ga": float(ga), "sh": sh,
                     "pts": 3 if gf > ga else (1 if gf == ga else 0)})
        for p in mine:
            x = per[p["pid"]]
            x["name"] = p["name"] or x["name"]
            x["pj"] += 1
            x["tit"] += int(p["starter"])
            for k in ("sh", "sot", "g", "a"):
                x[k] += p[k]
            if p["starter"]:
                x["xi"].add(str(e["id"]))
    if len(rows) < 3:
        return None
    t = pd.DataFrame(rows)
    tot_sh, tot_g = float(t["sh"].sum()), float(sum(p["g"] for p in per.values()))
    cand = [(pid, x) for pid, x in per.items() if x["pj"] >= 3]
    score = lambda x: (x["sh"] / tot_sh if tot_sh else 0) + ((x["g"] + x["a"]) / tot_g if tot_g else 0)
    cand.sort(key=lambda kv: score(kv[1]), reverse=True)

    def summ(d):
        return None if d.empty else {"n": int(len(d)), "ppp": round(float(d["pts"].mean()), 2), "gf": round(float(d["gf"].mean()), 2),
                                     "ga": round(float(d["ga"].mean()), 2), "sh": round(float(d["sh"].mean()), 1),
                                     "g": int((d["gf"] > d["ga"]).sum()), "e": int((d["gf"] == d["ga"]).sum()), "p": int((d["gf"] < d["ga"]).sum())}
    out = []
    for pid, x in cand[:TOP]:
        con, sin = t[t["id"].isin(x["xi"])], t[~t["id"].isin(x["xi"])]
        out.append({"n": x["name"], "pj": x["pj"], "tit": x["tit"], "g": int(x["g"]), "a": int(x["a"]), "sh": int(x["sh"]), "sot": int(x["sot"]),
                    "sh_pct": round(100 * x["sh"] / tot_sh) if tot_sh else None,
                    "g_pct": round(100 * x["g"] / tot_g) if tot_g else None,
                    "sh_pp": round(x["sh"] / x["pj"], 1), "con": summ(con), "sin": summ(sin)})
    return {"n": int(len(t)), "jug": out}


def _nba_team(team: str, games: list, boxes: dict) -> dict | None:
    rows, per = [], defaultdict(lambda: {"name": "", "gp": 0, "min": 0.0, "pts": 0.0, "reb": 0.0, "ast": 0.0, "team_pts": 0.0, "played": set()})
    for e in games:
        b = boxes.get(str(e["id"]))
        if not b:
            continue
        side = "h" if e["h"]["id"] == team else "a"
        pf, pa = e[side].get("g"), e["a" if side == "h" else "h"].get("g")
        mine = [p for p in b["players"] if p["team_id"] == team]
        if not mine or pf is None or pa is None:
            continue
        rows.append({"id": str(e["id"]), "t": e["t"], "pf": float(pf), "pa": float(pa)})
        for p in mine:
            m = p.get("min")
            if m is None or not np.isfinite(m) or m <= 0:
                continue
            x = per[p["pid"]]
            x["name"] = p["name"] or x["name"]
            x["gp"] += 1
            x["min"] += m
            for k in ("pts", "reb", "ast"):
                v = p.get(k)
                x[k] += v if v is not None and np.isfinite(v) else 0.0
            x["team_pts"] += float(pf)
            x["played"].add(str(e["id"]))
    if len(rows) < 3:
        return None
    t = pd.DataFrame(rows).sort_values("t")
    cand = [(pid, x) for pid, x in per.items() if x["gp"] >= 3]
    cand.sort(key=lambda kv: kv[1]["pts"] / kv[1]["gp"], reverse=True)

    def summ(d):
        return None if d.empty else {"n": int(len(d)), "w": int((d["pf"] > d["pa"]).sum()), "l": int((d["pf"] < d["pa"]).sum()),
                                     "pf": round(float(d["pf"].mean()), 1), "pa": round(float(d["pa"].mean()), 1)}
    out = []
    for pid, x in cand[:TOP + 1]:
        first = t[t["id"].isin(x["played"])]["t"].min()                   # «sin él» solo desde que juega en el equipo
        con, sin = t[t["id"].isin(x["played"])], t[(t["t"] >= first) & ~t["id"].isin(x["played"])]
        out.append({"n": x["name"], "pj": x["gp"], "min": round(x["min"] / x["gp"], 1), "pts": round(x["pts"] / x["gp"], 1),
                    "reb": round(x["reb"] / x["gp"], 1), "ast": round(x["ast"] / x["gp"], 1),
                    "pts_pct": round(100 * x["pts"] / x["team_pts"]) if x["team_pts"] else None, "con": summ(con), "sin": summ(sin)})
    return {"n": int(len(t)), "jug": out}


def clave(events: list, hid: str, aid: str, kick, code: str | None, pool: str, getter=None, cache: Path = BOX) -> dict | None:
    """{'h': {...}, 'a': {...}, 'ambito': 'liga'|'temporada'} o None (selecciones, NFL o sin datos)."""
    if pool not in ("soccer", "nba"):
        return None
    soccer = pool == "soccer"
    kick = pd.Timestamp(kick)
    kick = kick if kick.tzinfo else kick.tz_localize("UTC")
    out, scope = {}, None
    for k, team in (("h", hid), ("a", aid)):
        games, scope = _team_games(events, team, kick, code, soccer)
        if not games:
            continue
        if soccer:
            by_code = defaultdict(list)
            for e in games:
                by_code[e["code"]].append(str(e["id"]))
            boxes = {}
            for c, ids in by_code.items():
                boxes.update(_boxes(ids, c, True, getter, cache))
            r = _soccer_team(team, games, boxes)
        else:
            r = _nba_team(team, games, _boxes([str(e["id"]) for e in games], "nba", False, getter, cache))
        if r:
            out[k] = r
    if not out:
        return None
    out["ambito"] = scope
    return out
