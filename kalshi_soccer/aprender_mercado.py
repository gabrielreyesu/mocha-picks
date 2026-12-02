"""Modelo propio que aprende de las cuotas históricas (APRENDER_MERCADO_RESEARCH.md, issue #93).
Las cuotas se usan SOLO como objetivo de entrenamiento; al predecir el modelo usa solo datos propios.
python -m kalshi_soccer.aprender_mercado"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .models import CLASSES, NUM_1X2, Soccer1X2
from .tiros5 import EXTRA as TIROS, _ll, load_shots, shot_features

DEV = ("2122", "2324")
MKT = [f"mkt_{c}" for c in CLASSES]          # orden A, D, H


class SoftSoccer1X2(Soccer1X2):
    """El mismo modelo, entrenado con objetivo blando: lam·(prob. de las casas) + (1−lam)·(resultado real).
    Sin cuotas en un partido de entrenamiento, se usa su resultado real."""

    def __init__(self, num_cols=None, C: float = 0.3, lam: float = 1.0):
        super().__init__(num_cols, C)
        self.lam = lam

    def fit(self, df: pd.DataFrame):
        self.leagues = sorted(df["competition"].unique())
        X = self._X(df)
        Y = np.eye(3)[df["target"].map({c: i for i, c in enumerate(CLASSES)}).to_numpy()]
        M = df[MKT].to_numpy(float)
        ok = np.isfinite(M).all(1)
        T = Y.copy()
        T[ok] = self.lam * M[ok] + (1 - self.lam) * Y[ok]
        Xr = np.vstack([X, X, X]); yr = np.repeat(np.array(CLASSES), len(df)); w = T.T.reshape(-1)
        keep = w > 0
        from .models import _pipe
        self.pipe = _pipe(self.C).fit(Xr[keep], yr[keep], logisticregression__sample_weight=w[keep])
        self.classes = list(self.pipe.classes_)
        return self


def main():
    from kalshi_nba.backtest import paired_bootstrap
    from kalshi_intl.ligas import ece_top
    from .data import load_history
    from .engine import SoccerEngine
    feats = SoccerEngine().process(load_history(start_year=2015, verbose=False)).reset_index(drop=True)
    feats[TIROS] = shot_features(feats, load_shots())
    sc = feats[feats["target"].notna()].copy()
    sc["y"] = sc["target"].map({c: i for i, c in enumerate(CLASSES)})
    models = {"base": lambda: Soccer1X2(), "D": lambda: SoftSoccer1X2(lam=1.0), "D_mitad": lambda: SoftSoccer1X2(lam=0.5),
              "tiros": lambda: Soccer1X2(num_cols=NUM_1X2 + TIROS), "D_tiros": lambda: SoftSoccer1X2(num_cols=NUM_1X2 + TIROS, lam=1.0)}
    rows = []
    for s in [x for x in sorted(sc["season"].unique()) if x >= DEV[0]]:
        tr, te = sc[sc["season"] < s], sc[sc["season"] == s]
        rec = te[["date", "season", "y"] + MKT].copy()
        for name, mk in models.items():
            rec[[f"{name}_A", f"{name}_D", f"{name}_H"]] = mk().fit(tr).predict_proba(te)
        rows.append(rec)
    r = pd.concat(rows)
    P = lambda d, p: d[[f"{p}_A", f"{p}_D", f"{p}_H"]].to_numpy(float)
    res = {"cuotas_en_entrenamiento": round(float(np.isfinite(sc[MKT].to_numpy(float)).all(1).mean()), 3)}
    for win, x in (("desarrollo", r[r["season"] <= DEV[1]]), ("confirmacion", r[r["season"] > DEV[1]])):
        y = x["y"].to_numpy()
        met = {name: {"logloss": round(float(_ll(P(x, name), y).mean()), 5), "ece": round(ece_top(P(x, name), y), 4),
                      "brier": round(float(((P(x, name) - np.eye(3)[y]) ** 2).sum(1).mean()), 5),
                      "acierto": round(float((P(x, name).argmax(1) == y).mean()), 4)} for name in models}
        res[win] = {"n": int(len(x)), "metricas": met,
                    "D_frente_a_base": paired_bootstrap(_ll(P(x, "base"), y), _ll(P(x, "D"), y), x["date"]),
                    "D_mitad_frente_a_base": paired_bootstrap(_ll(P(x, "base"), y), _ll(P(x, "D_mitad"), y), x["date"]),
                    "D_tiros_frente_a_tiros": paired_bootstrap(_ll(P(x, "tiros"), y), _ll(P(x, "D_tiros"), y), x["date"]),
                    "D_tiros_frente_a_base": paired_bootstrap(_ll(P(x, "base"), y), _ll(P(x, "D_tiros"), y), x["date"])}
    conf = r[r["season"] > DEV[1]].dropna(subset=MKT); yc = conf["y"].to_numpy()
    res["brecha_confirmacion"] = {"n": int(len(conf)), "casas": round(float(_ll(conf[MKT].to_numpy(float), yc).mean()), 5),
                                  **{name: round(float(_ll(P(conf, name), yc).mean()), 5) for name in models}}
    c = res["confirmacion"]
    ok = c["D_frente_a_base"]["ic95_inf"] > 0 and c["metricas"]["D"]["ece"] <= c["metricas"]["base"]["ece"] + 0.005
    res["veredicto"] = "PASA_SOLO_SOMBRA" if ok else "NO_PASA"
    Path("reports").mkdir(exist_ok=True)
    Path("reports/aprender_mercado.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
