"""Historial LARGO de enfrentamientos directos (desde 2015/16, todas las competiciones), para la Previa.

Lee solo cachés locales que los bots ya guardan, sin pedir nada a la red:
- `data/intl/<código>/<mes>.json`: fútbol de clubes y selecciones (ESPN);
- `data/<nba|nfl>/sb/<día>.json`: NBA y NFL.

Los ids de equipo son los de ESPN, los mismos que usa `estadisticas.py`. Si una caché no está (porque ese bot no la
restaura), no se calcula y `estadisticas.build` conserva el historial anterior. Es descriptivo: no entra en el pick.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

FINAL = {"STATUS_FULL_TIME", "STATUS_FINAL", "STATUS_FINAL_AET", "STATUS_FINAL_PEN"}
_CACHE: dict = {}


def _soccer(pool: str, root: Path) -> pd.DataFrame | None:
    from kalshi_intl.data import GROUPS
    if pool == "national":
        codes = list(GROUPS["selecciones"]["target"]) + GROUPS["selecciones"]["feed"]
    else:
        codes = sorted({c for g in ("clubes", "ligas") for c in list(GROUPS[g]["target"]) + GROUPS[g]["feed"]})
    rows = []
    for c in codes:
        for f in sorted((root / c).glob("*.json")) if (root / c).is_dir() else []:
            try:
                rows += json.loads(f.read_text())
            except (OSError, ValueError):
                continue
    if not rows:
        return None
    d = pd.DataFrame(rows)
    d = d[d["status"].isin(FINAL) & d["hs"].notna()].drop_duplicates("event_id")
    return d.assign(t=pd.to_datetime(d["kickoff_utc"], utc=True, format="ISO8601"))[["event_id", "t", "code", "home_id", "away_id", "hs", "as_", "status"]]


def _us(lg: str, root: Path) -> pd.DataFrame | None:
    sb = root / lg / "sb"
    if not sb.is_dir():
        return None
    rows = []
    for f in sorted(sb.glob("*.json")):
        try:
            rows += json.loads(f.read_text())
        except (OSError, ValueError):
            continue
    if not rows:
        return None
    d = pd.DataFrame(rows)
    d = d[(d["status"] == "STATUS_FINAL")].drop_duplicates("event_id")
    return d.assign(t=pd.to_datetime(d["kickoff_utc"], utc=True, format="ISO8601"), code=lg)[["event_id", "t", "code", "home_id", "away_id", "hs", "as_", "status"]]


def history(pool: str, root: Path = Path("data")) -> pd.DataFrame | None:
    """Todos los partidos terminados de un grupo (`soccer`, `national`, `nba`, `nfl`), en caché por ejecución."""
    key = (pool, str(root))
    if key not in _CACHE:
        _CACHE[key] = _us(pool, root) if pool in ("nba", "nfl") else _soccer(pool, root / "intl")
    return _CACHE[key]


def historial(d: pd.DataFrame | None, hid: str, aid: str, kick, soccer: bool = True, last: int = 6) -> dict | None:
    """Balance de todos los enfrentamientos ANTERIORES al inicio, desde el punto de vista del local de hoy."""
    if d is None or d.empty:
        return None
    kick = pd.Timestamp(kick)
    kick = kick.tz_localize("UTC") if kick.tzinfo is None else kick.tz_convert("UTC")
    hid, aid = str(hid), str(aid)
    x = d[(d["t"] < kick) & (((d["home_id"].astype(str) == hid) & (d["away_id"].astype(str) == aid))
                             | ((d["home_id"].astype(str) == aid) & (d["away_id"].astype(str) == hid)))].sort_values("t")
    if x.empty:
        return {"n": 0}
    home_side = x["home_id"].astype(str) == hid
    gf = x["hs"].where(home_side, x["as_"]).astype(float)
    ga = x["as_"].where(home_side, x["hs"]).astype(float)
    # partidos con prórroga o penales: a los 90' fue empate (el marcador de ESPN incluye la prórroga)
    et = x["status"].isin({"STATUS_FINAL_AET", "STATUS_FINAL_PEN"}).to_numpy() if soccer else False
    w = int(((gf > ga) & ~et).sum()); l = int(((gf < ga) & ~et).sum()); dr = int(len(x) - w - l)
    at_home = x[home_side]
    gh, ga_h = at_home["hs"].astype(float), at_home["as_"].astype(float)
    out = {"n": int(len(x)), "desde": int(x["t"].iloc[0].year), "w": w, "d": dr, "l": l,
           "gf": round(float(gf.mean()), 2), "ga": round(float(ga.mean()), 2),
           "casa": {"n": int(len(at_home)), "w": int((gh > ga_h).sum()), "l": int((gh < ga_h).sum())},
           "ult": [{"d": r.t.strftime("%Y-%m-%d"), "s": f"{int(a)}-{int(b)}", "c": r.code, "loc": bool(h)}
                   for r, a, b, h in zip(x.itertuples(), gf, ga, home_side)][-last:][::-1]}
    big = (gf - ga).abs().idxmax()
    out["max"] = {"d": x.loc[big, "t"].strftime("%Y-%m-%d"), "s": f"{int(gf[big])}-{int(ga[big])}", "c": x.loc[big, "code"]}
    return out
