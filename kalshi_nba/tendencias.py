"""Rachas y tendencias de cada equipo (al estilo de FootyStats / FCStats), para la Previa.

Todo sale de partidos TERMINADOS antes del inicio, en todas las competiciones (mismas filas que `estadisticas.py`):
- rachas en curso: victorias, sin perder, sin ganar, derrotas, marca, portería a cero, marcan los dos, más de 2,5;
- puntos por partido de los últimos 10 (en total, en casa y fuera) y % de empates (fútbol);
- por mitades (fútbol): con los minutos de los goles de ESPN; solo partidos en los que los goles listados cuadran con
  el marcador final.

Es descriptivo: no cambia ningún pick (CLAUDE.md: la información útil se muestra aunque no entre en el modelo).
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

LAST = 10
MIN_RACHA = 3


def _streaks(d: pd.DataFrame, soccer: bool) -> list:
    """Rachas EN CURSO (desde el último partido hacia atrás) de al menos MIN_RACHA partidos: [[etiqueta, n], …]."""
    if d.empty:
        return []
    d = d.iloc[::-1]
    gf, ga = d["gf"].to_numpy(float), d["ga"].to_numpy(float)
    conds = [("victorias seguidas", gf > ga), ("partidos sin perder", gf >= ga), ("partidos sin ganar", gf <= ga),
             ("derrotas seguidas", gf < ga)]
    if soccer:
        conds += [("partidos marcando", gf > 0), ("partidos sin marcar", gf == 0), ("partidos con la portería a cero", ga == 0),
                  ("partidos marcando los dos", (gf > 0) & (ga > 0)), ("partidos con más de 2,5 goles", (gf + ga) > 2.5),
                  ("partidos con menos de 2,5 goles", (gf + ga) < 2.5)]
    out = []
    for lab, c in conds:
        n = int(np.argmin(c)) if not c.all() else len(c)
        if n >= MIN_RACHA:
            out.append([lab, n])
    # si «victorias» y «sin perder» son la misma racha, basta con la más fuerte
    names = {l for l, _ in out}
    drop = set()
    for strong, weak in (("victorias seguidas", "partidos sin perder"), ("derrotas seguidas", "partidos sin ganar")):
        if strong in names and weak in names and dict(out)[strong] == dict(out)[weak]:
            drop.add(weak)
    return sorted([x for x in out if x[0] not in drop], key=lambda x: -x[1])[:4]


def _ppg(d: pd.DataFrame) -> float | None:
    if d.empty:
        return None
    return round(float(np.where(d["gf"] > d["ga"], 3, np.where(d["gf"] == d["ga"], 1, 0)).mean()), 2)


def _minute(m) -> int | None:
    x = re.match(r"\s*(\d+)", str(m or ""))
    return int(x.group(1)) if x else None


_IDX: dict = {}


def _by_team(events: list) -> dict:
    """Índice equipo -> sus partidos (una vez por lista de eventos)."""
    key = id(events)
    if _IDX.get("key") != key:
        idx: dict = {}
        for e in events:
            for k in "ha":
                idx.setdefault(e[k]["id"], []).append(e)
        _IDX.clear(); _IDX.update(key=key, idx=idx)
    return _IDX["idx"]


def halves(events: list, team: str, kick, last: int = LAST) -> dict | None:
    """% de partidos (últimos `last` con goles fiables) en los que el equipo marca / encaja en cada mitad."""
    kick = pd.Timestamp(kick)
    rows = []
    for e in _by_team(events).get(team, []):
        if e.get("status") not in ("STATUS_FULL_TIME", "STATUS_FINAL") or pd.Timestamp(e["t"]) >= kick:
            continue
        side = "h" if e["h"]["id"] == team else ("a" if e["a"]["id"] == team else None)
        if not side or e.get("ev") is None:
            continue
        op = "a" if side == "h" else "h"
        goals = [(x.get("t"), _minute(x.get("m"))) for x in e["ev"] if x.get("k") == "g"]
        if any(m is None or m > 90 for _, m in goals):
            continue
        n_me, n_op = sum(t == side for t, _ in goals), sum(t == op for t, _ in goals)
        if n_me != e[side]["g"] or n_op != e[op]["g"]:          # goles listados ≠ marcador: no fiable
            continue
        rows.append((pd.Timestamp(e["t"]), {(t == side, m <= 45) for t, m in goals}))
    rows = sorted(rows, key=lambda r: r[0])[-last:]
    if len(rows) < 5:
        return None
    n = len(rows)
    f = lambda key: round(sum(key in s for _, s in rows) / n, 2)
    return {"n": n, "marca_1": f((True, True)), "marca_2": f((True, False)), "encaja_1": f((False, True)), "encaja_2": f((False, False))}


def tendencias(rows: pd.DataFrame, events: list, hid: str, aid: str, kick, soccer: bool = True) -> dict | None:
    kick = pd.Timestamp(kick)
    past = rows[rows["t"] < kick]
    out = {}
    for k, team, venue in (("h", hid, "L"), ("a", aid, "V")):
        t = past[past["team"] == team]
        if t.empty:
            continue
        x = {"rachas": _streaks(t.tail(40), soccer)}
        if soccer:
            last = t.tail(LAST)
            x.update({"ppg": _ppg(last), "ppg_sede": _ppg(t[t["ha"] == venue].tail(LAST)), "n": int(len(last)),
                      "empates": round(float((last["gf"] == last["ga"]).mean()), 2)})
            hv = halves(events, team, kick)
            if hv:
                x["mitades"] = hv
        out[k] = x
    return out or None
