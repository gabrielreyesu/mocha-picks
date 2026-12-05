import pandas as pd

from kalshi_intl.viajes import COORD, features, hours, km


def test_distancias_y_husos():
    assert km("Spain", "Spain") == 0 and km("Spain", None) == 0 and km("Spain", "Atlantis") == 0
    assert 450 < km("Spain", "Portugal") < 550                  # Madrid-Lisboa ~500 km
    assert 3500 < km("England", "Kazakhstan") < 5500
    assert abs(hours("England", "Kazakhstan") - 71.5 / 15) < 1e-9
    assert hours("Fiji", "Tahiti") < 3                          # cruza el antimeridiano


def test_variables_desde_el_local():
    g = pd.DataFrame({"event_id": ["1", "2", "3"], "home_id": ["a", "a", "a"], "away_id": ["b", "c", "b"],
                      "venue_country": ["Spain", "Spain", "Qatar"]})
    f = features(g, {"a": "Spain", "b": "Kazakhstan"}).set_index("event_id")
    assert f.loc["1", "viaje"] > 0 and f.loc["1", "husos"] > 0      # el visitante viaja: ventaja local
    assert f.loc["2", "viaje"] == 0 and f.loc["2", "husos"] == 0     # visitante sin país conocido: no se inventa
    assert f.loc["3", "viaje"] < f.loc["1", "viaje"]                 # sede neutral: los dos viajan


def test_cobertura_de_paises():
    assert len(COORD) >= 190 and all(-90 <= la <= 90 and -180 <= lo <= 180 for la, lo in COORD.values())
