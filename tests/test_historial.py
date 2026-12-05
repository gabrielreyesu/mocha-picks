import pandas as pd

from kalshi_nba.analisis import analyze
from kalshi_nba.historial import historial


def _d():
    r = [("1", "2020-01-01T15:00Z", "ger.1", "A", "B", 2, 0, "STATUS_FULL_TIME"),
         ("2", "2020-06-01T15:00Z", "ger.1", "B", "A", 1, 1, "STATUS_FULL_TIME"),
         ("3", "2021-03-01T15:00Z", "ger.dfb_pokal", "B", "A", 2, 2, "STATUS_FINAL_AET"),   # a los 90' fue empate
         ("4", "2022-01-01T15:00Z", "ger.1", "A", "B", 0, 3, "STATUS_FULL_TIME"),
         ("5", "2027-01-01T15:00Z", "ger.1", "A", "B", 5, 0, "STATUS_FULL_TIME"),           # después del partido: no cuenta
         ("6", "2021-01-01T15:00Z", "ger.1", "A", "C", 9, 0, "STATUS_FULL_TIME")]
    d = pd.DataFrame(r, columns=["event_id", "kickoff_utc", "code", "home_id", "away_id", "hs", "as_", "status"])
    return d.assign(t=pd.to_datetime(d["kickoff_utc"], utc=True))


def test_historial_sin_fugas_y_desde_el_local_de_hoy():
    h = historial(_d(), "A", "B", "2026-12-05T15:00Z")
    assert h["n"] == 4 and h["desde"] == 2020 and (h["w"], h["d"], h["l"]) == (1, 2, 1)
    assert h["casa"] == {"n": 2, "w": 1, "l": 1}
    assert h["ult"][0] == {"d": "2022-01-01", "s": "0-3", "c": "ger.1", "loc": True}
    assert h["ult"][1]["s"] == "2-2" and h["ult"][1]["loc"] is False
    assert historial(_d(), "A", "Z", "2026-12-05T15:00Z") == {"n": 0}
    assert historial(None, "A", "B", "2026-12-05T15:00Z") is None


def test_analisis_usa_el_historial():
    st = {"hist": historial(_d(), "A", "B", "2026-12-05T15:00Z")}
    g = {"sport": "liga", "home": "Equipo A", "away": "Equipo B", "three": True, "pick": None, "rows": [], "st": st}
    sec = [x for x in analyze(g, {}, {"ger.1": "Bundesliga"}).get("secciones", []) if x["t"] == "Historial"]
    assert sec and "Desde 2020 se enfrentaron 4 veces" in sec[0]["x"] and "empataron 2" in sec[0]["x"]


def test_el_balance_como_local_cuenta_la_prorroga_como_empate():
    history = _d()
    history.loc[history["event_id"] == "1", "status"] = "STATUS_FINAL_AET"
    h = historial(history, "A", "B", "2026-12-05T15:00Z")
    assert (h["w"], h["d"], h["l"]) == (0, 3, 1)
    assert h["casa"] == {"n": 2, "w": 0, "l": 1}
