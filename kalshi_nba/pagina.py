"""Mocha Picks: página web de predicciones pensada para el teléfono: docs/index.html (un solo archivo, sin dependencias).

Lee los mismos CSV de predictions/ que PREDICCIONES.md y no usa internet. Se publica con GitHub Pages
(Settings → Pages → rama main, carpeta /docs).   Uso:  python -m kalshi_nba.pagina
"""
from __future__ import annotations

import html
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from .injuries import OUT
from .logos import Logos
from .marcadores import LIGA_CODE, fetch as fetch_scores, hit, pick_hit
from .picks import over25, soccer_picks, us_picks, us_snapshot
from kalshi_external.final_shadow import kalshi3, source_label
from .final_pick import combine3, load_weights
from kalshi_intl.data import GROUPS
from kalshi_intl.ligas import PUBLICAR, market_only, publishable

LEAGUE_TARGETS = set(GROUPS["ligas"].get("league_targets", []))
from .resumen import TZ, _bajas_fut, _lat, _when

P = Path("predictions")
WINDOW_DAYS = 3                 # también se muestran los partidos de los últimos días (con resultado)
SPORT = {"nba": "NBA", "nfl": "NFL", "liga": "Ligas", "club": "Copas", "intl": "Selecciones"}


def _f(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return round(v, 4) if math.isfinite(v) else None


def _latest(path: Path, key="event_id") -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    d = pd.read_csv(path, dtype={key: str})
    return d.sort_values("snapshot_utc").drop_duplicates(key, keep="last").set_index(key) if "snapshot_utc" in d else d


def _final_picks() -> dict:
    f = P / "final_shadow.csv"
    if not f.exists():
        return {}
    d = pd.read_csv(f, dtype={"event_id": str}).sort_values("snapshot_utc").drop_duplicates(["sport", "event_id"], keep="last")
    return {(r.sport, r.event_id): r for r in d.itertuples()}


ESTADO = {"out": "baja", "doubtful": "dudoso", "injured reserve": "lista de lesionados", "suspension": "sancionado",
          "out for season": "baja toda la temporada"}


def _injured(lg: str) -> dict:
    """{team_id: [nombres fuera/dudosos]} de la foto más reciente."""
    path = P / f"{lg}_injuries.csv"
    if not path.exists():
        return {}
    d = pd.read_csv(path, dtype={"team_id": str})
    d = d[(d["day"] == d["day"].max()) & d["status"].str.lower().isin(OUT)]
    es = lambda x: ESTADO.get(str(x).lower(), str(x).lower())
    return {t: [f"{r.player} ({es(r.status)})" for r in g.itertuples()] for t, g in d.groupby("team_id")}


def _pick(names, probs):
    ok = [(n, p) for n, p in zip(names, probs) if p is not None]
    return max(ok, key=lambda z: z[1]) if ok else (None, None)


def games_us(lg: str, now, finals) -> list:
    reg = P / f"{lg}_registry.csv"
    if not reg.exists():
        return []
    r = pd.read_csv(reg, dtype={"event_id": str, "home_id": str, "away_id": str})
    r = (r.sort_values("created_utc") if "created_utc" in r else r).drop_duplicates("event_id", keep="last")
    r["t"] = _when(r["kickoff_utc"])
    r = r[r["t"] > now - pd.Timedelta(days=WINDOW_DAYS)].sort_values("t")
    s = pd.DataFrame()
    snap = P / f"{lg}_kalshi_snapshots.csv"
    if snap.exists():
        s = pd.read_csv(snap, dtype={"event_id": str})
        s = s[(s["kind"] == "winner") & (s["side"] == "home")].sort_values("snapshot_utc").drop_duplicates("event_id", keep="last").set_index("event_id")
    pm = _latest(P / f"{lg}_polymarket_snapshots.csv")
    inj = _injured(lg)
    lines = us_snapshot(P, lg)
    lines = {e: g for e, g in lines.groupby("event_id")} if len(lines) else {}
    out = []
    for x in r.itertuples():
        kh = _kmid(s["bid"].get(x.event_id), s["ask"].get(x.event_id)) if "bid" in s and "ask" in s else None
        bh = _f(s["p_book"].get(x.event_id)) if "p_book" in s else None
        ph = _f(pm["pm_home"].get(x.event_id)) if "pm_home" in pm else None
        model = [_f(x.p_home), _f(1 - x.p_home)]
        fin = finals.get((lg, x.event_id))
        if fin is not None and pd.notna(fin.final_H):
            final, src = [_f(fin.final_H), _f(fin.final_A)], source_label(fin.final_source)
        else:
            final, src = model, "modelo"
        pick, prob = _pick([x.home, x.away], final)
        out.append({"sport": lg, "id": x.event_id, "home_id": str(getattr(x, "home_id", "")), "away_id": str(getattr(x, "away_id", "")), "comp": SPORT[lg], "t": x.t.isoformat(), "home": x.home, "away": x.away, "three": False,
                    "pick": pick, "prob": prob, "src": src, "fp": final,
                    "rows": [["Modelo", model], ["Casas", [bh, None if bh is None else 1 - bh]],
                             ["Kalshi", [kh, None if kh is None else 1 - kh]], ["Polymarket", [ph, None if ph is None else 1 - ph]]],
                    "kp": {"margin": _f(x.mu_margin), "total": _f(x.mu_total)},
                    "rest": [_f(getattr(x, "rest_h", None)), _f(getattr(x, "rest_a", None))],
                    "extra": [["Diferencia esperada", f"{x.home if x.mu_margin >= 0 else x.away} por {abs(x.mu_margin):.1f} pts"],
                              ["Total esperado", f"{x.mu_total:.0f} pts"]],
                    "inj": {"home": inj.get(str(getattr(x, "home_id", "")), []), "away": inj.get(str(getattr(x, "away_id", "")), [])},
                    "picks": us_picks(lines.get(x.event_id), x.home, x.away, (pick, prob, src))})
    return out


KALSHI_SPREAD = 0.10      # misma regla que el pick (final_shadow.kalshi3): con más diferencia el precio no es fiable


def _kmid(b, a):
    """Precio medio de Kalshi solo si hay mercado de verdad (compra y venta a <= 10¢); si no, None."""
    b, a = _f(b), _f(a)
    return round((b + a) / 2, 4) if b is not None and a is not None and 0 < a - b <= KALSHI_SPREAD + 1e-9 else None


def _ktri(x):
    return [_kmid(getattr(x, f"k_bid_{c}", None), getattr(x, f"k_ask_{c}", None)) for c in "HDA"]


def _tri(x, cols):
    return [_f(getattr(x, c, None)) for c in cols]


def _norm(v):
    if any(p is None for p in v):
        return v if any(p is not None for p in v) else [None, None, None]
    s = sum(v)
    return [round(p / s, 4) for p in v] if s > 0 else v


K_COLS = ["k_event", "k_vol"] + [f"k_{k}_{c}" for k in ("bid", "ask", "last") for c in "HDA"]


def _ligas_kalshi(r: pd.DataFrame, snap: Path) -> pd.DataFrame:
    """El registro de ligas guarda el precio de Kalshi de cuando se apuntó el partido (~2 semanas antes, casi siempre
    sin mercado). Se sustituye por la ÚLTIMA foto de precios ANTERIOR al inicio (kalshi_snapshots.csv), como en NBA,
    NFL y copas: el pick usa el precio más cercano al partido y nunca uno posterior al inicio."""
    if not snap.exists() or "match_id" not in r:
        return r
    s = pd.read_csv(snap)
    if s.empty:
        return r
    kick = dict(zip(r["match_id"], pd.to_datetime(r["kickoff_utc"], utc=True)))
    s = s[s["match_id"].isin(kick)].copy()
    s["_t"] = pd.to_datetime(s["snapshot_utc"], utc=True, format="ISO8601")
    s = s[s["_t"] < s["match_id"].map(kick)].sort_values("_t").drop_duplicates("match_id", keep="last").set_index("match_id")
    r = r.copy()
    has = r["match_id"].isin(s.index)
    for c in K_COLS:
        if c in s:
            r[c] = r[c].astype(object) if c in r else None
            r.loc[has, c] = r.loc[has, "match_id"].map(s[c]).to_numpy()
    return r


CASAS_LIGAS = "liga_casas.csv"          # fotos de las cuotas de las casas en ligas (solo-añadir, como las de Kalshi)
CASAS_COLS = ["match_id", "snapshot_utc", "eid", "mkt_H", "mkt_D", "mkt_A", "mkt_over", "n_books"]


def _ligas_casas(r: pd.DataFrame, now, getter=None, path: Path | None = None, *, clock=None) -> dict:
    """Cuotas de las casas (ESPN, mediana sin margen) para las 5 grandes ligas. El registro usa IDs de otra fuente;
    el evento de ESPN sale de stats.json (`eid`).
    - Partido por empezar: se descargan, y si cambiaron se apuntan en predictions/liga_casas.csv.
    - Partido empezado: solo la última foto apuntada ANTES del inicio (nunca cuotas en vivo).
    Solo se escribe con la hora real (no en simulaciones ni pruebas con otra fecha)."""
    clock = clock or (lambda: pd.Timestamp.now(tz="UTC"))
    path = path or P / CASAS_LIGAS
    hist = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=CASAS_COLS)
    hist["_t"] = pd.to_datetime(hist["snapshot_utc"], utc=True, format="ISO8601")
    kick = {x.match_id: pd.Timestamp(x.kickoff_utc) for x in r.itertuples()}
    kick = {m: (k.tz_localize("UTC") if k.tzinfo is None else k) for m, k in kick.items()}
    now = pd.Timestamp(now)
    pre_hist = hist[hist["_t"] < hist["match_id"].map(kick)].sort_values("_t").drop_duplicates("match_id", keep="last")
    last = {m: {c: _f(v) for c, v in row.items() if c.startswith(("mkt_", "n_"))} for m, row in pre_hist.set_index("match_id").iterrows()}
    last = {m: {c: v for c, v in d.items() if v is not None} for m, d in last.items()}
    if getter is False:
        return {m: d for m, d in last.items() if d and kick[m] <= now}
    try:
        st = json.loads((P / "stats.json").read_text(encoding="utf-8")).get("games", {})
    except (OSError, ValueError):
        st = {}
    from kalshi_intl.odds import consensus
    from .marcadores import LIGA_CODE
    if getter is None:
        from .data import _json as getter
    jobs = []
    for x in r.itertuples():
        eid, code = (st.get(f"liga:{x.match_id}") or {}).get("eid"), LIGA_CODE.get(x.competition)
        if eid and code and kick[x.match_id] > now:
            jobs.append((x.match_id, code, str(eid)))

    def one(j):
        mid, code, eid = j
        try:
            payload = getter(f"https://sports.core.api.espn.com/v2/sports/soccer/leagues/{code}/events/{eid}/competitions/{eid}/odds")
        except Exception:  # noqa: BLE001 - sin cuotas si ESPN falla
            return mid, eid, None, {}
        received = clock()
        odds = consensus((payload or {}).get("items", [])) if received < kick[mid] else {}
        return mid, eid, received, odds
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex:
        fresh = list(ex.map(one, jobs))
    out = {m: d for m, d in last.items() if d and kick[m] <= now}      # empezados: la última foto previa
    new = []
    for mid, eid, received, o in fresh:
        if not o:
            o = last.get(mid) or {}                                       # ESPN sin cuotas ahora: la última apuntada
        else:
            same = last.get(mid) and all(abs((last[mid].get(c) or 0) - (o.get(c) or 0)) < 5e-4 for c in ("mkt_H", "mkt_D", "mkt_A", "mkt_over"))
            if not same:
                new.append({"match_id": mid, "snapshot_utc": received.isoformat(), "eid": eid,
                            **{c: o.get(c) for c in CASAS_COLS[3:]}})
        if o:
            out[mid] = o
    real = abs(now - clock()) < pd.Timedelta(minutes=30)
    if new and real:
        path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(new, columns=CASAS_COLS).to_csv(path, mode="a", header=not path.exists(), index=False)
    return out


def games_ligas(now, odds_getter=None) -> list:
    reg = P / "registry.csv"
    if not reg.exists():
        return []
    r = pd.read_csv(reg)
    r = r.drop_duplicates("match_id", keep="last") if "match_id" in r else r
    r = _ligas_kalshi(r, P / "kalshi_snapshots.csv")
    r["t"] = _when(r["kickoff_utc"])
    r = r[r["t"] > now - pd.Timedelta(days=WINDOW_DAYS)].sort_values("t")
    lat = _lat()
    casas = _ligas_casas(r, now, odds_getter)
    out = []
    for x in r.itertuples():
        model = _tri(x, ["p_H", "p_D", "p_A"])
        kal = _ktri(x)
        k3 = kalshi3(x)
        cs = casas.get(x.match_id, {})
        books = _norm([_f(cs.get(f"mkt_{c}")) for c in "HDA"])
        c3 = books if all(v is not None for v in books) else None
        final, src = combine3(k3, c3, model, load_weights("futbol")) if all(v is not None for v in model) else (model, "modelo")
        final = [round(v, 4) for v in final] if final else model
        pick, prob = _pick([x.home, "Empate", x.away], final)
        out.append({"sport": "liga", "id": str(getattr(x, "match_id", "")), "code": LIGA_CODE.get(x.competition), "comp": x.competition,
                    "t": x.t.isoformat(), "home": x.home, "away": x.away, "three": True,
                    "pick": pick, "prob": prob, "src": src, "fp": final,
                    "rows": [["Modelo", model], ["Casas", books], ["Kalshi", kal]],
                    "kp": _kp(x, "_cal", book_over=_f(cs.get("mkt_over"))),
                    "extra": _soccer_extra(x, cal=True) + [["Bajas local / visita", _bajas_fut(x, lat)]], "inj": None,
                    "picks": soccer_picks(x.home, x.away, final, src,
                                          {1.5: _f(getattr(x, "p_over_1_5_cal", None)), 2.5: _f(getattr(x, "p_over_2_5_cal", None))},
                                          _f(getattr(x, "p_btts_cal", None)), kalshi3=kal,
                                          book_over=_f(cs.get("mkt_over")))})
    return out


def _kp(x, sfx, book_over=None, goals_ok=True) -> dict:
    """Probabilidades clave de la ventana del partido (goles): modelo calibrado; más de 2,5 combinado con las casas."""
    g = lambda c: _f(getattr(x, c, None))
    o25, src = over25(g(f"p_over_2_5{sfx}"), book_over)
    lh, la = g("lambda_h"), g("lambda_a")
    out = {"o25": None if o25 is None else round(o25, 4), "o25src": src, "xg": None if lh is None or la is None else round(lh + la, 2), "xgh": lh, "xga": la}
    if goals_ok:
        out.update({"o15": g(f"p_over_1_5{sfx}"), "o35": g(f"p_over_3_5{sfx}"), "btts": g(f"p_btts{sfx}")})
    else:                                                     # selecciones: los goles del modelo solos no son fiables
        out.update({"xg": None, "xgh": None, "xga": None})
        if src == "modelo":
            out["o25"] = None
    return out


def _soccer_extra(x, cal):
    g = lambda c: _f(getattr(x, c, None))
    sfx = "_cal" if cal else ""
    pc = lambda v: "—" if v is None else f"{100 * v:.0f}%"
    return [["Más de 1.5 / 2.5 / 3.5 goles", " / ".join(pc(g(f"p_over_{k}{sfx}")) for k in ("1_5", "2_5", "3_5"))],
            ["Ambos anotan", pc(g(f"p_btts{sfx}"))],
            ["Gana por 2+ local / visita", f"{pc(g(f'p_home_m1_5{sfx}'))} / {pc(g(f'p_away_m1_5{sfx}'))}"]]


def _stakes() -> dict:
    f = P / "stakes_upcoming.csv"
    if not f.exists():
        return {}
    d = pd.read_csv(f, dtype={"event_id": str})
    return {r.event_id: [t for t, flag in ((r.home, r.nostake_h), (r.away, r.nostake_a)) if flag == 1] for r in d.itertuples()}


def games_intl(now, finals) -> list:
    reg = P / "intl_registry.csv"
    if not reg.exists():
        return []
    r = pd.read_csv(reg, dtype={"event_id": str})
    r = (r.sort_values("created_utc") if "created_utc" in r else r).drop_duplicates("event_id", keep="last")
    snap = P / "intl_kalshi_snapshots.csv"
    if snap.exists():
        s = _latest(snap)
        for c in [c for c in s.columns if c.startswith(("k_mid_", "k_bid_", "k_ask_", "mkt_", "p_over_1_5", "p_over_3_5", "p_home_m1_5", "p_away_m1_5"))]:
            r[c] = r["event_id"].map(s[c]).combine_first(r[c] if c in r else pd.Series(np.nan, index=r.index))
    r["t"] = _when(r["kickoff_utc"])
    r = r[r["t"] > now - pd.Timedelta(days=WINDOW_DAYS)].sort_values("t")
    lat = _lat()
    stakes = _stakes()
    out = []
    for x in r.itertuples():
        fsport = "intl" if x.grupo == "selecciones" else "club"           # deporte en final_shadow
        valid = x.grupo != "ligas" or publishable(x.code, getattr(x, "partidos_previos_local", None), getattr(x, "partidos_previos_visita", None))
        sport = "liga" if x.grupo == "ligas" and x.code in LEAGUE_TARGETS else fsport
        model, books = _tri(x, ["p_H", "p_D", "p_A"]), _norm(_tri(x, ["mkt_H", "mkt_D", "mkt_A"]))
        fin = finals.get((fsport, x.event_id))
        if not valid:                                # competición aún sin validar: el pick sale solo del mercado
            final, src = market_only(_ktri(x), books if all(v is not None for v in books) else None)
            final = [round(v, 4) for v in final] if final else [None, None, None]
        elif fin is not None and pd.notna(fin.final_H):
            final, src = [_f(fin.final_H), _f(fin.final_D), _f(fin.final_A)], source_label(fin.final_source)
        else:
            final, src = model, "modelo"
        pick, prob = _pick([x.home, "Empate", x.away], final)
        extra = (_soccer_extra(x, cal=False) if valid else []) + [["Bajas local / visita", _bajas_fut(x, lat)]]
        if not valid:
            extra.append(["Aviso", "Competición nueva aún sin validar: el pick sale solo de las casas o Kalshi (NUEVAS_LIGAS.md)."])
        if sport == "intl":
            extra.append(["Aviso", "En selecciones, los mercados de goles del modelo son poco fiables."])
        out.append({"sport": sport, "espn": True, "id": x.event_id, "code": x.code, "comp": x.competicion + (" · sede neutral" if x.neutral else ""), "t": x.t.isoformat(),
                    "home": x.home, "away": x.away, "three": True, "pick": pick, "prob": prob, "src": src, "fp": final,
                    "rows": [["Modelo" if valid else "Modelo (en validación)", model], ["Casas", books], ["Kalshi", _ktri(x)]],
                    "kp": _kp(x, "", book_over=_f(getattr(x, "mkt_over", None)), goals_ok=sport != "intl" and valid),
                    "extra": extra, "inj": None, "nostake": stakes.get(x.event_id, []),
                    "picks": soccer_picks(x.home, x.away, final, src,
                                          {1.5: _f(getattr(x, "p_over_1_5", None)), 2.5: _f(getattr(x, "p_over_2_5", None))},
                                          _f(getattr(x, "p_btts", None)), goals_ok=sport != "intl" and valid,
                                          book_over=_f(getattr(x, "mkt_over", None)),
                                          kalshi3=_ktri(x))})
    return out


# Catálogo de la sección «Ligas» (estilo Oddster): código -> (nombre, país, tipo). País = clave de COUNTRIES.
CATALOG = [
    ("esp.1", "LaLiga", "esp", "Primera división"), ("esp.2", "LaLiga 2", "esp", "Segunda división"), ("esp.copa_del_rey", "Copa del Rey", "esp", "Copa nacional"),
    ("eng.1", "Premier League", "eng", "Primera división"), ("eng.2", "Championship", "eng", "Segunda división"),
    ("eng.fa", "FA Cup", "eng", "Copa nacional"), ("eng.league_cup", "Copa de la Liga", "eng", "Copa nacional"),
    ("ita.1", "Serie A", "ita", "Primera división"), ("ita.2", "Serie B", "ita", "Segunda división"), ("ita.coppa_italia", "Coppa Italia", "ita", "Copa nacional"),
    ("ger.1", "Bundesliga", "ger", "Primera división"), ("ger.2", "2. Bundesliga", "ger", "Segunda división"), ("ger.dfb_pokal", "Copa de Alemania", "ger", "Copa nacional"),
    ("fra.1", "Ligue 1", "fra", "Primera división"), ("fra.2", "Ligue 2", "fra", "Segunda división"), ("fra.coupe_de_france", "Copa de Francia", "fra", "Copa nacional"),
    ("uefa.champions", "Champions League", "uefa", "Copa internacional"), ("uefa.europa", "Europa League", "uefa", "Copa internacional"),
    ("uefa.europa.conf", "Conference League", "uefa", "Copa internacional"),
    ("nba", "NBA", "usa", "Baloncesto"), ("nfl", "NFL", "usa", "Fútbol americano"), ("usa.1", "MLS", "usa", "Primera división"),
    ("por.1", "Liga Portugal", "por", "Primera división"), ("ned.1", "Eredivisie", "ned", "Primera división"),
    ("bel.1", "Liga de Bélgica", "bel", "Primera división"), ("tur.1", "Superliga", "tur", "Primera división"),
    ("sco.1", "Premiership", "sco", "Primera división"), ("mex.1", "Liga MX", "mex", "Primera división"),
    ("bra.1", "Brasileirão", "bra", "Primera división"), ("arg.1", "Liga Profesional", "arg", "Primera división"),
    ("ksa.1", "Liga Saudí", "ksa", "Primera división"),
    ("conmebol.libertadores", "Copa Libertadores", "conmebol", "Copa internacional"), ("conmebol.sudamericana", "Copa Sudamericana", "conmebol", "Copa internacional"),
    ("fifa.world", "Mundial", "world", "Selecciones"), ("fifa.worldq.uefa", "Eliminatorias UEFA", "world", "Selecciones"),
    ("fifa.worldq.conmebol", "Eliminatorias CONMEBOL", "world", "Selecciones"), ("uefa.nations", "Nations League", "world", "Selecciones"),
    ("uefa.euro", "Eurocopa", "world", "Selecciones"), ("uefa.euroq", "Clasificación Eurocopa", "world", "Selecciones"),
    ("conmebol.america", "Copa América", "world", "Selecciones"), ("fifa.friendly", "Amistosos", "world", "Selecciones"),
]
COUNTRIES = {"esp": "España", "eng": "Inglaterra", "ita": "Italia", "ger": "Alemania", "fra": "Francia", "uefa": "Europa (UEFA)",
             "usa": "Estados Unidos", "por": "Portugal", "ned": "Países Bajos", "bel": "Bélgica", "tur": "Turquía", "sco": "Escocia",
             "mex": "México", "bra": "Brasil", "arg": "Argentina", "ksa": "Arabia Saudí", "conmebol": "Sudamérica (CONMEBOL)",
             "world": "Selecciones"}
FLAG = "https://a.espncdn.com/i/teamlogos/countries/500/{}.png"


def catalog(logos) -> list:
    """Competiciones que cubre la página (las nuevas, solo si pasaron la validación)."""
    out = []
    for code, name, cc, tipo in CATALOG:
        sport = code if code in ("nba", "nfl") else None
        out.append({"code": code, "name": name, "cc": cc, "country": COUNTRIES[cc], "tipo": tipo,
                    "beta": code in GROUPS["ligas"]["target"] and code not in PUBLICAR,
                    "flag": FLAG.format(cc) if len(cc) == 3 and cc not in ("uefa",) else None,
                    "logo": logos.comp(sport, code) if sport else logos.comp("soccer", code)})
    return out


MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


def _fecha(t) -> str:
    """«4 dic 2026, 00:19» (en español; strftime daría el mes en inglés)."""
    t = pd.Timestamp(t)
    return f"{t.day} {MESES[t.month - 1]} {t.year}, {t:%H:%M}"


def collect(now=None, score_getter=None) -> dict:
    global P
    from . import resumen as _r
    P = _r.P                                   # misma carpeta que PREDICCIONES.md (las pruebas la cambian)
    now = now or pd.Timestamp.now(tz=TZ)
    finals = _final_picks()
    games = games_us("nba", now, finals) + games_us("nfl", now, finals) + games_ligas(now, odds_getter=score_getter) + games_intl(now, finals)
    games.sort(key=lambda g: g["t"])
    try:
        scores = fetch_scores(games, now, getter=score_getter) if score_getter is not False else {}
    except Exception:  # noqa: BLE001 - sin marcadores, la página sigue funcionando
        scores = {}
    logos = Logos.load(P / "logos.json")
    try:
        stats = json.loads((P / "stats.json").read_text(encoding="utf-8")).get("games", {})
    except (OSError, ValueError):
        stats = {}
    try:
        lineups = json.loads((P / "lineups.json").read_text(encoding="utf-8")).get("games", {})
    except (OSError, ValueError):
        lineups = {}
    try:
        players = json.loads((P / "jugadores.json").read_text(encoding="utf-8")).get("picks", [])
    except (OSError, ValueError):
        players = []
    try:                                                  # cuotas por casa (The Odds API) para el contraste de casas
        from kalshi_external.casas_libro import latest as _libros
        libros_df = pd.read_csv(P / "casas_por_casa.csv")
    except (OSError, ValueError, ImportError):
        libros_df = None
    for g in games:
        try:
            g["libros"] = _libros(g["home"], g["away"], g["t"], {g["sport"], g.get("code")}, df=libros_df) if libros_df is not None else []
        except Exception:  # noqa: BLE001 - sin contraste, la página sigue
            g["libros"] = []
    try:                                                  # NFL: eficiencia por jugada (nflverse), descriptiva
        epa = json.loads((P / "nfl_epa.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        epa = {}
    for g in games:
        if g["sport"] == "nfl" and str(g.get("id")) in (epa.get("games") or {}):
            g["epa"] = {**epa["games"][str(g["id"])], "n": epa.get("n_equipos", 32)}
        g["hlogo"], g["alogo"] = (logos.team(g["sport"], g["home"], g.get("code")),
                                  logos.team(g["sport"], g["away"], g.get("code")))
        g["clogo"] = logos.comp(g["sport"], g.get("code"))
        g["st"] = stats.get(f"{g['sport']}:{g['id']}")
        g["xi"] = lineups.get(f"{g['sport']}:{g['id']}")
    for g in games:
        sc = scores.get(f"{g['sport']}:{g.get('id')}")
        started = pd.Timestamp(g["t"]) <= now
        g["state"] = sc["state"] if sc else ("in" if started and pd.Timestamp(g["t"]) > now - pd.Timedelta(hours=3) else ("post" if started else "pre"))
        g["score"] = [sc["hs"], sc["as"]] if sc and sc["hs"] is not None and sc["state"] != "pre" else None
        g["detail"] = sc["detail"] if sc else ""
        g["ev"] = (sc or {}).get("ev") or []
        g["hit"] = hit(g, sc)
        for p in g.get("picks") or []:
            p["hit"] = pick_hit(g, p, sc)
    from .analisis import _fiab, analyze
    from .estadisticas import comp_names
    fiab = _fiab()
    for g in games:
        try:
            g["an"] = analyze(g, fiab, comp_names())
        except Exception:  # noqa: BLE001 - un análisis que falla no rompe la página
            g["an"] = None
    from .estadisticas import comp_names
    for g in games:                                      # código de competición también para NBA/NFL (sección Ligas)
        g.setdefault("code", g["sport"] if g["sport"] in ("nba", "nfl") else None)
        if not g.get("code"):
            g["code"] = g["sport"]
    try:
        from .combinadas import record_picks, update as combis_update
        # los registros (combinadas fijadas, aciertos) solo se escriben con la hora REAL: una simulación con otra fecha
        # (pruebas, reconstrucciones) no debe crear ni resolver combinadas
        real = abs(pd.Timestamp(now) - pd.Timestamp.now(tz=TZ)) < pd.Timedelta(minutes=30)
        combis = combis_update(games, now, P, TZ, write=real)
        if real:
            record_picks(games, P, TZ)
    except Exception as ex:  # noqa: BLE001 - sin registro de combinadas, la página calcula las suyas
        print("AVISO combinadas:", type(ex).__name__, ex); combis = {}
    return {"updated": now.isoformat(), "tz": TZ, "games": games, "codes": comp_names(), "catalog": catalog(logos), "combis": combis,
            "players": [{k: p.get(k) for k in ("sport", "gid", "player", "stat", "line", "p", "bid", "ask", "team", "team_name", "logo",
                                                "partido", "t", "proy", "p_modelo", "hit", "valor", "ticker")} for p in players]}


def render(data: dict) -> str:
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    return TEMPLATE.replace("__DATA__", payload).replace("__UPDATED__", html.escape(_fecha(data["updated"])))


from .marca import apply as _marca  # noqa: E402

TEMPLATE = _marca(Path(__file__).with_name("pagina_template.html").read_text(encoding="utf-8"))


def main(out="docs/index.html"):
    data = collect()
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(render(data), encoding="utf-8")
    (p.parent / ".nojekyll").write_text("", encoding="utf-8")
    (p.parent / "legal.html").write_text(_marca(Path(__file__).with_name("legal.html").read_text(encoding="utf-8")), encoding="utf-8")
    print(f"{out} generado: {len(data['games'])} partidos")


if __name__ == "__main__":
    main()
