"""Combinadas del día (1 a 5, de 3 a 6 jugadas) con registro auditable de su resultado.

* Se calculan con los picks de partidos que aún no empezaron, igual que en la página.
* Cada día (hora de Chicago) se recalculan en cada corrida hasta que empieza el PRIMER partido de ese día: desde ese
  momento quedan CONGELADAS (no se puede cambiar una combinada después de ver resultados).
* Cuando todas las jugadas de una combinada tienen resultado, se escribe su resultado.
Archivo: predictions/combinadas.jsonl (una línea por versión del día o por resultado; solo se añaden líneas).
No es una recomendación de apuesta.
"""
from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

FILE_NAME = "combinadas.jsonl"
MARKETS = ("Ganador", "Doble oportunidad", "Goles", "Ambos anotan", "Hándicap", "Total de puntos", "Puntos")
SPECS = [
    {"n": "Más segura", "k": (3,), "min_odds": 1.6, "obj": "p"},
    {"n": "Equilibrada", "k": (4,), "min_odds": 2.5, "obj": "p"},
    {"n": "Con valor", "k": (3, 4), "min_odds": 1.5, "obj": "ev", "real": True, "min_p": 0.2},
    {"n": "Ambiciosa", "k": (5,), "min_odds": 4.0, "obj": "p"},
    {"n": "Máxima", "k": (6,), "min_odds": 6.0, "obj": "p"},
]
POOL = 22
SANE = 0.12             # diferencia máxima entre el precio de Kalshi y nuestra probabilidad para usar ese precio


def legs(games: list) -> list:
    out = []
    for g in games:
        if g.get("state") != "pre":
            continue
        for p in g.get("picks") or []:
            pr = p.get("prob")
            if pr is None or pr < 0.55 or not str(p.get("mercado", "")).startswith(MARKETS):
                continue
            src = str(p.get("fuente", ""))
            if "validación" in src:
                continue
            if g["sport"] in ("nba", "nfl") and src == "modelo":   # en NBA/NFL el modelo solo es peor que el mercado
                continue
            price = p.get("precio")
            mkt = "casas" in src or "Kalshi" in src
            # precio de Kalshi solo si es fiable: con información de mercado en el pick y coherente con él (un libro
            # vacío da un punto medio sin sentido, p. ej. 53¢ para un 77%)
            real = price is not None and 0.02 < price < 0.99 and mkt and abs(price - float(pr)) <= SANE
            out.append({"mkt": mkt, "sport": g["sport"], "id": str(g["id"]), "partido": f"{g['home']} vs {g['away']}", "comp": g.get("comp"),
                        "t": g["t"], "mercado": p["mercado"], "pick": p["pick"], "prob": float(pr),
                        "odds": round(1 / price if real else 1 / pr, 4), "real": bool(real)})
    return sorted(out, key=lambda l: -l["prob"])


def _spread(cands: list, per_game: int = 2) -> list:
    """Como mucho `per_game` jugadas por partido entre las candidatas (si no, las dobles oportunidades de 2–3 partidos
    llenan la lista y no se llega a la cuota mínima)."""
    n, out = {}, []
    for l in cands:
        k = (l["sport"], l["id"])
        if n.get(k, 0) < per_game:
            out.append(l); n[k] = n.get(k, 0) + 1
    return out


def build(cands: list) -> list:
    tickets, seen = [], set()
    fair = lambda l: l["odds"]
    dp = None
    for sp in SPECS:
        if sp["obj"] == "p":                                   # la más probable con k jugadas que paga al menos min_odds
            if dp is None:
                dp = _dp(cands, fair, max(max(s["k"]) for s in SPECS), 200.0) if cands else None
            c = _best(dp[0], dp[1], fair, sp["k"], sp["min_odds"], None, seen) if dp else None
            if c:
                _, legs_, O, sig = c
                seen.add(sig)
                tickets.append({"perfil": sp["n"], "legs": sorted(legs_, key=lambda l: -l["prob"]),
                                "P": round(float(np.prod([l["prob"] for l in legs_])), 4), "O": round(O, 4)})
            continue
        pool = [l for l in cands if l["real"] and l.get("mkt") and l["prob"] * l["odds"] > 1.02] if sp.get("real") else cands
        pool = _spread(pool)[:POOL]
        best = None
        for k in sp["k"]:
            for c in combinations(pool, k):
                if len({(l["sport"], l["id"]) for l in c}) < k:           # partidos distintos
                    continue
                P = O = 1.0
                for l in c:
                    P *= l["prob"]; O *= l["odds"]
                if O < sp["min_odds"] or P < sp.get("min_p", 0):
                    continue
                sig = "|".join(sorted(f"{l['sport']}{l['id']}{l['mercado']}{l['pick']}" for l in c))
                if sig in seen:
                    continue
                score = P * O
                if best is None or score > best["score"]:
                    best = {"perfil": sp["n"], "legs": list(c), "P": round(P, 4), "O": round(O, 4), "score": score, "sig": sig}
        if best:
            seen.add(best["sig"])
            best.pop("score"); best.pop("sig")
            tickets.append(best)
    order = {sp["n"]: i for i, sp in enumerate(SPECS)}
    return sorted(tickets, key=lambda t: order[t["perfil"]])


SUENOS = (2, 3, 5, 10, 25, 50, 100)
MARGIN = 0.95            # sin precio real, la cuota se estima como 0,95/prob (las casas pagan menos que la cuota justa)
MAX_LEGS, STEP, OVER = 12, 0.01, 1.35


def _sueno_odds(l: dict) -> float:
    return l["odds"] if l["real"] else MARGIN / l["prob"]


def _dp(cands: list, odds, max_legs: int, top: float) -> tuple:
    """Programación dinámica: best[k][b] = (log P máx., jugadas) con k jugadas de partidos distintos y log(cuota) en el
    cubo b (de 0,01). Exacta en esa rejilla (no prueba combinaciones al azar)."""
    by_game: dict = {}
    for l in cands:
        o = odds(l)
        if o > 1.01:
            by_game.setdefault((l["sport"], l["id"]), []).append((l, o))
    nb = int(np.ceil(np.log(top) / STEP)) + 1
    best = [[None] * nb for _ in range(max_legs + 1)]
    best[0][0] = (0.0, ())
    for opts in by_game.values():
        new = [row[:] for row in best]
        for k in range(max_legs):
            for b, cur in enumerate(best[k]):
                if cur is None:
                    continue
                for l, o in opts:
                    b2 = b + int(round(np.log(o) / STEP))
                    if b2 >= nb:
                        continue
                    lp = cur[0] + np.log(l["prob"])
                    x = new[k + 1][b2]
                    if x is None or lp > x[0]:
                        new[k + 1][b2] = (lp, cur[1] + (l,))
        best = new
    return best, nb


def _best(best, nb, odds, ks, lo_x: float, hi_x: float | None, exclude: set) -> tuple | None:
    """La combinación más probable con k en ks jugadas y cuota en [lo_x, hi_x] que no esté en `exclude`."""
    lo = int(np.floor(np.log(lo_x) / STEP)) - 1
    hi = nb - 1 if hi_x is None else min(nb - 1, int(np.ceil(np.log(hi_x) / STEP)) + 1)
    cand = None
    for k in ks:
        for b in range(max(lo, 0), hi + 1):
            c = best[k][b] if k < len(best) else None
            if c is None:
                continue
            legs_ = list(c[1])
            O = float(np.prod([odds(l) for l in legs_]))
            if O < lo_x or (hi_x is not None and O > hi_x):
                continue
            sig = "|".join(sorted(f"{l['sport']}{l['id']}{l['mercado']}{l['pick']}" for l in legs_))
            if sig in exclude:
                continue
            score = c[0] - 0.002 * k                              # a igual probabilidad, menos jugadas
            if cand is None or score > cand[0]:
                cand = (score, legs_, O, sig)
    return cand


def build_suenos(cands: list, targets=SUENOS) -> list:
    """Para cada pago objetivo x, la combinación de partidos distintos con MÁS probabilidad de acertar entre las que
    pagan al menos x (y no más de 1,35·x). Probabilidades: las de cada pick (independientes entre partidos).
    Cuota: precio real de Kalshi si es fiable; si no, estimada con margen de casa (0,95/prob)."""
    if not cands:
        return []
    best, nb = _dp(cands, _sueno_odds, MAX_LEGS, max(targets) * OVER)
    out, seen = [], set()
    for x in targets:
        c = _best(best, nb, _sueno_odds, range(2, MAX_LEGS + 1), x, x * OVER, seen)
        if c is None:
            continue
        _, legs_, O, sig = c
        seen.add(sig)
        legs_ = sorted(legs_, key=lambda l: l["t"])
        P = float(np.prod([l["prob"] for l in legs_]))
        out.append({"perfil": f"Soñadora {x}x", "legs": [{**l, "odds": round(_sueno_odds(l), 4)} for l in legs_],
                    "P": round(P, 5), "O": round(O, 3)})
    return out


def _day(t: str, tz: str) -> str:
    return pd.Timestamp(t).tz_convert(tz).strftime("%Y-%m-%d")


def load(path: Path) -> list:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue                                              # línea dañada: se ignora
    return out


def latest(rows: list) -> dict:
    """{fecha: última versión de las combinadas de ese día}."""
    d = {}
    for r in rows:
        if r.get("tipo") == "combinadas" and (r["fecha"] not in d or r["creado"] > d[r["fecha"]]["creado"]):
            d[r["fecha"]] = r
    return d


def update(games: list, now, folder: Path, tz: str, write: bool = True) -> dict:
    """Recalcula los días no congelados, resuelve los terminados y devuelve {fecha: {creado, congelada, tickets}}."""
    path = folder / FILE_NAME
    rows = load(path)
    cur = latest(rows)
    done = {r["fecha"] for r in rows if r.get("tipo") == "resultado"}
    now = pd.Timestamp(now)
    by_day: dict = {}
    for g in games:
        by_day.setdefault(_day(g["t"], tz), []).append(g)
    new = []
    for day, gs in sorted(by_day.items()):
        first = min(pd.Timestamp(g["t"]) for g in gs)
        frozen = now >= first
        if frozen:
            continue
        cand = legs(gs)
        tk = build(cand) + build_suenos([l for l in cand if l["mkt"]])
        old = cur.get(day)
        sig = lambda ts: [[(l["sport"], l["id"], l["mercado"], l["pick"]) for l in t["legs"]] for t in ts]
        if tk and (old is None or sig(old["tickets"]) != sig(tk)):            # solo si cambian las jugadas
            row = {"tipo": "combinadas", "fecha": day, "creado": now.isoformat(), "tickets": tk}
            new.append(row); cur[day] = row
    # resultados: con los aciertos por jugada que ya calculó la página
    hits = {(g["sport"], str(g["id"]), p.get("mercado"), p.get("pick")): p.get("hit") for g in games for p in g.get("picks") or []}
    for day, r in cur.items():
        if day in done:
            continue
        res = []
        for t in r["tickets"]:
            hs = [hits.get((l["sport"], l["id"], l["mercado"], l["pick"])) for l in t["legs"]]
            if any(h is False for h in hs):
                res.append(False)
            elif all(h is True for h in hs):
                res.append(True)
            else:
                res = None
                break
        if res is not None and r["tickets"]:
            new.append({"tipo": "resultado", "fecha": day, "creado": now.isoformat(),
                        "tickets": [{"perfil": t["perfil"], "P": t["P"], "O": t["O"], "n": len(t["legs"]), "acierto": h}
                                    for t, h in zip(r["tickets"], res)]})
    if new and write:
        folder.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            for x in new:
                fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    out = {}
    for day, r in cur.items():
        if day not in by_day:
            continue
        first = min(pd.Timestamp(g["t"]) for g in by_day[day])
        tks = []
        for t in r["tickets"]:
            ls = [{**l, "hit": hits.get((l["sport"], l["id"], l["mercado"], l["pick"]))} for l in t["legs"]]
            st = False if any(l["hit"] is False for l in ls) else (True if all(l["hit"] is True for l in ls) else None)
            tks.append({**t, "legs": ls, "acierto": st})
        out[day] = {"creado": r["creado"], "congelada": bool(now >= first), "tickets": tks}
    return out


def summary(folder: Path) -> dict:
    """Resumen para Progreso: acierto real frente a la probabilidad prevista, por perfil."""
    rows = [r for r in load(folder / FILE_NAME) if r.get("tipo") == "resultado"]
    last = {}
    for r in rows:
        if r["fecha"] not in last or r["creado"] > last[r["fecha"]]["creado"]:
            last[r["fecha"]] = r
    by = {}
    for r in last.values():
        for t in r["tickets"]:
            b = by.setdefault(t["perfil"], {"n": 0, "aciertos": 0, "prob_media": 0.0, "cuota_media": 0.0})
            b["n"] += 1; b["aciertos"] += int(bool(t["acierto"])); b["prob_media"] += t["P"]; b["cuota_media"] += t["O"]
    for b in by.values():
        b["prob_media"] = round(b["prob_media"] / b["n"], 4); b["cuota_media"] = round(b["cuota_media"] / b["n"], 2)
        b["acierto"] = round(b["aciertos"] / b["n"], 4)
    order = [s["n"] for s in SPECS] + [f"Soñadora {x}x" for x in SUENOS]
    return {"dias": len(last), "por_perfil": [{"perfil": k, **by[k]} for k in order if k in by]}


# ------------------------------------------------------------------ registro de aciertos por mercado
PICKS_FILE = "picks_resultados.csv"
PICK_COLS = ["fecha", "sport", "id", "mercado", "pick", "prob", "fuente", "acierto"]


def record_picks(games: list, folder: Path, tz: str) -> int:
    """Añade una fila por jugada resuelta (una sola vez por partido y mercado). La probabilidad es la publicada antes
    del partido (los picks de partidos empezados ya no se recalculan)."""
    path = folder / PICKS_FILE
    seen = set()
    if path.exists():
        d = pd.read_csv(path, dtype={"id": str}, usecols=["sport", "id", "mercado"])
        seen = set(zip(d["sport"], d["id"], d["mercado"]))
    rows = []
    for g in games:
        for p in g.get("picks") or []:
            if p.get("hit") is None or p.get("prob") is None or (g["sport"], str(g["id"]), p["mercado"]) in seen:
                continue
            rows.append({"fecha": _day(g["t"], tz), "sport": g["sport"], "id": str(g["id"]), "mercado": p["mercado"], "pick": p["pick"],
                         "prob": round(float(p["prob"]), 4), "fuente": p.get("fuente"), "acierto": int(bool(p["hit"]))})
    if rows:
        folder.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows, columns=PICK_COLS).to_csv(path, mode="a", header=not path.exists(), index=False)
    return len(rows)


def picks_summary(folder: Path) -> list:
    path = folder / PICKS_FILE
    if not path.exists():
        return []
    d = pd.read_csv(path)
    d["grupo"] = d["mercado"].str.replace(r" \(línea segura\)| seguro", "", regex=True)
    out = []
    for m, x in d.groupby("grupo"):
        out.append({"mercado": m, "n": int(len(x)), "prob_media": round(float(x["prob"].mean()), 4), "acierto": round(float(x["acierto"].mean()), 4)})
    return sorted(out, key=lambda r: -r["n"])


def comp_summary(folder: Path, min_n: int = 10) -> list:
    """Acierto del pick de GANADOR por competición (para saber en qué ligas confiar más)."""
    path = folder / PICKS_FILE
    if not path.exists():
        return []
    d = pd.read_csv(path, dtype={"id": str})
    d = d[d["mercado"] == "Ganador"]
    comp = {}
    for f, idc, cc in (("intl_registry.csv", "event_id", "competicion"), ("registry.csv", "match_id", "competition")):
        p = folder / f
        if p.exists():
            r = pd.read_csv(p, dtype={idc: str}, usecols=[idc, cc])
            comp.update(dict(zip(r[idc].astype(str), r[cc])))
    d["comp"] = [("NBA" if s == "nba" else "NFL" if s == "nfl" else comp.get(i, "Otras")) for s, i in zip(d["sport"], d["id"])]
    out = [{"comp": c, "n": int(len(x)), "prob_media": round(float(x["prob"].mean()), 4), "acierto": round(float(x["acierto"].mean()), 4)}
           for c, x in d.groupby("comp") if len(x) >= min_n]
    return sorted(out, key=lambda r: -r["n"])
