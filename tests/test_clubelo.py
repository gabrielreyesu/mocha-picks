import pandas as pd

from kalshi_intl import clubelo as C


def test_norm_quita_siglas_y_tildes():
    assert C.norm("F.C. København") == "kobenhavn"
    assert C.norm("1. FC Heidenheim 1846") == "heidenheim"
    assert C.norm("Bodø/Glimt") == "bodo glimt"


def test_emparejar_nombres():
    clubs = pd.DataFrame({"Club": ["Man City", "Leicester", "Heidenheim", "Kobenhavn", "Brugge", "Lille", "Lens"],
                          "Country": ["ENG", "ENG", "GER", "DEN", "BEL", "FRA", "FRA"]})
    teams = pd.DataFrame({"id": list("abcdef"), "n": ["Manchester City", "Leicester City", "1. FC Heidenheim 1846",
                                                      "F.C. København", "Club Brugge", "Zzzz United"]})
    m = C.match_names(teams, clubs, {"b": "ENG", "e": "BEL"}).set_index("id")
    assert m.loc["a", "club"] == "Man City" and m.loc["a", "como"] == "alias"
    assert m.loc["b", "club"] == "Leicester"
    assert m.loc["c", "club"] == "Heidenheim"
    assert m.loc["d", "club"] == "Kobenhavn"
    assert m.loc["e", "club"] == "Brugge"
    assert pd.isna(m.loc["f", "club"])


def test_dias_sin_fugas():
    t = pd.DataFrame({"date": pd.to_datetime(["2024-09-17 19:00", "2024-09-17 21:00", "2024-10-01 16:45"])})
    assert C.days(t) == ["2024-09-16", "2024-09-30"]
