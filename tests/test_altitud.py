import pandas as pd

from kalshi_intl.altitud import altitude, features, norm


def test_norm_y_altitud():
    assert norm("El Alto, La Paz.") == "el alto"
    assert norm("Bogotá") == "bogota"
    assert altitude("Quito") == 2850
    assert altitude("Santa Cruz", "Bolivia") == 416
    assert altitude("Santa Cruz", "Spain") == 10
    assert altitude("Ciudad inventada") is None
    assert altitude("") is None


def _g(rows):
    return pd.DataFrame(rows, columns=["date", "event_id", "home_id", "away_id", "venue_city", "venue_country"]).assign(
        date=lambda d: pd.to_datetime(d["date"]))


def test_features_sin_fugas_y_signo():
    g = _g([
        ("2024-01-01", 1, "BOL", "X", "La Paz", "Bolivia"),        # BOL aún sin historial: subida 0
        ("2024-01-01", 2, "ARG", "Y", "Buenos Aires", "Argentina"),
        ("2024-02-01", 3, "BOL", "ARG", "La Paz", "Bolivia"),      # ARG sube 3.615 m, BOL 0
        ("2024-03-01", 4, "ARG", "BOL", "Buenos Aires", "Argentina"),  # nadie sube
        ("2024-04-01", 5, "Z", "ARG", "Ciudad inventada", "?"),    # sede sin altitud: 0
    ])
    f = features(g).set_index("event_id")
    assert f.loc[1, "altitud"] == 0.0
    assert abs(f.loc[3, "altitud"] - (3640 - 25) / 1000) < 1e-9
    assert f.loc[4, "altitud"] == 0.0
    assert f.loc[5, "altitud"] == 0.0 and pd.isna(f.loc[5, "alt_sede"])


def test_mismo_dia_no_cuenta():
    g = _g([
        ("2024-01-01", 1, "BOL", "X", "La Paz", "Bolivia"),
        ("2024-01-01", 2, "Y", "BOL", "La Paz", "Bolivia"),        # mismo día: BOL aún sin ciudad conocida
    ])
    f = features(g).set_index("event_id")
    assert f.loc[2, "altitud"] == 0.0
