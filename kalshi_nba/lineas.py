"""Probabilidades de líneas de córners, remates y remates a puerta (LINEAS_RESEARCH.md, issue #118).

* `fit(...)` / `prob_over(...)`: lo que usa la página (binomial negativa sobre el «esperado» recalibrado).
* `python -m kalshi_nba.lineas`: la validación pre-registrada -> reports/lineas.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

LAST, MIN_N, MIN_VENUE = 10, 3, 4
MARKETS = {"corners": ("cor_f", "cor_a", (8.5, 9.5, 10.5)),
           "shots": ("sh_f", "sh_a", (22.5, 24.5, 26.5)),
           "sot": ("sot_f", "sot_a", (7.5, 8.5, 9.5))}
DEV, CONF = (2019, 2022), 2023
PARAMS = Path(__file__).with_name("lineas_params.json")


# ------------------------------------------------------------------ modelo
def prob_over(mu: float, line: float, a: float, b: float, r: float, delta: float = 0.0) -> float:
    m = max(a + b * mu + delta, 0.5)
    return float(1 - stats.nbinom.cdf(np.floor(line), r, r / (r + m)))


def fit(mu: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """a, b, r por máxima verosimilitud de y ~ BinNeg(media a + b·mu, dispersión r)."""
    mu, y = np.asarray(mu, float), np.asarray(y, float)

    def nll(th):
        a, b, lr = th
        m = np.clip(a + b * mu, 0.5, None)
        r = np.exp(lr)
        return -stats.nbinom.logpmf(y, r, r / (r + m)).sum()
    x0 = np.array([0.3 * y.mean(), 0.7, np.log(20.0)])
    res = optimize.minimize(nll, x0, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-4, "fatol": 1e-3})
    a, b, lr = res.x
    return float(a), float(b), float(np.exp(lr))


def lineas_partido(exp: dict, params_path: Path = PARAMS, code: str | None = None, deltas: dict | None = None, t=None) -> dict | None:
    """{mercado: [[línea, prob. de más]]} solo para los mercados que pasaron la validación pre-registrada.
    Si el mercado lleva «nivel_liga» (segunda prueba, issue #131), se suma el desplazamiento δ de la competición con
    los partidos terminados en los 365 días ANTERIORES al inicio `t` (nunca partidos posteriores)."""
    try:
        P = json.loads(params_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    out = {}
    for k, q in P.items():
        mu = exp.get(k)
        if q.get("pasa") and mu is not None:
            d = delta_en(deltas, k, code, t) if q.get("nivel_liga") else 0.0
            out[k] = [[L, round(prob_over(mu, L, q["a"], q["b"], q["r"], d), 3)] for L in q["lineas"]]
    return out or None


DELTA_DAYS, DELTA_MIN, DELTA_HIST = 365, 50, 800


def _ns(t) -> np.datetime64:
    t = pd.Timestamp(t)
    return (t.tz_convert("UTC").tz_localize(None) if t.tzinfo else t).to_datetime64()


def delta_en(deltas: dict | None, k: str, code: str | None, t) -> float:
    """δ de la competición `code` para un partido que empieza en `t`: media de (real − (a + b·μ)) en sus partidos de
    los 365 días previos (al menos 50); si no, 0."""
    serie = ((deltas or {}).get(k) or {}).get(code)
    if serie is None or t is None:
        return 0.0
    tt, cs = serie
    q = _ns(t)
    lo, hi = np.searchsorted(tt, q - np.timedelta64(DELTA_DAYS, "D"), side="left"), np.searchsorted(tt, q, side="left")
    return float((cs[hi] - cs[lo]) / (hi - lo)) if hi - lo >= DELTA_MIN else 0.0


def deltas_actuales(rows: pd.DataFrame, now, params_path: Path = PARAMS) -> dict:
    """Para los mercados con «nivel_liga»: {mercado: {competición: (horas de inicio, suma acumulada de residuos)}} con los
    partidos terminados de los últimos ~2 años. `delta_en` saca de ahí el δ de cada partido según su hora de inicio."""
    try:
        P = json.loads(params_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    ks = [k for k, q in P.items() if q.get("pasa") and q.get("nivel_liga")]
    if not ks or rows is None or rows.empty:
        return {}
    now = pd.Timestamp(now)
    now = now.tz_localize("UTC") if now.tzinfo is None else now
    t = pd.to_datetime(rows["t"], utc=True)
    m = expected(rows[(t >= now - pd.Timedelta(days=DELTA_HIST)) & (t < now)].assign(t=t))
    out = {}
    for k in ks:
        x = m[m[f"mu_{k}"].notna() & m[f"y_{k}"].notna()].sort_values("t")
        x = x.assign(_r=x[f"y_{k}"] - (P[k]["a"] + P[k]["b"] * x[f"mu_{k}"]))
        out[k] = {c: (g["t"].dt.tz_convert(None).to_numpy("datetime64[ns]"), np.concatenate([[0.0], np.cumsum(g["_r"].to_numpy(float))]))
                  for c, g in x.groupby("code")}
    return out


# ------------------------------------------------------------------ datos
def _events() -> list:
    from .estadisticas import soccer_codes
    clubs, _ = soccer_codes()
    ev = {}
    for c in clubs:
        for f in sorted(Path("data/stats", c).glob("20*.json")):
            for r in json.loads(f.read_text()):
                ev[r["id"]] = r
    return list(ev.values())


def expected(rows: pd.DataFrame) -> pd.DataFrame:
    """Para cada partido (fila del local), el «esperado» de cada mercado igual que estadisticas._exp, solo con partidos
    anteriores; y el total real."""
    d = rows.sort_values("t").reset_index(drop=True)
    for f, ag, _ in MARKETS.values():
        for c in (f, ag):
            v = pd.to_numeric(d[c], errors="coerce")
            d[f"_{c}_v"] = v
            for key, name in ((["team"], "all"), (["team", "ha"], "ven")):
                g = d.assign(_v=v, _n=v.notna().astype(float), _one=1.0).groupby(key, sort=False)
                s = g["_v"].transform(lambda x: x.fillna(0).shift(1).rolling(LAST, min_periods=1).sum())
                n = g["_n"].transform(lambda x: x.shift(1).rolling(LAST, min_periods=1).sum())
                rows_n = g["_one"].transform(lambda x: x.shift(1).rolling(LAST, min_periods=1).sum())
                d[f"{c}_{name}"] = np.where(n >= MIN_N, s / n.replace(0, np.nan), np.nan)
                d[f"{c}_{name}_rows"] = rows_n.fillna(0)
    home = d[d["ha"] == "L"].copy()
    away = d[d["ha"] == "V"].set_index("eid")
    out = home[["eid", "t", "code"]].copy()
    for k, (f, ag, _) in MARKETS.items():
        def side(x, venue_ok):
            use = venue_ok & x[f"{f}_ven"].notna() & x[f"{ag}_ven"].notna()
            F = np.where(use, x[f"{f}_ven"], x[f"{f}_all"])
            A = np.where(use, x[f"{ag}_ven"], x[f"{ag}_all"])
            return F, A
        a = away.reindex(home["eid"])
        hF, hA = side(home, (home[f"{f}_ven_rows"] >= MIN_VENUE).to_numpy())
        aF, aA = side(a, (a[f"{f}_ven_rows"] >= MIN_VENUE).to_numpy())
        out[f"mu_{k}"] = (hF + aA.astype(float)) / 2 + (aF.astype(float) + hA) / 2
        out[f"y_{k}"] = home[f"_{f}_v"].to_numpy() + a[f"_{f}_v"].to_numpy()
    out["season"] = np.where(out["t"].dt.month >= 7, out["t"].dt.year, out["t"].dt.year - 1)
    return out.reset_index(drop=True)


def climatology(m: pd.DataFrame, k: str, line: float) -> np.ndarray:
    """Frecuencia de «más de line» en la misma competición en los 365 días previos (≥ 20 partidos)."""
    out = np.full(len(m), np.nan)
    for code, g in m[m[f"y_{k}"].notna()].groupby("code"):
        t = g["t"].dt.tz_convert(None).to_numpy("datetime64[ns]") if g["t"].dt.tz is not None else g["t"].to_numpy(); hit = (g[f"y_{k}"] > line).to_numpy().astype(float)
        cs = np.concatenate([[0], np.cumsum(hit)])
        lo = np.searchsorted(t, t - np.timedelta64(365, "D"), side="left")
        hi = np.searchsorted(t, t, side="left")
        n = hi - lo
        out[g.index] = np.where(n >= 20, (cs[hi] - cs[lo]) / np.maximum(n, 1), np.nan)
    return out


def _ll(p, y):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def _ece(p, y, bins=10):
    p, y = np.asarray(p), np.asarray(y)
    idx = np.minimum((p * bins).astype(int), bins - 1)
    return float(sum(abs(p[idx == b].mean() - y[idx == b].mean()) * (idx == b).sum() for b in range(bins) if (idx == b).any()) / len(p))


# ------------------------------------------------------------------ validación pre-registrada
def main():
    from .backtest import paired_bootstrap
    from .estadisticas import team_rows
    rows = team_rows(_events())
    m = expected(rows).sort_values("t").reset_index(drop=True)
    res, params = {}, {}
    for k, (_, _, lines) in MARKETS.items():
        ok = m[m[f"mu_{k}"].notna() & m[f"y_{k}"].notna()].copy()
        clim = {L: climatology(m, k, L)[ok.index] for L in lines}
        ok = ok.reset_index(drop=True)
        for L in lines:
            ok[f"c_{L}"] = clim[L]
        ok = ok.dropna(subset=[f"c_{L}" for L in lines])
        preds = []
        for s in sorted(ok["season"].unique()):
            if s < DEV[0]:
                continue
            tr, te = ok[ok["season"] < s], ok[ok["season"] == s]
            if len(tr) < 2000 or te.empty:
                continue
            a, b, r = fit(tr[f"mu_{k}"].to_numpy(), tr[f"y_{k}"].to_numpy())
            te = te.copy()
            for L in lines:
                te[f"p_{L}"] = [prob_over(x, L, a, b, r) for x in te[f"mu_{k}"]]
            te["a"], te["b"], te["r"] = a, b, r
            preds.append(te)
        P = pd.concat(preds)
        out = {}
        for name, x in (("desarrollo", P[P["season"] <= DEV[1]]), ("confirmacion", P[P["season"] >= CONF])):
            y = {L: (x[f"y_{k}"] > L).astype(float).to_numpy() for L in lines}
            lm = np.mean([_ll(x[f"p_{L}"].to_numpy(), y[L]) for L in lines], axis=0)
            lc = np.mean([_ll(x[f"c_{L}"].to_numpy(), y[L]) for L in lines], axis=0)
            pm = np.concatenate([x[f"p_{L}"].to_numpy() for L in lines]); pcl = np.concatenate([x[f"c_{L}"].to_numpy() for L in lines])
            yy = np.concatenate([y[L] for L in lines])
            out[name] = {"n": int(len(x)), "mejora_vs_climatologia": paired_bootstrap(lc, lm, x["t"].dt.date),
                         "ll_modelo": round(float(lm.mean()), 5), "ll_clima": round(float(lc.mean()), 5),
                         "brier_modelo": round(float(((pm - yy) ** 2).mean()), 5), "brier_clima": round(float(((pcl - yy) ** 2).mean()), 5),
                         "ece_modelo": round(_ece(pm, yy), 4), "ece_clima": round(_ece(pcl, yy), 4),
                         "por_linea": {str(L): {"prob_media": round(float(x[f"p_{L}"].mean()), 3), "real": round(float(y[L].mean()), 3),
                                                "ll_modelo": round(float(_ll(x[f"p_{L}"].to_numpy(), y[L]).mean()), 4),
                                                "ll_clima": round(float(_ll(x[f"c_{L}"].to_numpy(), y[L]).mean()), 4)} for L in lines},
                         "calibracion": [[round(float(pm[(pm >= lo) & (pm < lo + 0.1)].mean()), 3), round(float(yy[(pm >= lo) & (pm < lo + 0.1)].mean()), 3),
                                          int(((pm >= lo) & (pm < lo + 0.1)).sum())] for lo in np.arange(0, 1, 0.1) if ((pm >= lo) & (pm < lo + 0.1)).sum() >= 30]}
        c = out["confirmacion"]
        out["pasa"] = bool(c["mejora_vs_climatologia"]["ic95_inf"] > 0 and c["ece_modelo"] <= 0.03)
        a, b, r = fit(ok[f"mu_{k}"].to_numpy(), ok[f"y_{k}"].to_numpy())          # parámetros finales, todos los datos
        params[k] = {"a": round(a, 4), "b": round(b, 4), "r": round(r, 3), "lineas": list(lines), "pasa": out["pasa"]}
        out["params"] = params[k]
        res[k] = out
    Path("reports").mkdir(exist_ok=True)
    Path("reports/lineas.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    PARAMS.write_text(json.dumps(params, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
