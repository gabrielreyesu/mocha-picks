"""Segunda prueba de las líneas de remates: recalibrar el nivel (LINEAS_RESEARCH.md, issue #131).

  python -m kalshi_nba.lineas_nivel      # -> reports/lineas_nivel.json

Variantes (protocolo pre-registrado): A = calibrador con todas las temporadas anteriores (actual); B = solo la temporada
anterior; C = B + desplazamiento por competición con los 365 días previos.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from .lineas import MARKETS, _ece, _events, _ll, climatology, expected, fit

KS = ("shots", "sot")
DEV_S, CONF_S = 2024, 2025          # temporada que empieza en julio de ese año
MIN_DELTA = 50


def probs(mu, line, a, b, r, delta=0.0) -> np.ndarray:
    m = np.clip(a + b * np.asarray(mu, float) + delta, 0.5, None)
    return 1 - stats.nbinom.cdf(np.floor(line), r, r / (r + m))


def deltas(hist: pd.DataFrame, te: pd.DataFrame, k: str, a: float, b: float) -> np.ndarray:
    """δ de cada partido de `te`: media de (real − (a + b·μ)) en su competición, 365 días previos (≥ 50 partidos).
    `hist` = todos los partidos (anteriores incluidos); solo se usan los que empezaron antes del partido."""
    out = np.zeros(len(te))
    res = hist[f"y_{k}"].to_numpy(float) - (a + b * hist[f"mu_{k}"].to_numpy(float))
    h = hist.assign(_res=res)
    tt = lambda s: s.dt.tz_convert(None).to_numpy("datetime64[ns]") if s.dt.tz is not None else s.to_numpy("datetime64[ns]")
    pos = {ix: i for i, ix in enumerate(te.index)}
    for code, g in te.groupby("code"):
        hg = h[h["code"] == code].sort_values("t")
        if hg.empty:
            continue
        t = tt(hg["t"]); cs = np.concatenate([[0.0], np.cumsum(hg["_res"].to_numpy())])
        q = tt(g["t"])
        lo = np.searchsorted(t, q - np.timedelta64(365, "D"), side="left")
        hi = np.searchsorted(t, q, side="left")          # estrictamente antes del inicio
        n = hi - lo
        d = np.where(n >= MIN_DELTA, (cs[hi] - cs[lo]) / np.maximum(n, 1), 0.0)
        for ix, v in zip(g.index, d):
            out[pos[ix]] = v
    return out


def evaluate(m: pd.DataFrame, k: str) -> dict:
    from .backtest import paired_bootstrap
    lines = MARKETS[k][2]
    ok = m[m[f"mu_{k}"].notna() & m[f"y_{k}"].notna()].copy()
    for L in lines:
        ok[f"c_{L}"] = climatology(m, k, L)[ok.index]
    ok = ok.dropna(subset=[f"c_{L}" for L in lines]).reset_index(drop=True)
    parts = []
    for s in sorted(ok["season"].unique()):
        if s < DEV_S:
            continue
        te = ok[ok["season"] == s].copy()
        prev_all, prev_1 = ok[ok["season"] < s], ok[ok["season"] == s - 1]
        A = fit(prev_all[f"mu_{k}"], prev_all[f"y_{k}"])
        B = fit(prev_1[f"mu_{k}"], prev_1[f"y_{k}"])
        d = deltas(ok, te, k, B[0], B[1])
        for L in lines:
            te[f"A_{L}"] = probs(te[f"mu_{k}"], L, *A)
            te[f"B_{L}"] = probs(te[f"mu_{k}"], L, *B)
            te[f"C_{L}"] = probs(te[f"mu_{k}"], L, *B, delta=d)
        te["delta"] = d
        te["params"] = json.dumps({"A": [round(v, 4) for v in A], "B": [round(v, 4) for v in B]})
        parts.append(te)
    P = pd.concat(parts)
    out = {}
    for name, x in (("desarrollo", P[P["season"] == DEV_S]), ("confirmacion", P[P["season"] >= CONF_S])):
        y = {L: (x[f"y_{k}"] > L).astype(float).to_numpy() for L in lines}
        ll = {v: np.mean([_ll(x[f"{v}_{L}"].to_numpy(), y[L]) for L in lines], axis=0) for v in ("A", "B", "C", "c")}
        yy = np.concatenate([y[L] for L in lines])
        r = {"n": int(len(x)), "temporadas": sorted(int(s) for s in x["season"].unique()),
             "ll": {v: round(float(ll[v].mean()), 5) for v in ll},
             "ece": {v: round(_ece(np.concatenate([x[f"{v}_{L}"].to_numpy() for L in lines]), yy), 4) for v in ("A", "B", "C", "c")},
             "por_linea": {str(L): {"real": round(float(y[L].mean()), 3), **{v: round(float(x[f"{v}_{L}"].mean()), 3) for v in ("A", "B", "C")}}
                           for L in lines},
             "delta_medio": round(float(x["delta"].mean()), 3), "params": sorted(set(x["params"])),
             "_ll": ll, "_dates": x["t"].dt.date.to_numpy()}
        out[name] = r
    return out


def main():
    from .backtest import paired_bootstrap
    from .estadisticas import team_rows
    m = expected(team_rows(_events())).sort_values("t").reset_index(drop=True)
    ev = {k: evaluate(m, k) for k in KS}
    # elección en desarrollo: menor log loss medio, los dos mercados juntos
    dev = {v: float(np.mean([ev[k]["desarrollo"]["ll"][v] for k in KS])) for v in ("B", "C")}
    win = min(dev, key=dev.get)
    res = {"eleccion_desarrollo": {"ll_medio": dev, "elegida": win}}
    for k in KS:
        c = ev[k]["confirmacion"]
        vs_a = paired_bootstrap(c["_ll"]["A"], c["_ll"][win], c["_dates"])
        vs_clima = paired_bootstrap(c["_ll"]["c"], c["_ll"][win], c["_dates"])
        pasa = bool(vs_a["ic95_inf"] > 0 and c["ece"][win] <= c["ece"]["A"] and vs_clima["ic95_inf"] > 0)
        res[k] = {"desarrollo": {kk: v for kk, v in ev[k]["desarrollo"].items() if not kk.startswith("_")},
                  "confirmacion": {kk: v for kk, v in c.items() if not kk.startswith("_")},
                  "mejora_vs_A": vs_a, "mejora_vs_clima": vs_clima, "pasa": pasa}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/lineas_nivel.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


def produccion(season: int, markets=("shots",)):
    """Parámetros de producción de la variante C (aprobada solo para remates): a, b, r ajustados con la última
    temporada completa; δ de cada competición lo calcula la página (`lineas.deltas_actuales`). Reajustar cada verano."""
    from .estadisticas import team_rows
    from .lineas import PARAMS
    m = expected(team_rows(_events()))
    P = json.loads(PARAMS.read_text(encoding="utf-8"))
    for k in markets:
        x = m[(m["season"] == season) & m[f"mu_{k}"].notna() & m[f"y_{k}"].notna()]
        a, b, r = fit(x[f"mu_{k}"], x[f"y_{k}"])
        P[k].update({"a": round(a, 4), "b": round(b, 4), "r": round(r, 3), "nivel_liga": True, "temporada_ajuste": f"{season}/{(season + 1) % 100:02d}",
                     "n_ajuste": int(len(x))})
    PARAMS.write_text(json.dumps(P, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(P, indent=1))


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == "params":
        produccion(int(sys.argv[2]))
    else:
        main()
