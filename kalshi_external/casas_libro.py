"""Cuotas POR CASA (no solo la mediana) desde The Odds API, para contrastar muchas casas en todos los deportes.

  python -m kalshi_external.casas_libro      # registra (si hay ODDS_API_KEY) -> predictions/casas_por_casa.csv

Vía oficial y documentada (the-odds-api.com), con la misma clave ODDS_API_KEY que ya usa `kalshi_intl/odds_api.py`.
Las casas dependen de las regiones pedidas (ODDS_BOOKS_REGIONS, separadas por comas): por ejemplo «us» (DraftKings,
FanDuel, BetMGM…), «us2» (Fliff, ESPN BET…), «uk» (Betway, William Hill…), «eu» (Pinnacle…) y «us_ex»
(bolsas como Novig). Cada consulta cuesta 1 crédito por región. Por eso hay un tope por corrida
(ODDS_BOOKS_MAX_CREDITS) y nunca se baja de una reserva de créditos.

Se guarda solo lo que se publica ANTES del inicio. Cada fila es una casa en un partido y en una foto, con la
probabilidad sin margen (normalización proporcional) y la cuota decimal original.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import requests

BASE = "https://api.the-odds-api.com/v4"
OUT = Path("predictions/casas_por_casa.csv")
COLS = ["snapshot_utc", "sport", "api_event", "commence_utc", "home", "away", "book", "book_key",
        "p_H", "p_D", "p_A", "odds_H", "odds_D", "odds_A"]
# deporte de la página -> clave de The Odds API. El orden es la prioridad cuando el presupuesto no alcanza para todos.
SPORTS = {"nba": "basketball_nba", "nfl": "americanfootball_nfl", "eng.1": "soccer_epl", "esp.1": "soccer_spain_la_liga",
          "ita.1": "soccer_italy_serie_a", "ger.1": "soccer_germany_bundesliga", "fra.1": "soccer_france_ligue_one",
          "uefa.champions": "soccer_uefa_champs_league", "uefa.europa": "soccer_uefa_europa_league",
          "uefa.europa.conf": "soccer_uefa_europa_conference_league"}
RESERVE = 40          # créditos que nunca se tocan (los usa el relleno de cuotas de copas)


def _devig(prices) -> list | None:
    try:
        inv = [1 / float(x) for x in prices]
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    s = sum(inv)
    return [v / s for v in inv] if s > 0 and all(v > 0 for v in inv) else None


def parse_books(ev: dict, sport: str, snap: str) -> list:
    """Un evento de la API -> una fila por casa con 1X2 (o local/visitante) sin margen."""
    home, away = ev.get("home_team"), ev.get("away_team")
    start = pd.to_datetime(ev.get("commence_time"), utc=True, errors="coerce")
    received = pd.to_datetime(snap, utc=True, errors="coerce")
    if not home or not away or pd.isna(start) or pd.isna(received) or received >= start:
        return []
    rows = []
    for bk in ev.get("bookmakers", []):
        for m in bk.get("markets", []):
            if m.get("key") != "h2h":
                continue
            updated = m.get("last_update") or bk.get("last_update")
            if updated:
                updated = pd.to_datetime(updated, utc=True, errors="coerce")
                if pd.isna(updated) or updated >= start:
                    continue
            o = {x.get("name"): x.get("price") for x in m.get("outcomes", [])}
            three = "Draw" in o
            keys = [home, "Draw", away] if three else [home, away]
            if not set(keys) <= set(o):
                continue
            p = _devig([o[k] for k in keys])
            if not p:
                continue
            pH, pD, pA = (p[0], p[1], p[2]) if three else (p[0], np.nan, p[1])
            rows.append({"snapshot_utc": snap, "sport": sport, "api_event": ev.get("id"), "commence_utc": ev.get("commence_time"),
                         "home": home, "away": away, "book": bk.get("title") or bk.get("key"), "book_key": bk.get("key"),
                         "p_H": round(pH, 5), "p_D": round(pD, 5) if three else np.nan, "p_A": round(pA, 5),
                         "odds_H": o[home], "odds_D": o.get("Draw", np.nan), "odds_A": o[away]})
    return rows


def plan(sports, budget: int, n_regions: int, day: int) -> list:
    """Qué deportes consultar hoy: si el presupuesto no alcanza para todos, se rota por día para cubrirlos todos."""
    k = max(0, budget // max(n_regions, 1))
    if k >= len(sports):
        return list(sports)
    start = (day * k) % len(sports)
    return [sports[(start + i) % len(sports)] for i in range(k)]


def record(key: str | None = None, regions: str | None = None, budget: int | None = None, session=None, now=None, out: Path = OUT, *, clock=None) -> int:
    key = key if key is not None else (os.environ.get("ODDS_API_KEY") or "").strip()
    regions = (regions or os.environ.get("ODDS_BOOKS_REGIONS") or "us").replace(" ", "")
    budget = int(budget if budget is not None else os.environ.get("ODDS_BOOKS_MAX_CREDITS") or 2)
    if not key or budget <= 0:
        print("Casas por casa: sin clave o sin presupuesto; no se consulta nada.")
        return 0
    s = session or requests.Session()
    clock = clock or (lambda: pd.Timestamp.now(tz="UTC"))
    now = pd.Timestamp(now) if now is not None else clock()
    n_regions = len([r for r in regions.split(",") if r])
    rows, spent = [], 0
    for sport in plan(list(SPORTS), budget, n_regions, int(now.dayofyear)):
        r = s.get(f"{BASE}/sports/{SPORTS[sport]}/odds", params={"apiKey": key, "regions": regions, "markets": "h2h",
                                                                "oddsFormat": "decimal"}, timeout=30)
        received = clock().isoformat()
        spent += n_regions
        if r.status_code != 200:
            print(f"AVISO casas por casa {sport}: HTTP {r.status_code}")
            continue
        for ev in r.json():
            rows += parse_books(ev, sport, received)
        left = r.headers.get("x-requests-remaining")
        if left is not None and float(left) < RESERVE + n_regions:
            print(f"Casas por casa: quedan {left} créditos; se detiene para respetar la reserva.")
            break
    if rows:
        new = pd.DataFrame(rows)[COLS]
        if out.exists():
            new = pd.concat([pd.read_csv(out), new], ignore_index=True).drop_duplicates(["snapshot_utc", "api_event", "book_key"], keep="last")
        out.parent.mkdir(parents=True, exist_ok=True)
        new.to_csv(out, index=False)
    print(f"Casas por casa: {spent} créditos, {len(rows)} filas ({len({r['book_key'] for r in rows})} casas)")
    return len(rows)


def latest(home: str, away: str, kick, sport_codes, path: Path = OUT, df: pd.DataFrame | None = None) -> list:
    """Última foto ANTERIOR al inicio de cada casa para un partido: [[casa, [pH, pD, pA] o [pH, pA]], …]."""
    from kalshi_soccer.kalshi import _same
    d = df if df is not None else (pd.read_csv(path) if path.exists() else pd.DataFrame(columns=COLS))
    if d.empty:
        return []
    kick = pd.Timestamp(kick)
    kick = kick.tz_localize("UTC") if kick.tzinfo is None else kick.tz_convert("UTC")
    d = d[d["sport"].isin(sport_codes)]
    c = pd.to_datetime(d["commence_utc"], utc=True)
    d = d[(abs(c - kick) <= pd.Timedelta(hours=3)) & (pd.to_datetime(d["snapshot_utc"], utc=True, format="ISO8601") < kick)]
    d = d[[_same(h, home) and _same(a, away) for h, a in zip(d["home"], d["away"])]]
    if d.empty:
        return []
    d = d.sort_values("snapshot_utc").drop_duplicates("book_key", keep="last").sort_values("book")
    three = d["p_D"].notna().all()
    return [[b, [round(float(x), 4) for x in ((h, dr, a) if three else (h, a))]] for b, h, dr, a in zip(d["book"], d["p_H"], d["p_D"], d["p_A"])]


if __name__ == "__main__":
    record()
