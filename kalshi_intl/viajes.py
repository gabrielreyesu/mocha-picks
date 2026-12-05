"""Viajes y husos horarios en copas europeas y selecciones (VIAJES_FUTBOL_RESEARCH.md, IDEAS 13).

    python -m kalshi_intl.viajes        # -> reports/viajes_futbol.json
"""
from __future__ import annotations

import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

# Una ciudad de referencia por país (capital o ciudad futbolística principal), en grados (lat, lon).
COORD = {
    "Albania": (41.3, 19.8), "Algeria": (36.8, 3.1), "Andorra": (42.5, 1.5), "Angola": (-8.8, 13.2),
    "Anguilla": (18.2, -63.1), "Antigua and Barbuda": (17.1, -61.8), "Argentina": (-34.6, -58.4), "Armenia": (40.2, 44.5),
    "Aruba": (12.5, -70.0), "Australia": (-33.9, 151.2), "Austria": (48.2, 16.4), "Azerbaijan": (40.4, 49.9),
    "Bahrain": (26.2, 50.6), "Bangladesh": (23.8, 90.4), "Barbados": (13.1, -59.6), "Belarus": (53.9, 27.6),
    "Belgium": (50.8, 4.4), "Belize": (17.3, -88.8), "Benin": (6.4, 2.4), "Bermuda": (32.3, -64.8), "Bhutan": (27.5, 89.6),
    "Bolivia": (-16.5, -68.1), "Bonaire": (12.2, -68.3), "Bosnia-Herzegovina": (43.9, 18.4), "Botswana": (-24.6, 25.9),
    "Brazil": (-23.5, -46.6), "British Virgin Islands": (18.4, -64.6), "Brunei Darussalam": (4.9, 114.9),
    "Bulgaria": (42.7, 23.3), "Burkina Faso": (12.4, -1.5), "Burundi": (-3.4, 29.4), "Cambodia": (11.6, 104.9),
    "Cameroon": (3.9, 11.5), "Canada": (43.7, -79.4), "Cape Verde": (14.9, -23.5), "Cayman Islands": (19.3, -81.4),
    "Chad": (12.1, 15.0), "Chile": (-33.4, -70.6), "China": (39.9, 116.4), "Chinese Taipei": (25.0, 121.5),
    "Colombia": (4.7, -74.1), "Comoros": (-11.7, 43.3), "Congo": (-4.3, 15.3), "Cook Islands": (-21.2, -159.8),
    "Costa Rica": (9.9, -84.1), "Croatia": (45.8, 16.0), "Cuba": (23.1, -82.4), "Curaçao": (12.1, -68.9),
    "Cyprus": (35.2, 33.4), "Czechia": (50.1, 14.4), "Denmark": (55.7, 12.6), "Djibouti": (11.6, 43.1),
    "Dominica": (15.3, -61.4), "Dominican Republic": (18.5, -69.9), "Ecuador": (-0.2, -78.5), "Egypt": (30.0, 31.2),
    "El Salvador": (13.7, -89.2), "England": (51.5, -0.1), "Equatorial Guinea": (3.8, 8.8), "Eritrea": (15.3, 38.9),
    "Estonia": (59.4, 24.8), "Eswatini": (-26.3, 31.1), "Ethiopia": (9.0, 38.7), "Faroe Islands": (62.0, -6.8),
    "Fiji": (-18.1, 178.4), "Finland": (60.2, 24.9), "France": (48.9, 2.4), "French Guiana": (4.9, -52.3),
    "Gabon": (0.4, 9.5), "Gambia": (13.5, -16.6), "Georgia": (41.7, 44.8), "Germany": (51.0, 10.0), "Ghana": (5.6, -0.2),
    "Gibraltar": (36.1, -5.4), "Greece": (38.0, 23.7), "Grenada": (12.1, -61.7), "Guadeloupe": (16.2, -61.5),
    "Guam": (13.5, 144.8), "Guatemala": (14.6, -90.5), "Guinea": (9.5, -13.7), "Guinea-Bissau": (11.9, -15.6),
    "Guyana": (6.8, -58.2), "Haiti": (18.5, -72.3), "Honduras": (14.1, -87.2), "Hong Kong": (22.3, 114.2),
    "Hungary": (47.5, 19.0), "Iceland": (64.1, -21.9), "India": (28.6, 77.2), "Indonesia": (-6.2, 106.8),
    "Iran": (35.7, 51.4), "Iraq": (33.3, 44.4), "Israel": (32.1, 34.8), "Italy": (42.5, 12.5), "Ivory Coast": (5.3, -4.0),
    "Jamaica": (18.0, -76.8), "Japan": (35.7, 139.7), "Jordan": (31.9, 35.9), "Kazakhstan": (51.2, 71.4),
    "Kenya": (-1.3, 36.8), "Kosovo": (42.7, 21.2), "Kuwait": (29.4, 48.0), "Kyrgyz Republic": (42.9, 74.6),
    "Laos": (18.0, 102.6), "Latvia": (56.9, 24.1), "Lebanon": (33.9, 35.5), "Lesotho": (-29.3, 27.5), "Liberia": (6.3, -10.8),
    "Libya": (32.9, 13.2), "Liechtenstein": (47.1, 9.5), "Lithuania": (54.7, 25.3), "Luxembourg": (49.6, 6.1),
    "Macau": (22.2, 113.5), "Madagascar": (-18.9, 47.5), "Malawi": (-13.97, 33.8), "Malaysia": (3.1, 101.7),
    "Maldives": (4.2, 73.5), "Mali": (12.6, -8.0), "Malta": (35.9, 14.5), "Martinique": (14.6, -61.1),
    "Mauritania": (18.1, -16.0), "Mauritius": (-20.2, 57.5), "Mexico": (19.4, -99.1), "Moldova": (47.0, 28.9),
    "Mongolia": (47.9, 106.9), "Montenegro": (42.4, 19.3), "Montserrat": (16.7, -62.2), "Morocco": (34.0, -6.8),
    "Mozambique": (-25.97, 32.6), "Myanmar": (16.8, 96.2), "Namibia": (-22.6, 17.1), "Nepal": (27.7, 85.3),
    "Netherlands": (52.4, 4.9), "New Zealand": (-36.8, 174.8), "Nicaragua": (12.1, -86.3), "Niger": (13.5, 2.1),
    "Nigeria": (9.1, 7.4), "North Macedonia": (42.0, 21.4), "Northern Ireland": (54.6, -5.9), "Norway": (59.9, 10.8),
    "Oman": (23.6, 58.4), "Pakistan": (33.7, 73.1), "Palestine": (31.9, 35.2), "Panama": (9.0, -79.5),
    "Papua New Guinea": (-9.4, 147.2), "Paraguay": (-25.3, -57.6), "Peru": (-12.0, -77.0), "Philippines": (14.6, 121.0),
    "Poland": (52.2, 21.0), "Portugal": (38.7, -9.1), "Puerto Rico": (18.4, -66.1), "Qatar": (25.3, 51.5), "Republic of Ireland": (53.35, -6.26),
    "Romania": (44.4, 26.1), "Russia": (55.8, 37.6), "Rwanda": (-1.9, 30.1), "San Marino": (43.9, 12.4),
    "Saudi Arabia": (24.7, 46.7), "Scotland": (55.9, -3.9), "Senegal": (14.7, -17.4), "Serbia": (44.8, 20.5),
    "Seychelles": (-4.6, 55.5), "Sierra Leone": (8.5, -13.2), "Singapore": (1.35, 103.8), "Slovakia": (48.1, 17.1),
    "Slovenia": (46.1, 14.5), "South Africa": (-26.2, 28.0), "South Korea": (37.6, 127.0), "South Sudan": (4.9, 31.6),
    "Spain": (40.4, -3.7), "Sri Lanka": (6.9, 79.9), "St. Kitts and Nevis": (17.3, -62.7), "St. Lucia": (14.0, -61.0),
    "Sudan": (15.6, 32.5), "Suriname": (5.9, -55.2), "Sweden": (59.3, 18.1), "Switzerland": (47.0, 7.9),
    "Syria": (33.5, 36.3), "Tahiti": (-17.5, -149.6), "Tajikistan": (38.6, 68.8), "Tanzania": (-6.8, 39.3),
    "Thailand": (13.8, 100.5), "Togo": (6.1, 1.2), "Trinidad and Tobago": (10.7, -61.5), "Tunisia": (36.8, 10.2),
    "Turkmenistan": (37.95, 58.4), "Turks and Caicos Islands": (21.5, -71.1), "Türkiye": (41.0, 29.0),
    "US Virgin Islands": (18.3, -64.9), "Uganda": (0.3, 32.6), "Ukraine": (50.5, 30.5), "United Arab Emirates": (25.2, 55.3),
    "United States": (38.0, -97.0), "Uruguay": (-34.9, -56.2), "Uzbekistan": (41.3, 69.3), "Venezuela": (10.5, -66.9),
    "Vietnam": (21.0, 105.8), "Wales": (51.5, -3.2), "Zambia": (-15.4, 28.3), "Zimbabwe": (-17.8, 31.0),
}
FEATS = ["viaje", "husos"]


def km(a, b) -> float:
    """Distancia de círculo máximo entre dos países (km); 0 si son el mismo o falta alguno."""
    if not a or not b or a == b or a not in COORD or b not in COORD:
        return 0.0
    (la1, lo1), (la2, lo2) = COORD[a], COORD[b]
    p1, p2, dl = math.radians(la1), math.radians(la2), math.radians(lo2 - lo1)
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
    return 6371.0 * math.acos(max(-1.0, min(1.0, c)))


def hours(a, b) -> float:
    """Diferencia horaria aproximada por longitud (horas); 0 si son el mismo o falta alguno."""
    if not a or not b or a == b or a not in COORD or b not in COORD:
        return 0.0
    d = abs(COORD[a][1] - COORD[b][1])
    return min(d, 360 - d) / 15.0


def features(g: pd.DataFrame, hc: dict) -> pd.DataFrame:
    """g con venue_country; hc: equipo -> país. -> DataFrame(event_id, viaje, husos) desde el punto de vista del local."""
    rows = []
    for e, h, a, v in zip(g["event_id"], g["home_id"], g["away_id"], g["venue_country"]):
        v = v if isinstance(v, str) and v else None
        ch, ca = hc.get(h), hc.get(a)
        kh, ka = km(ch, v), km(ca, v)
        rows.append({"event_id": e, "viaje": math.log1p(ka / 100) - math.log1p(kh / 100),
                     "husos": hours(ca, v) - hours(ch, v)})
    return pd.DataFrame(rows)


def run_group(grp: str) -> dict:
    from sklearn.linear_model import LogisticRegression
    from kalshi_lineup.desglose import por_liga
    from kalshi_nba.backtest import paired_bootstrap
    from .ligas import ece_top
    from .model import CONFIGS, GROUP_FEATURES, IntlEngine, walk_forward
    from .odds import fetch as odds
    from .sede import home_countries, with_sede
    from .tiros import DEV, _ll
    g = with_sede(grp)
    hc = home_countries(g, national=(grp == "selecciones"))
    fx = features(g, hc)
    f = IntlEngine(CONFIGS[grp]).process(g).merge(fx, on="event_id", how="left")
    f[FEATS] = f[FEATS].fillna(0.0)
    base = GROUP_FEATURES[grp]
    keep = ["event_id", "date", "code", "competicion", "temporada", "res", "p_H", "p_D", "p_A"]
    r0 = walk_forward(f, first_year=2020, features=base, et_as_draw=True)[keep]
    r1 = walk_forward(f, first_year=2020, features=base + FEATS, et_as_draw=True)[["event_id", "p_H", "p_D", "p_A"]]
    r = r0.rename(columns={c: f"b_{c}" for c in ("p_H", "p_D", "p_A")}).merge(
        r1.rename(columns={c: f"v_{c}" for c in ("p_H", "p_D", "p_A")}), on="event_id")
    r = r[r["temporada"] >= DEV[0]].merge(f[["event_id"] + FEATS], on="event_id").reset_index(drop=True)
    r["y"] = r["res"].map({"H": 0, "D": 1, "A": 2})
    P = lambda d, p: d[[f"{p}_p_H", f"{p}_p_D", f"{p}_p_A"]].to_numpy(float)
    cf = (r["temporada"] > DEV[1]).to_numpy()
    res = {"cobertura_pais": round(float(np.mean([x in hc for x in pd.concat([g["home_id"], g["away_id"]])])), 3),
           "viaje_medio_conf": round(float(r.loc[cf, "viaje"].abs().mean()), 3)}

    def block(x):
        y = x["y"].to_numpy()
        return {"n": int(len(x)), "mejora": paired_bootstrap(_ll(P(x, "b"), y), _ll(P(x, "v"), y), x["date"]),
                "ll_base": round(float(_ll(P(x, "b"), y).mean()), 5), "ll_viaje": round(float(_ll(P(x, "v"), y).mean()), 5),
                "ece_base": round(ece_top(P(x, "b"), y), 4), "ece_viaje": round(ece_top(P(x, "v"), y), 4),
                "brier_base": round(float(((P(x, "b") - np.eye(3)[y]) ** 2).sum(1).mean()), 5),
                "brier_viaje": round(float(((P(x, "v") - np.eye(3)[y]) ** 2).sum(1).mean()), 5),
                "acierto_base": round(float((P(x, "b").argmax(1) == y).mean()), 4),
                "acierto_viaje": round(float((P(x, "v").argmax(1) == y).mean()), 4)}
    res["desarrollo"], res["confirmacion"] = block(r[~cf]), block(r[cf])
    yy = r["y"].to_numpy()
    res["por_competicion"] = por_liga(_ll(P(r, "b"), yy), _ll(P(r, "v"), yy), r["date"], r["code"], ~cf, cf)
    c = res["confirmacion"]
    lo, hi = c["mejora"]["ic95_inf"], c["mejora"]["ic95_sup"]
    if lo > 0 and c["ece_viaje"] <= c["ece_base"] + 0.005:
        res["veredicto"] = "PASA_SOLO_SOMBRA"
    elif c["n"] >= 300 and hi < 0.002 and not res["por_competicion"]["aportan"]:
        res["veredicto"] = "NO_AYUDA"
    else:
        res["veredicto"] = "NO_CONCLUYENTE"
    with ThreadPoolExecutor(8) as ex:                       # descriptivo: frente a las casas
        mk = list(ex.map(lambda t: odds(t[0], str(t[1]), Path("data/intl/odds")), zip(r["code"], r["event_id"])))
    b = pd.concat([r, pd.DataFrame(mk)], axis=1).dropna(subset=["mkt_H", "mkt_D", "mkt_A"]).reset_index(drop=True)
    lgt = lambda d: np.column_stack([np.log(d["mkt_H"] / d["mkt_D"]), np.log(d["mkt_A"] / d["mkt_D"])])
    X1 = lambda d: np.column_stack([lgt(d), d[FEATS].to_numpy(float)])
    pa, pb, idx = [], [], []
    for s in sorted(b["temporada"].unique()):
        tr, te = b[b["temporada"] < s], b[b["temporada"] == s]
        if s <= DEV[1] or len(tr) < 300:
            continue
        pa.append(LogisticRegression(C=10, max_iter=2000).fit(lgt(tr), tr["y"]).predict_proba(lgt(te)))
        pb.append(LogisticRegression(C=10, max_iter=2000).fit(X1(tr), tr["y"]).predict_proba(X1(te))); idx += list(te.index)
    if idx:
        e = b.loc[idx]; ye = e["y"].to_numpy()
        M = e[["mkt_H", "mkt_D", "mkt_A"]].to_numpy(float); M = M / M.sum(1, keepdims=True)
        res["frente_a_casas"] = {"n": int(len(e)), "mejora": paired_bootstrap(_ll(np.vstack(pa), ye), _ll(np.vstack(pb), ye), e["date"]),
                                 "brecha": {"casas": round(float(_ll(M, ye).mean()), 5),
                                            "modelo": round(float(_ll(P(e, "b"), ye).mean() - _ll(M, ye).mean()), 5),
                                            "modelo_con_viaje": round(float(_ll(P(e, "v"), ye).mean() - _ll(M, ye).mean()), 5)}}
    return res


def main():
    grupos = [a for a in sys.argv[1:] if not a.startswith("-")] or ["clubes", "selecciones"]
    res = {grp: run_group(grp) for grp in grupos}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/viajes_futbol.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
