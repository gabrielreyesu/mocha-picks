import pandas as pd

from kalshi_intl.sede import home_countries, sede


def _g(rows):
    return pd.DataFrame(rows, columns=["event_id", "home_id", "home", "away_id", "away", "venue_country"])


def test_pais_habitual_por_moda_y_por_nombre():
    g = _g([(1, "a", "Wales", "b", "Iran", "Wales"), (2, "a", "Wales", "c", "Spain", "Wales"),
            (3, "b", "Iran", "c", "Spain", "Iran"), (4, "x", "Club X", "a", "Wales", "Austria"),
            (5, "x", "Club X", "b", "Iran", "Austria"), (6, "x", "Club X", "c", "Spain", "Austria"),
            (7, "c", "Spain", "x", "Club X", "Qatar")])
    hc = home_countries(g, min_home=3)
    assert hc == {"x": "Austria"}                       # solo X tiene 3 partidos como local
    hcn = home_countries(g, min_home=3, national=True)
    assert hcn["a"] == "Wales" and hcn["b"] == "Iran" and "c" not in hcn   # «Spain» nunca aparece como sede


def test_sede_local_visitante_neutral_y_desconocida():
    hc = {"a": "Wales", "b": "Iran"}
    g = _g([(1, "a", "", "b", "", "Wales"), (2, "a", "", "b", "", "Iran"), (3, "a", "", "b", "", "Qatar"),
            (4, "a", "", "b", "", ""), (5, "z", "", "b", "", "Qatar")])
    assert sede(g, hc).tolist() == [1, -1, 0, 1, 1]
