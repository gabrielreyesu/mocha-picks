import pandas as pd

from kalshi_soccer import localia


def test_home_adv_uses_only_previous_days(monkeypatch):
    monkeypatch.setattr(localia, "MIN_N", 2)
    f = pd.DataFrame({"date": pd.to_datetime(["2024-08-01", "2024-08-01", "2024-08-08", "2024-08-15"]), "competition": "EPL",
                      "target": ["H", "H", "A", "H"], "elo_diff": [0.0, 0.0, 100.0, 0.0]})
    o = localia.home_adv(f)
    assert list(o["hadv_lg"]) == [0.0, 0.0, 1.0, 1 / 3]          # el día 8 solo ve las dos victorias locales del día 1
    assert o.loc[2, "hadv_x_elo"] == 1.0
    f.loc[2, "target"] = "H"                                       # cambiar el propio resultado no cambia su variable
    assert localia.home_adv(f).loc[2, "hadv_lg"] == 1.0
