"""ClubElo (clubelo.com) en las copas europeas: conector + prueba pre-registrada (CLUBELO_RESEARCH.md).

ClubElo solo sirve HTTP; esta prueba corre en un flujo de GitHub (`clubelo_research.yml`). Los datos de ClubElo no se
publican en el repositorio: se guardan en la caché del flujo.

    python -m kalshi_intl.clubelo fetch     # fotos diarias (día anterior a cada partido)
    python -m kalshi_intl.clubelo nombres   # emparejamiento ESPN -> ClubElo y cobertura
    python -m kalshi_intl.clubelo prueba    # combinador B (control) vs V (+ClubElo) -> reports/clubelo.json
"""
from __future__ import annotations

import difflib
import json
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

URL = "http://api.clubelo.com/{d}"
CACHE = Path("data/clubelo")
FIRST = "2020-07-01"
COUNTRY = {"eng": "ENG", "esp": "ESP", "ita": "ITA", "ger": "GER", "fra": "FRA", "por": "POR", "ned": "NED", "bel": "BEL",
           "tur": "TUR", "sco": "SCO", "aut": "AUT", "sui": "SUI", "gre": "GRE", "den": "DEN", "nor": "NOR", "swe": "SWE",
           "rou": "ROM", "isr": "ISR", "cyp": "CYP"}
# Alias escritos a mano (ESPN -> ClubElo) para los que la normalización no resuelve.
ALIAS = {
    "Manchester City": "Man City", "Manchester United": "Man United", "Paris Saint-Germain": "Paris SG",
    "Atlético Madrid": "Atletico", "Atletico Madrid": "Atletico", "Bayern Munich": "Bayern", "Borussia Dortmund": "Dortmund",
    "Bayer Leverkusen": "Leverkusen", "Internazionale": "Inter", "AC Milan": "Milan", "Borussia Mönchengladbach": "Gladbach",
    "Eintracht Frankfurt": "Frankfurt", "Real Sociedad": "Sociedad", "Athletic Club": "Bilbao", "Real Betis": "Betis",
    "Nottingham Forest": "Forest", "Wolverhampton Wanderers": "Wolves", "Tottenham Hotspur": "Tottenham",
    "Sporting CP": "Sporting", "Red Star Belgrade": "Crvena Zvezda", "F.C. København": "FC Kobenhavn",
    "Sparta Prague": "Sparta Praha", "Slavia Prague": "Slavia Praha", "Red Bull Salzburg": "Salzburg",
    "Olympiacos": "Olympiakos", "Shakhtar Donetsk": "Shakhtar", "Dynamo Kyiv": "Dynamo Kyiv",
}
STOP = {"fc", "cf", "afc", "sc", "ac", "as", "ss", "ssc", "us", "fk", "sk", "nk", "if", "bk", "ff", "cd", "sv", "vfl", "vfb",
        "tsg", "rc", "rcd", "ogc", "osc", "club", "de", "cp", "sad", "kv", "krc", "rsc", "pfc", "gnk", "hnk", "jk", "ks",
        "aik", "the", "calcio", "1", "04", "05", "09", "1846", "1899", "1909", "1913", "1919"}
_S = requests.Session()
_S.headers["User-Agent"] = "mocha-picks-research/1.0"


def norm(s: str) -> str:
    s = str(s).replace("ø", "o").replace("Ø", "O").replace("æ", "ae").replace("ß", "ss").replace("ł", "l")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'’]", "", s)                 # «F.C.» -> «fc», «D'Escaldes» -> «descaldes»
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(w for w in s.split() if w not in STOP)


# ── descarga ───────────────────────────────────────────────────────────────────────────────────────────────────────
def snapshot(day: str, cache: Path = CACHE) -> pd.DataFrame:
    """Foto de ClubElo de un día (todos los clubes con su Elo válido ese día)."""
    p = cache / f"{day}.csv"
    if not p.exists():
        for i in range(4):
            try:
                r = _S.get(URL.format(d=day), timeout=30)
                if r.ok and r.text.startswith("Rank"):
                    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(r.text, encoding="utf-8")
                    break
                _log(f"ClubElo {day}: HTTP {r.status_code} {r.text[:80]!r}")
            except requests.RequestException as e:
                _log(f"ClubElo {day}: {type(e).__name__} {str(e)[:120]}")
            time.sleep(2 * (i + 1))
        else:
            return pd.DataFrame(columns=["Club", "Country", "Elo"])
        time.sleep(0.3)
    return pd.read_csv(p)[["Club", "Country", "Elo"]]


def _log(msg: str):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def matches() -> tuple[pd.DataFrame, pd.DataFrame]:
    from .data import load_group
    _log("cargando partidos de ESPN (grupo clubes)…")
    g = load_group("clubes", verbose=False)
    t = g[g["target"] & (g["date"] >= FIRST)].copy()
    _log(f"{len(g)} partidos, {len(t)} de copas europeas desde {FIRST}")
    return g, t


def days(t: pd.DataFrame) -> list[str]:
    return sorted({(d - pd.Timedelta(days=1)).strftime("%Y-%m-%d") for d in pd.to_datetime(t["date"]).dt.normalize()})


def fetch():
    _, t = matches()
    ds = days(t)
    _log(f"ClubElo: {len(ds)} fotos ({sum((CACHE / f'{d}.csv').exists() for d in ds)} ya en caché)")
    if not len(snapshot(ds[0])) and not len(snapshot(ds[len(ds) // 2])):
        _log("ClubElo no responde: se detiene sin seguir intentando"); sys.exit(1)
    ok = 0
    with ThreadPoolExecutor(4) as ex:
        for i, n in enumerate(ex.map(lambda d: len(snapshot(d)), ds), 1):
            ok += n > 0
            if i % 25 == 0:
                _log(f"  {i}/{len(ds)}")
    _log(f"ClubElo: {ok}/{len(ds)} fotos")


# ── nombres ────────────────────────────────────────────────────────────────────────────────────────────────────────
def team_country(g: pd.DataFrame) -> dict:
    """País (código ClubElo) de cada equipo según la liga del feed en la que más juega."""
    f = g[~g["target"]]
    x = pd.concat([f[["home_id", "code"]].set_axis(["id", "code"], axis=1), f[["away_id", "code"]].set_axis(["id", "code"], axis=1)])
    x["c"] = x["code"].str.split(".").str[0].map(COUNTRY)
    x = x.dropna(subset=["c"])
    return x.groupby("id")["c"].agg(lambda s: s.value_counts().index[0]).to_dict()


def match_names(teams: pd.DataFrame, clubs: pd.DataFrame, country: dict) -> pd.DataFrame:
    """teams: columnas id, n (ESPN). clubs: Club, Country (ClubElo, todos los que aparecen). -> id, n, club, como."""
    clubs = clubs.drop_duplicates("Club").copy()
    clubs["k"] = clubs["Club"].map(norm)
    names = set(clubs["Club"])
    out = []
    for _, r in teams.iterrows():
        c, how = None, None
        pais = country.get(r["id"])
        pool = clubs[clubs["Country"] == pais] if pais else clubs
        if r["n"] in ALIAS and ALIAS[r["n"]] in names:
            c, how = ALIAS[r["n"]], "alias"
        k = norm(r["n"])
        for cand, lab in ((pool, "país"), (clubs, "global")):
            if c:
                break
            eq = cand[cand["k"] == k]
            if len(eq) == 1:
                c, how = eq["Club"].iloc[0], f"igual-{lab}"; break
            kw = set(k.split())
            inc = cand[cand["k"].map(lambda s: bool(s) and (set(s.split()) <= kw or kw <= set(s.split())))]
            if len(inc) == 1:
                c, how = inc["Club"].iloc[0], f"incluido-{lab}"; break
            best = difflib.get_close_matches(k, cand["k"].tolist(), n=2, cutoff=0.85)
            if len(best) == 1 or (len(best) == 2 and difflib.SequenceMatcher(None, k, best[0]).ratio()
                                  - difflib.SequenceMatcher(None, k, best[1]).ratio() > 0.05):
                c, how = cand.loc[cand["k"] == best[0], "Club"].iloc[0], f"parecido-{lab}"; break
        sug = difflib.get_close_matches(k, clubs["k"].tolist(), n=3, cutoff=0.5) if not c else []
        out.append({"id": r["id"], "n": r["n"], "pais": pais, "club": c, "como": how,
                    "sugerencias": [clubs.loc[clubs["k"] == s, "Club"].iloc[0] for s in sug]})
    return pd.DataFrame(out)


def elo_table(t: pd.DataFrame, g: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Elo de ClubElo de cada equipo el día anterior al partido. Devuelve (partidos con elo_h, elo_a; tabla de nombres)."""
    ds = days(t)
    with ThreadPoolExecutor(1) as ex:
        snaps = dict(zip(ds, ex.map(snapshot, ds)))
    clubs = pd.concat(snaps.values()).drop_duplicates("Club")[["Club", "Country"]]
    teams = pd.concat([t[["home_id", "home"]].set_axis(["id", "n"], axis=1),
                       t[["away_id", "away"]].set_axis(["id", "n"], axis=1)]).drop_duplicates("id")
    m = match_names(teams, clubs, team_country(g))
    club = m.set_index("id")["club"].to_dict()
    look = {d: s.set_index("Club")["Elo"].to_dict() for d, s in snaps.items()}
    prev = (pd.to_datetime(t["date"]).dt.normalize() - pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d")
    t = t.assign(_d=prev.to_numpy())
    t["elo_h"] = [look.get(d, {}).get(club.get(h)) for d, h in zip(t["_d"], t["home_id"])]
    t["elo_a"] = [look.get(d, {}).get(club.get(a)) for d, a in zip(t["_d"], t["away_id"])]
    return t.drop(columns="_d"), m


def nombres():
    g, t = matches()
    t, m = elo_table(t, g)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_colwidth", 60)
    print(m.sort_values(["como", "n"]).to_string(index=False))
    cov = float(t[["elo_h", "elo_a"]].notna().all(1).mean())
    print(f"\nCobertura: {cov:.1%} de {len(t)} partidos; sin emparejar: {m['club'].isna().sum()} de {len(m)} equipos")
    return cov


# ── prueba ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def _X(d: pd.DataFrame, arm: str) -> np.ndarray:
    P = np.clip(d[["p_H", "p_D", "p_A"]].to_numpy(float), 1e-6, 1)
    base = np.c_[np.log(P[:, 0] / P[:, 2]), np.log(P[:, 1] / (1 - P[:, 1]))]
    e = ((d["elo_h"] - d["elo_a"]) / 100).to_numpy(float)[:, None]
    return {"B": base, "V": np.c_[base, e], "E": e}[arm]


def stack(r: pd.DataFrame, arm: str) -> np.ndarray:
    """Combinador con ventana creciente por temporada: cada temporada se predice con un modelo entrenado en las anteriores."""
    from sklearn.linear_model import LogisticRegression
    out = np.full((len(r), 3), np.nan)
    seasons = sorted(r["temporada"].unique())
    for s in seasons[1:]:
        tr, te = (r["temporada"] < s).to_numpy(), (r["temporada"] == s).to_numpy()
        m = LogisticRegression(C=1.0, max_iter=2000).fit(_X(r[tr], arm), r.loc[tr, "y"])
        out[te] = m.predict_proba(_X(r[te], arm))[:, np.argsort(m.classes_)]
    return out


def prueba():
    from kalshi_nba.backtest import paired_bootstrap
    from .ligas import ece_top
    from .model import CONFIGS, GROUP_FEATURES, IntlEngine, walk_forward
    from .odds import fetch as odds
    from .tiros import DEV, _ll
    g, t = matches()
    t, m = elo_table(t, g)
    f = IntlEngine(CONFIGS["clubes"]).process(g)
    r = walk_forward(f, first_year=2020, features=GROUP_FEATURES["clubes"], et_as_draw=True)
    r = r.merge(t[["event_id", "elo_h", "elo_a"]], on="event_id", how="left")
    cov = {"partidos": int(len(r)), "con_clubelo": int(r[["elo_h", "elo_a"]].notna().all(1).sum())}
    r = r.dropna(subset=["elo_h", "elo_a"]).sort_values("date").reset_index(drop=True)
    r["y"] = r["res"].map({"H": 0, "D": 1, "A": 2})
    preds = {"base": r[["p_H", "p_D", "p_A"]].to_numpy(float), "B": stack(r, "B"), "V": stack(r, "V"), "E": stack(r, "E")}
    ok = ~np.isnan(preds["B"]).any(1) & (r["temporada"] >= DEV[0]).to_numpy()
    r = r[ok].reset_index(drop=True)
    preds = {k: v[ok] for k, v in preds.items()}

    def block(mask, a="B", b="V"):
        x = r[mask]; y = x["y"].to_numpy()
        if len(x) < 30:
            return {"n": int(len(x))}
        P = {k: v[mask] for k, v in preds.items()}
        res = {"n": int(len(x)), "mejora_V_vs_B": paired_bootstrap(_ll(P[a], y), _ll(P[b], y), x["date"]),
               "mejora_V_vs_base": paired_bootstrap(_ll(P["base"], y), _ll(P[b], y), x["date"])}
        for k, p in P.items():
            res[k] = {"ll": round(float(_ll(p, y).mean()), 5), "brier": round(float(((p - np.eye(3)[y]) ** 2).sum(1).mean()), 5),
                      "ece": round(ece_top(p, y), 4), "acierto": round(float((p.argmax(1) == y).mean()), 4)}
        return res
    dev = (r["temporada"] <= DEV[1]).to_numpy()
    out = {"cobertura": cov, "desarrollo": block(dev), "confirmacion": block(~dev),
           "por_competicion_confirmacion": {c: block(~dev & (r["competicion"] == c).to_numpy()) for c in r["competicion"].unique()},
           "por_temporada": {s: block((r["temporada"] == s).to_numpy()) for s in sorted(r["temporada"].unique())}}
    c = out["confirmacion"]
    lo, hi = c["mejora_V_vs_B"]["ic95_inf"], c["mejora_V_vs_B"]["ic95_sup"]
    comp_hi = [v["mejora_V_vs_B"]["ic95_sup"] for v in out["por_competicion_confirmacion"].values() if v.get("n", 0) >= 100]
    if lo > 0 and c["V"]["ece"] <= c["B"]["ece"] + 0.005:
        out["veredicto"] = "PASA"
    elif c["n"] >= 300 and hi < 0.002 and all(h < 0.002 for h in comp_hi):
        out["veredicto"] = "NO_AYUDA"
    else:
        out["veredicto"] = "NO_CONCLUYENTE"
    with ThreadPoolExecutor(8) as ex:              # descriptivo: brecha con las casas (cuotas de ESPN)
        mk = pd.DataFrame(list(ex.map(lambda q: odds(q[0], str(q[1]), Path("data/intl/odds")), zip(r["code"], r["event_id"]))))
    have = mk[["mkt_H", "mkt_D", "mkt_A"]].notna().all(1).to_numpy() & ~dev if len(mk.columns) else np.zeros(len(r), bool)
    if have.any():
        M = mk.loc[have, ["mkt_H", "mkt_D", "mkt_A"]].to_numpy(float); M = M / M.sum(1, keepdims=True)
        y = r.loc[have, "y"].to_numpy(); lk = _ll(M, y).mean()
        out["brecha_confirmacion"] = {"n": int(have.sum()), "casas": round(float(lk), 5),
                                      **{k: round(float(_ll(v[have], y).mean() - lk), 5) for k, v in preds.items()}}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/clubelo.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "prueba"
    if cmd == "nombres":                 # protocolo: sin 90 % de cobertura no se mira ningún resultado
        sys.exit(0 if nombres() >= 0.9 else 1)
    {"fetch": fetch, "prueba": prueba}[cmd]()
