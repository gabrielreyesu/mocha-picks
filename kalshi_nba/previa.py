"""Previa del partido (pestaña «Previa» de la ventana de cada partido), al estilo de las previas de redes sociales:
descanso y partido anterior, forma en la competición, números de la temporada como local / visitante con su puesto en
la competición, clasificación, goleadores y los datos más llamativos.

Todo sale de los partidos TERMINADOS antes del inicio (mismas filas que kalshi_nba/estadisticas.py). Es descriptivo:
no cambia ningún pick ni ninguna probabilidad.
"""
from __future__ import annotations

import re
from collections import Counter

import numpy as np
import pandas as pd

CAL_YEAR = {"usa.1", "bra.1", "arg.1", "swe.1", "nor.1", "chi.1", "col.1", "ksa.1x", "jpn.1", "chn.1"}   # temporada = año natural
# métrica -> (columna, etiqueta, más es mejor para el equipo)
METRICS_SOCCER = {
    "gf": ("gf", "goles a favor", True), "ga": ("ga", "goles en contra", False),
    "sh_f": ("sh_f", "remates a favor", True), "sot_f": ("sot_f", "remates a puerta", True), "sh_a": ("sh_a", "remates concedidos", False),
    "cor_f": ("cor_f", "córners a favor", True), "cor_a": ("cor_a", "córners en contra", False),
    "fou_f": ("fou_f", "faltas cometidas", False), "car_f": ("car_f", "tarjetas", False),
}
METRICS_US = {"gf": ("gf", "puntos a favor", True), "ga": ("ga", "puntos en contra", False)}


def season_start(kick: pd.Timestamp, code: str) -> pd.Timestamp:
    k = kick.tz_convert("UTC") if kick.tzinfo else kick.tz_localize("UTC")
    if code in CAL_YEAR:
        return pd.Timestamp(year=k.year, month=1, day=1, tz="UTC")
    if code == "nba":
        y = k.year if k.month >= 10 else k.year - 1
        return pd.Timestamp(year=y, month=10, day=1, tz="UTC")
    if code == "nfl":
        y = k.year if k.month >= 8 else k.year - 1
        return pd.Timestamp(year=y, month=8, day=1, tz="UTC")
    y = k.year if k.month >= 7 else k.year - 1
    return pd.Timestamp(year=y, month=7, day=1, tz="UTC")


def is_league(code: str) -> bool:
    return bool(re.search(r"\.\d$", code or "")) or code in ("nba", "nfl")


def _r(x, nd=2):
    return None if x is None or not np.isfinite(x) else round(float(x), nd)


def table(season: pd.DataFrame, soccer=True) -> pd.DataFrame:
    """Clasificación (fútbol 3/1/0; NBA/NFL por victorias) con partidos jugados, puntos, diferencia y goles."""
    d = season.copy()
    d["pts"] = np.where(d["gf"] > d["ga"], 3, np.where(d["gf"] == d["ga"], 1, 0)) if soccer else (d["gf"] > d["ga"]).astype(int)
    t = d.groupby("team").agg(name=("name", "last"), pj=("eid", "size"), pts=("pts", "sum"), gf=("gf", "sum"), ga=("ga", "sum"))
    t["dg"] = t["gf"] - t["ga"]
    t = t[t["pj"] >= max(3, int(0.5 * t["pj"].median()))]           # fuera equipos de exhibición o mal emparejados
    if not soccer:
        t["pct"] = t["pts"] / t["pj"]
        return t.sort_values(["pct", "dg"], ascending=False).assign(pos=lambda x: np.arange(1, len(x) + 1))
    return t.sort_values(["pts", "dg", "gf"], ascending=False).assign(pos=lambda x: np.arange(1, len(x) + 1))


def ranks(season: pd.DataFrame, metrics: dict, min_games=3) -> tuple[dict, int]:
    """{métrica: {equipo: (media, puesto)}}; puesto 1 = el que más (en lo que más es bueno o no, se ordena por valor)."""
    out, n_teams = {}, 0
    for k, (col, _, _) in metrics.items():
        if col not in season:
            continue
        m = season.groupby("team")[col].agg(["mean", "count"])
        m = m[m["count"] >= min_games].dropna()
        if len(m) < 6:
            continue
        m["rk"] = m["mean"].rank(ascending=False, method="min").astype(int)
        out[k] = {t: (float(v), int(r)) for t, v, r in zip(m.index, m["mean"], m["rk"])}
        n_teams = max(n_teams, len(m))
    return out, n_teams


def rest(past: pd.DataFrame, kick: pd.Timestamp) -> dict | None:
    if past.empty:
        return None
    r = past.iloc[-1]
    return {"dias": int((kick - r["t"]).total_seconds() // 86400), "rival": r["opp"], "c": r["code"], "s": f"{r['gf']:.0f}-{r['ga']:.0f}",
            "d": r["t"].strftime("%Y-%m-%d")}


DEAD = {"STATUS_CANCELED", "STATUS_POSTPONED", "STATUS_ABANDONED", "STATUS_SUSPENDED", "STATUS_FORFEIT"}


def siguiente(events: list, team: str, kick: pd.Timestamp, rival: str | None = None) -> dict | None:
    """Próximo partido del equipo DESPUÉS de este (el calendario se conoce antes del inicio: no es una fuga). Se salta
    el propio partido aunque su hora en ESPN no coincida con la de la página (mismo rival a menos de 36 h)."""
    lim = kick + pd.Timedelta(hours=1)
    for e in events:                                               # events está ordenado por fecha
        if team not in (e["h"]["id"], e["a"]["id"]) or e.get("status") in DEAD:
            continue
        t = pd.Timestamp(e["t"])
        if t <= lim or (rival and rival in (e["h"]["id"], e["a"]["id"]) and abs(t - kick) <= pd.Timedelta(hours=36)):
            continue
        me, op = ("h", "a") if e["h"]["id"] == team else ("a", "h")
        return {"dias": int((t - kick).total_seconds() // 86400), "rival": e[op].get("n", ""), "c": e.get("code"),
                "ha": "L" if me == "h" else "V", "d": t.strftime("%Y-%m-%d")}
    return None


def carga(past: pd.DataFrame, kick: pd.Timestamp, days=7) -> int:
    """Partidos jugados en los últimos `days` días antes de este."""
    return int((past["t"] >= kick - pd.Timedelta(days=days)).sum()) if len(past) else 0


def _line(x: pd.Series) -> float | None:
    """Línea «tipo casa» cerca de la mediana: x,5 por debajo de la mediana redondeada."""
    x = pd.to_numeric(x, errors="coerce").dropna()
    return None if len(x) < 20 else float(np.round(x.median()) - 0.5)


def _f(v: float) -> str:
    return f"{v:.1f}".replace(".", ",")


def habitos(season: pd.DataFrame, hid: str, aid: str, soccer=True) -> dict | None:
    """Cuántas veces pasó cada cosa esta temporada (todas y como local / visitante), al estilo «pasó de 11 tiros en 3
    de 14 partidos». Líneas fijas o cerca de la mediana de la competición."""
    if season.empty:
        return None
    s = season.assign(tot=season["gf"] + season["ga"])
    if soccer:
        ls, lc = _line(s["sh_f"]) if "sh_f" in s else None, _line(s["car_f"]) if "car_f" in s else None
        defs = [("o25", "Más de 2,5 goles en el partido", lambda d: d["tot"] > 2.5),
                ("btts", "Marcan los dos", lambda d: (d["gf"] > 0) & (d["ga"] > 0)),
                ("marca", "Marca al menos un gol", lambda d: d["gf"] > 0),
                ("cero", "Deja la portería a cero", lambda d: d["ga"] == 0)]
        if ls is not None:
            defs += [("shf", f"Más de {_f(ls)} remates a favor", lambda d: d["sh_f"] > ls, "sh_f"),
                     ("sha", f"Más de {_f(ls)} remates concedidos", lambda d: d["sh_a"] > ls, "sh_a")]
        if "cor_f" in s:
            defs += [("cor", "Más de 9,5 córners en el partido", lambda d: (d["cor_f"] + d["cor_a"]) > 9.5, "cor_f")]
        if lc is not None:
            defs += [("car", f"Más de {_f(lc)} tarjetas propias", lambda d: d["car_f"] > lc, "car_f")]
    else:
        lt, lp = _line(s["tot"]), _line(s["gf"])
        defs = []
        if lt is not None:
            defs += [("tot", f"Más de {_f(lt)} puntos en el partido", lambda d: d["tot"] > lt),
                     ("pf", f"Anota más de {_f(lp)}", lambda d: d["gf"] > lp),
                     ("pa", f"Recibe más de {_f(lp)}", lambda d: d["ga"] > lp)]
        defs += [("w10", "Gana por más de 10", lambda d: (d["gf"] - d["ga"]) > 10),
                 ("l10", "Pierde por más de 10", lambda d: (d["ga"] - d["gf"]) > 10)]
    out = {"items": []}
    for k, team, venue in (("h", hid, "L"), ("a", aid, "V")):
        out[k] = {}
    for d in defs:
        key, label, fn = d[0], d[1], d[2]
        col = d[3] if len(d) > 3 else None
        row = {"k": key, "lab": label}
        for k, team, venue in (("h", hid, "L"), ("a", aid, "V")):
            t = s[s["team"] == team]
            if col:
                t = t[t[col].notna()]
            v = t[t["ha"] == venue]
            row[k] = [int(fn(t).sum()), int(len(t)), int(fn(v).sum()), int(len(v))] if len(t) else None
        if row["h"] or row["a"]:
            out["items"].append(row)
    return out if out["items"] else None


def datos_habitos(hab: dict | None, name_h: str, name_a: str, min_n=6) -> list:
    """Los hábitos más marcados (≥ 80% o ≤ 20% en casa / fuera, con al menos `min_n` partidos), en frases."""
    if not hab:
        return []
    out = []
    for it in hab["items"]:
        for k, name, sede in (("h", name_h, "en casa"), ("a", name_a, "fuera")):
            r = it.get(k)
            if not r or r[3] < min_n:
                continue
            x, n = r[2], r[3]
            share = x / n
            tag = " (siempre)" if x == n else (" (nunca)" if x == 0 else "")
            if share >= 0.8 or share <= 0.2:
                out.append((abs(share - 0.5), f"{name} {sede}: «{it['lab']}» en {x} de {n} partidos{tag}."))
    return [t for _, t in sorted(out, key=lambda z: -z[0])[:5]]


def scorers(events: list, team: str, code: str, start, kick) -> list:
    c = Counter()
    for e in events:
        if e.get("code") != code or e.get("status") is None:
            continue
        t = pd.Timestamp(e["t"])
        if not (start <= t < kick):
            continue
        side = "h" if e["h"]["id"] == team else ("a" if e["a"]["id"] == team else None)
        if not side:
            continue
        for x in e.get("ev", []):
            if x.get("k") == "g" and x.get("t") == side and not x.get("og") and x.get("p"):
                c[x["p"]] += 1
    return [[n, k] for n, k in c.most_common(5)]


def datos(name_h, name_a, rk: dict, n_teams: int, metrics: dict, hid, aid, comp: str) -> list:
    """Frases con los puestos más llamativos (los 3 que más o los 3 que menos de la competición)."""
    out = []
    for k, tm in rk.items():
        _, label, _ = metrics[k]
        for tid, name in ((hid, name_h), (aid, name_a)):
            if tid not in tm:
                continue
            v, r = tm[tid]
            low = n_teams - r + 1
            if r <= 3:
                out.append((r, f"{name} es {'el' if r == 1 else f'el {r}.º'} que más {label} tiene por partido en {comp} ({v:.2f})."))
            elif low <= 3:
                out.append((low, f"{name} es {'el' if low == 1 else f'el {low}.º'} que menos {label} tiene por partido en {comp} ({v:.2f})."))
    return [s for _, s in sorted(out, key=lambda x: x[0])[:6]]


def previa(rows: pd.DataFrame, events: list, hid: str, aid: str, kick, code: str, comp_name: str, soccer=True) -> dict | None:
    """Todo lo de la pestaña «Previa» de un partido (solo con partidos terminados antes del inicio)."""
    kick = pd.Timestamp(kick)
    kick = kick if kick.tzinfo else kick.tz_localize("UTC")
    past = rows[rows["t"] < kick]
    th, ta = past[past["team"] == hid], past[past["team"] == aid]
    out = {"comp": comp_name, "descanso": {"h": rest(th, kick), "a": rest(ta, kick)},
           "siguiente": {"h": siguiente(events, hid, kick, aid), "a": siguiente(events, aid, kick, hid)},
           "carga7": {"h": carga(th, kick), "a": carga(ta, kick)}}
    if not code:
        return out
    start = season_start(kick, code)
    season = past[(past["code"] == code) & (past["t"] >= start)]
    if season.empty:
        return out
    metrics = METRICS_SOCCER if soccer else METRICS_US
    pts = lambda d: int(np.where(d["gf"] > d["ga"], 3, np.where(d["gf"] == d["ga"], 1, 0)).sum())
    for k, t, venue in (("h", hid, "L"), ("a", aid, "V")):
        s = season[season["team"] == t]
        last5 = s.tail(5)
        v = s[s["ha"] == venue]
        out[k] = {"pj": int(len(s)), "pj_sede": int(len(v)),
                  "u5": [{"s": f"{r.gf:.0f}-{r.ga:.0f}", "o": r.opp, "ha": r.ha, "r": "G" if r.gf > r.ga else ("P" if r.gf < r.ga else "E")}
                         for r in last5.iloc[::-1].itertuples()],
                  "u5_pts": pts(last5) if soccer else int((last5["gf"] > last5["ga"]).sum()),
                  "sede": {m: _r(v[col].mean()) if col in v and v[col].notna().sum() >= 2 else None for m, (col, _, _) in metrics.items()}}
        if soccer:
            out[k]["goleadores"] = scorers(events, t, code, start, kick)
    rk, n_teams = ranks(season, metrics)
    out["rangos"] = {k: {"h": tm.get(hid), "a": tm.get(aid)} for k, tm in rk.items()}
    out["n_equipos"] = n_teams
    if is_league(code):
        tb = table(season, soccer)
        if len(tb) >= 6:
            out["tabla"] = {k: (lambda r: {"pos": int(r["pos"]), "pts": int(r["pts"]), "pj": int(r["pj"]), "dg": int(r["dg"]),
                                            "ga_rk": int((tb["ga"] / tb["pj"]).rank(method="min").loc[t])} if r is not None else None)(tb.loc[t] if t in tb.index else None)
                            for k, t in (("h", hid), ("a", aid))}
            out["tabla"]["n"] = int(len(tb))
    name = lambda t: (th if t == hid else ta)["name"].iloc[-1] if len(th if t == hid else ta) else ""
    out["datos"] = datos(name(hid), name(aid), rk, n_teams, metrics, hid, aid, comp_name)
    out["habitos"] = habitos(season, hid, aid, soccer)
    out["datos_hab"] = datos_habitos(out["habitos"], name(hid), name(aid))
    return out
