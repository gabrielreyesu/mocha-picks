"""Altitud de la sede en Sudamérica y Liga MX (ALTITUD_RESEARCH.md, IDEAS 29).

    python -m kalshi_intl.altitud               # -> reports/altitud.json
    python -m kalshi_intl.altitud selecciones   # solo un grupo
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

# Metros sobre el nivel del mar (valores públicos redondeados). Clave: ciudad normalizada (ver `norm`).
# Incluye todas las ciudades de sede de Libertadores, Sudamericana, eliminatorias CONMEBOL, Copa América, Liga MX y las
# ligas de Brasil, Argentina, Colombia y Chile, más las sedes altas de otras confederaciones. Ciudad que falta: sin dato.
ALT = {
    # Bolivia
    "la paz": 3640, "el alto": 4090, "cochabamba": 2560, "sucre": 2810, "potosi": 4070, "oruro": 3735, "tarija": 1855,
    "santa cruz": 416, "montero": 300, "trinidad": 155,
    # Ecuador
    "quito": 2850, "ambato": 2580, "cuenca": 2560, "riobamba": 2755, "latacunga": 2790, "loja": 2060, "ibarra": 2225,
    "guayaquil": 5, "manta": 10, "machala": 10, "portoviejo": 50, "sangolqui": 2500,
    # Colombia
    "bogota": 2640, "tunja": 2820, "pasto": 2530, "ipiales": 2900, "zipaquira": 2650, "manizales": 2150, "medellin": 1495,
    "envigado": 1575, "itagui": 1550, "rionegro": 2125, "bello": 1450, "pereira": 1410, "armenia": 1480, "cali": 1000,
    "palmira": 1000, "tulua": 975, "ibague": 1285, "neiva": 445, "bucaramanga": 960, "floridablanca": 925,
    "cucuta": 320, "villavicencio": 470, "yopal": 350, "barranquilla": 20, "santa marta": 5, "magdalena": 5,
    "cartagena": 5, "monteria": 20, "sincelejo": 215, "valledupar": 170, "barrancabermeja": 75, "popayan": 1740,
    # Perú
    "lima": 150, "callao": 10, "cusco": 3400, "juliaca": 3825, "puno": 3830, "huancayo": 3260, "cajamarca": 2750,
    "arequipa": 2335, "ayacucho": 2760, "huanuco": 1900, "trujillo": 35, "chiclayo": 30, "piura": 30, "moquegua": 1410,
    "tarma": 3050, "andahuaylas": 2925,
    # Venezuela
    "caracas": 900, "merida": 1630, "san cristobal": 825, "barquisimeto": 565, "valencia": 480, "maracaibo": 10,
    "barinas": 185, "maturin": 70, "ciudad guayana": 50, "puerto ordaz": 50, "puerto la cruz": 10, "acarigua": 190,
    # Chile
    "santiago": 570, "el salvador": 2300, "calama": 2260, "rancagua": 500, "san fernando": 340, "san bernardo": 570,
    "melipilla": 170, "la calera": 200, "quillota": 130, "curico": 230, "talca": 100, "chillan": 120, "concepcion": 10,
    "talcahuano": 10, "temuco": 360, "coquimbo": 30, "la serena": 30, "estadio la portada": 30, "vina del mar": 30,
    "valparaiso": 30, "antofagasta": 40, "iquique": 10, "puerto montt": 10, "osorno": 25, "valdivia": 15,
    # Argentina
    "buenos aires": 25, "avellaneda": 25, "la plata": 25, "quilmes": 20, "malvinas argentinas": 30, "rosario": 25,
    "santa fe": 20, "parana": 80, "cordoba": 390, "rio cuarto": 440, "mendoza": 750, "san juan": 640, "tucuman": 450,
    "santiago del estero": 190, "salta": 1150, "jujuy": 1260, "san salvador de jujuy": 1260, "junin": 80,
    "mar del plata": 20, "bahia blanca": 20, "san luis": 720, "catamarca": 520, "la rioja": 500,
    # Paraguay y Uruguay
    "asuncion": 45, "ciudad del este": 175, "pedro juan caballero": 650, "encarnacion": 90, "luque": 100,
    "montevideo": 40, "maldonado": 20, "colonia del sacramento": 20, "melo": 140, "rivera": 200,
    # Brasil
    "rio de janeiro": 10, "ilha do governador": 10, "volta redonda": 390, "sao paulo": 760, "barueri": 730,
    "santos": 5, "braganca paulista": 820, "mirassol": 600, "ribeirao preto": 545, "campinas": 680,
    "belo horizonte": 850, "sete lagoas": 760, "uberlandia": 865, "curitiba": 935, "londrina": 610, "porto alegre": 10,
    "caxias do sul": 760, "florianopolis": 5, "chapeco": 670, "criciuma": 45, "goiania": 750, "brasilia": 1170,
    "cuiaba": 165, "salvador": 10, "recife": 5, "fortaleza": 20, "natal": 30, "maceio": 10, "belem": 10, "manaus": 90,
    "espirito santo": 10, "vitoria": 10,
    # México y Centroamérica
    "mexico city": 2240, "ciudad de mexico": 2240, "toluca": 2665, "pachuca": 2400, "puebla": 2135,
    "guadalajara": 1565, "zapopan": 1570, "leon de los aldamas": 1815, "leon": 1815, "aguascalientes": 1880,
    "santiago de queretaro": 1820, "queretaro": 1820, "san luis potosi": 1860, "morelia": 1920, "torreon": 1120,
    "ciudad juarez": 1140, "monterrey": 540, "guadalupe": 500, "san nicolas de los garza": 520, "tijuana": 20,
    "mazatlan": 10, "veracruz": 10, "cancun": 10,
    "guatemala city": 1500, "ciudad de guatemala": 1500, "estadio cementos progreso": 1500, "san jose": 1170,
    "estadio nacional de costa rica": 1170, "alajuela": 950, "tegucigalpa": 990, "estadio nacional chelato ucles": 990,
    "san pedro sula": 60, "san salvador": 660, "panama city": 10,
    # Estados Unidos (sedes altas)
    "denver": 1610, "commerce city": 1560, "sandy": 1370, "salt lake city": 1290,
    # África y Asia (sedes altas)
    "addis ababa": 2355, "nairobi": 1795, "kampala": 1190, "kigali": 1565, "johannesburg": 1750, "pretoria": 1340,
    "polokwane": 1310, "rustenburg": 1170, "bloemfontein": 1395, "nelspruit": 660, "harare": 1490, "lusaka": 1280,
    "ndola": 1300, "lilongwe": 1050, "francistown": 1000, "gaborone": 1010, "windhoek": 1650, "maseru": 1600,
    "asmara": 2325, "sanaa": 2250, "tehran": 1190, "kabul": 1790, "thimphu": 2330, "bishkek": 800, "erzurum": 1890,
    "yaounde": 730, "olembe": 730,
}
# Nombres de ciudad que existen en varios países (ciudad, país de la sede) -> metros.
ALT_PAIS = {("santa cruz", "Spain"): 10, ("merida", "Spain"): 220, ("merida", "Mexico"): 10, ("valencia", "Spain"): 15,
            ("san jose", "United States"): 25, ("cordoba", "Spain"): 120, ("guadalupe", "France"): 10,
            ("san juan", "Puerto Rico"): 10, ("santiago", "Dominican Republic"): 180, ("leon", "Spain"): 840,
            ("concepcion", "Paraguay"): 70, ("salvador", "El Salvador"): 660}
FEATS = ["altitud"]
PRINCIPALES = {"selecciones": {"fifa.worldq.conmebol", "conmebol.america"},
               "ligas": {"conmebol.libertadores", "conmebol.sudamericana"}}
SECUNDARIAS = {"ligas": {"mex.1"}}


def norm(city) -> str:
    """'El Alto, La Paz.' -> 'el alto'; quita tildes, puntos y lo que va tras la coma."""
    if not isinstance(city, str) or not city.strip():
        return ""
    c = unicodedata.normalize("NFKD", city).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[.'’]", "", c.split(",")[0]).strip()


def altitude(city, country=None):
    """Metros de la ciudad de sede, o None si no está en la tabla."""
    c = norm(city)
    if not c:
        return None
    if (c, country) in ALT_PAIS:
        return ALT_PAIS[(c, country)]
    return ALT.get(c)


def features(g: pd.DataFrame) -> pd.DataFrame:
    """g con date, event_id, home_id, away_id, venue_city, venue_country. -> DataFrame(event_id, altitud, alt_sede).

    Ciudad de cada equipo: moda de sus sedes como local en partidos ANTERIORES (estrictamente antes de la fecha).
    Ciudad del equipo sin altitud en la tabla: se toma 0 m (la tabla cubre las ciudades altas de las regiones
    estudiadas). Equipo sin partidos anteriores como local: su subida cuenta 0."""
    g = g.sort_values(["date", "event_id"], kind="stable")
    seen: dict = defaultdict(Counter)              # equipo -> Counter(ciudad normalizada -> veces local)
    casa_pais: dict = {}                            # (equipo, ciudad) -> último país visto (para ALT_PAIS)
    rows, pending = [], []
    last = None
    for d, e, h, a, vc, vp in zip(g["date"], g["event_id"], g["home_id"], g["away_id"], g["venue_city"], g["venue_country"]):
        if last is not None and d != last:          # actualizar la moda solo con partidos de fechas anteriores
            for t, c, p in pending:
                seen[t][c] += 1
                casa_pais[(t, c)] = p
            pending = []
        last = d
        vp = vp if isinstance(vp, str) else ""
        av = altitude(vc, vp)

        def subida(t):
            if av is None or not seen[t]:
                return 0.0
            c = seen[t].most_common(1)[0][0]
            at = altitude(c, casa_pais.get((t, c)))
            return max(0.0, av - (at if at is not None else 0.0))
        rows.append({"event_id": e, "altitud": (subida(a) - subida(h)) / 1000.0,
                     "alt_sede": np.nan if av is None else float(av)})
        c = norm(vc)
        if c:
            pending.append((h, c, vp))
    return pd.DataFrame(rows)


def _ll(P, y):
    return -np.log(np.clip(P[np.arange(len(y)), y], 1e-12, 1))


def run_group(grp: str) -> dict:
    from sklearn.linear_model import LogisticRegression
    from kalshi_lineup.desglose import por_liga
    from kalshi_nba.backtest import paired_bootstrap
    from .ligas import ece_top
    from .model import CONFIGS, GROUP_FEATURES, IntlEngine, walk_forward
    from .odds import fetch as odds
    from .sede import home_countries, with_sede
    from .tiros import DEV
    from . import viajes
    g = with_sede(grp)
    fx = features(g)
    f = IntlEngine(CONFIGS[grp]).process(g).merge(fx, on="event_id", how="left")
    f["altitud"] = f["altitud"].fillna(0.0)
    variantes = {"b": [], "v": FEATS}
    if grp == "selecciones":                       # contraste descriptivo con el viaje
        hc = home_countries(g, national=True)
        f = f.merge(viajes.features(g, hc), on="event_id", how="left")
        f[viajes.FEATS] = f[viajes.FEATS].fillna(0.0)
        variantes.update({"via": viajes.FEATS, "via_alt": viajes.FEATS + FEATS})
    base = GROUP_FEATURES[grp]
    target = PRINCIPALES[grp] | SECUNDARIAS.get(grp, set())
    f["eval"] = f["target"] if grp == "selecciones" else f["code"].isin(target)
    keep = ["event_id", "date", "code", "temporada", "res"]
    r = None
    for k, extra in variantes.items():
        x = walk_forward(f, first_year=2020, features=base + extra, eval_col="eval", et_as_draw=True)
        x = x[(keep if r is None else ["event_id"]) + ["p_H", "p_D", "p_A"]].rename(
            columns={c: f"{k}_{c}" for c in ("p_H", "p_D", "p_A")})
        r = x if r is None else r.merge(x, on="event_id")
    r = r[r["temporada"] >= DEV[0]].merge(f[["event_id", "altitud", "alt_sede"]], on="event_id").reset_index(drop=True)
    r["y"] = r["res"].map({"H": 0, "D": 1, "A": 2})
    P = lambda d, p: d[[f"{p}_p_H", f"{p}_p_D", f"{p}_p_A"]].to_numpy(float)
    cf = (r["temporada"] > DEV[1]).to_numpy()

    def block(x, a="b", b="v"):
        y = x["y"].to_numpy()
        if len(x) == 0:
            return {"n": 0}
        return {"n": int(len(x)), "mejora": paired_bootstrap(_ll(P(x, a), y), _ll(P(x, b), y), x["date"]),
                "ll_base": round(float(_ll(P(x, a), y).mean()), 5), "ll_variante": round(float(_ll(P(x, b), y).mean()), 5),
                "ece_base": round(ece_top(P(x, a), y), 4), "ece_variante": round(ece_top(P(x, b), y), 4),
                "brier_base": round(float(((P(x, a) - np.eye(3)[y]) ** 2).sum(1).mean()), 5),
                "brier_variante": round(float(((P(x, b) - np.eye(3)[y]) ** 2).sum(1).mean()), 5),
                "acierto_base": round(float((P(x, a).argmax(1) == y).mean()), 4),
                "acierto_variante": round(float((P(x, b).argmax(1) == y).mean()), 4)}

    res = {}
    for nombre, codes in [("principal", PRINCIPALES[grp])] + ([("liga_mx", SECUNDARIAS[grp])] if grp in SECUNDARIAS else []):
        m = r["code"].isin(codes).to_numpy()
        s = r[m]
        out = {"cobertura_sede": round(float(s["alt_sede"].notna().mean()), 3) if len(s) else None,
               "partidos_sede_1500m": int((s["alt_sede"] >= 1500).sum()),
               "altitud_media_abs_conf": round(float(s.loc[cf[m], "altitud"].abs().mean()), 3) if len(s) else None,
               "desarrollo": block(r[m & ~cf]), "confirmacion": block(r[m & cf])}
        if grp == "selecciones":
            out["viaje_frente_a_viaje_mas_altitud"] = {"desarrollo": block(r[m & ~cf], "via", "via_alt"),
                                                       "confirmacion": block(r[m & cf], "via", "via_alt"),
                                                       "viaje_solo_conf": block(r[m & cf], "b", "via")}
        c, d = out["confirmacion"], out["desarrollo"]
        if nombre == "principal":
            mc, md = c.get("mejora", {}), d.get("mejora", {})
            if (c["n"] >= 100 and mc["ic95_inf"] > 0 and md.get("mejora", -1) > 0
                    and c["ece_variante"] <= c["ece_base"] + 0.005):
                out["veredicto"] = "PASA_SOLO_SOMBRA"
            elif c["n"] >= 300 and mc["ic95_sup"] < 0.002:
                out["veredicto"] = "NO_AYUDA"
            else:
                out["veredicto"] = "NO_CONCLUYENTE"
            # frente al mercado (descriptivo)
            with ThreadPoolExecutor(8) as ex:
                mk = list(ex.map(lambda t: odds(t[0], str(t[1]), Path("data/intl/odds")), zip(s["code"], s["event_id"])))
            b = pd.concat([s.reset_index(drop=True), pd.DataFrame(mk)], axis=1).dropna(subset=["mkt_H", "mkt_D", "mkt_A"])
            b = b.reset_index(drop=True)
            lgt = lambda d: np.column_stack([np.log(d["mkt_H"] / d["mkt_D"]), np.log(d["mkt_A"] / d["mkt_D"])])
            X1 = lambda d: np.column_stack([lgt(d), d[FEATS].to_numpy(float)])
            pa, pb, idx = [], [], []
            for t in sorted(b["temporada"].unique()):
                tr, te = b[b["temporada"] < t], b[b["temporada"] == t]
                if t <= DEV[1] or len(tr) < 200:
                    continue
                pa.append(LogisticRegression(C=10, max_iter=2000).fit(lgt(tr), tr["y"]).predict_proba(lgt(te)))
                pb.append(LogisticRegression(C=10, max_iter=2000).fit(X1(tr), tr["y"]).predict_proba(X1(te)))
                idx += list(te.index)
            out["cuotas_disponibles"] = int(len(b))
            if idx:
                e = b.loc[idx]
                ye = e["y"].to_numpy()
                M = e[["mkt_H", "mkt_D", "mkt_A"]].to_numpy(float)
                M = M / M.sum(1, keepdims=True)
                out["frente_a_casas"] = {"n": int(len(e)),
                                         "mejora": paired_bootstrap(_ll(np.vstack(pa), ye), _ll(np.vstack(pb), ye), e["date"]),
                                         "brecha": {"casas": round(float(_ll(M, ye).mean()), 5),
                                                    "modelo": round(float(_ll(P(e, "b"), ye).mean() - _ll(M, ye).mean()), 5),
                                                    "modelo_con_altitud": round(float(_ll(P(e, "v"), ye).mean() - _ll(M, ye).mean()), 5)}}
        res[nombre] = out
    yy = r["y"].to_numpy()
    res["por_competicion"] = por_liga(_ll(P(r, "b"), yy), _ll(P(r, "v"), yy), r["date"], r["code"], ~cf, cf)
    return res


def main():
    grupos = [a for a in sys.argv[1:] if not a.startswith("-")] or ["selecciones", "ligas"]
    res = {grp: run_group(grp) for grp in grupos}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/altitud.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
